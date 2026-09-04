from __future__ import annotations

import json
from pathlib import Path

import pytest

from zotero_lit.model import NormalizedRecord
from zotero_lit.obsidian import sync_knowledge_graph_vault, sync_obsidian_vault
from zotero_lit.obsidian.knowledge_graph import load_knowledge_graph_config
from zotero_lit.obsidian.exporter import render_obsidian_vault


def _write_config(tmp_path: Path, body: str) -> Path:
    config_dir = tmp_path / "config" / "knowledge_graphs"
    config_dir.mkdir(parents=True)
    path = config_dir / "graph.yaml"
    path.write_text(body, encoding="utf-8")
    return path


def _valid_config(tmp_path: Path) -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "review.md").write_text(
        "# Review\n\nRaw review evidence.\n", encoding="utf-8"
    )
    (tmp_path / "docs" / "guide.md").write_text(
        "# Guide\n\nPlain-language guide.\n", encoding="utf-8"
    )
    return _write_config(
        tmp_path,
        """
version: 1
graph:
  id: agent-credit
  title: Agent Credit Assignment
  observed_at: 2026-08-31
source_root: ../..
documents:
  - id: review
    title: Credit Assignment Review
    source_path: docs/review.md
  - id: guide
    title: Plain Guide
    source_path: docs/guide.md
entities:
  - id: sparse-reward
    type: problem
    name: Sparse Terminal Reward
    summary: Only the final outcome is scored.
    sources: [review]
  - id: adaptive-credit
    type: idea
    name: Adaptive Credit
    summary: Buy expensive credit only when needed.
    sources: [review, guide]
relations:
  - from: adaptive-credit
    type: addresses
    to: sparse-reward
    fact: Adaptive credit targets sparse supervision.
    sources: [review]
    evidence_urls:
      - https://example.org/paper
""".lstrip(),
    )


def test_load_and_render_typed_graph_with_provenance(tmp_path: Path):
    graph = load_knowledge_graph_config(_valid_config(tmp_path))

    files, counts = render_obsidian_vault([], knowledge_graph=graph)

    problem = Path("40 知识图谱/10 问题/Sparse Terminal Reward.md")
    idea = Path("40 知识图谱/40 Idea/Adaptive Credit.md")
    review = Path("40 知识图谱/00 来源/Credit Assignment Review.md")
    guide = Path("40 知识图谱/00 来源/Plain Guide.md")
    assert {problem, idea, review, guide}.issubset(files)
    assert counts["knowledge_graph_entities"] == 2
    assert counts["knowledge_graph_documents"] == 2
    assert counts["knowledge_graph_relations"] == 1

    idea_text = files[idea]
    assert "**addresses** → [[40 知识图谱/10 问题/Sparse Terminal Reward|Sparse Terminal Reward]]" in idea_text
    assert "Adaptive credit targets sparse supervision." in idea_text
    assert "[[40 知识图谱/00 来源/Credit Assignment Review|Credit Assignment Review]]" in idea_text
    assert "https://example.org/paper" in idea_text
    assert "<!-- zotero-lit:human:start -->" in idea_text
    assert "Plain-language guide." in files[guide]


def test_document_can_render_to_a_safe_custom_vault_path(tmp_path: Path):
    path = _valid_config(tmp_path)
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "    source_path: docs/review.md\n",
            "    source_path: docs/review.md\n"
            "    vault_path: 10_专题/多目标优化/10 文献综述/Credit Assignment Review.md\n",
            1,
        ),
        encoding="utf-8",
    )

    graph = load_knowledge_graph_config(path)
    files, _ = render_obsidian_vault([], knowledge_graph=graph)

    assert Path(
        "10_专题/多目标优化/10 文献综述/Credit Assignment Review.md"
    ) in files
    assert Path("40 知识图谱/00 来源/Credit Assignment Review.md") not in files


@pytest.mark.parametrize(
    "vault_path",
    [
        "/tmp/review.md",
        "../review.md",
        "10_专题/多目标优化/review.txt",
        "10_专题/./review.md",
    ],
)
def test_document_rejects_unsafe_custom_vault_path(
    tmp_path: Path, vault_path: str
):
    path = _valid_config(tmp_path)
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "    source_path: docs/review.md\n",
            f"    source_path: docs/review.md\n    vault_path: {vault_path}\n",
            1,
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="document.vault_path"):
        load_knowledge_graph_config(path)


def test_custom_document_path_cannot_overwrite_an_entity_path(tmp_path: Path):
    path = _valid_config(tmp_path)
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "    source_path: docs/review.md\n",
            "    source_path: docs/review.md\n"
            "    vault_path: 40 知识图谱/10 问题/Sparse Terminal Reward.md\n",
            1,
        ),
        encoding="utf-8",
    )
    graph = load_knowledge_graph_config(path)

    with pytest.raises(ValueError, match="knowledge graph path collision"):
        render_obsidian_vault([], knowledge_graph=graph)


