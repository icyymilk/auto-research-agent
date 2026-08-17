from __future__ import annotations

import hashlib
import re
from typing import Any

from .model import NormalizedRecord, RawRecord, WarningItem
from .validator import validate_record


def normalize_record(raw: RawRecord) -> NormalizedRecord:
    data = raw.data
    warnings = validate_record(raw)
    title = _clean_text(data.get("title")) or "Untitled"
    doi = normalize_doi(data.get("doi"))
    creators = _parse_creators(data)
    date_value = _clean_text(data.get("date")) or _clean_text(data.get("year"))
    raw_year = _extract_year(_clean_text(data.get("year")))
    year = raw_year if raw_year is not None else _extract_year(date_value)
    pdf_path = data.get("pdf_path")

    record_id = _make_id(doi, title)
    fact = {
        "item_type": data.get("item_type") or "journalArticle",
        "zotero_key": _clean_text(data.get("zotero_key")),
        "citation_key": _clean_text(data.get("citation_key")),
        "title": title,
        "creators": creators,
        "publication_title": _clean_text(data.get("publication_title") or data.get("publication") or data.get("journal")),
        "isbn": _clean_text(data.get("isbn")),
        "publisher": _clean_text(data.get("publisher")),
        "place": _clean_text(data.get("place")),
        "date": date_value,
        "year": year,
        "volume": _clean_text(data.get("volume")),
        "issue": _clean_text(data.get("issue")),
        "pages": _clean_text(data.get("pages")),
        "journal_abbreviation": _clean_text(data.get("journal_abbreviation")),
        "doi": doi,
        "url": _clean_text(data.get("url")),
        "access_date": _clean_text(data.get("access_date")),
        "language": _clean_text(data.get("language")) or "en",
        "library_catalog": _clean_text(data.get("library_catalog")),
        "issn": _clean_text(data.get("issn")),
        "license": _clean_text(data.get("license")),
        "date_added": _clean_text(data.get("date_added")),
        "date_modified": _clean_text(data.get("date_modified")),
        "abstract_note": _clean_text(data.get("abstract_note") or data.get("abstract")),
        "archive": _clean_text(data.get("archive")),
        "archive_location": _clean_text(data.get("archive_location")),
        "call_number": _clean_text(data.get("call_number")),
        "short_title": _clean_text(data.get("short_title")),
        "series": _clean_text(data.get("series")),
        "series_number": _clean_text(data.get("series_number")),
        "series_text": _clean_text(data.get("series_text")),
        "series_title": _clean_text(data.get("series_title")),
        "extra": _clean_text(data.get("extra")),
    }

    topics = [_clean_text(topic) for topic in _as_list(data.get("topics")) if _clean_text(topic)]
    topic_source = "zotero_manual" if raw.source_format == "zotero" else "user"
    zotero_attachments = _as_list(data.get("attachments")) if raw.source_format == "zotero" else []
    if zotero_attachments:
        warnings = [warning for warning in warnings if warning.code != "missing_pdf"]
    pdf_attachment = next(
        (attachment for attachment in zotero_attachments if attachment.get("kind") == "pdf"),
        None,
    )
    management = {
        "topics": [{"name": topic, "source": topic_source} for topic in topics],
        "collections": [],
        "zotero_collections": _as_list(data.get("collections")) if raw.source_format == "zotero" else [],
        "zotero_collection_keys": _as_list(data.get("collection_keys")) if raw.source_format == "zotero" else [],
        "tags": _as_list(data.get("tags")) if raw.source_format == "zotero" else [],
        "pdf": (
            {
                "path": pdf_attachment.get("path"),
                "status": "available",
                "key": pdf_attachment.get("key"),
                "zotero_uri": pdf_attachment.get("zotero_uri"),
            }
            if pdf_attachment
            else {"path": pdf_path, "status": "present" if pdf_path and not _has_warning(warnings, "missing_pdf") else "missing"}
        ),
        "attachments": (
            zotero_attachments
            if raw.source_format == "zotero"
            else [
                {
                    "kind": "pdf",
                    "path": pdf_path,
                    "status": "present" if pdf_path and not _has_warning(warnings, "missing_pdf") else "missing",
                }
            ]
            if pdf_path
            else []
        ),
        "notes": _as_list(data.get("notes")) if raw.source_format == "zotero" else _clean_text(data.get("notes")),
        "annotations": _as_list(data.get("annotations")) if raw.source_format == "zotero" else [],
    }

    return NormalizedRecord(
        id=record_id,
        fact=fact,
        management=management,
        warnings=warnings,
        field_sources=_field_sources(fact, data, raw),
        decisions=[],
        ai_suggestions=[],
    )


