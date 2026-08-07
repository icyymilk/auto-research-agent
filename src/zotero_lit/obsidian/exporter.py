from __future__ import annotations

from collections import Counter, defaultdict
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
KEYWORDS_DIR = "30 关键词"
MAPS_DIR = "90 地图"
HOME_DIR = "00 首页"

# 主题内子核关键词词表：topic -> [(label, [title 子串])]。只用于 Vault 关系图谱
# 的展示层（子核聚类），不写入 fact，也不回流 Zotero。config/keywords.yaml 存在时
# 整体替换该内置默认值；聚类阈值同样可被文件覆盖。
DEFAULT_KEYWORD_LEXICON: dict[str, list[tuple[str, list[str]]]] = {
    "monte-carlo-tree-search": [
        ("tree search", ["tree search", "tree-search", "tree mdps"]),
        ("monte carlo", ["monte carlo", "monte-carlo", "mcts"]),
        ("planning", ["planning"]),
        ("self-play", ["self-play", "self play"]),
        ("rollout", ["rollout"]),
        ("uct", [" upper confidence", " uct "]),
        ("game", ["game", " chess ", " board game"]),
        ("bandit", ["bandit", "multi-armed", "multi armed"]),
        ("tree-of-thought", ["tree of thought", "tree-of-thought"]),
    ],
    "reinforcement-learning": [
        ("policy optimization", ["policy optimization", " policy gradient", " ppo"]),
        ("rlhf", ["rlhf", "human feedback", "from human feedback"]),
        ("rlvr", ["rlvr", "verifiable reward"]),
        ("reward model", ["reward model", "reward modelling", "reward-modelling"]),
        ("off-policy", ["off-policy", "off policy"]),
        ("actor-critic", ["actor-critic", "actor critic"]),
        ("model-based", ["model-based", "model based"]),
        ("sparse reward", ["sparse reward"]),
        ("distribution", ["distribution", "importance sampling"]),
    ],
    "llm": [
        ("language model", ["language model", "large language", " llm", " llms", "gpt"]),
        ("reasoning", ["reasoning"]),
        ("chain of thought", ["chain of thought", "chain-of-thought"]),
        ("instruction following", ["instruction-following", "instruction following"]),
        ("in-context", ["in-context", "in context"]),
        ("world model", ["world model", "world-model"]),
        ("tool", ["tool use", "tool-use", "tool calling"]),
        ("agent", ["agent", "agents", "agentic"]),
    ],
    "preference-optimization": [
        ("preference", ["preference", "preferences"]),
        ("dpo", [" dpo", "direct preference"]),
        ("alignment", ["alignment", " align"]),
        ("human feedback", ["human feedback", "from human feedback"]),
        ("reward model", ["reward model"]),
    ],
    "math-reasoning": [
        ("math", [" math", "mathematical", "maths"]),
        ("proof", ["proof", "prover"]),
        ("arithmetic", ["arithmetic"]),
        ("theorem", ["theorem"]),
        ("word problem", ["word problem"]),
    ],
    "statistics": [
        ("gaussian", ["gaussian"]),
        ("importance sampling", ["importance sampling"]),
        ("empirical", ["empirical"]),
        ("semiparametric", ["semiparametric"]),
        ("sequential decision", ["sequential decision"]),
        ("doubly robust", ["doubly robust"]),
        ("quantile", ["quantile"]),
    ],
}

DEFAULT_KEYWORD_PARAMS: dict[str, int] = {
    "min_cluster_size": 2,
    "max_per_topic": 6,
    "max_per_paper": 3,
}

KEYWORD_CONFIG_KEYS = ("min_cluster_size", "max_per_topic", "max_per_paper")


