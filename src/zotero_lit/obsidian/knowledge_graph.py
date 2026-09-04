from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from pathlib import PurePosixPath
import re
from typing import Any

import yaml


ENTITY_TYPES = {"problem", "method", "experiment", "idea"}
_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


@dataclass(frozen=True)
class KnowledgeDocument:
    id: str
    title: str
    source_path: str
    content: str
    vault_path: str | None = None


@dataclass(frozen=True)
class KnowledgeEntity:
    id: str
    type: str
    name: str
    summary: str
    sources: tuple[str, ...]
    aliases: tuple[str, ...] = ()
    status: str = "active"


@dataclass(frozen=True)
class KnowledgeRelation:
    source: str
    type: str
    target: str
    fact: str
    sources: tuple[str, ...]
    evidence_urls: tuple[str, ...] = ()
    valid_from: str | None = None
    invalid_at: str | None = None


@dataclass(frozen=True)
class KnowledgeGraph:
    id: str
    title: str
    observed_at: str
    documents: tuple[KnowledgeDocument, ...]
    entities: tuple[KnowledgeEntity, ...]
    relations: tuple[KnowledgeRelation, ...]


def load_knowledge_graph_config(path: str | Path) -> KnowledgeGraph:
    config_path = Path(path).expanduser().resolve()
    if config_path.is_symlink() or not config_path.is_file():
        raise ValueError("knowledge graph config is not a regular file")
    data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("unsupported knowledge graph config")

    graph_data = _require_mapping(data.get("graph"), "graph")
    graph_id = _require_id(graph_data.get("id"), "graph.id")
    title = _require_text(graph_data.get("title"), "graph.title")
    observed_at = _require_text(graph_data.get("observed_at"), "graph.observed_at")

    source_root_value = _require_text(data.get("source_root", "."), "source_root")
    source_root = (config_path.parent / source_root_value).resolve()
    if not source_root.is_dir():
        raise ValueError("knowledge graph source_root is not a directory")

    documents: list[KnowledgeDocument] = []
    document_ids: set[str] = set()
    for raw in _require_list(data.get("documents"), "documents"):
        item = _require_mapping(raw, "document")
        item_id = _require_id(item.get("id"), "document.id")
        _ensure_unique_id(item_id, document_ids)
        source_path = _require_text(item.get("source_path"), "document.source_path")
        resolved = (source_root / source_path).resolve()
        try:
            resolved.relative_to(source_root)
        except ValueError as error:
            raise ValueError("knowledge graph source_path escapes source_root") from error
        if resolved.is_symlink() or not resolved.is_file():
            raise ValueError(f"knowledge graph source is not a regular file: {source_path}")
        documents.append(
            KnowledgeDocument(
                id=item_id,
                title=_require_text(item.get("title"), "document.title"),
                source_path=source_path,
                content=resolved.read_text(encoding="utf-8"),
                vault_path=_optional_vault_path(item.get("vault_path")),
            )
        )

    entities: list[KnowledgeEntity] = []
    entity_ids: set[str] = set()
    for raw in _require_list(data.get("entities"), "entities"):
        item = _require_mapping(raw, "entity")
        item_id = _require_id(item.get("id"), "entity.id")
        _ensure_unique_id(item_id, entity_ids)
        entity_type = _require_text(item.get("type"), "entity.type")
        if entity_type not in ENTITY_TYPES:
            raise ValueError(f"unsupported knowledge graph entity type: {entity_type}")
        sources = _text_tuple(item.get("sources"), "entity.sources")
        _validate_sources(sources, document_ids)
        entities.append(
            KnowledgeEntity(
                id=item_id,
                type=entity_type,
                name=_require_text(item.get("name"), "entity.name"),
                summary=_require_text(item.get("summary"), "entity.summary"),
                sources=sources,
                aliases=_text_tuple(item.get("aliases", []), "entity.aliases"),
                status=_require_text(item.get("status", "active"), "entity.status"),
            )
        )

    relations: list[KnowledgeRelation] = []
    for raw in _require_list(data.get("relations"), "relations"):
        item = _require_mapping(raw, "relation")
        source = _require_id(item.get("from"), "relation.from")
        target = _require_id(item.get("to"), "relation.to")
        if source not in entity_ids or target not in entity_ids:
            raise ValueError(f"unknown relation endpoint: {source} -> {target}")
        sources = _text_tuple(item.get("sources"), "relation.sources")
        _validate_sources(sources, document_ids)
        relations.append(
            KnowledgeRelation(
                source=source,
                type=_require_text(item.get("type"), "relation.type"),
                target=target,
                fact=_require_text(item.get("fact"), "relation.fact"),
                sources=sources,
                evidence_urls=_text_tuple(
                    item.get("evidence_urls", []), "relation.evidence_urls"
                ),
                valid_from=_optional_text(item.get("valid_from")),
                invalid_at=_optional_text(item.get("invalid_at")),
            )
        )

    return KnowledgeGraph(
        id=graph_id,
        title=title,
        observed_at=observed_at,
        documents=tuple(documents),
        entities=tuple(entities),
        relations=tuple(relations),
    )


def _require_mapping(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a mapping")
    return value


def _require_list(value: Any, name: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list")
    return value


def _require_text(value: Any, name: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValueError(f"{name} must be non-empty")
    return text


def _optional_text(value: Any) -> str | None:
    text = str(value or "").strip()
    return text or None


def _optional_vault_path(value: Any) -> str | None:
    if value in (None, ""):
        return None
    text = _require_text(value, "document.vault_path")
    path = PurePosixPath(text)
    raw_parts = text.split("/")
    if (
        path.is_absolute()
        or "\\" in text
        or re.match(r"^[A-Za-z]:", text)
        or any(part in {"", ".", ".."} for part in raw_parts)
        or path.suffix.casefold() != ".md"
    ):
        raise ValueError(
            "document.vault_path must be a normalized relative Markdown path"
        )
    return path.as_posix()


def _require_id(value: Any, name: str) -> str:
    item_id = _require_text(value, name)
    if not _ID_PATTERN.fullmatch(item_id):
        raise ValueError(f"{name} must match {_ID_PATTERN.pattern}")
    return item_id


def _text_tuple(value: Any, name: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list")
    result = tuple(_require_text(item, name) for item in value)
    return tuple(dict.fromkeys(result))


def _ensure_unique_id(item_id: str, seen: set[str]) -> None:
    if item_id in seen:
        raise ValueError(f"duplicate knowledge graph id: {item_id}")
    seen.add(item_id)


def _validate_sources(sources: tuple[str, ...], document_ids: set[str]) -> None:
    if not sources:
        raise ValueError("knowledge graph source list must not be empty")
    unknown = [source for source in sources if source not in document_ids]
    if unknown:
        raise ValueError(f"unknown knowledge graph source: {unknown[0]}")
