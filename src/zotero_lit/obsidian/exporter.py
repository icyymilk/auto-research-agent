from __future__ import annotations

from collections import Counter, defaultdict
import html
from pathlib import Path
import re
from typing import Any

import yaml

from ..model import NormalizedRecord
from .knowledge_graph import KnowledgeGraph, KnowledgeRelation


PAPERS_DIR = "10 文献"
TOPICS_DIR = "20 主题"
KEYWORDS_DIR = "30 关键词"
HOME_DIR = "00 首页"

# 主题名同义词归一：AI 输出细粒度自由标签，同一概念会有全称/缩写/拼写变体
# （LLM ↔ Large Language Models、MCTS ↔ Monte-Carlo Tree Search ↔ tree search），
# 不归一会在图谱里分裂成互不相连的小簇。键为 casefold 后的主题名，值统一归到规范名。
TOPIC_ALIASES: dict[str, str] = {
    "large language models": "LLM",
    "llms": "LLM",
    "monte-carlo tree search": "Monte Carlo Tree Search",
    "mcts": "Monte Carlo Tree Search",
    "tree search": "Monte Carlo Tree Search",
    "monte carlo search": "Monte Carlo Tree Search",
}


def _canonical_topic(name: str) -> str:
    """主题名同义词归一：TOPIC_ALIASES 命中的全称/缩写/拼写变体归一到规范名。"""
    topic = str(name or "").strip()
    if not topic:
        return topic
    return TOPIC_ALIASES.get(topic.casefold(), topic)

# Obsidian Graph View 配色（.obsidian/graph.json colorGroups）：分层 + 重要性。
# 先匹配先上色，最具体在前。path 为子串匹配，目录名互不包含；importance 数值
# 搜索为 Obsidian 原生属性查询。rgb 用 int(hex, 16) 打包。
_GRAPH_COLOR_SCHEME: list[tuple[str, str]] = [
    ('path:"00 首页"', "#f1c40f"),
    ('path:"20 主题"', "#9b59b6"),
    ('path:"30 关键词"', "#16a085"),
    ('path:"10 文献" [importance:>=5]', "#e74c3c"),
    ('path:"10 文献" [importance:>=4]', "#f39c12"),
    ('path:"10 文献" [importance:>=3]', "#2ecc71"),
]


_KNOWLEDGE_GRAPH_COLOR_SCHEME: list[tuple[str, str]] = [
    ('path:"40 知识图谱/00 来源"', "#7f8c8d"),
    ('path:"40 知识图谱/10 问题"', "#c0392b"),
    ('path:"40 知识图谱/20 方法"', "#2980b9"),
    ('path:"40 知识图谱/30 实验"', "#27ae60"),
    ('path:"40 知识图谱/40 Idea"', "#d35400"),
]


