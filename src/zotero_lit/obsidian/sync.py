from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any

import yaml

from ..model import NormalizedRecord
from .exporter import (
    PAPERS_DIR,
    build_graph_color_groups,
    render_knowledge_graph_overlay,
    render_obsidian_vault,
)
from .knowledge_graph import KnowledgeGraph


MANIFEST_PATH = Path(".zotero-lit") / "manifest.json"
MANIFEST_VERSION = 1

# 已废弃的生成产物目录：不再生成 *.canvas，apply 时删除其中 manifest 追踪过的 stale 文件。
ABANDONED_CANVAS_DIR = "90 地图"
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
    source_path: str | None = None

    def to_dict(self) -> dict[str, str]:
        data = {
            "path": self.path,
            "action": self.action,
            "reason": self.reason,
        }
        if self.source_path:
            data["source_path"] = self.source_path
        return data


@dataclass
class SyncPlan:
    vault: Path
    actions: list[SyncAction]
    artifact_counts: dict[str, int | str]
    manifest: dict[str, Any]
    knowledge_graph_enabled: bool = False
    update_graph_config: bool = True
    applied: bool = False

    @property
    def counts(self) -> dict[str, int]:
        names = ("add", "move", "update", "skip", "conflict", "stale")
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
    *,
    keywords_config: dict[str, Any] | None = None,
    cluster_descriptions: dict[tuple[str, str], str] | None = None,
    knowledge_graph: KnowledgeGraph | None = None,
) -> SyncPlan:
    vault = Path(vault_dir)
    desired_files, artifact_counts = render_obsidian_vault(
        records,
        keywords_config=keywords_config,
        cluster_descriptions=cluster_descriptions,
        knowledge_graph=knowledge_graph,
    )
    return _plan_generated_files(
        vault,
        desired_files,
        artifact_counts,
        knowledge_graph_enabled=knowledge_graph is not None,
    )


def plan_knowledge_graph_sync(
    knowledge_graph: KnowledgeGraph,
    vault_dir: str | Path,
) -> SyncPlan:
    """Plan only the reviewed graph overlay without regenerating paper notes."""
    vault = Path(vault_dir)
    desired_files, artifact_counts = render_knowledge_graph_overlay(knowledge_graph)
    return _plan_generated_files(
        vault,
        desired_files,
        artifact_counts,
        knowledge_graph_enabled=True,
        stale_prefix="40 知识图谱/",
    )


def plan_obsidian_card_sync(
    records: list[NormalizedRecord],
    vault_dir: str | Path,
) -> SyncPlan:
    """Plan only exact paper cards; never regenerate aggregate Vault pages."""
    vault = Path(vault_dir)
    desired_files, _ = render_obsidian_vault(records)
    paper_files = {
        path: content
        for path, content in desired_files.items()
        if path.parts and path.parts[0] == PAPERS_DIR
    }
    return _plan_generated_files(
        vault,
        paper_files,
        {"papers": len(paper_files)},
        knowledge_graph_enabled=False,
        report_stale=False,
        update_graph_config=False,
    )