def parse_keywords_lexicon(
    data: dict[str, Any],
) -> dict[str, list[tuple[str, list[str]]]] | None:
    """把 config 的 lexicon 结构(yml dict[topic -> [{label, phrases}]])转为内部元组结构。

    任一结构不合法 → 返回 None,调用方回退到内置默认词表(安全失败)。
    """
    lexicon: dict[str, list[tuple[str, list[str]]]] = {}
    for topic, entries in data.items():
        if not isinstance(entries, list):
            return None
        parsed_entries: list[tuple[str, list[str]]] = []
        for entry in entries:
            if not isinstance(entry, dict):
                return None
            label = str(entry.get("label") or "").strip()
            phrases = entry.get("phrases")
            if not label or not isinstance(phrases, list) or not phrases:
                return None
            if not all(isinstance(phrase, str) and phrase for phrase in phrases):
                return None
            parsed_entries.append((label, [str(phrase) for phrase in phrases]))
        if parsed_entries:
            lexicon[str(topic)] = parsed_entries
    return lexicon


def load_keywords_config(
    path: str | Path = "config/keywords.yaml",
) -> dict[str, Any]:
    """读取关键词词表配置。文件缺失 → 内置默认；文件存在 → 整体替换(文件为权威)。"""
    params = dict(DEFAULT_KEYWORD_PARAMS)
    lexicon = dict(DEFAULT_KEYWORD_LEXICON)
    source = Path(path)
    if not source.exists():
        return {"lexicon": lexicon, **params}
    data = yaml.safe_load(source.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return {"lexicon": lexicon, **params}
    file_lexicon = data.get("lexicon")
    if isinstance(file_lexicon, dict):
        parsed = parse_keywords_lexicon(file_lexicon)
        if parsed is not None:
            lexicon = parsed
    for key in KEYWORD_CONFIG_KEYS:
        if isinstance(data.get(key), int):
            params[key] = data[key]
    return {"lexicon": lexicon, **params}


def export_obsidian_vault(
    records: list[NormalizedRecord],
    vault_dir: str | Path,
) -> dict[str, int | str]:
    from .sync import sync_obsidian_vault

    return sync_obsidian_vault(records, vault_dir, apply=True).artifact_counts


def render_obsidian_vault(
    records: list[NormalizedRecord],
    *,
    keywords_config: dict[str, Any] | None = None,
) -> tuple[dict[Path, str], dict[str, int | str]]:
    files: dict[Path, str] = {}

    kw_config = keywords_config or load_keywords_config()
    kept_records, duplicate_keys = _dedupe_records(records)
    ordered_records = sorted(kept_records, key=lambda record: (str(record.fact.get("title") or "").casefold(), record.id))
    note_paths = _paper_note_paths(ordered_records)
    topics = _collect_topics(ordered_records)
    _ensure_unique_paths(note_paths.values(), "paper note path collision")

    topic_paths = {
        topic: Path(TOPICS_DIR) / f"{_safe_filename(topic)}.md"
        for topic in topics
    }
    _ensure_unique_paths(topic_paths.values(), "topic path collision")

    related_paths = _compute_related(ordered_records, note_paths, topics)
    topic_links = _compute_topic_links(ordered_records, topics)
    keyword_records, record_keywords = _assign_keywords(ordered_records, topics, kw_config)

    keyword_paths: dict[tuple[str, str], Path] = {
        (topic, label): Path(KEYWORDS_DIR) / _safe_filename(topic) / f"{_safe_filename(label)}.md"
        for topic, label in keyword_records
    }

    for record in ordered_records:
        files[note_paths[id(record)]] = _render_paper_note(
            record,
            related_paths=related_paths.get(id(record), []),
            duplicate_keys=duplicate_keys.get(id(record), []),
            keywords=record_keywords.get(id(record), []),
        )

    for (topic, label), records_in_cluster in keyword_records.items():
        files[keyword_paths[(topic, label)]] = _render_keyword_note(
            topic,
            label,
            records_in_cluster,
            note_paths,
            topic_paths,
        )

    for topic, topic_records in topics.items():
        topic_path = topic_paths[topic]
        topic_keywords = [
            label
            for (scope_topic, label) in keyword_records
            if scope_topic == topic
        ]
        files[topic_path] = _render_topic_moc(
            topic,
            topic_records,
            note_paths,
            related_topics=topic_links.get(topic, []),
            topic_paths=topic_paths,
            keywords=topic_keywords,
            keyword_paths=keyword_paths,
        )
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

    summary: dict[str, int | str] = {
        "root": ".",
        "notes": len(ordered_records),
        "topics": len(topics),
        "keywords": len(keyword_records),
        "canvases": len(topics),
        "deduplicated": len(records) - len(kept_records),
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


def _normalized_title_key(title: Any) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", str(title or "").lower())).strip()


def _record_canonical_rank(record: NormalizedRecord) -> int:
    score = 0
    if record.management.get("paper_analysis"):
        score += 100
    if record.fact.get("doi"):
        score += 10
    if record.management.get("attachments"):
        score += 3
    if record.fact.get("year"):
        score += 1
    return score


def _normalized_doi(doi: Any) -> str:
    value = re.sub(
        r"^(https?://)?(dx\.)?doi\.org/",
        "",
        str(doi or "").strip().lower(),
    )
    return value.rstrip(".").strip()


def _same_identity(a: NormalizedRecord, b: NormalizedRecord) -> bool:
    doi_a = _normalized_doi(a.fact.get("doi"))
    doi_b = _normalized_doi(b.fact.get("doi"))
    if doi_a and doi_b and doi_a != doi_b:
        return False
    family_a = _first_author_family(a)
    family_b = _first_author_family(b)
    if family_a and family_b and family_a != family_b:
        return False
    return bool((doi_a or doi_b) or (family_a and family_b))


def _dedupe_records(
    records: list[NormalizedRecord],
) -> tuple[list[NormalizedRecord], dict[int, list[str]]]:
    groups: dict[str, list[NormalizedRecord]] = defaultdict(list)
    for record in records:
        groups[_normalized_title_key(record.fact.get("title"))].append(record)

    kept: list[NormalizedRecord] = []
    duplicate_keys: dict[int, list[str]] = {}
    for group in groups.values():
        if len(group) == 1:
            kept.append(group[0])
            continue
        clusters: list[list[NormalizedRecord]] = []
        for record in group:
            target = next(
                (
                    cluster
                    for cluster in clusters
                    if any(_same_identity(record, other) for other in cluster)
                ),
                None,
            )
            if target is None:
                clusters.append([record])
            else:
                target.append(record)
        for cluster in clusters:
            if len(cluster) == 1:
                kept.append(cluster[0])
                continue
            canonical = max(cluster, key=_record_canonical_rank)
            kept.append(canonical)
            duplicate_keys[id(canonical)] = [
                str(other.fact.get("zotero_key") or other.id)
                for other in cluster
                if other is not canonical
            ]
    return kept, duplicate_keys


_STOPWORDS = frozenset(
    """
    the a an and or of in on for to with via by from using based towards
    toward against through into across over under between during after
    before within without above below behind beyond up down out off at
    is are was were be been being am this that these those its it they
    their theirs them our ours you your yours we us et al new
    """.split()
)


def _title_tokens(title: Any) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z][a-z0-9]{1,}", str(title or "").lower())
        if token not in _STOPWORDS and len(token) >= 3
    }


