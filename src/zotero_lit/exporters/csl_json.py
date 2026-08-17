from __future__ import annotations

from typing import Any

from zotero_lit.model import NormalizedRecord

# Zotero item_type → CSL 受控词表。Zotero 的 item_type 不能直接当 CSL type 用
# （如 bookSection 对应 CSL chapter），未映射的回落 generic "article"。
ZOTERO_TO_CSL_TYPE = {
    "journalArticle": "article-journal",
    "book": "book",
    "bookSection": "chapter",
    "conferencePaper": "paper-conference",
    "thesis": "thesis",
    "report": "report",
    "webpage": "webpage",
    "preprint": "article",
    "magazineArticle": "article-magazine",
    "newspaperArticle": "article-newspaper",
    "encyclopediaArticle": "entry-encyclopedia",
    "dictionaryEntry": "entry-dictionary",
    "patent": "patent",
    "software": "software",
    "dataset": "dataset",
    "manuscript": "manuscript",
    "presentation": "speech",
    "film": "motion_picture",
    "audioRecording": "song",
    "videoRecording": "motion_picture",
    "post": "webpage",
    "podcast": "song",
    "interview": "interview",
    "letter": "personal_communication",
}


def export_csl_json(records: list[NormalizedRecord]) -> list[dict[str, Any]]:
    return [_record_to_csl(record) for record in records]


def _record_to_csl(record: NormalizedRecord) -> dict[str, Any]:
    fact = record.fact
    item: dict[str, Any] = {
        "id": record.id,
        "type": ZOTERO_TO_CSL_TYPE.get(fact.get("item_type"), "article"),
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
