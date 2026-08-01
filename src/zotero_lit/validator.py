from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .model import RawRecord, WarningItem

DOI_RE = re.compile(r"^10\.\d{4,9}/[-._;()/:a-z0-9]+$", re.IGNORECASE)


def validate_record(raw: RawRecord) -> list[WarningItem]:
    data = raw.data
    warnings: list[WarningItem] = []

    for row_warning in raw.source_meta.get("row_format_warnings", []):
        warnings.append(
            WarningItem(
                row_warning.get("code", "csv_row_format_warning"),
                row_warning.get("message", "CSV row format warning."),
                row_warning.get("severity", "warning"),
                row_warning.get("field"),
            )
        )

    if not _non_empty_string(data.get("title")):
        warnings.append(WarningItem("missing_title", "Title is required.", "error", "title"))

    authors = data.get("authors")
    if not isinstance(authors, list) or not authors:
        warnings.append(
            WarningItem(
                "missing_authors",
                "Authors are missing and will not be invented.",
                "warning",
                "authors",
            )
        )

    doi = data.get("doi")
    if doi in (None, ""):
        warnings.append(WarningItem("missing_doi", "DOI is missing and will not be invented.", "warning", "doi"))
    elif not isinstance(doi, str) or not DOI_RE.match(doi.strip()):
        warnings.append(WarningItem("invalid_doi", f"Invalid DOI format: {doi}", "error", "doi"))

    topics = data.get("topics")
    if not isinstance(topics, list) or not topics:
        warnings.append(WarningItem("missing_topics", "No topics were provided.", "warning", "topics"))

    if not data.get("abstract_note") and not data.get("abstract"):
        warnings.append(WarningItem("missing_abstract", "Abstract is missing.", "warning", "abstract_note"))

    pdf_path = data.get("pdf_path")
    if not pdf_path:
        warnings.append(WarningItem("missing_pdf", "PDF path is missing.", "warning", "pdf_path"))
    else:
        resolved = _resolve_relative(raw.source_path, str(pdf_path))
        if not resolved.exists():
            warnings.append(WarningItem("missing_pdf", f"PDF does not exist: {pdf_path}", "warning", "pdf_path"))

    return warnings


def has_errors(warnings: list[WarningItem]) -> bool:
    return any(warning.severity == "error" for warning in warnings)


def _non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _resolve_relative(source_path: str, value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return Path(source_path).parent / path
