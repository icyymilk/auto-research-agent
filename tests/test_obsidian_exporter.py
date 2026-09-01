from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from zotero_lit.model import NormalizedRecord
from zotero_lit.obsidian import export_obsidian_vault
from zotero_lit.obsidian.exporter import (
    _canonical_topic,
    _collect_topics,
    _safe_filename,
    build_graph_color_groups,
    load_keywords_config,
    preview_keyword_clusters,
    render_obsidian_vault,
)
from zotero_lit.obsidian.sync import sync_obsidian_vault


def _record(
    *,
    record_id: str = "paper-123",
    zotero_key: str | None = "ABCD1234",
    title: str = "A Reliable Research Workflow",
    topics: tuple[str, ...] = ("agent debugging",),
    parent_topics: tuple[str, ...] = (),
    doi: str | None = "10.1000/example",
) -> NormalizedRecord:
    management: dict[str, Any] = {
        "topics": [{"name": topic, "source": "user"} for topic in topics],
        "collections": ["AI Coding/Debugging"],
        "tags": [],
        "pdf": {"path": None, "status": "missing"},
        "attachments": [],
        "notes": None,
    }
    if parent_topics:
        management["parent_topics"] = [
            {"name": topic, "source": "ai"} for topic in parent_topics
        ]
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
        management=management,
    )


def test_export_creates_paper_note_topic_moc_and_graph_colors(tmp_path: Path):
    summary = export_obsidian_vault([_record()], tmp_path)

    paper = tmp_path / "10 文献" / "A Reliable Research Workflow.md"
    topic = tmp_path / "20 主题" / "agent debugging.md"

    assert summary == {
        "root": ".",
        "notes": 1,
        "topics": 1,
        "keywords": 0,
        "graph_color_groups": 6,
        "deduplicated": 0,
    }
    assert paper.exists()
    assert topic.exists()
    # canvas 路线已废弃，不应再生成 90 地图/*.canvas
    assert not (tmp_path / "90 地图").exists()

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


def test_build_graph_color_groups():
    groups = build_graph_color_groups()

    assert [group["query"] for group in groups] == [
        'path:"00 首页"',
        'path:"20 主题"',
        'path:"30 关键词"',
        'path:"10 文献" [importance:>=5]',
        'path:"10 文献" [importance:>=4]',
        'path:"10 文献" [importance:>=3]',
    ]
    # 具体性优先：最具体的（首页/主题/关键词）在前，importance 档位从高到低
    for group in groups:
        assert set(group["color"]) == {"a", "rgb"}
        assert group["color"]["a"] == 1
    assert groups[0]["color"]["rgb"] == int("f1c40f", 16)  # home 黄
    assert groups[1]["color"]["rgb"] == int("9b59b6", 16)  # topic 紫
    assert groups[2]["color"]["rgb"] == int("16a085", 16)  # keyword 青
    assert groups[3]["color"]["rgb"] == int("e74c3c", 16)  # importance>=5 红
    assert groups[4]["color"]["rgb"] == int("f39c12", 16)  # importance>=4 橙
    assert groups[5]["color"]["rgb"] == int("2ecc71", 16)  # importance>=3 绿


def test_build_graph_color_groups_includes_typed_knowledge_nodes_when_enabled():
    groups = build_graph_color_groups(include_knowledge_graph=True)
    queries = [group["query"] for group in groups]

    assert queries[:5] == [
        'path:"40 知识图谱/00 来源"',
        'path:"40 知识图谱/10 问题"',
        'path:"40 知识图谱/20 方法"',
        'path:"40 知识图谱/30 实验"',
        'path:"40 知识图谱/40 Idea"',
    ]
    assert queries[5:] == [group["query"] for group in build_graph_color_groups()]


