from __future__ import annotations

import json
from pathlib import Path

from zotero_lit.model import NormalizedRecord
from zotero_lit.obsidian import plan_obsidian_sync, sync_obsidian_vault
from zotero_lit.obsidian_sync import main


def _record(
    *,
    zotero_key: str = "ABCD1234",
    title: str = "A Reliable Research Workflow",
    topic: str = "agent debugging",
) -> NormalizedRecord:
    return NormalizedRecord(
        id="paper-123",
        fact={
            "zotero_key": zotero_key,
            "title": title,
            "creators": [
                {
                    "creator_type": "author",
                    "given": "Ada",
                    "family": "Lovelace",
                }
            ],
            "year": 2026,
            "doi": "10.1000/example",
            "publication_title": "Reliable Systems",
            "abstract_note": "A verified abstract.",
        },
        management={
            "topics": [{"name": topic, "source": "user"}],
            "collections": ["AI Coding/Debugging"],
            "tags": [],
            "pdf": {"path": None, "status": "missing"},
            "attachments": [],
            "notes": None,
        },
    )


def _paper(vault: Path, key: str = "ABCD1234") -> Path:
    return vault / "10 文献" / f"zotero-{key}.md"


def test_dry_run_does_not_write_and_apply_creates_manifest(tmp_path: Path):
    vault = tmp_path / "Vault"

    dry_run = sync_obsidian_vault([_record()], vault)

    assert dry_run.counts == {"add": 5, "update": 0, "skip": 0, "conflict": 0, "stale": 0}
    assert dry_run.applied is False
    assert not vault.exists()

    applied = sync_obsidian_vault([_record()], vault, apply=True)

    assert applied.applied is True
    assert _paper(vault).exists()
    manifest = json.loads((vault / ".zotero-lit" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["version"] == 1
    assert "10 文献/zotero-ABCD1234.md" in manifest["files"]

    unchanged = plan_obsidian_sync([_record()], vault)
    assert unchanged.counts == {"add": 0, "update": 0, "skip": 5, "conflict": 0, "stale": 0}


def test_update_preserves_human_region(tmp_path: Path):
    vault = tmp_path / "Vault"
    sync_obsidian_vault([_record()], vault, apply=True)
    paper = _paper(vault)
    original = paper.read_text(encoding="utf-8")
    edited = original.replace(
        "## 我的理解\n\n## 研究启发",
        "## 我的理解\n\n这是我的长期阅读笔记。\n\n## 研究启发",
    )
    paper.write_text(edited, encoding="utf-8")

    plan = sync_obsidian_vault(
        [_record(title="A Revised Reliable Research Workflow")],
        vault,
        apply=True,
    )

    assert plan.counts["update"] >= 1
    updated = paper.read_text(encoding="utf-8")
    assert "# A Revised Reliable Research Workflow" in updated
    assert "这是我的长期阅读笔记。" in updated


def test_generated_region_change_causes_conflict_without_overwrite(tmp_path: Path):
    vault = tmp_path / "Vault"
    sync_obsidian_vault([_record()], vault, apply=True)
    paper = _paper(vault)
    tampered = paper.read_text(encoding="utf-8").replace("A verified abstract.", "手动修改自动区")
    paper.write_text(tampered, encoding="utf-8")

    plan = sync_obsidian_vault(
        [_record(title="A Revised Reliable Research Workflow")],
        vault,
        apply=True,
    )

    assert plan.counts["conflict"] == 1
    assert plan.applied is False
    assert paper.read_text(encoding="utf-8") == tampered


def test_unknown_and_malformed_files_are_not_overwritten(tmp_path: Path):
    unknown_vault = tmp_path / "Unknown"
    unknown_paper = _paper(unknown_vault)
    unknown_paper.parent.mkdir(parents=True)
    unknown_paper.write_text("personal file", encoding="utf-8")

    unknown_plan = sync_obsidian_vault([_record()], unknown_vault, apply=True)

    assert unknown_plan.counts["conflict"] == 1
    assert unknown_plan.applied is False
    assert unknown_paper.read_text(encoding="utf-8") == "personal file"

    malformed_vault = tmp_path / "Malformed"
    sync_obsidian_vault([_record()], malformed_vault, apply=True)
    malformed_paper = _paper(malformed_vault)
    malformed = malformed_paper.read_text(encoding="utf-8").replace(
        "<!-- zotero-lit:human:end -->",
        "",
    )
    malformed_paper.write_text(malformed, encoding="utf-8")

    malformed_plan = sync_obsidian_vault([_record(title="Changed")], malformed_vault, apply=True)

    assert malformed_plan.counts["conflict"] == 1
    assert malformed_plan.applied is False
    assert malformed_paper.read_text(encoding="utf-8") == malformed


def test_unknown_canvas_is_not_adopted_or_overwritten(tmp_path: Path):
    vault = tmp_path / "Vault"
    canvas = vault / "90 地图" / "文献知识总览.canvas"
    canvas.parent.mkdir(parents=True)
    canvas.write_text('{"nodes": [{"id": "personal"}], "edges": []}\n', encoding="utf-8")

    plan = sync_obsidian_vault([_record()], vault, apply=True)

    assert any(
        action.path == "90 地图/文献知识总览.canvas" and action.action == "conflict"
        for action in plan.actions
    )
    assert plan.applied is False
    assert json.loads(canvas.read_text(encoding="utf-8"))["nodes"][0]["id"] == "personal"


def test_directory_at_target_path_is_reported_as_conflict(tmp_path: Path):
    vault = tmp_path / "Vault"
    paper = _paper(vault)
    paper.mkdir(parents=True)

    plan = sync_obsidian_vault([_record()], vault, apply=True)

    assert any(
        action.path == "10 文献/zotero-ABCD1234.md"
        and action.action == "conflict"
        and action.reason == "target_is_not_a_regular_file"
        for action in plan.actions
    )
    assert plan.applied is False
    assert paper.is_dir()


def test_stale_files_are_reported_but_not_deleted(tmp_path: Path):
    vault = tmp_path / "Vault"
    second = _record(zotero_key="SECOND", title="Second Paper", topic="software testing")
    sync_obsidian_vault([_record(), second], vault, apply=True)
    second_paper = _paper(vault, "SECOND")

    plan = sync_obsidian_vault([_record()], vault, apply=True)

    assert plan.counts["stale"] == 3
    assert plan.applied is True
    assert second_paper.exists()
    manifest = json.loads((vault / ".zotero-lit" / "manifest.json").read_text(encoding="utf-8"))
    assert "10 文献/zotero-SECOND.md" in manifest["files"]


def test_cli_defaults_to_dry_run_and_apply_writes(tmp_path: Path, capsys):
    records_path = tmp_path / "records.normalized.json"
    records_path.write_text(
        json.dumps([_record().to_dict()], ensure_ascii=False),
        encoding="utf-8",
    )
    vault = tmp_path / "Vault"

    assert main([str(records_path), "--vault", str(vault)]) == 0
    dry_run_output = json.loads(capsys.readouterr().out)
    assert dry_run_output["mode"] == "dry-run"
    assert not vault.exists()

    assert main([str(records_path), "--vault", str(vault), "--apply"]) == 0
    apply_output = json.loads(capsys.readouterr().out)
    assert apply_output["mode"] == "apply"
    assert apply_output["applied"] is True
    assert (vault / ".zotero-lit" / "manifest.json").exists()

    paper = _paper(vault)
    paper.write_text(
        paper.read_text(encoding="utf-8").replace("A verified abstract.", "tampered"),
        encoding="utf-8",
    )
    assert main([str(records_path), "--vault", str(vault), "--apply"]) == 2
    conflict_output = json.loads(capsys.readouterr().out)
    assert conflict_output["counts"]["conflict"] == 1
    assert conflict_output["applied"] is False


def test_annotation_comment_change_stays_in_zotero_and_preserves_human_region(
    tmp_path: Path,
):
    vault = tmp_path / "Vault"
    record = _record()
    record.management["annotations"] = [
        {
            "key": "ANN1",
            "attachment_key": "PDF1",
            "type": "highlight",
            "text": "First highlight",
            "comment": "",
            "page_label": "2",
            "sort_index": "00002",
            "zotero_uri": "zotero://open-pdf/library/items/PDF1?page=2&annotation=ANN1",
        }
    ]
    sync_obsidian_vault([record], vault, apply=True)
    paper = _paper(vault)
    paper.write_text(
        paper.read_text(encoding="utf-8").replace(
            "## 我的理解\n\n## 研究启发",
            "## 我的理解\n\n人工阅读结论。\n\n## 研究启发",
        ),
        encoding="utf-8",
    )

    record.management["annotations"][0]["comment"] = "New Zotero comment"
    plan = sync_obsidian_vault([record], vault, apply=True)

    assert plan.counts["conflict"] == 0
    assert plan.applied is True
    updated = paper.read_text(encoding="utf-8")
    assert plan.counts["update"] == 0
    assert "New Zotero comment" not in updated
    assert "人工阅读结论。" in updated
