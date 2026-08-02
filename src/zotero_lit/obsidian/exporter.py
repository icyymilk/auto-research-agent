from __future__ import annotations

import hashlib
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
    note_paths = {id(record): _paper_note_path(record) for record in ordered_records}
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


def _paper_note_path(record: NormalizedRecord) -> Path:
    zotero_key = record.fact.get("zotero_key")
    stem = f"zotero-{_safe_filename(str(zotero_key))}" if zotero_key else _safe_filename(record.id)
    return Path(PAPERS_DIR) / f"{stem}.md"


def _render_paper_note(record: NormalizedRecord) -> str:
    fact = record.fact
    title = str(fact.get("title") or "Untitled")
    topics = [str(item["name"]) for item in record.management.get("topics", []) if item.get("name")]
    authors = [_creator_name(creator) for creator in fact.get("creators", [])]
    zotero_key = fact.get("zotero_key")
    citation_key = fact.get("citation_key")
    zotero_uri = f"zotero://select/library/items/{zotero_key}" if zotero_key else None
    tag_names = [
        str(tag.get("name"))
        for tag in record.management.get("tags", [])
        if tag.get("name")
    ]
    aliases = [title]
    if citation_key:
        aliases.insert(0, f"@{citation_key}")
    frontmatter: dict[str, Any] = {
        "id": record.id,
        "zotero_key": zotero_key,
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
    }
    if zotero_key:
        frontmatter["zotero_uri"] = zotero_uri
        frontmatter["zoteroSelectURI"] = zotero_uri

    source_notes = _render_source_notes(record.management.get("notes"))
    annotation_lines = _render_annotations(record.management.get("annotations", []))

    lines = [
        "---",
        yaml.safe_dump(frontmatter, allow_unicode=True, sort_keys=False).rstrip(),
        "---",
        "",
        f"# {title}",
        "",
        "<!-- zotero-lit:generated:start -->",
        "## 文献事实",
        "",
        f"- 作者：{'; '.join(authors) if authors else '缺失'}",
        f"- 年份：{fact.get('year') or '缺失'}",
        f"- 出版物：{fact.get('publication_title') or '缺失'}",
        f"- DOI：{_doi_link(fact.get('doi'))}",
        f"- Zotero：{f'[打开条目](zotero://select/library/items/{zotero_key})' if zotero_key else '缺失'}",
        f"- 主题：{', '.join(f'[[{TOPICS_DIR}/{topic}|{topic}]]' for topic in topics) if topics else '待人工整理'}",
        "",
        "## 摘要",
        "",
        str(fact.get("abstract_note") or "缺失；系统没有自动补写。"),
        "",
        "## 原始笔记",
        "",
        source_notes,
        "",
        *annotation_lines,
        "## 整理证据",
        "",
        f"- Warning：{', '.join(warning.code for warning in record.warnings) if record.warnings else '无'}",
        "- AI 建议未写入事实区。",
        "<!-- zotero-lit:generated:end -->",
        "",
        "<!-- zotero-lit:human:start -->",
        "## 我的笔记",
        "",
        "## 研究启发",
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
        return str(notes)
    rendered = [
        str(note.get("html") or "").strip()
        for note in notes
        if isinstance(note, dict) and str(note.get("html") or "").strip()
    ]
    return "\n\n".join(rendered) if rendered else "无"


def _render_annotations(annotations: list[dict[str, Any]]) -> list[str]:
    lines = ["## Zotero Annotations", ""]
    ordered = sorted(
        annotations,
        key=lambda annotation: (
            str(annotation.get("sort_index") or ""),
            str(annotation.get("key") or ""),
        ),
    )
    if not ordered:
        return [*lines, "无", ""]

    for annotation in ordered:
        page = annotation.get("page_label") or "未知"
        annotation_type = annotation.get("type") or "annotation"
        lines.extend([f"### 第 {page} 页 · {annotation_type}", ""])
        text = str(annotation.get("text") or "").strip()
        if text:
            lines.extend(_blockquote(text))
            lines.append("")
        comment = str(annotation.get("comment") or "").strip()
        if comment:
            lines.extend(["> [!note] 批注", *_blockquote(comment)])
            lines.append("")
        metadata = []
        if annotation.get("color"):
            metadata.append(f"颜色 `{annotation['color']}`")
        tags = [str(tag) for tag in annotation.get("tags", []) if str(tag).strip()]
        if tags:
            metadata.append(f"标签 {', '.join(tags)}")
        if metadata:
            lines.extend([f"- {'；'.join(metadata)}", ""])
        if annotation.get("zotero_uri"):
            lines.extend(
                [
                    f"- [在 Zotero PDF 中打开]({annotation['zotero_uri']})",
                    "",
                ]
            )
        lines.extend([f"^{_annotation_block_id(annotation)}", ""])
    return lines


def _blockquote(value: str) -> list[str]:
    return [f"> {line}" if line else ">" for line in value.splitlines()]


def _annotation_block_id(annotation: dict[str, Any]) -> str:
    key = re.sub(r"[^a-zA-Z0-9-]", "-", str(annotation.get("key") or "").strip()).strip("-").lower()
    if not key:
        key = _stable_id(json.dumps(annotation, ensure_ascii=False, sort_keys=True))
    return f"zotero-ann-{key}"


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


def _stable_id(value: str) -> str:
    return hashlib.sha1(value.encode("utf-8")).hexdigest()[:16]


def _ensure_unique_paths(paths: Any, message: str) -> None:
    normalized = [path.as_posix().casefold() for path in paths]
    if len(normalized) != len(set(normalized)):
        raise ValueError(message)