def build_graph_color_groups(
    *, include_knowledge_graph: bool = False
) -> list[dict[str, dict | str]]:
    """返回 Obsidian Graph View colorGroups 配置（分层 + importance 着色）。"""
    scheme = (
        _KNOWLEDGE_GRAPH_COLOR_SCHEME + _GRAPH_COLOR_SCHEME
        if include_knowledge_graph
        else _GRAPH_COLOR_SCHEME
    )
    return [
        {"query": query, "color": {"a": 1, "rgb": int(hex_color.lstrip("#"), 16)}}
        for query, hex_color in scheme
    ]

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
    cluster_descriptions: dict[tuple[str, str], str] | None = None,
    knowledge_graph: KnowledgeGraph | None = None,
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

    parents, children_of = _collect_topic_hierarchy(ordered_records)
    parent_of_sub = {
        child: parent
        for parent, subs in children_of.items()
        for child in subs
    }
    related_paths = _compute_related(ordered_records, note_paths, topics)
    topic_links = _compute_topic_links(ordered_records, topics, children_of=children_of)
    keyword_records, record_keywords = _assign_keywords(ordered_records, topics, kw_config)

    keyword_paths: dict[tuple[str, str], Path] = {
        (topic, label): Path(KEYWORDS_DIR) / _safe_filename(topic) / f"{_safe_filename(label)}.md"
        for topic, label in keyword_records
    }
    _ensure_unique_paths(keyword_paths.values(), "keyword path collision")

    for record in ordered_records:
        files[note_paths[id(record)]] = _render_paper_note(
            record,
            related_paths=related_paths.get(id(record), []),
            duplicate_keys=duplicate_keys.get(id(record), []),
            keywords=record_keywords.get(id(record), []),
            topic_paths=topic_paths,
        )

    for (topic, label), records_in_cluster in keyword_records.items():
        files[keyword_paths[(topic, label)]] = _render_keyword_note(
            topic,
            label,
            records_in_cluster,
            note_paths,
            topic_paths,
            cluster_description=(
                cluster_descriptions.get((topic, label))
                if cluster_descriptions
                else None
            ),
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
            parent=parent_of_sub.get(topic),
            children=children_of.get(topic, []),
        )

    files[Path(HOME_DIR) / "文献知识库.md"] = _render_home(
        ordered_records,
        topic_paths,
    )

    if knowledge_graph is not None:
        graph_files, _ = render_knowledge_graph_overlay(knowledge_graph)
        overlap = set(files).intersection(graph_files)
        if overlap:
            raise ValueError(
                f"knowledge graph path collision: {sorted(path.as_posix() for path in overlap)[0]}"
            )
        files.update(graph_files)

    summary: dict[str, int | str] = {
        "root": ".",
        "notes": len(ordered_records),
        "topics": len(topics),
        "keywords": len(keyword_records),
        "graph_color_groups": len(build_graph_color_groups()),
        "deduplicated": len(records) - len(kept_records),
    }
    if knowledge_graph is not None:
        summary.update(
            {
                "knowledge_graph_documents": len(knowledge_graph.documents),
                "knowledge_graph_entities": len(knowledge_graph.entities),
                "knowledge_graph_relations": len(knowledge_graph.relations),
                "graph_color_groups": len(
                    build_graph_color_groups(include_knowledge_graph=True)
                ),
            }
        )
    return files, summary


_KNOWLEDGE_ENTITY_DIRS = {
    "problem": "10 问题",
    "method": "20 方法",
    "experiment": "30 实验",
    "idea": "40 Idea",
}


def render_knowledge_graph_overlay(
    graph: KnowledgeGraph,
) -> tuple[dict[Path, str], dict[str, int | str]]:
    root = Path("40 知识图谱")
    document_paths = {
        document.id: (
            Path(document.vault_path)
            if document.vault_path is not None
            else root / "00 来源" / f"{_safe_filename(document.title)}.md"
        )
        for document in graph.documents
    }
    entity_paths = {
        entity.id: root
        / _KNOWLEDGE_ENTITY_DIRS[entity.type]
        / f"{_safe_filename(entity.name)}.md"
        for entity in graph.entities
    }
    _ensure_unique_paths(
        [*document_paths.values(), *entity_paths.values()],
        "knowledge graph path collision",
    )

    files: dict[Path, str] = {}
    entities_by_id = {entity.id: entity for entity in graph.entities}
    documents_by_id = {document.id: document for document in graph.documents}
    for document in graph.documents:
        mentioned = [
            entity
            for entity in graph.entities
            if document.id in entity.sources
            or any(
                document.id in relation.sources
                and entity.id in {relation.source, relation.target}
                for relation in graph.relations
            )
        ]
        files[document_paths[document.id]] = _render_knowledge_document(
            graph, document, mentioned, entity_paths
        )

    for entity in graph.entities:
        outgoing = [r for r in graph.relations if r.source == entity.id]
        incoming = [r for r in graph.relations if r.target == entity.id]
        files[entity_paths[entity.id]] = _render_knowledge_entity(
            graph,
            entity,
            outgoing,
            incoming,
            entities_by_id,
            entity_paths,
            document_paths,
            documents_by_id,
        )
    return files, {
        "root": "40 知识图谱",
        "notes": len(files),
        "knowledge_graph_documents": len(graph.documents),
        "knowledge_graph_entities": len(graph.entities),
        "knowledge_graph_relations": len(graph.relations),
        "graph_color_groups": len(
            build_graph_color_groups(include_knowledge_graph=True)
        ),
    }


