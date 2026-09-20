from __future__ import annotations

import json
from pathlib import Path

from zotero_lit.model import NormalizedRecord
from zotero_lit.obsidian import plan_obsidian_sync, sync_obsidian_cards, sync_obsidian_vault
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


def _paper(vault: Path, title: str = "A Reliable Research Workflow") -> Path:
    return vault / "10 文献" / f"{title}.md"


def test_dry_run_does_not_write_and_apply_creates_manifest(tmp_path: Path):
    vault = tmp_path / "Vault"

    dry_run = sync_obsidian_vault([_record()], vault)

    assert dry_run.counts == {
        "add": 3,
        "move": 0,
        "update": 0,
        "skip": 0,
        "conflict": 0,
        "stale": 0,
    }
    assert dry_run.applied is False
    assert not vault.exists()

    applied = sync_obsidian_vault([_record()], vault, apply=True)

    assert applied.applied is True
    assert _paper(vault).exists()
    manifest = json.loads((vault / ".zotero-lit" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["version"] == 1
    assert "10 文献/A Reliable Research Workflow.md" in manifest["files"]

    unchanged = plan_obsidian_sync([_record()], vault)
    assert unchanged.counts == {
        "add": 0,
        "move": 0,
        "update": 0,
        "skip": 3,
        "conflict": 0,
        "stale": 0,
    }


def test_targeted_card_sync_does_not_regenerate_aggregate_pages(tmp_path: Path):
    vault = tmp_path / "Vault"
    records = [_record(), _record(zotero_key="EFGH5678", title="Second Paper")]
    sync_obsidian_vault(records, vault, apply=True)
    aggregate_before = {
        path.relative_to(vault).as_posix(): path.read_bytes()
        for path in vault.rglob("*")
        if path.is_file()
        and not path.relative_to(vault).as_posix().startswith("10 文献/")
        and path.relative_to(vault).as_posix() != ".zotero-lit/manifest.json"
    }

    changed = _record()
    changed.fact["abstract_note"] = "A newly verified abstract."
    plan = sync_obsidian_cards([changed], vault, apply=True)

    aggregate_after = {
        path.relative_to(vault).as_posix(): path.read_bytes()
        for path in vault.rglob("*")
        if path.is_file()
        and not path.relative_to(vault).as_posix().startswith("10 文献/")
        and path.relative_to(vault).as_posix() != ".zotero-lit/manifest.json"
    }
    assert plan.counts == {
        "add": 0,
        "move": 0,
        "update": 1,
        "skip": 0,
        "conflict": 0,
        "stale": 0,
    }
    assert aggregate_after == aggregate_before
    assert "A newly verified abstract." in _paper(vault).read_text(encoding="utf-8")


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

    renamed = _paper(vault, "A Revised Reliable Research Workflow")
    assert plan.counts["move"] == 1
    assert not paper.exists()
    updated = renamed.read_text(encoding="utf-8")
    assert "# A Revised Reliable Research Workflow" in updated
    assert "这是我的长期阅读笔记。" in updated

    manifest = json.loads(
        (vault / ".zotero-lit" / "manifest.json").read_text(encoding="utf-8")
    )
    assert "10 文献/A Reliable Research Workflow.md" not in manifest["files"]
    assert "10 文献/A Revised Reliable Research Workflow.md" in manifest["files"]


def test_legacy_zotero_key_path_is_migrated_to_title(tmp_path: Path):
    vault = tmp_path / "Vault"
    sync_obsidian_vault([_record()], vault, apply=True)
    title_path = _paper(vault)
    legacy_path = vault / "10 文献" / "zotero-ABCD1234.md"
    title_path.rename(legacy_path)
    manifest_path = vault / ".zotero-lit" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"]["10 文献/zotero-ABCD1234.md"] = manifest["files"].pop(
        "10 文献/A Reliable Research Workflow.md"
    )
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    legacy_path.write_text(
        legacy_path.read_text(encoding="utf-8").replace(
            "## 我的理解\n\n## 研究启发",
            "## 我的理解\n\n旧路径中的人工笔记。\n\n## 研究启发",
        ),
        encoding="utf-8",
    )

    plan = sync_obsidian_vault([_record()], vault, apply=True)

    assert plan.counts["move"] == 1
    assert plan.counts["conflict"] == 0
    assert not legacy_path.exists()
    assert "旧路径中的人工笔记。" in title_path.read_text(encoding="utf-8")
    migrated_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert "10 文献/zotero-ABCD1234.md" not in migrated_manifest["files"]
    assert "10 文献/A Reliable Research Workflow.md" in migrated_manifest["files"]


def test_legacy_paths_with_duplicate_record_ids_match_by_zotero_key(tmp_path: Path):
    vault = tmp_path / "Vault"
    records = [
        _record(zotero_key="FIRST", title="First Paper"),
        _record(zotero_key="SECOND", title="Second Paper"),
    ]
    sync_obsidian_vault(records, vault, apply=True)
    manifest_path = vault / ".zotero-lit" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for key, title in (("FIRST", "First Paper"), ("SECOND", "Second Paper")):
        title_key = f"10 文献/{title}.md"
        legacy_key = f"10 文献/zotero-{key}.md"
        (vault / title_key).rename(vault / legacy_key)
        manifest["files"][legacy_key] = manifest["files"].pop(title_key)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    plan = sync_obsidian_vault(records, vault, apply=True)

    assert plan.counts["move"] == 2
    assert plan.counts["conflict"] == 0
    assert _paper(vault, "First Paper").exists()
    assert _paper(vault, "Second Paper").exists()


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
    canvas = vault / "90 地图" / "个人画布.canvas"
    canvas.parent.mkdir(parents=True)
    canvas.write_text('{"nodes": [{"id": "personal"}], "edges": []}\n', encoding="utf-8")

    plan = sync_obsidian_vault([_record()], vault, apply=True)

    assert plan.applied is True
    assert json.loads(canvas.read_text(encoding="utf-8"))["nodes"][0]["id"] == "personal"


def test_directory_at_target_path_is_reported_as_conflict(tmp_path: Path):
    vault = tmp_path / "Vault"
    paper = _paper(vault)
    paper.mkdir(parents=True)

    plan = sync_obsidian_vault([_record()], vault, apply=True)

    assert any(
        action.path == "10 文献/A Reliable Research Workflow.md"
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
    second_paper = _paper(vault, "Second Paper")

    plan = sync_obsidian_vault([_record()], vault, apply=True)

    assert plan.counts["stale"] == 2
    assert plan.applied is True
    assert second_paper.exists()
    manifest = json.loads((vault / ".zotero-lit" / "manifest.json").read_text(encoding="utf-8"))
    assert "10 文献/Second Paper.md" in manifest["files"]


def test_title_move_refuses_tampered_managed_content(tmp_path: Path):
    vault = tmp_path / "Vault"
    sync_obsidian_vault([_record()], vault, apply=True)
    old_paper = _paper(vault)
    tampered = old_paper.read_text(encoding="utf-8").replace(
        "A verified abstract.",
        "手动修改自动区",
    )
    old_paper.write_text(tampered, encoding="utf-8")

    plan = sync_obsidian_vault(
        [_record(title="Renamed Paper")],
        vault,
        apply=True,
    )

    assert plan.counts["conflict"] == 1
    assert plan.applied is False
    assert old_paper.read_text(encoding="utf-8") == tampered
    assert not _paper(vault, "Renamed Paper").exists()


def test_title_swap_conflicts_instead_of_swapping_human_regions(tmp_path: Path):
    vault = tmp_path / "Vault"
    first = _record(zotero_key="FIRST", title="First Paper")
    second = _record(zotero_key="SECOND", title="Second Paper")
    sync_obsidian_vault([first, second], vault, apply=True)
    first_path = _paper(vault, "First Paper")
    second_path = _paper(vault, "Second Paper")
    first_path.write_text(
        first_path.read_text(encoding="utf-8").replace(
            "## 我的理解\n\n## 研究启发",
            "## 我的理解\n\n第一篇人工笔记。\n\n## 研究启发",
        ),
        encoding="utf-8",
    )
    second_path.write_text(
        second_path.read_text(encoding="utf-8").replace(
            "## 我的理解\n\n## 研究启发",
            "## 我的理解\n\n第二篇人工笔记。\n\n## 研究启发",
        ),
        encoding="utf-8",
    )

    first.fact["title"] = "Second Paper"
    second.fact["title"] = "First Paper"
    plan = sync_obsidian_vault([first, second], vault, apply=True)

    assert plan.counts["conflict"] == 2
    assert plan.applied is False
    assert "第一篇人工笔记。" in first_path.read_text(encoding="utf-8")
    assert "第二篇人工笔记。" in second_path.read_text(encoding="utf-8")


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


EXPECTED_GRAPH_QUERIES = [
    'path:"00 首页"',
    'path:"20 主题"',
    'path:"30 关键词"',
    'path:"10 文献" [importance:>=5]',
    'path:"10 文献" [importance:>=4]',
    'path:"10 文献" [importance:>=3]',
]


def test_apply_writes_graph_json_color_groups(tmp_path: Path):
    vault = tmp_path / "Vault"
    sync_obsidian_vault([_record()], vault, apply=True)

    graph = vault / ".obsidian" / "graph.json"
    assert graph.exists()
    data = json.loads(graph.read_text(encoding="utf-8"))
    assert [group["query"] for group in data["colorGroups"]] == EXPECTED_GRAPH_QUERIES
    # 首组 home 黄
    assert data["colorGroups"][0]["color"] == {"a": 1, "rgb": int("f1c40f", 16)}


def test_graph_json_created_when_missing(tmp_path: Path):
    vault = tmp_path / "Vault"
    sync_obsidian_vault([_record()], vault, apply=True)

    data = json.loads(
        (vault / ".obsidian" / "graph.json").read_text(encoding="utf-8")
    )
    assert len(data["colorGroups"]) == 6


def test_apply_preserves_user_color_groups_and_other_keys(tmp_path: Path):
    vault = tmp_path / "Vault"
    (vault / ".obsidian").mkdir(parents=True)
    (vault / ".obsidian" / "graph.json").write_text(
        json.dumps(
            {
                "colorGroups": [
                    {"query": "tag:#mine", "color": {"a": 1, "rgb": 0}},
                ],
                "search": 'path:"00 首页"',
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    sync_obsidian_vault([_record()], vault, apply=True)

    data = json.loads((vault / ".obsidian" / "graph.json").read_text(encoding="utf-8"))
    queries = [group["query"] for group in data["colorGroups"]]
    assert queries[:6] == EXPECTED_GRAPH_QUERIES
    # 用户已有分组追加在我们后面（第一个匹配优先，我们的颜色先命中）
    assert queries[6:] == ["tag:#mine"]
    # 非 colorGroups 键原样保留
    assert data["search"] == 'path:"00 首页"'


def test_apply_does_not_clobber_symlinked_graph_json(tmp_path: Path):
    vault = tmp_path / "Vault"
    outside = tmp_path / "shared-graph.json"
    outside.write_text(json.dumps({"colorGroups": [{"query": "tag:#keep", "color": {"a": 1, "rgb": 0}}]}), encoding="utf-8")
    (vault / ".obsidian").mkdir(parents=True)
    (vault / ".obsidian" / "graph.json").symlink_to(outside)

    sync_obsidian_vault([_record()], vault, apply=True)

    graph = vault / ".obsidian" / "graph.json"
    assert graph.is_symlink()
    assert json.loads(outside.read_text(encoding="utf-8")) == {
        "colorGroups": [{"query": "tag:#keep", "color": {"a": 1, "rgb": 0}}]
    }


def test_dry_run_does_not_write_graph_json(tmp_path: Path):
    vault = tmp_path / "Vault"
    sync_obsidian_vault([_record()], vault, apply=True)
    graph = vault / ".obsidian" / "graph.json"
    before = graph.read_text(encoding="utf-8")

    sync_obsidian_vault([_record()], vault)  # dry-run

    assert graph.read_text(encoding="utf-8") == before


def test_apply_deletes_abandoned_canvas_files_but_keeps_untracked_ones(tmp_path: Path):
    vault = tmp_path / "Vault"
    sync_obsidian_vault([_record()], vault, apply=True)

    # 模拟旧路线 manifest 追踪过的 canvas：stale 时应被删除
    tracked_canvas = vault / "90 地图" / "llm.canvas"
    tracked_canvas.parent.mkdir(parents=True, exist_ok=True)
    tracked_canvas.write_text('{"nodes": [], "edges": []}\n', encoding="utf-8")
    manifest_path = vault / ".zotero-lit" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"]["90 地图/llm.canvas"] = {"managed_hash": "legacy-hash"}
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # 未追踪的个人 canvas：不应被标记 stale，也不应被删除
    personal_canvas = vault / "90 地图" / "个人画布.canvas"
    personal_canvas.write_text(
        '{"nodes": [{"id": "personal"}], "edges": []}\n',
        encoding="utf-8",
    )

    plan = sync_obsidian_vault([_record()], vault, apply=True)

    assert plan.applied is True
    assert not tracked_canvas.exists()
    assert json.loads(personal_canvas.read_text(encoding="utf-8"))["nodes"][0][
        "id"
    ] == "personal"