def test_case_variant_topics_merge_into_single_moc(tmp_path: Path):
    records = [
        _record(record_id="paper-a", title="AlphaGo Zero Paper", topics=("Reinforcement Learning",)),
        _record(record_id="paper-b", title="PPO Paper", topics=("reinforcement learning",)),
    ]

    summary = export_obsidian_vault(records, tmp_path)

    # AI 主题的大小写变体不应触发 topic path collision，只生成一个 MOC
    assert summary["topics"] == 1
    assert summary["notes"] == 2
    mocs = [p.name for p in (tmp_path / "20 主题").glob("*.md")]
    assert len(mocs) == 1
    assert mocs[0].casefold() == "reinforcement learning.md"
    # 大小写变体的文献链接到同一 MOC（别名保留原文）
    ppo = (tmp_path / "10 文献" / "PPO Paper.md").read_text(encoding="utf-8")
    assert "[[20 主题/Reinforcement Learning|reinforcement learning]]" in ppo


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


def test_distinct_chinese_titles_not_false_duplicated(tmp_path: Path):
    records = [
        _record(record_id="cn-1", zotero_key="CNKEY1", title="科研工作流研究", doi=None),
        _record(record_id="cn-2", zotero_key="CNKEY2", title="智能代理综述", doi=None),
    ]

    summary = export_obsidian_vault(records, tmp_path)

    notes = [p for p in (tmp_path / "10 文献").glob("*.md")]
    assert len(notes) == 2
    assert summary["notes"] == 2
    assert summary["deduplicated"] == 0


def test_identical_chinese_title_still_deduplicated(tmp_path: Path):
    records = [
        _record(record_id="cn-1", zotero_key="SAMEKEY", title="科研工作流研究", doi=None),
        _record(record_id="cn-2", zotero_key="OTHERKEY", title="科研工作流研究", doi=None),
    ]

    summary = export_obsidian_vault(records, tmp_path)

    notes = [p for p in (tmp_path / "10 文献").glob("*.md")]
    assert len(notes) == 1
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


def test_parent_topic_creates_hierarchy(tmp_path: Path):
    records = [
        _record(
            record_id="paper-a",
            zotero_key="KEYA",
            title="Language Model Reasoning for Agents",
            topics=("LLM reasoning",),
            parent_topics=("LLM",),
            doi="10.1000/aa",
        ),
        _record(
            record_id="paper-b",
            zotero_key="KEYB",
            title="KV Cache Compression for Inference",
            topics=("KV cache",),
            parent_topics=("LLM",),
            doi="10.1000/bb",
        ),
    ]

    summary = export_obsidian_vault(records, tmp_path)

    parent_moc = (tmp_path / "20 主题" / "LLM.md").read_text(encoding="utf-8")
    assert "## 子主题" in parent_moc
    assert "[[20 主题/LLM reasoning|LLM reasoning]]" in parent_moc
    assert "[[20 主题/KV cache|KV cache]]" in parent_moc
    assert "[[10 文献/" in parent_moc

    sub_moc = (tmp_path / "20 主题" / "LLM reasoning.md").read_text(encoding="utf-8")
    assert "## 所属主主题" in sub_moc
    assert "[[20 主题/LLM|LLM]]" in sub_moc

    # 主主题统一为 LLM：两篇的细分 LLM reasoning / KV cache 都挂在其下
    assert summary["topics"] == 3  # LLM + LLM reasoning + KV cache
    assert summary["notes"] == 2


def test_canonical_topic_maps_synonyms():
    assert _canonical_topic("Large Language Models") == "LLM"
    assert _canonical_topic("LLMs") == "LLM"
    assert _canonical_topic("MCTS") == "Monte Carlo Tree Search"
    assert _canonical_topic("Monte-Carlo Tree Search") == "Monte Carlo Tree Search"
    assert _canonical_topic("tree search") == "Monte Carlo Tree Search"
    # 未命中别名时原样保留（大小写不变）
    assert _canonical_topic("RLHF") == "RLHF"
    assert _canonical_topic("") == ""