def _render_knowledge_document(
    graph: KnowledgeGraph,
    document: Any,
    entities: list[Any],
    entity_paths: dict[str, Path],
) -> str:
    frontmatter = {
        "type": "knowledge-episode",
        "graph_id": graph.id,
        "episode_id": document.id,
        "observed_at": graph.observed_at,
        "source_path": document.source_path,
        "generated_by": "zotero-lit",
    }
    body = _strip_source_frontmatter(document.content)
    lines = [
        "---",
        yaml.safe_dump(frontmatter, allow_unicode=True, sort_keys=False).rstrip(),
        "---",
        "",
        f"# {document.title}",
        "",
        "<!-- zotero-lit:generated:start -->",
        "## 图谱来源",
        "",
        f"- 记录时间：{graph.observed_at}",
        f"- 仓库来源：`{document.source_path}`",
        "",
        "## 支持的实体",
        "",
        *[
            f"- {_wiki_link(entity_paths[entity.id], entity.name)}"
            for entity in entities
        ],
        "",
        "## 原始内容",
        "",
        body,
        "",
        "<!-- zotero-lit:generated:end -->",
        "",
        "<!-- zotero-lit:human:start -->",
        "## 我的补充",
        "<!-- zotero-lit:human:end -->",
        "",
    ]
    return "\n".join(lines)


def _render_knowledge_entity(
    graph: KnowledgeGraph,
    entity: Any,
    outgoing: list[KnowledgeRelation],
    incoming: list[KnowledgeRelation],
    entities_by_id: dict[str, Any],
    entity_paths: dict[str, Path],
    document_paths: dict[str, Path],
    documents_by_id: dict[str, Any],
) -> str:
    frontmatter = {
        "type": "knowledge-entity",
        "graph_id": graph.id,
        "entity_id": entity.id,
        "entity_type": entity.type,
        "status": entity.status,
        "observed_at": graph.observed_at,
        "aliases": list(entity.aliases),
        "generated_by": "zotero-lit",
    }
    lines = [
        "---",
        yaml.safe_dump(frontmatter, allow_unicode=True, sort_keys=False).rstrip(),
        "---",
        "",
        f"# {entity.name}",
        "",
        "<!-- zotero-lit:generated:start -->",
        entity.summary,
        "",
        "## 关系",
        "",
    ]
    for relation in outgoing:
        target = entities_by_id[relation.target]
        lines.extend(
            _render_relation_lines(
                relation,
                direction="→",
                other_name=target.name,
                other_path=entity_paths[target.id],
                document_paths=document_paths,
                documents_by_id=documents_by_id,
            )
        )
    for relation in incoming:
        source = entities_by_id[relation.source]
        lines.extend(
            _render_relation_lines(
                relation,
                direction="←",
                other_name=source.name,
                other_path=entity_paths[source.id],
                document_paths=document_paths,
                documents_by_id=documents_by_id,
            )
        )
    if not outgoing and not incoming:
        lines.append("- 暂无结构化关系。")
    lines.extend(["", "## 来源", ""])
    lines.extend(
        f"- {_wiki_link(document_paths[source], documents_by_id[source].title)}"
        for source in entity.sources
    )
    lines.extend(
        [
            "",
            "<!-- zotero-lit:generated:end -->",
            "",
            "<!-- zotero-lit:human:start -->",
            "## 我的理解",
            "",
            "## 待验证",
            "<!-- zotero-lit:human:end -->",
            "",
        ]
    )
    return "\n".join(lines)


