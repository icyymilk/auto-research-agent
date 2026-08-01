from __future__ import annotations

from typing import Any

from zotero_lit.model import NormalizedRecord


def export_csl_json(records: list[NormalizedRecord]) -> list[dict[str, Any]]:
    return [_record_to_csl(record) for record in records]


def _record_to_csl(record: NormalizedRecord) -> dict[str, Any]:
    fact = record.fact
    item: dict[str, Any] = {
        "id": record.id,
        "type": "article-journal" if fact.get("item_type") == "journalArticle" else fact.get("item_type"),
        "title": fact.get("title"),
    }
    for csl_key, creators in _group_creators(fact.get("creators", [])).items():
        item[csl_key] = creators
    mappings = {
        "container-title": "publication_title",
        "volume": "volume",
        "issue": "issue",
        "page": "pages",
        "DOI": "doi",
        "URL": "url",
        "language": "language",
        "ISSN": "issn",
        "abstract": "abstract_note",
    }
    for csl_key, fact_key in mappings.items():
        if fact.get(fact_key):
            item[csl_key] = fact[fact_key]
    if fact.get("year"):
        item["issued"] = {"date-parts": [[fact["year"]]]}
    return item


def _group_creators(creators: list[dict[str, Any]]) -> dict[str, list[dict[str, str]]]:
    creator_key_map = {
        "author": "author",
        "editor": "editor",
        "seriesEditor": "collection-editor",
        "translator": "translator",
        "bookAuthor": "container-author",
        "contributor": "contributor",
    }
    grouped: dict[str, list[dict[str, str]]] = {}
    for creator in creators:
        csl_key = creator_key_map.get(creator.get("creator_type"))
        if csl_key is None:
            continue
        grouped.setdefault(csl_key, []).append(
            {"family": creator.get("family", ""), "given": creator.get("given", "")}
        )
    return grouped
