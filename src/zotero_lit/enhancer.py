from __future__ import annotations

import re
from collections import defaultdict

from .model import Decision, NormalizedRecord, WarningItem
from .normalizer import normalize_doi

DOI_URL_RE = re.compile(r"^https?://(?:dx\.)?doi\.org/(?P<doi>10\.\d{4,9}/[-._;()/:a-z0-9]+)$", re.IGNORECASE)
ISSN_RE = re.compile(r"^\d{4}-\d{3}[\dXx]$")


def enhance_records(records: list[NormalizedRecord]) -> list[NormalizedRecord]:
    for record in records:
        _derive_doi_from_url(record)
        _suggest_url_from_doi(record)
        _check_doi_url_consistency(record)
        _check_issn(record)
        _check_date_year_consistency(record)
        _record_string_preservation(record)
    _check_duplicate_dois(records)
    return records


def _derive_doi_from_url(record: NormalizedRecord) -> None:
    if record.fact.get("doi"):
        return
    url = record.fact.get("url")
    if not isinstance(url, str):
        return
    match = DOI_URL_RE.match(url.strip())
    if not match:
        return

    derived = normalize_doi(match.group("doi"))
    record.fact["doi"] = derived
    record.field_sources["doi"] = "derived_from_url"
    record.warnings = [warning for warning in record.warnings if warning.code != "missing_doi"]
    record.decisions.append(
        Decision(
            kind="fact_enhancement",
            value={"field": "doi", "value": derived},
            source="deterministic_enhancement",
            reason="Derived DOI from DOI URL without network access.",
        )
    )


def _suggest_url_from_doi(record: NormalizedRecord) -> None:
    doi = record.fact.get("doi")
    if not doi or record.fact.get("url"):
        return
    record.decisions.append(
        Decision(
            kind="suggested_field",
            value={"field": "url", "value": f"https://doi.org/{doi}"},
            source="deterministic_enhancement",
            reason="Suggested DOI URL from existing DOI; fact.url was not overwritten.",
        )
    )


def _check_doi_url_consistency(record: NormalizedRecord) -> None:
    doi = record.fact.get("doi")
    url = record.fact.get("url")
    if not doi or not isinstance(url, str):
        return
    match = DOI_URL_RE.match(url.strip())
    if not match:
        return
    url_doi = normalize_doi(match.group("doi"))
    if url_doi != doi:
        record.warnings.append(
            WarningItem(
                "doi_url_mismatch",
                f"DOI field '{doi}' does not match DOI URL '{url_doi}'.",
                "warning",
                "url",
            )
        )


def _check_issn(record: NormalizedRecord) -> None:
    issn = record.fact.get("issn")
    if not isinstance(issn, str) or not issn.strip():
        return
    values = [part.strip() for part in issn.split(",") if part.strip()]
    invalid = [value for value in values if not ISSN_RE.match(value)]
    if invalid:
        record.warnings.append(
            WarningItem(
                "invalid_issn",
                f"Invalid ISSN value(s): {', '.join(invalid)}.",
                "warning",
                "issn",
            )
        )


def _check_date_year_consistency(record: NormalizedRecord) -> None:
    date = record.fact.get("date")
    year = record.fact.get("year")
    if not isinstance(date, str) or year is None:
        return
    match = re.search(r"(19|20)\d{2}", date)
    if match and int(match.group(0)) != year:
        record.warnings.append(
            WarningItem(
                "date_year_mismatch",
                f"Date '{date}' does not match publication year '{year}'.",
                "warning",
                "year",
            )
        )


def _record_string_preservation(record: NormalizedRecord) -> None:
    for field in ["volume", "issue", "pages"]:
        if record.fact.get(field) is not None:
            record.field_sources[field] = f"{record.field_sources.get(field, 'user')}:string_preserved"


def _check_duplicate_dois(records: list[NormalizedRecord]) -> None:
    by_doi: dict[str, list[NormalizedRecord]] = defaultdict(list)
    for record in records:
        doi = record.fact.get("doi")
        if doi:
            by_doi[str(doi).lower()].append(record)

    for doi, grouped in by_doi.items():
        if len(grouped) < 2:
            continue
        ids = [record.id for record in grouped]
        for record in grouped:
            record.warnings.append(
                WarningItem(
                    "duplicate_doi",
                    f"Duplicate DOI '{doi}' appears in records: {', '.join(ids)}.",
                    "warning",
                    "doi",
                )
            )

