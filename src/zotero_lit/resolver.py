from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from .model import NormalizedRecord, WarningItem


DEFAULT_USER_AGENT = "zotero-lit/0.1 (mailto:local@example.invalid)"


@dataclass
class ResolverResult:
    logs: list[dict[str, Any]] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)


class UrllibHttpClient:
    def open(self, request: Request, timeout: float):
        return urlopen(request, timeout=timeout)


class ExternalResolver:
    def __init__(
        self,
        http_client: Any | None = None,
        timeout: float = 10.0,
        user_agent: str = DEFAULT_USER_AGENT,
    ) -> None:
        self.http_client = http_client or UrllibHttpClient()
        self.timeout = timeout
        self.user_agent = user_agent

    def resolve_crossref_by_doi(self, record: NormalizedRecord) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        doi = record.fact.get("doi")
        if not doi:
            return None, None

        url = f"https://api.crossref.org/works/{quote(str(doi), safe='')}"
        request = Request(url, headers={"Accept": "application/json", "User-Agent": self.user_agent})
        log: dict[str, Any] = {
            "record_id": record.id,
            "provider": "crossref",
            "request": {
                "method": "GET",
                "url": url,
                "headers": _safe_headers(dict(request.header_items())),
                "timeout_seconds": self.timeout,
            },
        }

        try:
            with self.http_client.open(request, timeout=self.timeout) as response:
                body = response.read()
                status_code = getattr(response, "status", getattr(response, "code", None))
                headers = dict(getattr(response, "headers", {}) or {})
                log["response"] = {
                    "status_code": status_code,
                    "headers": _safe_headers(headers),
                    "body_preview": _body_preview(body),
                }
                payload = json.loads(body.decode("utf-8"))
        except HTTPError as exc:
            body = exc.read()
            log["response"] = {
                "status_code": exc.code,
                "headers": _safe_headers(dict(exc.headers or {})),
                "body_preview": _body_preview(body),
            }
            log["error"] = {"type": type(exc).__name__, "message": str(exc)}
            record.warnings.append(
                WarningItem(
                    "external_resolver_error",
                    f"Crossref lookup failed for DOI '{doi}': {exc}",
                    "warning",
                    "doi",
                )
            )
            return None, log
        except Exception as exc:  # pragma: no cover - network errors vary by platform
            log["error"] = {"type": type(exc).__name__, "message": str(exc)}
            record.warnings.append(
                WarningItem(
                    "external_resolver_error",
                    f"Crossref lookup failed for DOI '{doi}': {exc}",
                    "warning",
                    "doi",
                )
            )
            return None, log

        candidate = _candidate_from_crossref(record, payload)
        if candidate:
            record.external_candidates.append(candidate)
        return candidate, log


def resolve_external_candidates(
    records: list[NormalizedRecord],
    *,
    enabled: bool = True,
    resolver: ExternalResolver | None = None,
) -> ResolverResult:
    if not enabled:
        return ResolverResult(summary={"enabled": False, "requests": 0, "candidates": 0, "errors": 0})

    resolver = resolver or ExternalResolver()
    logs: list[dict[str, Any]] = []
    candidates = 0
    errors = 0
    for record in records:
        candidate, log = resolver.resolve_crossref_by_doi(record)
        if log:
            logs.append(log)
            if "error" in log:
                errors += 1
        if candidate:
            candidates += 1

    return ResolverResult(
        logs=logs,
        summary={"enabled": True, "requests": len(logs), "candidates": candidates, "errors": errors},
    )


def _candidate_from_crossref(record: NormalizedRecord, payload: dict[str, Any]) -> dict[str, Any] | None:
    message = payload.get("message") if isinstance(payload, dict) else None
    if not isinstance(message, dict):
        return None

    fields = {
        "title": _first(message.get("title")),
        "creators": _authors_from_crossref(message.get("author")),
        "publication_title": _first(message.get("container-title")),
        "year": _year_from_crossref(message),
        "issn": ", ".join(message.get("ISSN", []) or []) or None,
        "doi": str(message.get("DOI")).lower() if message.get("DOI") else None,
    }
    fields = {key: value for key, value in fields.items() if value not in (None, "", [])}
    conflicts = _field_conflicts(record, fields)
    return {
        "source": "crossref",
        "matched_by": "doi",
        "confidence": "high",
        "fields": fields,
        "conflicts": conflicts,
        "policy": "candidate_only_fact_not_overwritten",
    }


def _field_conflicts(record: NormalizedRecord, candidate_fields: dict[str, Any]) -> list[dict[str, Any]]:
    conflicts = []
    comparable_fields = ["title", "publication_title", "year", "issn", "doi"]
    for field in comparable_fields:
        existing = record.fact.get(field)
        candidate = candidate_fields.get(field)
        if existing in (None, "") or candidate in (None, ""):
            continue
        if str(existing).strip().lower() != str(candidate).strip().lower():
            conflicts.append({"field": field, "fact": existing, "candidate": candidate})
    return conflicts


def _first(value: Any) -> Any:
    if isinstance(value, list) and value:
        return value[0]
    return value


def _authors_from_crossref(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []
    creators = []
    for item in value:
        if not isinstance(item, dict):
            continue
        creators.append(
            {
                "creator_type": "author",
                "family": str(item.get("family", "")).strip(),
                "given": str(item.get("given", "")).strip(),
            }
        )
    return creators


def _year_from_crossref(message: dict[str, Any]) -> int | None:
    for key in ["published-print", "published-online", "published", "issued"]:
        value = message.get(key)
        if not isinstance(value, dict):
            continue
        date_parts = value.get("date-parts")
        if isinstance(date_parts, list) and date_parts and isinstance(date_parts[0], list) and date_parts[0]:
            try:
                return int(date_parts[0][0])
            except (TypeError, ValueError):
                return None
    return None


def _safe_headers(headers: dict[str, Any]) -> dict[str, str]:
    redacted = {}
    for key, value in headers.items():
        if key.lower() in {"authorization", "cookie", "x-api-key", "zotero-api-key"}:
            redacted[key] = "[redacted]"
        else:
            redacted[key] = str(value)
    return redacted


def _body_preview(body: bytes, limit: int = 800) -> str:
    text = body.decode("utf-8", errors="replace")
    return text[:limit]
