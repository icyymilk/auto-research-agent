from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import re
from collections import defaultdict
from typing import Any

import yaml

from .model import Decision, NormalizedRecord, WarningItem
from .normalizer import normalize_doi

DOI_URL_RE = re.compile(r"^https?://(?:dx\.)?doi\.org/(?P<doi>10\.\d{4,9}/[-._;()/:a-z0-9]+)$", re.IGNORECASE)
ISSN_RE = re.compile(r"^\d{4}-\d{3}[\dXx]$")
ARXIV_URL_RE = re.compile(r"https?://arxiv\.org/(?:abs|pdf)/(?P<id>[0-9A-Za-z][\w.\-/]*)", re.IGNORECASE)
ARXIV_DOI_RE = re.compile(r"^10\.48550/arXiv\.(?P<id>[0-9A-Za-z][\w.\-/]*)$", re.IGNORECASE)

# 增强策略默认配置(安全旋钮):每条规则 enabled 开关 + 少量标量参数。
# 不暴露正则(正则带命名组,面板改动容易改坏);正则仍是代码常量。
DEFAULT_ENHANCE_CONFIG: dict[str, Any] = {
    "rules": {
        "derive_doi_from_url": {"enabled": True},
        "suggest_url_from_doi": {"enabled": True},
        "check_doi_url_consistency": {"enabled": True},
        "normalize_issn_field": {"enabled": True},
        "check_issn": {"enabled": True},
        "check_date_year_consistency": {"enabled": True},
        "record_string_preservation": {"enabled": True, "fields": ["volume", "issue", "pages"]},
        "extract_arxiv_from_url": {"enabled": True},
        "check_duplicate_dois": {"enabled": True, "min_group": 2},
    }
}

def _merge_enhance_config(
    base: dict[str, Any],
    patch: dict[str, Any] | None,
) -> dict[str, Any]:
    """把 patch 的 rules 逐条覆盖到 base 上(patch 语义),未知规则名忽略。"""
    config = deepcopy(base)
    if not isinstance(patch, dict):
        return config
    for name, rule_patch in patch.items():
        if name not in config["rules"] or not isinstance(rule_patch, dict):
            continue
        merged = dict(config["rules"][name])
        if isinstance(rule_patch.get("enabled"), bool):
            merged["enabled"] = rule_patch["enabled"]
        if name == "check_duplicate_dois" and isinstance(rule_patch.get("min_group"), int):
            merged["min_group"] = max(2, rule_patch["min_group"])
        if name == "record_string_preservation" and isinstance(rule_patch.get("fields"), list):
            merged["fields"] = [str(field) for field in rule_patch["fields"] if isinstance(field, str)]
        config["rules"][name] = merged
    return config


def load_enhance_config(path: str | Path = "config/enhance.yaml") -> dict[str, Any]:
    """读取 config/enhance.yaml,逐条规则覆盖默认值(patch 语义)。

    文件缺失 → 返回默认(全部开启);文件中未提及的规则回落默认。未知规则名忽略。
    """
    source = Path(path)
    if not source.exists():
        return deepcopy(DEFAULT_ENHANCE_CONFIG)
    data = yaml.safe_load(source.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("rules"), dict):
        return deepcopy(DEFAULT_ENHANCE_CONFIG)
    return _merge_enhance_config(DEFAULT_ENHANCE_CONFIG, data["rules"])


def enhance_records(
    records: list[NormalizedRecord],
    config: dict[str, Any] | None = None,
) -> list[NormalizedRecord]:
    cfg = (
        deepcopy(DEFAULT_ENHANCE_CONFIG)
        if config is None
        else _merge_enhance_config(DEFAULT_ENHANCE_CONFIG, config.get("rules"))
    )
    rules = cfg["rules"]
    for record in records:
        if rules["derive_doi_from_url"]["enabled"]:
            _derive_doi_from_url(record)
        if rules["suggest_url_from_doi"]["enabled"]:
            _suggest_url_from_doi(record)
        if rules["check_doi_url_consistency"]["enabled"]:
            _check_doi_url_consistency(record)
        if rules["normalize_issn_field"]["enabled"]:
            _normalize_issn_field(record)
        if rules["check_issn"]["enabled"]:
            _check_issn(record)
        if rules["check_date_year_consistency"]["enabled"]:
            _check_date_year_consistency(record)
        if rules["record_string_preservation"]["enabled"]:
            _record_string_preservation(
                record,
                fields=rules["record_string_preservation"].get("fields"),
            )
        if rules["extract_arxiv_from_url"]["enabled"]:
            _extract_arxiv_from_url(record)
    if rules["check_duplicate_dois"]["enabled"]:
        _check_duplicate_dois(
            records,
            min_group=rules["check_duplicate_dois"].get("min_group", 2),
        )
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


def _normalize_issn_value(value: str) -> str | None:
    cleaned = re.sub(r"[^0-9Xx]", "", value)
    if len(cleaned) != 8:
        return None
    return f"{cleaned[:4]}-{cleaned[4:7]}{cleaned[7].upper()}"


def _normalize_issn_field(record: NormalizedRecord) -> None:
    issn = record.fact.get("issn")
    if not isinstance(issn, str) or not issn.strip():
        return
    parts = [part.strip() for part in issn.split(",") if part.strip()]
    normalized: list[str] = []
    changed = False
    for part in parts:
        value = _normalize_issn_value(part)
        if value is None or value == part:
            normalized.append(part)
            continue
        normalized.append(value)
        changed = True
    if not changed:
        return
    normalized_issn = ", ".join(normalized)
    record.fact["issn"] = normalized_issn
    record.field_sources["issn"] = f"{record.field_sources.get('issn', 'user')}:normalized_issn"
    record.decisions.append(
        Decision(
            kind="fact_enhancement",
            value={"field": "issn", "value": normalized_issn},
            source="deterministic_enhancement",
            reason="Normalized ISSN separators and uppercased check digit.",
        )
    )


def _extract_arxiv_from_url(record: NormalizedRecord) -> None:
    arxiv_id: str | None = None
    url = record.fact.get("url")
    if isinstance(url, str):
        match = ARXIV_URL_RE.search(url)
        if match:
            arxiv_id = match.group("id").rstrip("/")
    if arxiv_id is None:
        doi = record.fact.get("doi")
        if isinstance(doi, str):
            match = ARXIV_DOI_RE.match(doi.strip())
            if match:
                arxiv_id = match.group("id").rstrip("/")
    if arxiv_id is None:
        return
    if any(
        decision.kind == "suggested_field"
        and isinstance(decision.value, dict)
        and decision.value.get("field") == "arxiv_id"
        for decision in record.decisions
    ):
        return
    record.decisions.append(
        Decision(
            kind="suggested_field",
            value={"field": "arxiv_id", "value": arxiv_id},
            source="deterministic_enhancement",
            reason="Extracted arXiv identifier from metadata URL.",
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


def _record_string_preservation(
    record: NormalizedRecord,
    *,
    fields: list[str] | None = None,
) -> None:
    for field in (fields or ["volume", "issue", "pages"]):
        if record.fact.get(field) is not None:
            record.field_sources[field] = f"{record.field_sources.get(field, 'user')}:string_preserved"


def _check_duplicate_dois(
    records: list[NormalizedRecord],
    *,
    min_group: int = 2,
) -> None:
    by_doi: dict[str, list[NormalizedRecord]] = defaultdict(list)
    for record in records:
        doi = record.fact.get("doi")
        if doi:
            by_doi[str(doi).lower()].append(record)

    for doi, grouped in by_doi.items():
        if len(grouped) < min_group:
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