def normalize_doi(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value:
        return None
    if value.lower().startswith("https://doi.org/"):
        value = value[16:]
    elif value.lower().startswith("http://doi.org/"):
        value = value[15:]
    return value.lower()


CREATOR_FIELDS = [
    ("authors", "author"),
    ("editors", "editor"),
    ("series_editors", "seriesEditor"),
    ("translators", "translator"),
    ("contributors", "contributor"),
    ("book_authors", "bookAuthor"),
]


def _parse_creators(data: dict[str, Any]) -> list[dict[str, str]]:
    if isinstance(data.get("creators"), list):
        return [
            _parse_zotero_creator(value)
            for value in data["creators"]
            if isinstance(value, dict)
        ]
    creators: list[dict[str, str]] = []
    for field, creator_type in CREATOR_FIELDS:
        for value in _as_list(data.get(field)):
            if str(value).strip():
                creators.append(_parse_creator(value, creator_type))
    return creators


def _parse_zotero_creator(value: dict[str, Any]) -> dict[str, str]:
    return {
        "creator_type": str(value.get("creatorType") or "author"),
        "family": str(value.get("lastName") or value.get("name") or "").strip(),
        "given": str(value.get("firstName") or "").strip(),
    }


def _parse_author(value: Any) -> dict[str, str]:
    return _parse_creator(value, "author")


def _parse_creator(value: Any, creator_type: str) -> dict[str, str]:
    text = str(value).strip()
    if "," in text:
        family, given = [part.strip() for part in text.split(",", 1)]
        return {"creator_type": creator_type, "family": family, "given": given}
    parts = text.split()
    if len(parts) == 1:
        return {"creator_type": creator_type, "family": parts[0], "given": ""}
    return {"creator_type": creator_type, "family": parts[-1], "given": " ".join(parts[:-1])}


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _clean_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _extract_year(value: str | None) -> int | None:
    if not value:
        return None
    match = re.search(r"(19|20)\d{2}", value)
    return int(match.group(0)) if match else None


def _make_id(doi: str | None, title: str) -> str:
    base = doi or title.lower()
    digest = hashlib.sha1(base.encode("utf-8")).hexdigest()[:10]
    return f"paper-{digest}"


def _has_warning(warnings: list[WarningItem], code: str) -> bool:
    return any(warning.code == code for warning in warnings)


def _field_sources(fact: dict[str, Any], raw: dict[str, Any], raw_record: RawRecord) -> dict[str, str]:
    csv_reverse_mapping = {}
    if raw_record.source_format == "csv":
        csv_reverse_mapping = {
            internal_field: csv_column
            for csv_column, internal_field in raw_record.source_meta.get("column_mapping", {}).items()
        }

    sources: dict[str, str] = {}
    for key, value in fact.items():
        if raw_record.source_format == "zotero":
            source_key = _zotero_source_key(key)
            if value is None:
                sources[key] = "missing"
            elif key == "doi":
                sources[key] = f"zotero:{source_key}:verified_format"
            elif key == "year" and "year" not in raw:
                sources[key] = "derived_from_zotero:date"
            else:
                sources[key] = f"zotero:{source_key}"
            continue
        if key == "creators":
            sources[key] = _creator_source_label(raw, csv_reverse_mapping) if value else "missing"
            continue
        source_key = _source_key_for_fact(key)
        if value is None:
            sources[key] = "missing"
        elif key == "doi":
            sources[key] = _source_label(source_key, csv_reverse_mapping, "verified_format")
        elif key == "year" and "year" not in raw:
            sources[key] = "derived_from_date"
        else:
            sources[key] = _source_label(source_key, csv_reverse_mapping)
    return sources


def _zotero_source_key(key: str) -> str:
    aliases = {
        "item_type": "itemType",
        "zotero_key": "key",
        "citation_key": "citationKey",
        "creators": "creators",
        "publication_title": "publicationTitle",
        "isbn": "ISBN",
        "issn": "ISSN",
        "doi": "DOI",
        "abstract_note": "abstractNote",
        "date_added": "dateAdded",
        "date_modified": "dateModified",
        "access_date": "accessDate",
        "journal_abbreviation": "journalAbbreviation",
        "short_title": "shortTitle",
        "series_number": "seriesNumber",
        "series_text": "seriesText",
        "series_title": "seriesTitle",
        "license": "rights",
        "archive_location": "archiveLocation",
        "library_catalog": "libraryCatalog",
        "call_number": "callNumber",
    }
    return aliases.get(key, key)


def _creator_source_label(raw: dict[str, Any], csv_reverse_mapping: dict[str, str]) -> str:
    present_fields = [field for field, _creator_type in CREATOR_FIELDS if raw.get(field)]
    if not present_fields:
        return "missing"
    if csv_reverse_mapping:
        labels = [f"csv:{csv_reverse_mapping[field]}" for field in present_fields if field in csv_reverse_mapping]
        return "+".join(labels) if labels else "user"
    return "+".join(f"user:{field}" for field in present_fields)


def _source_key_for_fact(key: str) -> str:
    aliases = {
        "creators": "authors",
    }
    return aliases.get(key, key)


def _source_label(key: str, csv_reverse_mapping: dict[str, str], suffix: str | None = None) -> str:
    if key in csv_reverse_mapping:
        label = f"csv:{csv_reverse_mapping[key]}"
        return f"{label}:{suffix}" if suffix else label
    if suffix:
        return f"user_{suffix}"
    return "user"