def _render_relation_lines(
    relation: KnowledgeRelation,
    *,
    direction: str,
    other_name: str,
    other_path: Path,
    document_paths: dict[str, Path],
    documents_by_id: dict[str, Any],
) -> list[str]:
    source_links = ", ".join(
        _wiki_link(document_paths[source], documents_by_id[source].title)
        for source in relation.sources
    )
    evidence = " ".join(
        f"[证据 {index}]({url})"
        for index, url in enumerate(relation.evidence_urls, start=1)
    )
    time_bits = [
        value
        for value in [
            f"valid_from={relation.valid_from}" if relation.valid_from else "",
            f"invalid_at={relation.invalid_at}" if relation.invalid_at else "",
        ]
        if value
    ]
    detail = f"  - 事实：{relation.fact}；来源：{source_links}"
    if evidence:
        detail += f"；{evidence}"
    if time_bits:
        detail += f"；{'，'.join(time_bits)}"
    return [
        f"- **{relation.type}** {direction} {_wiki_link(other_path, other_name)}",
        detail,
    ]


def _strip_source_frontmatter(content: str) -> str:
    text = content.strip()
    if not text.startswith("---\n"):
        return text
    _, separator, rest = text[4:].partition("\n---\n")
    return rest.strip() if separator else text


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
    # 保留 Unicode 字母数字（含中文/西里尔等），否则中文标题全部坍缩成空串，
    # 结合同姓首作者会被 _same_identity 误判为重复而丢笔记。
    value = re.sub(r"^\s*【\d{4}\s+[^\u3011]+】\s*", "", str(title or ""))
    return re.sub(r"\s+", " ", re.sub(r"[^\w]+", " ", value.lower())).strip()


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
        key = _normalized_title_key(record.fact.get("title"))
        # 空 key（无标题或全符号标题）不做标题分组，避免不同论文坍缩到同一桶
        # 后被 _same_identity 误判为重复而丢笔记。
        groups[key or f"__empty_title_{id(record)}__"].append(record)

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
    *,
    children_of: dict[str, list[str]],
) -> dict[str, list[str]]:
    """主题间"相关主题"链接：多信号评分（共享细分 / 共享文献 / 标题词），
    排除父子对（主主题↔自身细分已在 MOC 显式成层）。"""
    topic_tokens: dict[str, set[str]] = {}
    topic_papers: dict[str, set[int]] = {}
    for topic, topic_records in topics.items():
        merged: set[str] = set()
        for record in topic_records:
            merged |= _title_tokens(record.fact.get("title"))
            topic_papers.setdefault(topic, set()).add(id(record))
        topic_tokens[topic] = merged

    def is_parent_child(a: str, b: str) -> bool:
        return b in children_of.get(a, []) or a in children_of.get(b, [])

    links: dict[str, list[str]] = {}
    for topic in topics:
        scored: list[tuple[float, str]] = []
        for other in topics:
            if other == topic or is_parent_child(topic, other):
                continue
            children_a = set(children_of.get(topic, []))
            children_b = set(children_of.get(other, []))
            child_union = children_a | children_b
            child_sim = (len(children_a & children_b) / len(child_union)) if child_union else 0.0
            cooccur = len(topic_papers[topic] & topic_papers[other])
            intersection = len(topic_tokens[topic] & topic_tokens[other])
            union = len(topic_tokens[topic] | topic_tokens[other]) or 1
            token_jac = intersection / union
            if child_sim >= 0.2 or cooccur >= 1 or (token_jac >= 0.12 and intersection >= 2):
                scored.append((max(child_sim * 3, cooccur * 1.5, token_jac), other))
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
    *,
    cluster_description: str | None = None,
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
    if cluster_description:
        lines.extend(
            [
                f"> AI 子核描述：{cluster_description}",
                "",
            ]
        )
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
    topic_paths: dict[str, Path] | None = None,
) -> str:
    fact = record.fact
    title = str(fact.get("title") or "Untitled")
    topics = list(
        dict.fromkeys(
            _canonical_topic(str(item["name"]))
            for item in list(record.management.get("parent_topics", []))
            + list(record.management.get("topics", []))
            if item.get("name")
        )
    )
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
        "topics": [_topic_wiki_link(topic, topic_paths) for topic in topics],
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
    importance = record.management.get("importance")
    if isinstance(importance, int) and 1 <= importance <= 5:
        frontmatter["importance"] = importance
    ai_keywords = record.management.get("ai_keywords")
    if ai_keywords:
        frontmatter["ai_keywords"] = list(ai_keywords)
    if isinstance(paper_analysis, dict) and paper_analysis.get("quality_score"):
        frontmatter["quality_score"] = paper_analysis["quality_score"]
    if zotero_key:
        frontmatter["zoteroSelectURI"] = zotero_uri
    if duplicate_keys:
        frontmatter["duplicate_keys"] = duplicate_keys

    source_notes = _render_source_notes(record.management.get("notes"))
    annotation_lines = _render_annotation_overview(annotations)
    analysis_lines = _render_paper_analysis(paper_analysis)
    importance_lines = [f"- 重要性：{_importance_label(importance)}"] if importance else []
    ai_keyword_lines = [f"- AI 关键词：{', '.join(str(kw) for kw in ai_keywords)}"] if ai_keywords else []
    abstract_lines = [
        _format_obsidian_markdown(
            str(fact.get("abstract_note") or "缺失；系统没有自动补写。")
        )
    ]
    ai_abstract = record.management.get("ai_abstract")
    if isinstance(ai_abstract, dict) and ai_abstract.get("text"):
        confidence = ai_abstract.get("confidence")
        confidence_note = (
            f"（置信度 {float(confidence):.0%}）"
            if isinstance(confidence, (int, float))
            else ""
        )
        abstract_lines.append("")
        abstract_lines.append(f"> AI 推断摘要{confidence_note}")
        abstract_lines.append(">")
        abstract_lines.extend(
            f"> {line}"
            for line in _format_obsidian_markdown(str(ai_abstract["text"])).splitlines()
        )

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
        *importance_lines,
        *ai_keyword_lines,
        "",
        "### 摘要",
        "",
        *abstract_lines,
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
    parent: str | None = None,
    children: list[str] | None = None,
) -> str:
    children = children or []
    lines = [
        "---",
        yaml.safe_dump(
            {
                "type": "topic-moc",
                "topic": topic,
                "related_topics": related_topics,
                "generated_by": "zotero-lit",
                **({"parent": parent} if parent else {}),
                **({"children": list(children)} if children else {}),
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
    if children:
        lines.extend(["", "## 子主题", ""])
        lines.extend(
            f"- {_wiki_link(topic_paths[child], child)}"
            for child in children
            if child in topic_paths
        )
    if keywords:
        lines.extend(["", "## 子主题关键词", ""])
        lines.extend(
            f"- {_wiki_link(keyword_paths[(topic, label)], label)}"
            for label in keywords
        )
    if parent:
        lines.extend(["", "## 所属主主题", ""])
        lines.append(f"- {_wiki_link(topic_paths[parent], parent)}")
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
    topic_paths: dict[str, Path],
) -> str:
    # 首页完全退出图谱：不含任何 wikilink，避免 home 成为把主题/文献吸向自己的中心 hub。
    # 图谱浏览入口靠主题 MOC；home 仅作文档入口与统计。
    lines = [
        "# 文献知识库",
        "",
        "<!-- zotero-lit:generated:start -->",
        f"- 文献：{len(records)}",
        f"- 主题：{len(topic_paths)}",
        "",
        "图谱已去中心化：请从侧栏或 Graph View 浏览主题簇。",
        "",
        "<!-- zotero-lit:generated:end -->",
        "",
    ]
    return "\n".join(lines)


def _collect_topics(records: list[NormalizedRecord]) -> dict[str, list[NormalizedRecord]]:
    # 按 casefold 归并主题身份：AI 会给出 "reinforcement learning" / "Reinforcement Learning"
    # 等大小写变体，macOS 文件系统大小写不敏感，直接按原串会生成同名 MOC 触发 path collision。
    # 首见名作为规范名；与 ai_enhance._append_sourced 的去重口径保持一致。
    # 主主题（management.parent_topics）与细分主题（management.topics）统一收集为图谱主题。
    canonical: dict[str, str] = {}
    topics: dict[str, list[NormalizedRecord]] = {}
    for record in records:
        seen_keys: set[str] = set()
        for item in list(record.management.get("parent_topics", [])) + list(
            record.management.get("topics", [])
        ):
            topic = _canonical_topic(str(item.get("name") or ""))
            if not topic:
                continue
            key = topic.casefold()
            if key not in canonical:
                canonical[key] = topic
            if key in seen_keys:
                continue
            seen_keys.add(key)
            topics.setdefault(canonical[key], []).append(record)
    return {topic: topics[topic] for topic in sorted(topics, key=str.casefold)}


def _collect_topic_hierarchy(
    records: list[NormalizedRecord],
) -> tuple[set[str], dict[str, list[str]]]:
    """返回 (主主题规范名集合, {主主题规范名: [细分规范名...]})。

    主主题 = 出现在 management.parent_topics 的主题；细分主题通过"同一条记录的主主题 + 细分"
    共现归到主主题（同一细分关联多个父时取计数最高者）。细分名与主主题名相同（casefold 相等）
    视为同一节点，不构成父子。细分名同时独立存在时仍是图谱主题，仅多一条父链。
    """
    parent_canon: dict[str, str] = {}
    sub_canon: dict[str, str] = {}

    def canon(table: dict[str, str], name: str) -> str:
        topic = _canonical_topic(name)
        if not topic:
            return topic
        key = topic.casefold()
        if key not in table:
            table[key] = topic
        return table[key]

    for record in records:
        for item in record.management.get("parent_topics", []):
            canon(parent_canon, str(item.get("name") or ""))
        for item in record.management.get("topics", []):
            canon(sub_canon, str(item.get("name") or ""))

    votes: dict[str, Counter] = {}
    for record in records:
        parents = [
            canon(parent_canon, str(item.get("name") or "").strip())
            for item in record.management.get("parent_topics", [])
            if str(item.get("name") or "").strip()
        ]
        subs = [
            canon(sub_canon, str(item.get("name") or "").strip())
            for item in record.management.get("topics", [])
            if str(item.get("name") or "").strip()
        ]
        parent_keys = {p.casefold() for p in parents}
        for s in subs:
            if s.casefold() in parent_keys:
                continue
            for p in parents:
                votes.setdefault(s.casefold(), Counter())[p] += 1

    children_of: dict[str, list[str]] = {p: [] for p in parent_canon.values()}
    for sub_key, counts in votes.items():
        if counts:
            parent = counts.most_common(1)[0][0]
            children_of.setdefault(parent, []).append(sub_canon.get(sub_key, sub_key))
    return set(parent_canon.values()), children_of


def _creator_name(creator: dict[str, Any]) -> str:
    return " ".join(
        part for part in [str(creator.get("given") or "").strip(), str(creator.get("family") or "").strip()] if part
    )


def _doi_link(doi: Any) -> str:
    return f"[{doi}](https://doi.org/{doi})" if doi else "缺失"


def _importance_label(value: Any) -> str:
    labels = {
        1: "1 · 浅读",
        2: "2 · 次要",
        3: "3 · 一般",
        4: "4 · 较重要",
        5: "5 · 重点精读",
    }
    return labels.get(value, str(value))


def _wiki_link(path: Path, alias: str) -> str:
    return f"[[{path.with_suffix('').as_posix()}|{alias}]]"


def _topic_wiki_link(topic: str, topic_paths: dict[str, Path] | None) -> str:
    """把记录的主题名解析到规范 MOC 路径：大小写变体归一到首见名，避免指向不存在文件。"""
    key = topic.casefold()
    if topic_paths:
        for canonical, path in topic_paths.items():
            if canonical.casefold() == key:
                return _wiki_link(path, topic)
    return f"[[{TOPICS_DIR}/{_safe_filename(topic)}|{topic}]]"


def _safe_filename(value: str) -> str:
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", value.strip())
    safe = re.sub(r"\s+", " ", safe).strip(" .")
    # 与 _safe_paper_filename 一致按 UTF-8 字节截断：120 字符的中文 label 可达 360+
    # 字节，超过文件系统 255 字节组件上限会 ENAMETOOLONG。
    return _truncate_filename(safe) or "untitled"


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


def _ensure_unique_paths(paths: Any, message: str) -> None:
    normalized = [path.as_posix().casefold() for path in paths]
    if len(normalized) != len(set(normalized)):
        raise ValueError(message)
