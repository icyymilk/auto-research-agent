from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from .model import RawRecord

try:
    import yaml
except ImportError:  # pragma: no cover - documented classroom fallback
    yaml = None


def load_records(path: str | Path) -> list[RawRecord]:
    source = Path(path)
    if source.is_dir():
        records: list[RawRecord] = []
        for child in sorted(source.glob("*.yaml")):
            records.extend(load_records(child))
        for child in sorted(source.glob("*.yml")):
            records.extend(load_records(child))
        for child in sorted(source.glob("*.csv")):
            records.extend(load_records(child))
        return records

    if not source.exists():
        raise FileNotFoundError(f"Input file does not exist: {source}")

    if source.suffix.lower() == ".csv":
        return _load_csv(source)

    return [RawRecord(data=_parse_yaml(source.read_text(encoding="utf-8")), source_path=str(source))]


CSV_COLUMN_MAP = {
    "Key": "zotero_key",
    "Item Type": "item_type",
    "Publication Year": "year",
    "Author": "authors",
    "Editor": "editors",
    "Series Editor": "series_editors",
    "Translator": "translators",
    "Contributor": "contributors",
    "Book Author": "book_authors",
    "Title": "title",
    "Publication Title": "publication_title",
    "ISBN": "isbn",
    "ISSN": "issn",
    "DOI": "doi",
    "Url": "url",
    "Abstract Note": "abstract_note",
    "Date": "date",
    "Date Added": "date_added",
    "Date Modified": "date_modified",
    "Access Date": "access_date",
    "Pages": "pages",
    "Issue": "issue",
    "Volume": "volume",
    "Journal Abbreviation": "journal_abbreviation",
    "Short Title": "short_title",
    "Series": "series",
    "Series Number": "series_number",
    "Series Text": "series_text",
    "Series Title": "series_title",
    "Publisher": "publisher",
    "Place": "place",
    "Language": "language",
    "Rights": "license",
    "Archive": "archive",
    "Archive Location": "archive_location",
    "Library Catalog": "library_catalog",
    "Call Number": "call_number",
    "Extra": "extra",
    "Notes": "notes",
    "File Attachments": "pdf_path",
    "Manual Tags": "topics",
    "Automatic Tags": "automatic_tags",
}

CSV_CORE_COLUMNS = ["Item Type", "Author", "Title", "DOI", "Date", "Publication Title", "File Attachments"]
CREATOR_TARGETS = {"authors", "editors", "series_editors", "translators", "contributors", "book_authors"}


def _load_csv(source: Path) -> list[RawRecord]:
    with source.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        column_mapping = {column: CSV_COLUMN_MAP[column] for column in fieldnames if column in CSV_COLUMN_MAP}
        unmapped_columns = [column for column in fieldnames if column not in CSV_COLUMN_MAP]
        missing_core_columns = [column for column in CSV_CORE_COLUMNS if column not in fieldnames]

        records: list[RawRecord] = []
        for index, row in enumerate(reader, start=1):
            data = _map_csv_row(row)
            row_format_warnings = _row_format_warnings(row)
            records.append(
                RawRecord(
                    data=data,
                    source_path=str(source),
                    source_format="csv",
                    source_meta={
                        "row_number": index,
                        "columns": fieldnames,
                        "column_mapping": column_mapping,
                        "unmapped_columns": unmapped_columns,
                        "missing_core_columns": missing_core_columns,
                        "row_format_warnings": row_format_warnings,
                        "zotero_key": row.get("Key", ""),
                    },
                )
            )
        return records


def _map_csv_row(row: dict[str, str]) -> dict[str, Any]:
    data: dict[str, Any] = {}
    for column, target in CSV_COLUMN_MAP.items():
        value = _empty_to_none(row.get(column))
        if value is None:
            continue
        if target in CREATOR_TARGETS:
            data[target] = _split_semicolon_list(value)
        elif target == "topics":
            data[target] = _split_semicolon_list(value)
        elif target == "pdf_path":
            data[target] = _first_attachment(value)
        else:
            data[target] = value
    return data


def _row_format_warnings(row: dict[str | None, Any]) -> list[dict[str, Any]]:
    extra_values = row.get(None)
    if not extra_values:
        return []
    return [
        {
            "code": "csv_extra_columns",
            "message": "CSV row has more values than header columns.",
            "severity": "warning",
            "field": "csv_row",
            "extra_values": [value for value in extra_values if value not in (None, "")],
        }
    ]


def _split_semicolon_list(value: str) -> list[str]:
    return [part.strip() for part in value.split(";") if part.strip()]


def _first_attachment(value: str) -> str | None:
    parts = _split_semicolon_list(value)
    return parts[0] if parts else None


def _empty_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def _parse_yaml(text: str) -> dict[str, Any]:
    if yaml is not None:
        loaded = yaml.safe_load(text)
        if loaded is None:
            return {}
        if not isinstance(loaded, dict):
            raise ValueError("Input YAML must contain a mapping at the top level")
        return loaded
    return _parse_simple_yaml(text)


def _parse_simple_yaml(text: str) -> dict[str, Any]:
    data: dict[str, Any] = {}
    current_key: str | None = None

    for raw_line in text.splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue

        if raw_line.startswith("  - "):
            if current_key is None:
                raise ValueError("List item found before a list key")
            data.setdefault(current_key, []).append(_parse_scalar(raw_line[4:].strip()))
            continue

        if ":" not in raw_line:
            raise ValueError(f"Unsupported YAML line: {raw_line}")

        key, value = raw_line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            raise ValueError(f"Unsupported YAML line: {raw_line}")

        if value == "":
            data[key] = []
            current_key = key
        else:
            data[key] = _parse_scalar(value)
            current_key = None

    return data


def _parse_scalar(value: str) -> Any:
    if value in {"null", "Null", "NULL", "~"}:
        return None
    if value in {"true", "True", "TRUE"}:
        return True
    if value in {"false", "False", "FALSE"}:
        return False
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value