def _first_author_family(record: NormalizedRecord) -> str:
    creators = record.fact.get("creators", [])
    if not isinstance(creators, list) or not creators:
        return ""
    return str((creators[0].get("family") or "").strip()).casefold()


def _paper_short_label(record: NormalizedRecord) -> str:
    title = str(record.fact.get("title") or "Untitled").strip()
    year = record.fact.get("year")
    short = _truncate_filename(title, max_chars=56)
    short = short.replace("|", " ").replace("]", " ").replace("[", " ")
    return f"{short}" + (f" ({year})" if year else "")


def _compute_related(
    records: list[NormalizedRecord],
    note_paths: dict[int, Path],
    topics: dict[str, list[NormalizedRecord]],
) -> dict[int, list[tuple[Path, str]]]:
    by_id = {id(record): record for record in records}
    tokens = {rid: _title_tokens(record.fact.get("title")) for rid, record in by_id.items()}
    families = {rid: _first_author_family(record) for rid, record in by_id.items()}
    by_topic: dict[str, list[int]] = {
        topic: [id(record) for record in topic_records]
        for topic, topic_records in topics.items()
    }
    topic_of: dict[int, str] = {}
    for topic, topic_records in topics.items():
        for record in topic_records:
            topic_of[id(record)] = topic

    def tie(rid: int) -> str:
        return str((by_id[rid].fact.get("title") or "").casefold())

    result: dict[int, list[tuple[Path, str]]] = {}
    for record in records:
        rid = id(record)
        my_topic = topic_of.get(rid)

        same_topic: list[tuple[int, int]] = []
        if my_topic:
            for oid in by_topic.get(my_topic, []):
                if oid == rid:
                    continue
                shared = len(tokens[rid] & tokens[oid])
                author_bonus = 3 if families[rid] and families[rid] == families[oid] else 0
                same_topic.append((shared + author_bonus, oid))
        same_topic.sort(key=lambda item: (-item[0], tie(item[1])))

        cross_topic: list[tuple[float, int]] = []
        for oid, other in by_id.items():
            if oid == rid or topic_of.get(oid) == my_topic:
                continue
            intersection = len(tokens[rid] & tokens[oid])
            union = len(tokens[rid] | tokens[oid]) or 1
            if intersection >= 2:
                cross_topic.append((intersection / union, oid))
        cross_topic.sort(key=lambda item: (-item[0], tie(item[1])))

        selected = [oid for _, oid in same_topic[:3]] + [oid for _, oid in cross_topic[:1]]
        result[rid] = [
            (note_paths[oid], _paper_short_label(by_id[oid]))
            for oid in selected
        ]
    return result