@pytest.mark.parametrize(
    "mutation, message",
    [
        ("duplicate", "duplicate knowledge graph id"),
        ("unknown_endpoint", "unknown relation endpoint"),
        ("unknown_source", "unknown knowledge graph source"),
    ],
)
def test_graph_validation_rejects_ambiguous_or_dangling_data(
    tmp_path: Path, mutation: str, message: str
):
    path = _valid_config(tmp_path)
    text = path.read_text(encoding="utf-8")
    if mutation == "duplicate":
        text += "\n  - id: adaptive-credit\n    type: method\n    name: Duplicate\n    summary: Duplicate.\n    sources: [review]\n"
        text = text.replace("relations:\n", "relations:\n", 1)
        # 将追加段落放回 entities 区而不是 relations 区。
        marker = "relations:\n"
        extra = text[text.rfind("\n  - id: adaptive-credit"):]
        text = text[:text.rfind("\n  - id: adaptive-credit")]
        text = text.replace(marker, extra + "\n" + marker, 1)
    elif mutation == "unknown_endpoint":
        text = text.replace("to: sparse-reward", "to: missing")
    else:
        text = text.replace("sources: [review]\n  - id: adaptive-credit", "sources: [missing]\n  - id: adaptive-credit", 1)
    path.write_text(text, encoding="utf-8")

    with pytest.raises(ValueError, match=message):
        load_knowledge_graph_config(path)


def test_graph_loader_rejects_source_path_escape(tmp_path: Path):
    path = _valid_config(tmp_path)
    outside = tmp_path.parent / "outside.md"
    outside.write_text("secret", encoding="utf-8")
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "docs/review.md", "../../../outside.md"
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="escapes source_root"):
        load_knowledge_graph_config(path)


def test_graph_only_sync_preserves_existing_literature_and_manifest(tmp_path: Path):
    vault = tmp_path / "Vault"
    record = NormalizedRecord(
        id="paper-1",
        fact={"zotero_key": "KEY1", "title": "Existing Paper"},
        management={"topics": [], "collections": [], "tags": []},
    )
    sync_obsidian_vault([record], vault, apply=True)
    paper = vault / "10 文献" / "Existing Paper.md"
    paper_before = paper.read_text(encoding="utf-8")
    graph = load_knowledge_graph_config(_valid_config(tmp_path))

    preview = sync_knowledge_graph_vault(graph, vault)

    assert preview.counts == {
        "add": 4,
        "move": 0,
        "update": 0,
        "skip": 0,
        "conflict": 0,
        "stale": 0,
    }
    assert all(action.path.startswith("40 知识图谱/") for action in preview.actions)

    applied = sync_knowledge_graph_vault(graph, vault, apply=True)
    manifest = json.loads(
        (vault / ".zotero-lit" / "manifest.json").read_text(encoding="utf-8")
    )
    assert applied.applied is True
    assert paper.read_text(encoding="utf-8") == paper_before
    assert "10 文献/Existing Paper.md" in manifest["files"]
    assert "40 知识图谱/10 问题/Sparse Terminal Reward.md" in manifest["files"]

    unchanged = sync_knowledge_graph_vault(graph, vault)
    assert unchanged.counts == {
        "add": 0,
        "move": 0,
        "update": 0,
        "skip": 4,
        "conflict": 0,
        "stale": 0,
    }


def test_graph_document_path_change_is_a_safe_move_and_preserves_human_text(
    tmp_path: Path,
):
    vault = tmp_path / "Vault"
    path = _valid_config(tmp_path)
    graph = load_knowledge_graph_config(path)
    sync_knowledge_graph_vault(graph, vault, apply=True)
    old_path = vault / "40 知识图谱/00 来源/Credit Assignment Review.md"
    old_path.write_text(
        old_path.read_text(encoding="utf-8").replace(
            "## 我的补充\n", "## 我的补充\n保留这段人工笔记。\n"
        ),
        encoding="utf-8",
    )
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "    source_path: docs/review.md\n",
            "    source_path: docs/review.md\n"
            "    vault_path: 10_专题/多目标优化/10 文献综述/Credit Assignment Review.md\n",
            1,
        ),
        encoding="utf-8",
    )
    moved_graph = load_knowledge_graph_config(path)

    preview = sync_knowledge_graph_vault(moved_graph, vault)

    assert preview.counts == {
        "add": 0,
        "move": 1,
        "update": 2,
        "skip": 1,
        "conflict": 0,
        "stale": 0,
    }
    move = next(action for action in preview.actions if action.action == "move")
    assert move.source_path == "40 知识图谱/00 来源/Credit Assignment Review.md"

    applied = sync_knowledge_graph_vault(moved_graph, vault, apply=True)
    new_path = vault / "10_专题/多目标优化/10 文献综述/Credit Assignment Review.md"
    assert applied.counts["move"] == 1
    assert not old_path.exists()
    assert "保留这段人工笔记。" in new_path.read_text(encoding="utf-8")
    assert sync_knowledge_graph_vault(moved_graph, vault).counts == {
        "add": 0,
        "move": 0,
        "update": 0,
        "skip": 4,
        "conflict": 0,
        "stale": 0,
    }
