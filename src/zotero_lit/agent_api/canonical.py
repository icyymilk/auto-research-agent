"""NormalizedRecord → CanonicalPaper 映射（P0 核心输出契约）。

``arxiv_id`` 只进 ``CanonicalPaper.identity``，绝不写回 fact；year 缺失就是缺失。
"""
from __future__ import annotations

import re
from typing import Any

from ..enhancer import ARXIV_DOI_RE, ARXIV_URL_RE
from ..model import NormalizedRecord
from ..normalizer import normalize_doi
from ..obsidian.exporter import _normalized_title_key
from .contracts import AgentWarning, CanonicalPaper, PaperIdentity


def _extract_arxiv(record: NormalizedRecord) -> str | None:
    url = record.fact.get("url")
    if isinstance(url, str):
        match = ARXIV_URL_RE.search(url)
        if match:
            return match.group("id").rstrip("/")
    doi = record.fact.get("doi")
    if isinstance(doi, str):
        match = ARXIV_DOI_RE.match(doi.strip())
        if match:
            return match.group("id").rstrip("/")
    return None


def _parse_year(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        match = re.match(r"\d{4}", value.strip())
        if match:
            return int(match.group(0))
    return None


def _creator_label(creator: Any) -> str:
    if not isinstance(creator, dict):
        return str(creator or "")
    family = str(creator.get("family") or "").strip()
    given = str(creator.get("given") or "").strip()
    return (family + " " + given).strip() or str(creator.get("name") or "").strip()


def record_to_canonical(record: NormalizedRecord) -> CanonicalPaper:
    fact = record.fact
    zotero_key = str(fact.get("zotero_key") or "").strip() or None
    doi = normalize_doi(fact.get("doi"))
    title = str(fact.get("title") or "").strip() or None
    arxiv_id = _extract_arxiv(record)
    return CanonicalPaper(
        canonical_id=record.id,
        identity=PaperIdentity(
            doi=doi,
            arxiv_id=arxiv_id,
            zotero_key=zotero_key,
            normalized_title=_normalized_title_key(title) or None,
        ),
        title=title,
        creators=[_creator_label(creator) for creator in fact.get("creators", [])],
        year=_parse_year(fact.get("year")),
        venue=str(fact.get("publication_title") or fact.get("conference_name") or "").strip() or None,
        library_status="in_library" if zotero_key else "unknown",
        source="zotero" if zotero_key else "external",
        field_sources=dict(record.field_sources),
        warnings=[
            AgentWarning(code=warning.code, message=warning.message, field=warning.field)
            for warning in record.warnings
        ],
    )