def _compute_topic_links(
    records: list[NormalizedRecord],
    topics: dict[str, list[NormalizedRecord]],
) -> dict[str, list[str]]:
    topic_tokens: dict[str, set[str]] = {}
    for topic, topic_records in topics.items():
        merged: set[str] = set()
        for record in topic_records:
            merged |= _title_tokens(record.fact.get("title"))
        topic_tokens[topic] = merged

    links: dict[str, list[str]] = {}
    for topic in topics:
        scored: list[tuple[float, str]] = []
        for other in topics:
            if other == topic:
                continue
            intersection = len(topic_tokens[topic] & topic_tokens[other])
            union = len(topic_tokens[topic] | topic_tokens[other]) or 1
            if intersection >= 3:
                scored.append((intersection / union, other))
        scored.sort(key=lambda item: (-item[0], str(item[1]).casefold()))
        links[topic] = [other for _, other in scored[:3]]
    return links


def _assign_keywords(
    records: list[NormalizedRecord],
    topics: dict[str, list[NormalizedRecord]],
    config: dict[str, Any],
) -> tuple[dict[tuple[str, str], list[NormalizedRecord]], dict[int, list[str]]]:
    lexicon = config["lexicon"]
    min_cluster_size = config.get("min_cluster_size", DEFAULT_KEYWORD_PARAMS["min_cluster_size"])
    max_per_topic = config.get("max_per_topic", DEFAULT_KEYWORD_PARAMS["max_per_topic"])
    max_per_paper = config.get("max_per_paper", DEFAULT_KEYWORD_PARAMS["max_per_paper"])
    keyword_records: dict[tuple[str, str], list[NormalizedRecord]] = {}
    record_keywords: dict[int, list[str]] = {}
    for topic, topic_records in topics.items():
        rules = lexicon.get(topic, [])
        if not rules:
            continue
        cluster: dict[str, list[int]] = defaultdict(list)
        for record in topic_records:
            title = str(record.fact.get("title") or "").lower()
            for label, phrases in rules:
                if any(phrase in title for phrase in phrases):
                    cluster[label].append(id(record))
        sized = sorted(
            (
                (label, ids)
                for label, ids in cluster.items()
                if len(ids) >= min_cluster_size
            ),
            key=lambda item: (-len(item[1]), item[0]),
        )[:max_per_topic]
        by_id = {id(record): record for record in topic_records}
        for label, ids in sized:
            keyword_records[(topic, label)] = [by_id[i] for i in ids]
        for record in topic_records:
            matches = [label for label, _ids in sized if id(record) in _ids]
            if matches:
                record_keywords[id(record)] = matches[:max_per_paper]
    return keyword_records, record_keywords


