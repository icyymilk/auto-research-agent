from __future__ import annotations

import json
from pathlib import Path

import yaml

from zotero_lit.model import NormalizedRecord
from zotero_lit.obsidian import export_obsidian_vault
from zotero_lit.obsidian.exporter import (
    load_keywords_config,
    preview_keyword_clusters,
    render_obsidian_vault,
)


def _record(
    *,
    record_id: str = "paper-123",
    zotero_key: str | None = "ABCD1234",
    title: str = "A Reliable Research Workflow",
    topics: tuple[str, ...] = ("agent debugging",),
    doi: str | None = "10.1000/example",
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
            "doi": doi,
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

    paper = tmp_path / "10 文献" / "A Reliable Research Workflow.md"
    topic = tmp_path / "20 主题" / "agent debugging.md"
    topic_canvas = tmp_path / "90 地图" / "agent debugging.canvas"

    assert summary == {
        "root": ".",
        "notes": 1,
        "topics": 1,
        "keywords": 0,
        "canvases": 1,
        "deduplicated": 0,
    }
    assert paper.exists()
    assert topic.exists()
    assert not (tmp_path / "90 地图" / "文献知识总览.canvas").exists()
    assert topic_canvas.exists()

    note = paper.read_text(encoding="utf-8")
    frontmatter = yaml.safe_load(note.split("---", 2)[1])
    assert frontmatter["zotero-key"] == "ABCD1234"
    assert frontmatter["zoteroSelectURI"] == (
        "zotero://select/library/items/ABCD1234"
    )
    assert "zotero_key" not in frontmatter
    assert "zotero_uri" not in frontmatter
    assert "zotero://select/library/items/ABCD1234" in note
    assert "[[20 主题/agent debugging|agent debugging]]" in note
    assert "<!-- zotero-lit:generated:start -->" in note
    assert "<!-- zotero-lit:generated:end -->" in note
    assert "<!-- zotero-lit:human:start -->" in note
    assert "<!-- zotero-lit:human:end -->" in note

    moc = topic.read_text(encoding="utf-8")
    assert "[[10 文献/A Reliable Research Workflow|A Reliable Research Workflow]]" in moc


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


def test_filename_uses_title_without_zotero_key(tmp_path: Path):
    export_obsidian_vault([_record(zotero_key=None)], tmp_path)

    assert (tmp_path / "10 文献" / "A Reliable Research Workflow.md").exists()


def test_same_title_different_identity_keeps_both_notes(tmp_path: Path):
    records = [
        _record(record_id="paper-123", zotero_key="SAMEKEY", doi="10.1000/one"),
        _record(record_id="paper-456", zotero_key="OTHERKEY", doi="10.1000/two"),
    ]

    export_obsidian_vault(records, tmp_path)

    assert (
        tmp_path / "10 文献" / "A Reliable Research Workflow--SAMEKEY.md"
    ).exists()
    assert (
        tmp_path / "10 文献" / "A Reliable Research Workflow--OTHERKEY.md"
    ).exists()


def test_true_duplicate_collapses_to_one_canonical_note(tmp_path: Path):
    records = [
        _record(record_id="paper-123", zotero_key="SAMEKEY", doi="10.1000/example"),
        _record(record_id="paper-456", zotero_key="OTHERKEY", doi="10.1000/example"),
    ]

    summary = export_obsidian_vault(records, tmp_path)

    canonical = tmp_path / "10 文献" / "A Reliable Research Workflow.md"
    assert canonical.exists()
    assert not (
        tmp_path / "10 文献" / "A Reliable Research Workflow--SAMEKEY.md"
    ).exists()
    assert summary["notes"] == 1
    assert summary["deduplicated"] == 1
    frontmatter = yaml.safe_load(canonical.read_text(encoding="utf-8").split("---", 2)[1])
    assert frontmatter["duplicate_keys"] == ["OTHERKEY"]


def test_filename_sanitizes_obsidian_link_characters_and_limits_stem(tmp_path: Path):
    title = "A / B: [Evidence] #Section ^Block? " + ("x" * 140)

    export_obsidian_vault([_record(title=title)], tmp_path)

    paper = next((tmp_path / "10 文献").glob("*.md"))
    assert paper.stem.startswith("A - B- -Evidence- -Section -Block- ")
    assert len(paper.stem) == 120
    assert not any(character in paper.name for character in '/:[]#^?')


def test_filename_limits_utf8_bytes_for_long_chinese_title(tmp_path: Path):
    export_obsidian_vault([_record(title="科研论文标题" * 40)], tmp_path)

    paper = next((tmp_path / "10 文献").glob("*.md"))
    assert len(paper.stem.encode("utf-8")) <= 200
    assert paper.exists()


def test_duplicate_stable_identity_collapses_to_one_note(tmp_path: Path):
    records = [
        _record(record_id="paper-123", zotero_key="SAMEKEY"),
        _record(record_id="paper-123", zotero_key="SAMEKEY"),
    ]

    summary = export_obsidian_vault(records, tmp_path)

    assert (tmp_path / "10 文献" / "A Reliable Research Workflow.md").exists()
    assert summary["notes"] == 1
    assert summary["deduplicated"] == 1


def test_paper_note_has_zotlit_frontmatter_and_compact_reading_card(tmp_path: Path):
    record = _record()
    record.fact.update(
        {
            "item_type": "journalArticle",
            "citation_key": "Lovelace2026Reliable",
            "url": "https://example.test/paper",
            "abstract_note": (
                r"The objective is \(L(\theta)\). "
                r"The main result is \[E = mc^2\]."
            ),
        }
    )
    record.management.update(
        {
            "zotero_collections": ["Research/Methods"],
            "tags": [
                {"name": "Diffusion", "source": "manual"},
                {"name": "Monte Carlo", "source": "automatic"},
                {"name": "Sequential  Monte Carlo", "source": "automatic"},
            ],
            "notes": [
                {
                    "key": "NOTE1",
                    "html": r"<p>A Zotero note with \(q_\phi(z)\).</p>"
                    r"<p>\[x = y + z\]</p>",
                }
            ],
            "annotations": [
                {
                    "key": "ANN2",
                    "attachment_key": "PDF1",
                    "type": "note",
                    "text": "",
                    "comment": "Second thought",
                    "color": "#ffd400",
                    "page_label": "10",
                    "sort_index": "00010",
                    "tags": ["question"],
                    "zotero_uri": "zotero://open-pdf/library/items/PDF1?page=10&annotation=ANN2",
                },
                {
                    "key": "ANN1",
                    "attachment_key": "PDF1",
                    "type": "highlight",
                    "text": "Verified quotation\nwith two lines.",
                    "comment": "Important",
                    "color": "#2ea8e5",
                    "page_label": "2",
                    "sort_index": "00002",
                    "tags": [],
                    "zotero_uri": "zotero://open-pdf/library/items/PDF1?page=2&annotation=ANN1",
                },
                *[
                    {
                        "key": f"ANN{index}",
                        "attachment_key": "PDF1",
                        "type": "highlight",
                        "text": f"Raw highlight {index}",
                        "comment": f"Reader comment {index}",
                        "color": "#ffd400",
                        "page_label": str(index),
                        "sort_index": f"{index:05d}",
                        "tags": [],
                        "zotero_uri": (
                            "zotero://open-pdf/library/items/"
                            f"PDF1?page={index}&annotation=ANN{index}"
                        ),
                    }
                    for index in range(3, 8)
                ],
            ],
        }
    )

    export_obsidian_vault([record], tmp_path)

    note = (
        tmp_path / "10 文献" / "A Reliable Research Workflow.md"
    ).read_text(encoding="utf-8")
    frontmatter = yaml.safe_load(note.split("---", 2)[1])
    assert frontmatter["citekey"] == "Lovelace2026Reliable"
    assert frontmatter["aliases"] == ["@Lovelace2026Reliable", "A Reliable Research Workflow"]
    assert frontmatter["item-type"] == "journalArticle"
    assert frontmatter["publication-title"] == "Reliable Systems"
    assert frontmatter["zotero-key"] == "ABCD1234"
    assert frontmatter["zoteroSelectURI"] == "zotero://select/library/items/ABCD1234"
    assert frontmatter["tags"] == [
        "Diffusion",
        "Monte-Carlo",
        "Sequential-Monte-Carlo",
    ]
    assert frontmatter["zotero-collections"] == ["Research/Methods"]
    assert frontmatter["note_type"] == "paper-reading-card"
    assert frontmatter["analysis_status"] == "reading-card"
    assert frontmatter["annotation_count"] == 7
    assert "annotation_comment_count" not in frontmatter

    assert "## 研究阅读卡片" in note
    assert "## 阅读批注概览" in note
    assert "共 7 条" in note
    assert "highlight 6" in note
    assert "note 1" in note
    assert "### 人工批注精选" not in note
    assert "Important" not in note
    assert "Second thought" not in note
    assert "Reader comment 5" not in note
    assert "Verified quotation" not in note
    assert "Raw highlight 3" not in note
    assert "[在 Zotero PDF 中打开](zotero://open-pdf/library/items/PDF1?page=2&annotation=ANN1)" in note
    assert "^zotero-ann-ann1" not in note
    assert "<p>" not in note
    assert r"$q_\phi(z)$" in note
    assert "$$\nx = y + z\n$$" in note
    assert r"$L(\theta)$" in note
    assert "$$\nE = mc^2\n$$" in note
    assert r"\(" not in note
    assert r"\[" not in note
    assert "## 深度分析" in note
    assert "待深度分析" in note
    assert "## 我的理解" in note
    assert "## 与我的课题关系" in note


def test_paper_note_renders_structured_deep_analysis_without_inventing_sections(
    tmp_path: Path,
):
    record = _record()
    record.management["paper_analysis"] = {
        "status": "analyzed",
        "abstract_translation": "本文研究可验证科研工作流。",
        "key_points": [
            "研究背景：自动同步容易破坏人工内容。",
            "核心方法：建立明确的所有权边界。",
        ],
        "background_motivation": "现有同步工具缺少证据边界。",
        "research_problem": "如何让科研工作流保持可验证？",
        "method": r"使用证据边界并最小化 \(L(\theta)\)。",
        "key_equations": [
            {
                "page": 4,
                "title": "训练目标",
                "latex": r"L(\theta)=\mathbb{E}[r]",
                "explanation": "定义训练目标。",
            }
        ],
        "experiments": "使用冲突注入与幂等同步测试。",
        "contributions": ["建立事实与建议分层。", "保护人工笔记。"],
        "limitations": ["尚未解析 PDF 全文。"],
        "related_work": ["[[Related_Paper|Related Paper]]"],
        "technical_roadmap": "规则同步 → 证据同步 → 深度分析",
        "future_work": ["增加 PDF 全文解析。"],
        "assessment": "结构清晰，安全边界明确。",
        "related_papers": ["[[Related_Paper|Related Paper]]"],
        "external_resources": ["[项目主页](https://example.test)"],
        "quality_score": "8.2/10",
        "scores": {
            "innovation": {"score": 8, "reason": "组合具有新意。"},
            "technical_quality": {"score": 9, "reason": "方法严谨。"},
            "experimental_rigor": {"score": 8, "reason": "覆盖关键路径。"},
            "writing_quality": {"score": 8, "reason": "表达清晰。"},
            "practical_value": {"score": 8, "reason": "可以直接使用。"},
        },
        "figures": [
            {
                "page": 3,
                "title": "Figure 1",
                "caption": r"目标函数 \(L(\theta)\)。",
                "relevance": "展示核心方法。",
                "asset": "90 资源/ABCD1234/page-003.png",
            }
        ],
    }

    export_obsidian_vault([record], tmp_path)

    note = (
        tmp_path / "10 文献" / "A Reliable Research Workflow.md"
    ).read_text(encoding="utf-8")
    frontmatter = yaml.safe_load(note.split("---", 2)[1])
    assert frontmatter["analysis_status"] == "analyzed"
    assert frontmatter["status"] == "analyzed"
    assert frontmatter["quality_score"] == "8.2/10"
    assert "## 摘要翻译" in note
    assert "### 中文翻译" in note
    assert "## 研究背景与动机" in note
    assert "## 研究问题" in note
    assert "如何让科研工作流保持可验证？" in note
    assert "## 方法概述" in note
    assert r"$L(\theta)$" in note
    assert "### 关键公式" in note
    assert "$$\nL(\\theta)=\\mathbb{E}[r]\n$$" in note
    assert "## 实验结果" in note
    assert "## 深度分析" in note
    assert "- 建立事实与建议分层。" in note
    assert "## 与相关论文对比" in note
    assert "## 技术路线定位" in note
    assert "## 未来工作建议" in note
    assert "## 我的综合评价" in note
    assert "| 创新性 | 8/10 | 组合具有新意。 |" in note
    assert "| 技术质量 | 9/10 | 方法严谨。 |" in note
    assert "| 实验充分性 | 8/10 | 覆盖关键路径。 |" in note
    assert "| 写作质量 | 8/10 | 表达清晰。 |" in note
    assert "| 实用性 | 8/10 | 可以直接使用。 |" in note
    assert "## 关键图表" in note
    assert "![[90 资源/ABCD1234/page-003.png|800]]" in note
    assert r"目标函数 $L(\theta)$。" in note
    assert "## 相关论文" in note
    assert "## 外部资源" in note


def test_same_topic_papers_link_to_each_other_in_related_section(tmp_path: Path):
    records = [
        _record(
            record_id="paper-a",
            zotero_key="KEYA",
            title="Reliable Debugging Workflow for Agents",
            doi="10.1000/aa",
        ),
        _record(
            record_id="paper-b",
            zotero_key="KEYB",
            title="Reliable Workflow for Debugging Software Agents",
            doi="10.1000/bb",
        ),
    ]

    export_obsidian_vault(records, tmp_path)

    note_a = (
        tmp_path / "10 文献" / "Reliable Debugging Workflow for Agents.md"
    ).read_text(encoding="utf-8")
    assert "## 相关文献" in note_a
    assert "[[10 文献/Reliable Workflow for Debugging Software Agents|" in note_a


def test_topic_moc_links_related_topics(tmp_path: Path):
    records = [
        _record(
            record_id="paper-a",
            zotero_key="KEYA",
            title="Reliable Agent Debugging Methods for Research",
            doi="10.1000/aa",
        ),
        _record(
            record_id="paper-b",
            zotero_key="KEYB",
            title="Reliable Software Testing Methods for Research",
            topics=("software testing",),
            doi="10.1000/bb",
        ),
    ]

    export_obsidian_vault(records, tmp_path)

    moc = (tmp_path / "20 主题" / "agent debugging.md").read_text(encoding="utf-8")
    assert "## 相关主题" in moc
    assert "[[20 主题/software testing|software testing]]" in moc


def test_keyword_sub_nuclei_build_hierarchy_and_link_papers(tmp_path: Path):
    records = [
        _record(
            record_id="paper-a",
            zotero_key="KEYA",
            title="Language Model Pretraining Methods",
            topics=("llm",),
            doi="10.1000/aa",
        ),
        _record(
            record_id="paper-b",
            zotero_key="KEYB",
            title="Language Model Evaluation Benchmarks",
            topics=("llm",),
            doi="10.1000/bb",
        ),
    ]

    summary = export_obsidian_vault(records, tmp_path)

    keyword_note = tmp_path / "30 关键词" / "llm" / "language model.md"
    assert summary["keywords"] == 1
    assert keyword_note.exists()

    note = keyword_note.read_text(encoding="utf-8")
    assert "共 2 篇文献。" in note
    assert "[[10 文献/Language Model Pretraining Methods|" in note
    assert "[[10 文献/Language Model Evaluation Benchmarks|" in note
    assert "所属主题：[[20 主题/llm|llm]]" in note

    paper = (
        tmp_path / "10 文献" / "Language Model Pretraining Methods.md"
    ).read_text(encoding="utf-8")
    frontmatter = yaml.safe_load(paper.split("---", 2)[1])
    assert frontmatter["keywords"] == [
        "[[30 关键词/llm/language model|language model]]"
    ]
    assert "- 关键词：[[30 关键词/llm/language model|language model]]" in paper

    moc = (tmp_path / "20 主题" / "llm.md").read_text(encoding="utf-8")
    assert "## 子主题关键词" in moc
    assert "[[30 关键词/llm/language model|language model]]" in moc


def test_keyword_cluster_requires_two_papers(tmp_path: Path):
    export_obsidian_vault(
        [_record(title="Language Model Pretraining Methods", topics=("llm",))],
        tmp_path,
    )

    assert not (tmp_path / "30 关键词" / "llm" / "language model.md").exists()
    paper = (
        tmp_path / "10 文献" / "Language Model Pretraining Methods.md"
    ).read_text(encoding="utf-8")
    frontmatter = yaml.safe_load(paper.split("---", 2)[1])
    assert frontmatter["keywords"] == []


def test_home_links_topics_and_featured_but_not_all_papers(tmp_path: Path):
    records = [
        _record(
            record_id="paper-a",
            zotero_key="KEYA",
            title="Language Model Pretraining Methods",
            topics=("llm",),
            doi="10.1000/aa",
        ),
        _record(
            record_id="paper-b",
            zotero_key="KEYB",
            title="Language Model Evaluation Benchmarks",
            topics=("llm",),
            doi="10.1000/bb",
        ),
    ]
    records[0].management["paper_analysis"] = {
        "status": "analyzed",
        "assessment": "ok",
    }

    export_obsidian_vault(records, tmp_path)

    home = (tmp_path / "00 首页" / "文献知识库.md").read_text(encoding="utf-8")
    assert "## 主题" in home
    assert "[[20 主题/llm|llm]]" in home
    assert "## 重点文献" in home
    assert "[[10 文献/Language Model Pretraining Methods|" in home
    assert "[[10 文献/Language Model Evaluation Benchmarks|" not in home
    assert "## 全部文献" not in home


def test_load_keywords_config_returns_defaults_when_file_missing(tmp_path: Path):
    config = load_keywords_config(tmp_path / "keywords.yaml")

    assert config["min_cluster_size"] == 2
    assert config["max_per_topic"] == 6
    assert config["max_per_paper"] == 3
    assert "llm" in config["lexicon"]


def test_custom_keywords_config_file_replaces_default_lexicon(tmp_path: Path):
    path = tmp_path / "keywords.yaml"
    path.write_text(
        yaml.safe_dump(
            {
                "lexicon": {
                    "llm": [{"label": "my subfield", "phrases": ["my subfield"]}],
                },
                "min_cluster_size": 1,
                "max_per_topic": 4,
                "max_per_paper": 2,
            },
            allow_unicode=True,
            sort_keys=False,
        ),
        encoding="utf-8",
    )

    config = load_keywords_config(path)

    assert list(config["lexicon"]) == ["llm"]
    assert config["lexicon"]["llm"] == [("my subfield", ["my subfield"])]
    assert config["min_cluster_size"] == 1
    assert config["max_per_topic"] == 4
    assert config["max_per_paper"] == 2


def test_render_uses_custom_keywords_config(tmp_path: Path):
    records = [
        _record(
            record_id="paper-a",
            zotero_key="KEYA",
            title="My Subfield Paper One",
            topics=("llm",),
            doi="10.1000/aa",
        ),
        _record(
            record_id="paper-b",
            zotero_key="KEYB",
            title="My Subfield Paper Two",
            topics=("llm",),
            doi="10.1000/bb",
        ),
    ]
    config = {
        "lexicon": {"llm": [("my subfield", ["my subfield"])]},
        "min_cluster_size": 1,
        "max_per_topic": 6,
        "max_per_paper": 3,
    }

    files, summary = render_obsidian_vault(records, keywords_config=config)

    assert summary["keywords"] == 1
    assert any("my subfield.md" in path.as_posix() for path in files)


def test_preview_keyword_clusters_returns_counts():
    records = [
        _record(
            record_id="paper-a",
            zotero_key="KEYA",
            title="Language Model Pretraining Methods",
            topics=("llm",),
            doi="10.1000/aa",
        ),
        _record(
            record_id="paper-b",
            zotero_key="KEYB",
            title="Language Model Evaluation Benchmarks",
            topics=("llm",),
            doi="10.1000/bb",
        ),
    ]
    config = {
        "lexicon": {"llm": [("language model", ["language model", "llm"])]},
        "min_cluster_size": 1,
        "max_per_topic": 6,
        "max_per_paper": 3,
    }

    clusters = preview_keyword_clusters(records, config)

    assert clusters == {"llm": {"language model": 2}}


def test_preview_min_cluster_size_threshold():
    single = [
        _record(
            record_id="paper-a",
            zotero_key="KEYA",
            title="Language Model Pretraining Methods",
            topics=("llm",),
            doi="10.1000/aa",
        )
    ]
    config = {
        "lexicon": {"llm": [("language model", ["language model"])]},
        "min_cluster_size": 2,
        "max_per_topic": 6,
        "max_per_paper": 3,
    }

    assert preview_keyword_clusters(single, config) == {}

    config["min_cluster_size"] = 1
    assert preview_keyword_clusters(single, config) == {"llm": {"language model": 1}}