def _plan_generated_files(
    vault: Path,
    desired_files: dict[Path, str],
    artifact_counts: dict[str, int | str],
    *,
    knowledge_graph_enabled: bool,
    stale_prefix: str | None = None,
    report_stale: bool = True,
    update_graph_config: bool = True,
) -> SyncPlan:
    old_manifest = _load_manifest(vault)
    old_entries = old_manifest.get("files", {})
    actions: list[SyncAction] = []
    next_entries: dict[str, dict[str, str]] = dict(old_entries)
    desired_keys = {path.as_posix() for path in desired_files}
    move_sources = _find_move_sources(
        vault,
        old_entries,
        desired_keys,
    )
    claimed_sources: set[str] = set()

    for relative_path in sorted(desired_files, key=lambda path: path.as_posix().casefold()):
        desired = desired_files[relative_path]
        path_key = relative_path.as_posix()
        target = vault / relative_path
        old_entry = old_entries.get(path_key)
        desired_identity = _frontmatter_identity(desired)

        if target.is_symlink():
            actions.append(SyncAction(path_key, "conflict", "target_is_not_a_regular_file"))
            continue

        if not target.exists():
            source_paths = (
                move_sources.get(desired_identity, [])
                if desired_identity
                else []
            )
            if source_paths:
                claimed_sources.update(source_paths)
                if len(source_paths) > 1:
                    actions.append(
                        SyncAction(
                            path_key,
                            "conflict",
                            "multiple_source_paths_for_record",
                        )
                    )
                    continue
                source_path = source_paths[0]
                action = _plan_tracked_move(
                    vault,
                    path_key,
                    desired,
                    desired_identity,
                    source_path,
                    old_entries[source_path],
                )
                actions.append(action)
                if action.action != "conflict" and action.managed_hash:
                    next_entries.pop(source_path, None)
                    next_entries[path_key] = {"managed_hash": action.managed_hash}
                continue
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
            action = _plan_untracked_file(
                path_key,
                existing,
                desired,
                desired_identity=desired_identity,
            )
        else:
            action = _plan_tracked_file(
                path_key,
                existing,
                desired,
                old_entry,
                desired_identity=desired_identity,
            )
        actions.append(action)
        if action.action != "conflict" and action.managed_hash:
            next_entries[path_key] = {"managed_hash": action.managed_hash}

    if report_stale:
        stale_keys = set(old_entries) - desired_keys
        if stale_prefix is not None:
            stale_keys = {path for path in stale_keys if path.startswith(stale_prefix)}
        for path_key in sorted(stale_keys, key=str.casefold):
            if path_key in claimed_sources:
                continue
            actions.append(SyncAction(path_key, "stale", "no_longer_generated"))

    manifest = {
        "version": MANIFEST_VERSION,
        "files": dict(sorted(next_entries.items())),
    }
    return SyncPlan(
        vault,
        actions,
        artifact_counts,
        manifest,
        knowledge_graph_enabled=knowledge_graph_enabled,
        update_graph_config=update_graph_config,
    )


def sync_obsidian_vault(
    records: list[NormalizedRecord],
    vault_dir: str | Path,
    *,
    apply: bool = False,
    keywords_config: dict[str, Any] | None = None,
    cluster_descriptions: dict[tuple[str, str], str] | None = None,
    knowledge_graph: KnowledgeGraph | None = None,
) -> SyncPlan:
    plan = plan_obsidian_sync(
        records,
        vault_dir,
        keywords_config=keywords_config,
        cluster_descriptions=cluster_descriptions,
        knowledge_graph=knowledge_graph,
    )
    return _apply_sync_plan(plan) if apply else plan


def sync_obsidian_cards(
    records: list[NormalizedRecord],
    vault_dir: str | Path,
    *,
    apply: bool = False,
) -> SyncPlan:
    plan = plan_obsidian_card_sync(records, vault_dir)
    return _apply_sync_plan(plan) if apply else plan


def sync_knowledge_graph_vault(
    knowledge_graph: KnowledgeGraph,
    vault_dir: str | Path,
    *,
    apply: bool = False,
) -> SyncPlan:
    plan = plan_knowledge_graph_sync(knowledge_graph, vault_dir)
    return _apply_sync_plan(plan) if apply else plan


def _apply_sync_plan(plan: SyncPlan) -> SyncPlan:
    if plan.counts["conflict"]:
        return plan

    for action in plan.actions:
        if action.action in {"add", "update"} and action.content is not None:
            _atomic_write(plan.vault / action.path, action.content)
        elif (
            action.action == "move"
            and action.content is not None
            and action.source_path is not None
        ):
            _atomic_write(plan.vault / action.path, action.content)
            (plan.vault / action.source_path).unlink()
        elif action.action == "stale" and _is_abandoned_canvas(action.path):
            _safe_unlink(plan.vault / action.path)
    if plan.update_graph_config:
        _write_graph_color_config(
            plan.vault,
            build_graph_color_groups(
                include_knowledge_graph=plan.knowledge_graph_enabled
            ),
        )
    _atomic_write(
        plan.vault / MANIFEST_PATH,
        json.dumps(plan.manifest, ensure_ascii=False, indent=2) + "\n",
    )
    plan.applied = True
    return plan


def _plan_untracked_file(
    path: str,
    existing: str,
    desired: str,
    *,
    desired_identity: str | None = None,
) -> SyncAction:
    if existing == desired:
        managed_hash = _managed_hash(desired)
        return SyncAction(path, "skip", "adopt_identical", existing, managed_hash)
    if (
        desired_identity is not None
        and _frontmatter_identity(existing) != desired_identity
    ):
        return SyncAction(path, "conflict", "target_identity_mismatch")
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
    *,
    desired_identity: str | None = None,
) -> SyncAction:
    if (
        desired_identity is not None
        and _frontmatter_identity(existing) != desired_identity
    ):
        return SyncAction(path, "conflict", "target_identity_mismatch")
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


