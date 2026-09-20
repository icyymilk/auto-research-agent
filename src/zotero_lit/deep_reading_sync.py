from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import shutil
from typing import Any

import yaml

from .obsidian.sync import (
    GENERATED_END,
    GENERATED_START,
    HUMAN_END,
    HUMAN_START,
    _apply_sync_plan,
    _plan_generated_files,
)


class DeepReadingSyncError(RuntimeError):
    pass


def _split_frontmatter(content: str, path: Path) -> tuple[dict[str, Any], str]:
    if not content.startswith("---\n"):
        raise DeepReadingSyncError(f"missing YAML frontmatter: {path}")
    parts = content.split("---", 2)
    if len(parts) != 3:
        raise DeepReadingSyncError(f"invalid YAML frontmatter: {path}")
    try:
        metadata = yaml.safe_load(parts[1])
    except yaml.YAMLError as error:
        raise DeepReadingSyncError(f"invalid YAML frontmatter: {path}") from error
    if not isinstance(metadata, dict):
        raise DeepReadingSyncError(f"frontmatter must be an object: {path}")
    return metadata, parts[2].lstrip("\n")


def _source_root(path: Path) -> Path:
    for parent in (path, *path.parents):
        if (parent / ".git").exists():
            return parent
    return path.parent


def _hash_files(paths: list[Path], options: dict[str, str]) -> str:
    digest = hashlib.sha256()
    digest.update(json.dumps(options, ensure_ascii=False, sort_keys=True).encode())
    for path in sorted(paths, key=lambda value: value.as_posix().casefold()):
        digest.update(path.name.encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def plan_deep_reading_sync(
    source_dir: str | Path,
    vault: str | Path,
    *,
    vault_relative_dir: str,
    resource_relative_dir: str,
) -> dict[str, Any]:
    source = Path(source_dir).resolve()
    vault_path = Path(vault).resolve()
    if not source.is_dir():
        raise DeepReadingSyncError(f"source directory does not exist: {source}")
    markdown = sorted(source.glob("*.md"), key=lambda value: value.name.casefold())
    if not markdown:
        raise DeepReadingSyncError("source directory contains no Markdown files")
    images = sorted(
        (source / "images").glob("*"), key=lambda value: value.name.casefold()
    ) if (source / "images").is_dir() else []
    if any(path.is_symlink() or not path.is_file() for path in markdown + images):
        raise DeepReadingSyncError("source batch contains a symlink or non-regular file")

    source_root = _source_root(source)
    batch_token = re.sub(r"[^0-9A-Za-z]+", "", source.name) or "batch"
    base = Path(vault_relative_dir)
    resource_base = Path(resource_relative_dir)
    parsed: dict[Path, tuple[dict[str, Any], str]] = {}
    target_by_stem: dict[str, Path] = {}
    for path in markdown:
        metadata, body = _split_frontmatter(path.read_text(encoding="utf-8"), path)
        filename = str(metadata.get("vault_filename") or path.name)
        if Path(filename).name != filename or not filename.endswith(".md"):
            raise DeepReadingSyncError(f"invalid vault_filename in {path}")
        target = base / filename
        if target in target_by_stem.values():
            raise DeepReadingSyncError(f"duplicate target filename: {filename}")
        parsed[path] = metadata, body
        target_by_stem[path.stem] = target

    desired: dict[Path, str] = {}
    for path, (metadata, body) in parsed.items():
        target = target_by_stem[path.stem]
        rendered_metadata = dict(metadata)
        rendered_metadata.pop("vault_filename", None)
        zotero_key = rendered_metadata.pop("zotero_key", None)
        if zotero_key:
            rendered_metadata["source_zotero_key"] = zotero_key
        rendered_metadata["generated_by"] = "PaperClean"
        rendered_metadata["source_path"] = path.relative_to(source_root).as_posix()
        paper_id = str(metadata.get("paper_id") or "index")
        rendered_metadata["id"] = f"deep-reading-{batch_token}-{paper_id}"

        body = re.sub(
            r"!\[([^\]]*)\]\(images/([^\)]+)\)",
            lambda match: f"![[{(resource_base / match.group(2)).as_posix()}|1000]]",
            body,
        )

        def rewrite_wikilink(match: re.Match[str]) -> str:
            raw_target = match.group(1)
            label = match.group(2)
            stem = Path(raw_target).stem
            mapped = target_by_stem.get(stem)
            if mapped is None:
                return match.group(0)
            return f"[[{mapped.with_suffix('').as_posix()}|{label or stem}]]"

        body = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", rewrite_wikilink, body)
        rendered = (
            "---\n"
            + yaml.safe_dump(rendered_metadata, allow_unicode=True, sort_keys=False)
            + "---\n\n"
            + GENERATED_START
            + "\n"
            + body.rstrip()
            + "\n"
            + GENERATED_END
            + "\n\n## 我的批注\n\n"
            + HUMAN_START
            + "\n\n"
            + HUMAN_END
            + "\n"
        )
        desired[target] = rendered

    sync_plan = _plan_generated_files(
        vault_path,
        desired,
        {"deep_reading_markdown": len(desired), "figure_assets": len(images)},
        knowledge_graph_enabled=False,
        report_stale=False,
        update_graph_config=False,
    )
    options = {
        "source_dir": str(source),
        "vault": str(vault_path),
        "vault_relative_dir": base.as_posix(),
        "resource_relative_dir": resource_base.as_posix(),
    }
    artifact_hash = _hash_files(markdown + images, options)
    asset_actions = []
    for image in images:
        destination = vault_path / resource_base / image.name
        source_hash = hashlib.sha256(image.read_bytes()).hexdigest()
        action = "add"
        target_hash = None
        if destination.exists():
            if destination.is_symlink() or not destination.is_file():
                action = "conflict"
            else:
                target_hash = hashlib.sha256(destination.read_bytes()).hexdigest()
                action = "skip" if target_hash == source_hash else "conflict"
        asset_actions.append(
            {
                "source": str(image),
                "target": (resource_base / image.name).as_posix(),
                "sha256": source_hash,
                "target_sha256": target_hash,
                "action": action,
            }
        )
    return {
        "schema_version": "paperclean.deep-reading-sync.v1",
        "artifact_hash": artifact_hash,
        "options": options,
        "counts": sync_plan.counts,
        "actions": [action.to_dict() for action in sync_plan.actions],
        "asset_actions": asset_actions,
        "_plan": sync_plan,
    }


def apply_deep_reading_sync(
    source_dir: str | Path,
    vault: str | Path,
    *,
    vault_relative_dir: str,
    resource_relative_dir: str,
    expected_artifact_hash: str,
    expected_target_hashes: dict[str, str] | None = None,
) -> dict[str, Any]:
    preview = plan_deep_reading_sync(
        source_dir,
        vault,
        vault_relative_dir=vault_relative_dir,
        resource_relative_dir=resource_relative_dir,
    )
    if preview["artifact_hash"] != expected_artifact_hash:
        raise DeepReadingSyncError("source or target changed after preview")
    plan = preview.pop("_plan")
    authorized_targets = expected_target_hashes or {}
    for action in preview["asset_actions"]:
        if (
            action["action"] == "conflict"
            and action.get("target_sha256")
            and authorized_targets.get(action["target"]) == action["target_sha256"]
        ):
            action["action"] = "update"
    if plan.counts["conflict"] or any(
        action["action"] == "conflict" for action in preview["asset_actions"]
    ):
        raise DeepReadingSyncError("preview contains conflicts")
    vault_path = Path(vault).resolve()
    for action in preview["asset_actions"]:
        if action["action"] not in {"add", "update"}:
            continue
        source = Path(action["source"])
        destination = vault_path / action["target"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_name(f".{destination.name}.tmp")
        shutil.copyfile(source, temporary)
        temporary.replace(destination)
    applied = _apply_sync_plan(plan)
    if not applied.applied:
        raise DeepReadingSyncError("PaperClean did not apply the Markdown plan")
    verification = verify_deep_reading_sync(
        source_dir,
        vault,
        vault_relative_dir=vault_relative_dir,
        resource_relative_dir=resource_relative_dir,
    )
    return {
        **preview,
        "mode": "apply",
        "applied": True,
        "verification": verification,
    }


def verify_deep_reading_sync(
    source_dir: str | Path,
    vault: str | Path,
    *,
    vault_relative_dir: str,
    resource_relative_dir: str,
) -> dict[str, Any]:
    preview = plan_deep_reading_sync(
        source_dir,
        vault,
        vault_relative_dir=vault_relative_dir,
        resource_relative_dir=resource_relative_dir,
    )
    plan = preview.pop("_plan")
    pending = [
        action.to_dict() for action in plan.actions if action.action != "skip"
    ]
    bad_assets = [
        action for action in preview["asset_actions"] if action["action"] != "skip"
    ]
    return {
        "verified": not pending and not bad_assets,
        "artifact_hash": preview["artifact_hash"],
        "markdown": len(plan.actions),
        "assets": len(preview["asset_actions"]),
        "pending": pending,
        "asset_mismatches": bad_assets,
    }
