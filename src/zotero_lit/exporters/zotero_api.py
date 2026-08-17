from __future__ import annotations

from typing import Any


FACT_TO_ZOTERO_FIELDS = {
    "publication_title": "publicationTitle",
    "isbn": "ISBN",
    "publisher": "publisher",
    "place": "place",
    "date": "date",
    "volume": "volume",
    "issue": "issue",
    "pages": "pages",
    "journal_abbreviation": "journalAbbreviation",
    "doi": "DOI",
    "url": "url",
    "access_date": "accessDate",
    "language": "language",
    "library_catalog": "libraryCatalog",
    "issn": "ISSN",
    "license": "rights",
    "abstract_note": "abstractNote",
    "archive": "archive",
    "archive_location": "archiveLocation",
    "call_number": "callNumber",
    "short_title": "shortTitle",
    "series": "series",
    "series_number": "seriesNumber",
    "series_text": "seriesText",
    "series_title": "seriesTitle",
    "extra": "extra",
}

CREATOR_TYPE_MAP = {
    "author": "author",
    "editor": "editor",
    "seriesEditor": "seriesEditor",
    "translator": "translator",
    "contributor": "contributor",
    "bookAuthor": "bookAuthor",
}


def records_to_zotero_items(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [_record_to_zotero_item(record) for record in records]


def _record_to_zotero_item(record: dict[str, Any]) -> dict[str, Any]:
    fact = record.get("fact", {})
    management = record.get("management", {})
    item: dict[str, Any] = {
        "itemType": fact.get("item_type") or "journalArticle",
        "title": fact.get("title") or "",
        "creators": _zotero_creators(fact.get("creators", [])),
        "tags": _zotero_tags(management),
    }

    for fact_key, zotero_key in FACT_TO_ZOTERO_FIELDS.items():
        value = fact.get(fact_key)
        if value not in (None, "", []):
            item[zotero_key] = value

    attachments = management.get("attachments") or []
    if attachments:
        item["relations"] = {}
        item["note"] = _attachment_note(attachments)

    return item


def _zotero_creators(creators: list[dict[str, Any]]) -> list[dict[str, str]]:
    zotero_creators = []
    for creator in creators:
        creator_type = CREATOR_TYPE_MAP.get(creator.get("creator_type"), "author")
        zotero_creators.append(
            {
                "creatorType": creator_type,
                "firstName": str(creator.get("given", "") or ""),
                "lastName": str(creator.get("family", "") or ""),
            }
        )
    return zotero_creators


AI_SOURCE_MARKERS = ("ai-generated", "ai:tags")


def _zotero_tags(
    management: dict[str, Any],
    *,
    add_ai_markers: bool = True,
) -> list[dict[str, str]]:
    tags: list[dict[str, str]] = []
    seen: set[str] = set()
    has_ai = False
    for topic in management.get("topics", []):
        name = topic.get("name") if isinstance(topic, dict) else topic
        if name and name not in seen:
            tags.append({"tag": str(name)})
            seen.add(str(name))
            if isinstance(topic, dict) and topic.get("source") == "ai":
                has_ai = True
    for tag in management.get("tags", []):
        name = tag.get("name") if isinstance(tag, dict) else tag
        if name and name not in seen:
            tags.append({"tag": str(name)})
            seen.add(str(name))
            if isinstance(tag, dict) and tag.get("source") == "ai":
                has_ai = True
    if add_ai_markers and has_ai:
        for marker in AI_SOURCE_MARKERS:
            if marker not in seen:
                tags.append({"tag": marker})
                seen.add(marker)
    return tags


def merge_zotero_tags(existing: list[dict], target: list[dict]) -> list[dict]:
    """按 tag 名 union 合并；existing 在前，target 中不重复的补在后面。

    保留库内现有 tag 的 type（0=automatic / 1=manual）：Zotero 读回的 tags 总带
    type，若合并时丢弃，目标值与库内值永不等价，每次 update 都重复 PATCH 且剥掉
    type 元数据。
    """
    seen: set[str] = set()
    merged: list[dict[str, Any]] = []
    for tags in (existing, target):
        for tag in tags:
            name = tag.get("tag") if isinstance(tag, dict) else tag
            if not name or str(name) in seen:
                continue
            seen.add(str(name))
            if isinstance(tag, dict) and "type" in tag:
                merged.append({"tag": str(name), "type": tag["type"]})
            else:
                merged.append({"tag": str(name)})
    return merged


def _attachment_note(attachments: list[dict[str, Any]]) -> str:
    lines = ["Local attachment paths were not uploaded by this item sync:"]
    for attachment in attachments:
        path = attachment.get("path")
        status = attachment.get("status")
        if path:
            lines.append(f"- {path} ({status or 'unknown'})")
    return "\n".join(lines)
