from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any

from ..model import NormalizedRecord
from .exporter import render_obsidian_vault


MANIFEST_PATH = Path(".zotero-lit") / "manifest.json"
MANIFEST_VERSION = 1
GENERATED_START = "<!-- zotero-lit:generated:start -->"
GENERATED_END = "<!-- zotero-lit:generated:end -->"
HUMAN_START = "<!-- zotero-lit:human:start -->"
HUMAN_END = "<!-- zotero-lit:human:end -->"
HUMAN_PLACEHOLDER = "<!-- zotero-lit:human:content -->"


@dataclass(frozen=True)
class SyncAction:
    path: str
    action: str
    reason: str
    content: str | None = None
    managed_hash: str | None = None

    def to_dict(self) -> dict[str, str]:
        return {
            "path": self.path,
            "action": self.action,
            "reason": self.reason,
        }


@dataclass
class SyncPlan:
    vault: Path
    actions: list[SyncAction]
    artifact_counts: dict[str, int | str]
    manifest: dict[str, Any]
    applied: bool = False

    @property
    def counts(self) -> dict[str, int]:
        names = ("add", "update", "skip", "conflict", "stale")
        return {
            name: sum(action.action == name for action in self.actions)
            for name in names
        }

    def to_dict(self, *, mode: str) -> dict[str, Any]:
        return {
            "mode": mode,
            "applied": self.applied,
            "vault": str(self.vault),
            "counts": self.counts,
            "artifacts": self.artifact_counts,
            "actions": [action.to_dict() for action in self.actions],
        }


def plan_obsidian_sync(
    records: list[NormalizedRecord],
    vault_dir: str | Path,
) -> SyncPlan:
    vault = Path(vault_dir)
    desired_files, artifact_counts = render_obsidian_vault(records)
    old_manifest = _load_manifest(vault)
    old_entries = old_manifest.get("files", {})
    actions: list[SyncAction] = []
    next_entries: dict[str, dict[str, str]] = dict(old_entries)

    for relative_path in sorted(desired_files, key=lambda path: path.as_posix().casefold()):
        desired = desired_files[relative_path]
        path_key = relative_path.as_posix()
        target = vault / relative_path
        old_entry = old_entries.get(path_key)

        if target.is_symlink():
            actions.append(SyncAction(path_key, "conflict", "target_is_not_a_regular_file"))
            continue

        if not target.exists():
            managed_hash = _managed_hash(desired)
            actions.append(
                SyncAction(
                    path_key,
                    "add",
                    "new_file" if old_entry is None else "recreate_missing",
                    desired,
                    managed_hash,
                )
            )
            next_entries[path_key] = {"managed_hash": managed_hash}
            continue

        if not target.is_file():
            actions.append(SyncAction(path_key, "conflict", "target_is_not_a_regular_file"))
            continue

        existing = target.read_text(encoding="utf-8")
        if old_entry is None:
            action = _plan_untracked_file(path_key, existing, desired)
        else:
            action = _plan_tracked_file(path_key, existing, desired, old_entry)
        actions.append(action)
        if action.action != "conflict" and action.managed_hash:
            next_entries[path_key] = {"managed_hash": action.managed_hash}

    desired_keys = {path.as_posix() for path in desired_files}
    for path_key in sorted(set(old_entries) - desired_keys, key=str.casefold):
        actions.append(SyncAction(path_key, "stale", "no_longer_generated"))

    manifest = {
        "version": MANIFEST_VERSION,
        "files": dict(sorted(next_entries.items())),
    }
    return SyncPlan(vault, actions, artifact_counts, manifest)


def sync_obsidian_vault(
    records: list[NormalizedRecord],
    vault_dir: str | Path,
    *,
    apply: bool = False,
) -> SyncPlan:
    plan = plan_obsidian_sync(records, vault_dir)
    if not apply or plan.counts["conflict"]:
        return plan

    for action in plan.actions:
        if action.action in {"add", "update"} and action.content is not None:
            _atomic_write(plan.vault / action.path, action.content)
    _atomic_write(
        plan.vault / MANIFEST_PATH,
        json.dumps(plan.manifest, ensure_ascii=False, indent=2) + "\n",
    )
    plan.applied = True
    return plan


def _plan_untracked_file(path: str, existing: str, desired: str) -> SyncAction:
    if existing == desired:
        managed_hash = _managed_hash(desired)
        return SyncAction(path, "skip", "adopt_identical", existing, managed_hash)
    if GENERATED_START not in existing or GENERATED_START not in desired:
        return SyncAction(path, "conflict", "untracked_target")
    try:
        _managed_hash(existing)
        merged = _merge_human_region(desired, existing)
    except ValueError as error:
        return SyncAction(path, "conflict", str(error))
    managed_hash = _managed_hash(merged)
    return SyncAction(path, "update", "adopt_legacy_generated_file", merged, managed_hash)


def _plan_tracked_file(
    path: str,
    existing: str,
    desired: str,
    old_entry: dict[str, Any],
) -> SyncAction:
    try:
        existing_hash = _managed_hash(existing)
        merged = _merge_human_region(desired, existing)
    except ValueError as error:
        return SyncAction(path, "conflict", str(error))

    if existing_hash != old_entry.get("managed_hash"):
        return SyncAction(path, "conflict", "managed_content_changed")

    managed_hash = _managed_hash(merged)
    if merged == existing:
        return SyncAction(path, "skip", "unchanged", existing, managed_hash)
    return SyncAction(path, "update", "generated_content_changed", merged, managed_hash)


def _merge_human_region(desired: str, existing: str) -> str:
    desired_region = _human_region(desired)
    existing_region = _human_region(existing)
    if desired_region is None and existing_region is None:
        return desired
    if desired_region is None or existing_region is None:
        raise ValueError("ownership_markers_malformed")
    desired_start, desired_end = desired_region
    existing_start, existing_end = existing_region
    return desired[:desired_start] + existing[existing_start:existing_end] + desired[desired_end:]


def _managed_hash(content: str) -> str:
    generated_starts = content.count(GENERATED_START)
    generated_ends = content.count(GENERATED_END)
    if generated_starts != generated_ends or generated_starts not in {0, 1}:
        raise ValueError("generated_markers_malformed")
    if generated_starts and content.index(GENERATED_END) < content.index(GENERATED_START):
        raise ValueError("generated_markers_malformed")
    human_region = _human_region(content)
    if human_region is None:
        managed = content
    else:
        start, end = human_region
        managed = content[:start] + HUMAN_PLACEHOLDER + content[end:]
    return hashlib.sha256(managed.encode("utf-8")).hexdigest()


def _human_region(content: str) -> tuple[int, int] | None:
    start_count = content.count(HUMAN_START)
    end_count = content.count(HUMAN_END)
    if start_count == 0 and end_count == 0:
        return None
    if start_count != 1 or end_count != 1:
        raise ValueError("ownership_markers_malformed")
    marker_start = content.index(HUMAN_START)
    content_start = marker_start + len(HUMAN_START)
    content_end = content.index(HUMAN_END)
    if content_end < content_start:
        raise ValueError("ownership_markers_malformed")
    return content_start, content_end


def _load_manifest(vault: Path) -> dict[str, Any]:
    path = vault / MANIFEST_PATH
    if not path.exists():
        return {"version": MANIFEST_VERSION, "files": {}}
    if path.is_symlink() or not path.is_file():
        raise ValueError("Obsidian manifest is not a regular file")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != MANIFEST_VERSION or not isinstance(data.get("files"), dict):
        raise ValueError("unsupported Obsidian manifest")
    return data


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        temporary_path.replace(path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()