def test_main_topic_synonyms_merge_into_one_moc(tmp_path: Path):
    records = [
        _record(
            record_id="paper-a",
            zotero_key="KEYA",
            title="Language Model Reasoning for Agents",
            topics=("LLM reasoning",),
            parent_topics=("LLM",),
            doi="10.1000/aa",
        ),
        _record(
            record_id="paper-b",
            zotero_key="KEYB",
            title="Instruction Following at Scale",
            topics=("RLHF",),
            parent_topics=("Large Language Models",),
            doi="10.1000/bb",
        ),
    ]

    summary = export_obsidian_vault(records, tmp_path)

    # 两个主主题拼写归一到 LLM，不生成 Large Language Models MOC
    assert (tmp_path / "20 主题" / "LLM.md").exists()
    assert not (tmp_path / "20 主题" / "Large Language Models.md").exists()
    llm_moc = (tmp_path / "20 主题" / "LLM.md").read_text(encoding="utf-8")
    assert "[[10 文献/Language Model Reasoning for Agents|" in llm_moc
    assert "[[10 文献/Instruction Following at Scale|" in llm_moc
    # 两篇 paper note 的主题链接都指向规范名 LLM，不产生死链
    for name in ("Language Model Reasoning for Agents", "Instruction Following at Scale"):
        paper = (tmp_path / "10 文献" / f"{name}.md").read_text(encoding="utf-8")
        frontmatter = yaml.safe_load(paper.split("---", 2)[1])
        assert any("20 主题/LLM|" in t for t in frontmatter["topics"])
    # 主题 = LLM + LLM reasoning + RLHF（主主题合并、细分各自保留）
    assert summary["topics"] == 3


def test_subtopic_synonyms_merge_into_one_moc(tmp_path: Path):
    records = [
        _record(
            record_id="paper-a",
            zotero_key="KEYA",
            title="A Survey of Monte Carlo Tree Search Methods",
            topics=("Monte Carlo Tree Search",),
            parent_topics=("Reinforcement Learning",),
            doi="10.1000/aa",
        ),
        _record(
            record_id="paper-b",
            zotero_key="KEYB",
            title="Game Agent With Tree Search",
            topics=("tree search",),
            parent_topics=("Reinforcement Learning",),
            doi="10.1000/bb",
        ),
        _record(
            record_id="paper-c",
            zotero_key="KEYC",
            title="Planning with MCTS",
            topics=("MCTS",),
            parent_topics=("Reinforcement Learning",),
            doi="10.1000/cc",
        ),
    ]

    summary = export_obsidian_vault(records, tmp_path)

    moc = (tmp_path / "20 主题" / "Monte Carlo Tree Search.md")
    assert moc.exists()
    assert not (tmp_path / "20 主题" / "tree search.md").exists()
    assert not (tmp_path / "20 主题" / "MCTS.md").exists()
    body = moc.read_text(encoding="utf-8")
    assert "共 3 篇文献" in body
    # 三篇 paper note 的主题链接都指向规范名 Monte Carlo Tree Search
    for name in (
        "A Survey of Monte Carlo Tree Search Methods",
        "Game Agent With Tree Search",
        "Planning with MCTS",
    ):
        paper = (tmp_path / "10 文献" / f"{name}.md").read_text(encoding="utf-8")
        frontmatter = yaml.safe_load(paper.split("---", 2)[1])
        assert any("20 主题/Monte Carlo Tree Search|" in t for t in frontmatter["topics"])
    assert summary["topics"] == 2  # RL 主主题 + 合并后的 Monte Carlo Tree Search


def test_collect_topics_dedupes_after_synonym_merge():
    records = [
        _record(
            record_id="paper-a",
            title="Alpha",
            topics=("LLM",),
            parent_topics=("Large Language Models",),
        ),
    ]
    topics = _collect_topics(records)
    assert set(topics) == {"LLM"}
    assert len(topics["LLM"]) == 1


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


def test_home_is_entry_only_without_any_links(tmp_path: Path):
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
    # 首页完全退出图谱：不含任何 wikilink，不链主题、不链文献
    assert "[[" not in home
    assert "## 主题" not in home
    assert "## 重点文献" not in home
    assert "## 全部文献" not in home
    # 仍保留统计与入口说明
    assert "- 文献：2" in home
    assert "- 主题：1" in home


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


def test_safe_filename_truncates_multibyte_labels_by_bytes(tmp_path: Path):
    # 120 字符中文 label 有 360+ 字节，超过文件系统 255 字节组件上限会 ENAMETOOLONG。
    name = _safe_filename("汉" * 120)

    assert len(name) <= 120
    assert len(name.encode("utf-8")) <= 200
    assert name == "汉" * 66


