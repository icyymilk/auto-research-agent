from __future__ import annotations

from collections import Counter
import hashlib
import html
import json
from pathlib import Path
import re
from typing import Any

import yaml

from ..model import NormalizedRecord


PAPERS_DIR = "10 文献"
TOPICS_DIR = "20 主题"
MAPS_DIR = "90 地图"
HOME_DIR = "00 首页"


def export_obsidian_vault(
    records: list[NormalizedRecord],
    vault_dir: str | Path,
) -> dict[str, int | str]:
    from .sync import sync_obsidian_vault

    return sync_obsidian_vault(records, vault_dir, apply=True).artifact_counts


def render_obsidian_vault(
    records: list[NormalizedRecord],
) -> tuple[dict[Path, str], dict[str, int | str]]:
    files: dict[Path, str] = {}

    ordered_records = sorted(records, key=lambda record: (str(record.fact.get("title") or "").casefold(), record.id))
    note_paths = _paper_note_paths(ordered_records)
    topics = _collect_topics(ordered_records)
    _ensure_unique_paths(note_paths.values(), "paper note path collision")

    topic_paths = {
        topic: Path(TOPICS_DIR) / f"{_safe_filename(topic)}.md"
        for topic in topics
    }
    _ensure_unique_paths(topic_paths.values(), "topic path collision")

    for record in ordered_records:
        files[note_paths[id(record)]] = _render_paper_note(record)

    for topic, topic_records in topics.items():
        topic_path = topic_paths[topic]
        files[topic_path] = _render_topic_moc(topic, topic_records, note_paths)
        files[Path(MAPS_DIR) / f"{_safe_filename(topic)}.canvas"] = (
            json.dumps(
                _render_canvas(topic_path, topic_records, note_paths),
                ensure_ascii=False,
                indent=2,
            )
            + "\n"
        )

    files[Path(HOME_DIR) / "文献知识库.md"] = _render_home(
        ordered_records,
        note_paths,
        topic_paths,
    )
    files[Path(MAPS_DIR) / "文献知识总览.canvas"] = (
        json.dumps(
            _render_canvas(Path(HOME_DIR) / "文献知识库.md", ordered_records, note_paths),
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )

    summary: dict[str, int | str] = {
        "root": ".",
        "notes": len(ordered_records),
        "topics": len(topics),
        "canvases": len(topics) + 1,
    }
    return files, summary


def _paper_note_paths(
    records: list[NormalizedRecord],
) -> dict[int, Path]:
    base_stems = {
        id(record): _paper_title_stem(record)
        for record in records
    }
    stem_counts = Counter(stem.casefold() for stem in base_stems.values())
    note_paths: dict[int, Path] = {}
    for record in records:
        stem = base_stems[id(record)]
        if stem_counts[stem.casefold()] > 1:
            stem = _paper_title_stem(
                record,
                suffix=_paper_identity_suffix(record),
            )
        note_paths[id(record)] = Path(PAPERS_DIR) / f"{stem}.md"
    return note_paths


def _paper_title_stem(
    record: NormalizedRecord,
    *,
    suffix: str | None = None,
) -> str:
    title = str(record.fact.get("title") or "").strip()
    base = _safe_paper_filename(title or record.id)
    if not suffix:
        return base
    safe_suffix = _safe_paper_filename(suffix)
    separator = "--"
    available_chars = max(1, 120 - len(safe_suffix) - len(separator))
    available_bytes = max(
        1,
        200 - len(safe_suffix.encode("utf-8")) - len(separator),
    )
    base = _truncate_filename(
        base,
        max_chars=available_chars,
        max_bytes=available_bytes,
    ).rstrip(" .-") or "untitled"
    return f"{base}{separator}{safe_suffix}"


def _paper_identity_suffix(record: NormalizedRecord) -> str:
    return str(record.fact.get("zotero_key") or record.id)


def _render_paper_note(record: NormalizedRecord) -> str:
    fact = record.fact
    title = str(fact.get("title") or "Untitled")
    topics = [str(item["name"]) for item in record.management.get("topics", []) if item.get("name")]
    authors = [_creator_name(creator) for creator in fact.get("creators", [])]
    zotero_key = fact.get("zotero_key")
    citation_key = fact.get("citation_key")
    zotero_uri = f"zotero://select/library/items/{zotero_key}" if zotero_key else None
    tag_names = [
        normalized_tag
        for tag in record.management.get("tags", [])
        if tag.get("name")
        and (normalized_tag := _obsidian_tag(str(tag["name"])))
    ]
    tag_names = list(dict.fromkeys(tag_names))
    aliases = [title]
    if citation_key:
        aliases.insert(0, f"@{citation_key}")
    annotations = list(record.management.get("annotations", []))
    paper_analysis = record.management.get("paper_analysis")
    analysis_status = (
        str(paper_analysis.get("status") or "analyzed")
        if isinstance(paper_analysis, dict) and paper_analysis
        else "reading-card"
    )
    frontmatter: dict[str, Any] = {
        "id": record.id,
        "zotero-key": zotero_key,
        "citekey": citation_key,
        "title": title,
        "aliases": aliases,
        "authors": authors,
        "year": fact.get("year"),
        "doi": fact.get("doi"),
        "url": fact.get("url"),
        "item-type": fact.get("item_type"),
        "publication-title": fact.get("publication_title"),
        "topics": [f"[[{TOPICS_DIR}/{topic}|{topic}]]" for topic in topics],
        "collections": record.management.get("collections", []),
        "zotero-collections": record.management.get("zotero_collections", []),
        "tags": tag_names,
        "source": "zotero-lit",
        "generated_by": "zotero-lit",
        "note_type": "paper-reading-card",
        "analysis_status": analysis_status,
        "status": analysis_status,
        "annotation_count": len(annotations),
    }
    if isinstance(paper_analysis, dict) and paper_analysis.get("quality_score"):
        frontmatter["quality_score"] = paper_analysis["quality_score"]
    if zotero_key:
        frontmatter["zoteroSelectURI"] = zotero_uri

    source_notes = _render_source_notes(record.management.get("notes"))
    annotation_lines = _render_annotation_overview(annotations)
    analysis_lines = _render_paper_analysis(paper_analysis)

    lines = [
        "---",
        yaml.safe_dump(frontmatter, allow_unicode=True, sort_keys=False).rstrip(),
        "---",
        "",
        f"# {title}",
        "",
        "<!-- zotero-lit:generated:start -->",
        "## 研究阅读卡片",
        "",
        "### 核心信息",
        "",
        f"- 作者：{'; '.join(authors) if authors else '缺失'}",
        f"- 年份：{fact.get('year') or '缺失'}",
        f"- 出版物：{fact.get('publication_title') or '缺失'}",
        f"- DOI：{_doi_link(fact.get('doi'))}",
        f"- Zotero：{f'[打开条目](zotero://select/library/items/{zotero_key})' if zotero_key else '缺失'}",
        f"- 主题：{', '.join(f'[[{TOPICS_DIR}/{topic}|{topic}]]' for topic in topics) if topics else '待人工整理'}",
        "",
        "### 摘要",
        "",
        _format_obsidian_markdown(
            str(fact.get("abstract_note") or "缺失；系统没有自动补写。")
        ),
        "",
        "### Zotero 阅读笔记",
        "",
        source_notes,
        "",
        *annotation_lines,
        *analysis_lines,
        "## 整理证据",
        "",
        f"- Warning：{', '.join(warning.code for warning in record.warnings) if record.warnings else '无'}",
        "- AI 建议未写入事实区。",
        "<!-- zotero-lit:generated:end -->",
        "",
        "<!-- zotero-lit:human:start -->",
        "## 我的理解",
        "",
        "## 研究启发",
        "",
        "## 与我的课题关系",
        "",
        "## 待验证问题",
        "<!-- zotero-lit:human:end -->",
        "",
    ]
    return "\n".join(lines)


def _render_source_notes(notes: Any) -> str:
    if not notes:
        return "无"
    if not isinstance(notes, list):
        return _format_obsidian_markdown(str(notes))
    rendered = [
        _html_to_obsidian_markdown(str(note.get("html") or ""))
        for note in notes
        if isinstance(note, dict) and str(note.get("html") or "").strip()
    ]
    return "\n\n".join(rendered) if rendered else "无"


def _render_annotation_overview(
    annotations: list[dict[str, Any]],
) -> list[str]:
    lines = ["## 阅读批注概览", ""]
    ordered = sorted(
        annotations,
        key=lambda annotation: (
            str(annotation.get("sort_index") or ""),
            str(annotation.get("key") or ""),
        ),
    )
    if not ordered:
        return [
            *lines,
            "当前没有 Zotero PDF 批注；系统不会自动补写阅读结论。",
            "",
        ]

    type_counts = Counter(
        str(annotation.get("type") or "annotation")
        for annotation in ordered
    )
    type_summary = "，".join(
        f"{annotation_type} {count}"
        for annotation_type, count in sorted(type_counts.items())
    )
    page_labels = list(
        dict.fromkeys(
            str(annotation.get("page_label"))
            for annotation in ordered
            if annotation.get("page_label")
        )
    )
    shown_pages = "、".join(page_labels[:12]) or "未知"
    if len(page_labels) > 12:
        shown_pages += f" 等 {len(page_labels)} 页"

    lines.extend(
        [
            f"- 共 {len(ordered)} 条：{type_summary}",
            f"- 页码覆盖：{shown_pages}",
            "- 原始高亮、文本与墨迹保留在 Zotero，不逐条复制到 Obsidian。",
        ]
    )
    first_uri = next(
        (
            str(annotation.get("zotero_uri"))
            for annotation in ordered
            if annotation.get("zotero_uri")
        ),
        None,
    )
    if first_uri:
        lines.append(f"- [在 Zotero PDF 中打开]({first_uri})")
    lines.append("")
    return lines


def _render_paper_analysis(analysis: Any) -> list[str]:
    if not isinstance(analysis, dict) or not analysis:
        return [
            "## 深度分析",
            "",
            "> [!info] 待深度分析",
            (
                "> 当前只生成基于 Zotero 元数据与摘要的阅读卡片。"
                "方法、实验、贡献与局限需要读取论文全文后再写入。"
            ),
            (
                "> 完成后将按创新性、技术质量、实验充分性、"
                "写作质量和实用性五个维度评分。"
            ),
            "",
        ]

    lines: list[str] = []
    _append_analysis_section(
        lines,
        "摘要翻译",
        (
            ("中文翻译", analysis.get("abstract_translation")),
            ("核心要点提炼", analysis.get("key_points")),
        ),
    )
    _append_analysis_section(
        lines,
        "研究背景与动机",
        (("", analysis.get("background_motivation")),),
    )
    _append_analysis_section(
        lines,
        "研究问题",
        (("核心研究问题", analysis.get("research_problem")),),
    )
    _append_analysis_section(
        lines,
        "方法概述",
        (("核心思想与方法框架", analysis.get("method")),),
    )
    _append_equation_section(lines, analysis.get("key_equations"))
    _append_analysis_section(
        lines,
        "实验结果",
        (("", analysis.get("experiments")),),
    )
    _append_analysis_section(
        lines,
        "深度分析",
        (
            ("研究价值与主要贡献", analysis.get("contributions")),
            ("局限性分析", analysis.get("limitations")),
            ("适用性与场景分析", analysis.get("applicability")),
            ("其他分析", analysis.get("deep_analysis")),
        ),
    )
    _append_analysis_section(
        lines,
        "与相关论文对比",
        (("", analysis.get("related_work")),),
    )
    _append_analysis_section(
        lines,
        "技术路线定位",
        (("", analysis.get("technical_roadmap")),),
    )
    _append_analysis_section(
        lines,
        "未来工作建议",
        (("", analysis.get("future_work")),),
    )
    _append_figure_section(lines, analysis.get("figures"))

    assessment = analysis.get("assessment")
    scores = analysis.get("scores")
    quality_score = analysis.get("quality_score")
    if assessment not in (None, "", []) or isinstance(scores, dict) or quality_score:
        lines.extend(["## 我的综合评价", ""])
        if quality_score:
            lines.extend(
                [
                    "### 总体评分",
                    "",
                    f"**{_single_line(str(quality_score))}**",
                    "",
                ]
            )
        if assessment not in (None, "", []):
            lines.extend(_render_analysis_value(assessment))
            lines.append("")
        if isinstance(scores, dict):
            lines.extend(["### 分项评分", "", *_render_score_table(scores), ""])

    _append_analysis_section(
        lines,
        "相关论文",
        (("", analysis.get("related_papers")),),
    )
    _append_analysis_section(
        lines,
        "外部资源",
        (("", analysis.get("external_resources")),),
    )

    if not lines:
        return [
            "## 深度分析",
            "",
            "> [!warning] 分析结果为空",
            "> 已收到深度分析状态，但没有可验证的分析内容。",
            "",
        ]
    return lines


def _append_figure_section(lines: list[str], figures: Any) -> None:
    if not isinstance(figures, list):
        return
    available = [figure for figure in figures if isinstance(figure, dict)]
    if not available:
        return
    lines.extend(["## 关键图表", ""])
    for index, figure in enumerate(available, start=1):
        title = _single_line(
            str(figure.get("title") or f"关键图表 {index}")
        )
        lines.extend([f"### {title}", ""])
        asset = str(figure.get("asset") or "").strip()
        if asset:
            lines.extend([f"![[{asset}|800]]", ""])
        if figure.get("page"):
            lines.append(f"- PDF 页码：{figure['page']}")
        if figure.get("caption"):
            lines.append(
                f"- 图注：{_format_obsidian_markdown(str(figure['caption']))}"
            )
        if figure.get("relevance"):
            lines.append(
                f"- 研究意义：{_format_obsidian_markdown(str(figure['relevance']))}"
            )
        lines.append("")


def _append_equation_section(lines: list[str], equations: Any) -> None:
    if not isinstance(equations, list):
        return
    available = [item for item in equations if isinstance(item, dict)]
    if not available:
        return
    lines.extend(["### 关键公式", ""])
    for index, equation in enumerate(available, start=1):
        title = _single_line(
            str(equation.get("title") or f"关键公式 {index}")
        )
        lines.extend([f"#### {title}", ""])
        latex = str(equation.get("latex") or "").strip()
        latex = re.sub(r"^\$\$|\$\$$", "", latex).strip()
        if latex:
            lines.extend(["$$", latex, "$$", ""])
        if equation.get("page"):
            lines.append(f"- PDF 页码：{equation['page']}")
        if equation.get("explanation"):
            lines.append(
                "- 含义："
                + _format_obsidian_markdown(str(equation["explanation"]))
            )
        lines.append("")


def _render_analysis_value(value: Any) -> list[str]:
    if isinstance(value, list):
        return [
            f"- {_format_obsidian_markdown(str(item))}"
            for item in value
            if str(item).strip()
        ]
    return _format_obsidian_markdown(str(value)).splitlines()


def _append_analysis_section(
    lines: list[str],
    section: str,
    subsections: tuple[tuple[str, Any], ...],
) -> None:
    available = [
        (heading, value)
        for heading, value in subsections
        if value not in (None, "", [])
    ]
    if not available:
        return
    lines.extend([f"## {section}", ""])
    for heading, value in available:
        if heading:
            lines.extend([f"### {heading}", ""])
        lines.extend(_render_analysis_value(value))
        lines.append("")


def _render_score_table(scores: dict[str, Any]) -> list[str]:
    dimensions = (
        ("创新性", "innovation"),
        ("技术质量", "technical_quality"),
        ("实验充分性", "experimental_rigor"),
        ("写作质量", "writing_quality"),
        ("实用性", "practical_value"),
    )
    lines = [
        "| 评分维度 | 分数 | 评分理由 |",
        "|---|---:|---|",
    ]
    for label, key in dimensions:
        item = scores.get(key)
        if isinstance(item, dict):
            score = item.get("score", "--")
            reason = _single_line(str(item.get("reason") or "--"))
        else:
            score = item if item not in (None, "") else "--"
            reason = "--"
        score_text = f"{score}/10" if score != "--" else "--"
        lines.append(f"| {label} | {score_text} | {reason} |")
    return lines


def _obsidian_tag(value: str) -> str:
    value = html.unescape(value).strip().lstrip("#").strip()
    value = re.sub(r"\s+", "-", value)
    value = re.sub(r"-{2,}", "-", value)
    value = re.sub(r"/{2,}", "/", value)
    return value.strip("-/")


def _html_to_obsidian_markdown(value: str) -> str:
    value = html.unescape(value)
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r"<li(?:\s[^>]*)?>", "- ", value, flags=re.IGNORECASE)
    value = re.sub(r"</li\s*>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r"</p\s*>", "\n\n", value, flags=re.IGNORECASE)
    value = re.sub(r"<p(?:\s[^>]*)?>", "", value, flags=re.IGNORECASE)
    value = re.sub(r"</?(?:ul|ol|div|span)(?:\s[^>]*)?>", "", value, flags=re.IGNORECASE)
    value = re.sub(r"<\/?[A-Za-z][^>]*>", "", value)
    return _format_obsidian_markdown(value)


def _format_obsidian_markdown(value: str) -> str:
    value = html.unescape(value).strip()
    value = re.sub(
        r"\\\[(.*?)\\\]",
        lambda match: f"$$\n{match.group(1).strip()}\n$$",
        value,
        flags=re.DOTALL,
    )
    value = re.sub(
        r"\$\$\s*(.*?)\s*\$\$",
        lambda match: f"\n\n$$\n{match.group(1).strip()}\n$$\n\n",
        value,
        flags=re.DOTALL,
    )
    value = re.sub(
        r"\\\((.*?)\\\)",
        lambda match: f"${match.group(1).strip()}$",
        value,
        flags=re.DOTALL,
    )
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def _single_line(value: str) -> str:
    return " ".join(value.split())


def _render_topic_moc(
    topic: str,
    records: list[NormalizedRecord],
    note_paths: dict[int, Path],
) -> str:
    lines = [
        "---",
        yaml.safe_dump(
            {
                "type": "topic-moc",
                "topic": topic,
                "generated_by": "zotero-lit",
            },
            allow_unicode=True,
            sort_keys=False,
        ).rstrip(),
        "---",
        "",
        f"# {topic}",
        "",
        "<!-- zotero-lit:generated:start -->",
        f"共 {len(records)} 篇文献。",
        "",
    ]
    for record in records:
        lines.append(f"- {_wiki_link(note_paths[id(record)], str(record.fact.get('title') or 'Untitled'))}")
    lines.extend(
        [
            "<!-- zotero-lit:generated:end -->",
            "",
            "<!-- zotero-lit:human:start -->",
            "## 主题综述",
            "",
            "## 开放问题",
            "<!-- zotero-lit:human:end -->",
            "",
        ]
    )
    return "\n".join(lines)


def _render_home(
    records: list[NormalizedRecord],
    note_paths: dict[int, Path],
    topic_paths: dict[str, Path],
) -> str:
    lines = [
        "# 文献知识库",
        "",
        "<!-- zotero-lit:generated:start -->",
        f"- 文献：{len(records)}",
        f"- 主题：{len(topic_paths)}",
        "",
        "## 主题",
        "",
    ]
    lines.extend(f"- {_wiki_link(path, topic)}" for topic, path in sorted(topic_paths.items()))
    lines.extend(["", "## 全部文献", ""])
    lines.extend(
        f"- {_wiki_link(note_paths[id(record)], str(record.fact.get('title') or 'Untitled'))}"
        for record in records
    )
    lines.extend(["<!-- zotero-lit:generated:end -->", ""])
    return "\n".join(lines)


def _render_canvas(
    root_path: Path,
    records: list[NormalizedRecord],
    note_paths: dict[int, Path],
) -> dict[str, Any]:
    root_id = _stable_id(f"root:{root_path.as_posix()}")
    nodes: list[dict[str, Any]] = [
        {
            "id": root_id,
            "type": "file",
            "file": root_path.as_posix(),
            "x": 0,
            "y": 0,
            "width": 320,
            "height": 180,
        }
    ]
    edges: list[dict[str, Any]] = []
    for index, record in enumerate(records):
        node_path = note_paths[id(record)]
        node_id = _stable_id(f"paper:{node_path.as_posix()}")
        column = index % 3
        row = index // 3
        nodes.append(
            {
                "id": node_id,
                "type": "file",
                "file": node_path.as_posix(),
                "x": 420 + column * 380,
                "y": row * 240,
                "width": 320,
                "height": 180,
            }
        )
        edges.append(
            {
                "id": _stable_id(f"edge:{root_id}:{node_id}"),
                "fromNode": root_id,
                "toNode": node_id,
            }
        )
    return {"nodes": nodes, "edges": edges}


def _collect_topics(records: list[NormalizedRecord]) -> dict[str, list[NormalizedRecord]]:
    topics: dict[str, list[NormalizedRecord]] = {}
    for record in records:
        for item in record.management.get("topics", []):
            topic = str(item.get("name") or "").strip()
            if topic:
                topics.setdefault(topic, []).append(record)
    return {topic: topics[topic] for topic in sorted(topics, key=str.casefold)}


def _creator_name(creator: dict[str, Any]) -> str:
    return " ".join(
        part for part in [str(creator.get("given") or "").strip(), str(creator.get("family") or "").strip()] if part
    )


def _doi_link(doi: Any) -> str:
    return f"[{doi}](https://doi.org/{doi})" if doi else "缺失"


def _wiki_link(path: Path, alias: str) -> str:
    return f"[[{path.with_suffix('').as_posix()}|{alias}]]"


def _safe_filename(value: str) -> str:
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", value.strip())
    safe = re.sub(r"\s+", " ", safe).strip(" .")
    return safe[:120] or "untitled"


def _safe_paper_filename(value: str) -> str:
    safe = re.sub(r'[\[\]#^<>:"/\\|?*\x00-\x1f]', "-", value.strip())
    safe = re.sub(r"\s+", " ", safe).strip(" .")
    return _truncate_filename(safe) or "untitled"


def _truncate_filename(
    value: str,
    *,
    max_chars: int = 120,
    max_bytes: int = 200,
) -> str:
    truncated = value[:max_chars]
    while len(truncated.encode("utf-8")) > max_bytes:
        truncated = truncated[:-1]
    return truncated.rstrip(" .")


def _stable_id(value: str) -> str:
    return hashlib.sha1(value.encode("utf-8")).hexdigest()[:16]


def _ensure_unique_paths(paths: Any, message: str) -> None:
    normalized = [path.as_posix().casefold() for path in paths]
    if len(normalized) != len(set(normalized)):
        raise ValueError(message)