def _plan_tracked_move(
    vault: Path,
    path: str,
    desired: str,
    desired_identity: str,
    source_path: str,
    old_entry: dict[str, Any],
) -> SyncAction:
    source = vault / source_path
    if source.is_symlink() or not source.is_file():
        return SyncAction(
            path,
            "conflict",
            "move_source_is_not_a_regular_file",
            source_path=source_path,
        )
    existing = source.read_text(encoding="utf-8")
    if _frontmatter_identity(existing) != desired_identity:
        return SyncAction(
            path,
            "conflict",
            "move_source_identity_changed",
            source_path=source_path,
        )
    try:
        existing_hash = _managed_hash(existing)
        merged = _merge_human_region(desired, existing)
    except ValueError as error:
        return SyncAction(
            path,
            "conflict",
            str(error),
            source_path=source_path,
        )
    if existing_hash != old_entry.get("managed_hash"):
        return SyncAction(
            path,
            "conflict",
            "managed_content_changed",
            source_path=source_path,
        )
    managed_hash = _managed_hash(merged)
    return SyncAction(
        path,
        "move",
        "managed_identity_path_changed",
        merged,
        managed_hash,
        source_path,
    )


def _find_move_sources(
    vault: Path,
    old_entries: dict[str, Any],
    desired_keys: set[str],
) -> dict[str, list[str]]:
    sources: dict[str, list[str]] = {}
    for path_key in old_entries:
        if path_key in desired_keys:
            continue
        source = vault / path_key
        if source.is_symlink() or not source.is_file():
            continue
        identity = _frontmatter_identity(source.read_text(encoding="utf-8"))
        if identity:
            sources.setdefault(identity, []).append(path_key)
    return sources


def _is_paper_path(path: str) -> bool:
    return path.startswith(f"{PAPERS_DIR}/") and path.endswith(".md")


def _frontmatter_identity(content: str) -> str | None:
    if not content.startswith("---\n"):
        return None
    parts = content.split("---", 2)
    if len(parts) != 3:
        return None
    try:
        frontmatter = yaml.safe_load(parts[1])
    except yaml.YAMLError:
        return None
    if not isinstance(frontmatter, dict):
        return None
    zotero_key = frontmatter.get("zotero_key") or frontmatter.get("zotero-key")
    if zotero_key not in (None, ""):
        return f"zotero:{zotero_key}"
    if frontmatter.get("id") not in (None, ""):
        return f"id:{frontmatter['id']}"
    if frontmatter.get("episode_id") not in (None, ""):
        return f"episode:{frontmatter['episode_id']}"
    return None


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


def _safe_unlink(path: Path) -> None:
    """删除已废弃的生成文件；目标非常规文件（symlink 等）不动。"""
    if path.is_symlink():
        return
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def _is_abandoned_canvas(path: str) -> bool:
    return path.startswith(f"{ABANDONED_CANVAS_DIR}/") and path.endswith(".canvas")


def _write_graph_color_config(vault: Path, color_groups: list[dict[str, Any]]) -> None:
    """把 Graph View 配色合并写入 <vault>/.obsidian/graph.json。

    graph.json 是 Obsidian 应用配置，Obsidian 改图谱设置时会重写，故不做
    manifest 追踪；只动 colorGroups 键，保留其余键与用户已有分组（追加在后，
    我们的分组先匹配先上色）。
    """
    target = vault / ".obsidian" / "graph.json"
    if target.is_symlink():
        # 不穿透也不覆盖用户的 symlink（可能指向多端同步的 graph.json）。
        return
    data: dict[str, Any] = {}
    if target.exists() and target.is_file():
        try:
            loaded = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except json.JSONDecodeError:
            data = {}
    existing = data.get("colorGroups")
    if not isinstance(existing, list):
        existing = []
    ours_queries = {group.get("query") for group in color_groups}
    data["colorGroups"] = color_groups + [
        group for group in existing if group.get("query") not in ours_queries
    ]
    _atomic_write(target, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