def test_safe_filename_keeps_ascii_labels_unchanged():
    assert _safe_filename("Monte Carlo Tree Search") == "Monte Carlo Tree Search"
    assert _safe_filename("  spaced  ") == "spaced"


def test_keyword_labels_that_sanitize_to_same_path_raise_collision(tmp_path: Path):
    records = [
        _record(
            record_id="paper-a",
            zotero_key="KEYA",
            title="Sub:Field Study One",
            topics=("llm",),
            doi="10.1000/aa",
        ),
        _record(
            record_id="paper-b",
            zotero_key="KEYB",
            title="Sub-Field Study Two",
            topics=("llm",),
            doi="10.1000/bb",
        ),
    ]
    config = {
        "lexicon": {
            "llm": [
                ("sub:field", ["sub:field"]),
                ("sub-field", ["sub-field"]),
            ]
        },
        "min_cluster_size": 1,
        "max_per_topic": 6,
        "max_per_paper": 3,
    }

    with pytest.raises(ValueError, match="keyword path collision"):
        render_obsidian_vault(records, keywords_config=config)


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


def test_paper_note_renders_importance_and_ai_keywords(tmp_path: Path):
    record = _record()
    record.management["importance"] = 5
    record.management["importance_reason"] = "landmark work"
    record.management["ai_keywords"] = ["scaling", "robustness"]

    export_obsidian_vault([record], tmp_path)

    note = (
        tmp_path / "10 文献" / "A Reliable Research Workflow.md"
    ).read_text(encoding="utf-8")
    frontmatter = yaml.safe_load(note.split("---", 2)[1])
    assert frontmatter["importance"] == 5
    assert frontmatter["ai_keywords"] == ["scaling", "robustness"]
    assert "- 重要性：5 · 重点精读" in note
    assert "- AI 关键词：scaling, robustness" in note


def test_importance_out_of_range_not_written_to_frontmatter(tmp_path: Path):
    record = _record()
    record.management["importance"] = 9

    export_obsidian_vault([record], tmp_path)

    note = (
        tmp_path / "10 文献" / "A Reliable Research Workflow.md"
    ).read_text(encoding="utf-8")
    frontmatter = yaml.safe_load(note.split("---", 2)[1])
    assert "importance" not in frontmatter


def test_ai_abstract_block_keeps_missing_text(tmp_path: Path):
    record = _record()
    record.fact["abstract_note"] = None
    record.management["ai_abstract"] = {
        "text": "AI inferred abstract.",
        "confidence": 0.9,
        "model": "deepseek-test",
    }

    export_obsidian_vault([record], tmp_path)

    note = (
        tmp_path / "10 文献" / "A Reliable Research Workflow.md"
    ).read_text(encoding="utf-8")
    assert "缺失；系统没有自动补写。" in note
    assert "> AI 推断摘要（置信度 90%）" in note
    assert "> AI inferred abstract." in note


def test_home_features_paper_by_importance_only(tmp_path: Path):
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
    records[0].management["importance"] = 4  # 无 paper_analysis

    export_obsidian_vault(records, tmp_path)

    home = (tmp_path / "00 首页" / "文献知识库.md").read_text(encoding="utf-8")
    # 首页完全退出图谱：不因 importance 链接任何文献或主题（重点在主题簇内以颜色体现）
    assert "[[10 文献/" not in home
    assert "[[" not in home


def test_keyword_note_renders_cluster_description(tmp_path: Path):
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

    export_obsidian_vault(records, tmp_path)

    keyword_note = (
        tmp_path / "30 关键词" / "llm" / "language model.md"
    ).read_text(encoding="utf-8")
    assert "> AI 子核描述：" not in keyword_note


def test_cluster_description_threaded_through_sync(tmp_path: Path):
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
    descriptions = {("llm", "language model"): "研究语言模型训练与评测。"}

    sync_obsidian_vault(
        records,
        tmp_path,
        apply=True,
        cluster_descriptions=descriptions,
    )

    keyword_note = (
        tmp_path / "30 关键词" / "llm" / "language model.md"
    ).read_text(encoding="utf-8")
    assert "> AI 子核描述：研究语言模型训练与评测。" in keyword_note
