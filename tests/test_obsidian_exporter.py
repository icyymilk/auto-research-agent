from __future__ import annotations

import json
from pathlib import Path

import pytest

from zotero_lit.model import NormalizedRecord
from zotero_lit.obsidian import export_obsidian_vault


def _record(
    *,
    record_id: str = "paper-123",
    zotero_key: str | None = "ABCD1234",
    title: str = "A Reliable Research Workflow",
    topics: tuple[str, ...] = ("agent debugging",),
) -> NormalizedRecord:
    return NormalizedRecord(
        id=record_id,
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
            "topics": [{"name": topic, "source": "user"} for topic in topics],
            "collections": ["AI Coding/Debugging"],
            "tags": [],
            "pdf": {"path": None, "status": "missing"},
            "attachments": [],
            "notes": None,
        },
    )


def test_export_creates_paper_note_topic_moc_and_canvases(tmp_path: Path):
    summary = export_obsidian_vault([_record()], tmp_path)

    paper = tmp_path / "10 文献" / "zotero-ABCD1234.md"
    topic = tmp_path / "20 主题" / "agent debugging.md"
    overview_canvas = tmp_path / "90 地图" / "文献知识总览.canvas"
    topic_canvas = tmp_path / "90 地图" / "agent debugging.canvas"

    assert summary == {
        "root": ".",
        "notes": 1,
        "topics": 1,
        "canvases": 2,
    }
    assert paper.exists()
    assert topic.exists()
    assert overview_canvas.exists()
    assert topic_canvas.exists()

    note = paper.read_text(encoding="utf-8")
    assert "zotero_key: ABCD1234" in note
    assert "zotero://select/library/items/ABCD1234" in note
    assert "[[20 主题/agent debugging|agent debugging]]" in note
    assert "<!-- zotero-lit:generated:start -->" in note
    assert "<!-- zotero-lit:generated:end -->" in note
    assert "<!-- zotero-lit:human:start -->" in note
    assert "<!-- zotero-lit:human:end -->" in note

    moc = topic.read_text(encoding="utf-8")
    assert "[[10 文献/zotero-ABCD1234|A Reliable Research Workflow]]" in moc


def test_canvas_references_existing_files_and_valid_nodes(tmp_path: Path):
    records = [
        _record(),
        _record(
            record_id="paper-123",
            zotero_key=None,
            title="Second Paper",
            topics=("agent debugging", "software testing"),
        ),
    ]

    export_obsidian_vault(records, tmp_path)

    for canvas_path in (tmp_path / "90 地图").glob("*.canvas"):
        canvas = json.loads(canvas_path.read_text(encoding="utf-8"))
        node_ids = {node["id"] for node in canvas["nodes"]}
        assert len(node_ids) == len(canvas["nodes"])
        for node in canvas["nodes"]:
            if node["type"] == "file":
                assert (tmp_path / node["file"]).exists(), (canvas_path, node)
        for edge in canvas["edges"]:
            assert edge["fromNode"] in node_ids
            assert edge["toNode"] in node_ids


def test_export_is_deterministic_and_ignores_ai_topic_suggestions(tmp_path: Path):
    record = _record()
    record.ai_suggestions.append(
        {
            "kind": "topic_suggestion",
            "source": "local_stub",
            "topics": ["unverified topic"],
        }
    )

    export_obsidian_vault([record], tmp_path)
    first = {
        path.relative_to(tmp_path): path.read_bytes()
        for path in sorted(tmp_path.rglob("*"))
        if path.is_file()
    }
    export_obsidian_vault([record], tmp_path)
    second = {
        path.relative_to(tmp_path): path.read_bytes()
        for path in sorted(tmp_path.rglob("*"))
        if path.is_file()
    }

    assert first == second
    assert not (tmp_path / "20 主题" / "unverified topic.md").exists()


def test_filename_falls_back_to_stable_record_id(tmp_path: Path):
    export_obsidian_vault([_record(zotero_key=None)], tmp_path)

    assert (tmp_path / "10 文献" / "paper-123.md").exists()


def test_export_rejects_duplicate_note_paths(tmp_path: Path):
    records = [
        _record(record_id="paper-123", zotero_key="SAMEKEY"),
        _record(record_id="paper-456", zotero_key="SAMEKEY", title="Different Paper"),
    ]

    with pytest.raises(ValueError, match="paper note path collision"):
        export_obsidian_vault(records, tmp_path)