def preview_keyword_clusters(
    records: list[NormalizedRecord],
    keywords_config: dict[str, Any],
) -> dict[str, dict[str, int]]:
    """只读预览:按给定词表配置聚类,返回 {topic: {label: count}},按 count 降序。不写盘。"""
    kept_records, _duplicate_keys = _dedupe_records(records)
    topics = _collect_topics(kept_records)
    keyword_records, _record_keywords = _assign_keywords(kept_records, topics, keywords_config)
    result: dict[str, dict[str, int]] = {}
    for (topic, label), cluster_records in keyword_records.items():
        result.setdefault(topic, {})[label] = len(cluster_records)
    return {
        topic: dict(
            sorted(
                labels.items(),
                key=lambda item: (-item[1], item[0]),
            )
        )
        for topic, labels in sorted(result.items(), key=lambda item: item[0].casefold())
    }


def _render_keyword_note(
    topic: str,
    label: str,
    records: list[NormalizedRecord],
    note_paths: dict[int, Path],
    topic_paths: dict[str, Path],
) -> str:
    lines = [
        "---",
        yaml.safe_dump(
            {
                "type": "keyword-moc",
                "topic": topic,
                "keyword": label,
                "generated_by": "zotero-lit",
            },
            allow_unicode=True,
            sort_keys=False,
        ).rstrip(),
        "---",
        "",
        f"# {label}",
        "",
        "<!-- zotero-lit:generated:start -->",
        f"共 {len(records)} 篇文献。",
        "",
    ]
    for record in records:
        lines.append(
            f"- {_wiki_link(note_paths[id(record)], str(record.fact.get('title') or 'Untitled'))}"
        )
    lines.extend(
        [
            "",
            f"所属主题：{_wiki_link(topic_paths[topic], topic)}",
            "",
            "<!-- zotero-lit:generated:end -->",
            "",
        ]
    )
    return "\n".join(lines)


def _render_paper_note(
    record: NormalizedRecord,
    *,
    related_paths: list[tuple[Path, str]] | None = None,
    duplicate_keys: list[str] | None = None,
    keywords: list[str] | None = None,
) -> str:
    fact = record.fact
    title = str(fact.get("title") or "Untitled")
    topics = [str(item["name"]) for item in record.management.get("topics", []) if item.get("name")]
    primary_topic = topics[0] if topics else ""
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
        "keywords": [
            f"[[{KEYWORDS_DIR}/{_safe_filename(primary_topic)}/{_safe_filename(label)}|{label}]]"
            for label in (keywords or [])
            if primary_topic
        ],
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
    if duplicate_keys:
        frontmatter["duplicate_keys"] = duplicate_keys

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
        f"- 关键词：{', '.join(f'[[{KEYWORDS_DIR}/{_safe_filename(primary_topic)}/{_safe_filename(label)}|{label}]]' for label in (keywords or [])) if (keywords and primary_topic) else '待人工整理'}",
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
        *_render_related_section(related_paths or []),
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


def _render_related_section(
    related_paths: list[tuple[Path, str]],
) -> list[str]:
    if not related_paths:
        return []
    lines = ["## 相关文献", ""]
    lines.extend(f"- {_wiki_link(path, alias)}" for path, alias in related_paths)
    lines.append("")
    return lines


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
    *,
    related_topics: list[str],
    topic_paths: dict[str, Path],
    keywords: list[str],
    keyword_paths: dict[tuple[str, str], Path],
) -> str:
    lines = [
        "---",
        yaml.safe_dump(
            {
                "type": "topic-moc",
                "topic": topic,
                "related_topics": related_topics,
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
    if keywords:
        lines.extend(["", "## 子主题关键词", ""])
        lines.extend(
            f"- {_wiki_link(keyword_paths[(topic, label)], label)}"
            for label in keywords
        )
    if related_topics:
        lines.extend(["", "## 相关主题", ""])
        lines.extend(
            f"- {_wiki_link(topic_paths[other], other)}"
            for other in related_topics
        )
    lines.extend(
        [
            "",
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
    featured = [
        record
        for record in records
        if record.management.get("paper_analysis")
    ]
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
    if featured:
        lines.extend(["", "## 重点文献", ""])
        lines.extend(
            f"- {_wiki_link(note_paths[id(record)], str(record.fact.get('title') or 'Untitled'))}"
            for record in featured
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
