"""Canonical identity 与查重：候选文献 ↔ Zotero 库确定性身份匹配。

匹配顺序：zotero_key 精确 → 归一 DOI 精确 → 归一标题+首作者姓。
同一层多个命中视为 ambiguous（证据不足不自动合并）。
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from ..enhancer import ARXIV_URL_RE
from ..model import NormalizedRecord
from ..normalizer import normalize_doi
from ..obsidian.exporter import _first_author_family, _normalized_title_key
from .contracts import CandidatePaper, IdentityResolution


def _candidate_arxiv_id(candidate: CandidatePaper) -> str | None:
    if candidate.arxiv_id:
        return candidate.arxiv_id.strip()
    if candidate.arxiv_url:
        match = ARXIV_URL_RE.search(candidate.arxiv_url)
        if match:
            return match.group("id").rstrip("/")
    return None


def _candidate_first_family(candidate: CandidatePaper) -> str:
    creators = candidate.creators or []
    if not creators:
        return ""
    first = creators[0]
    if not isinstance(first, dict):
        return ""
    return str(first.get("family") or first.get("lastName") or "").strip().casefold()


def _canonical_id_for(candidate: CandidatePaper, *, arxiv_id: str | None, doi: str | None) -> str:
    if arxiv_id:
        return f"arxiv:{arxiv_id}"
    if doi:
        return f"doi:{doi}"
    if candidate.zotero_key:
        return f"zotero:{candidate.zotero_key}"
    return f"candidate:{candidate.candidate_id}"


def _source_ids(candidate: CandidatePaper, *, arxiv_id: str | None, doi: str | None) -> dict[str, list[str]]:
    merged: dict[str, list[str]] = {}
    if candidate.zotero_key:
        merged["zotero"] = [candidate.zotero_key]
    if doi:
        merged["doi"] = [doi]
    if arxiv_id:
        merged["arxiv"] = [arxiv_id]
    if candidate.openreview_id:
        merged["openreview"] = [candidate.openreview_id]
    return merged


def _merge_library_ids(
    merged: dict[str, list[str]],
    record: NormalizedRecord,
    *,
    arxiv_id: str | None,
) -> dict[str, list[str]]:
    result = {source: list(ids) for source, ids in merged.items()}
    key = str(record.fact.get("zotero_key") or "").strip()
    if key and "zotero" not in result:
        result["zotero"] = [key]
    if arxiv_id and "arxiv" not in result:
        result["arxiv"] = [arxiv_id]
    return result


def _build_index(records: list[NormalizedRecord]) -> dict[str, dict[str, Any]]:
    by_key: dict[str, NormalizedRecord] = {}
    by_doi: dict[str, list[NormalizedRecord]] = defaultdict(list)
    by_title: dict[str, list[NormalizedRecord]] = defaultdict(list)
    for record in records:
        key = str(record.fact.get("zotero_key") or "").strip()
        if key:
            by_key[key.casefold()] = record
        doi = normalize_doi(record.fact.get("doi"))
        if doi:
            by_doi[doi].append(record)
        title_key = _normalized_title_key(record.fact.get("title"))
        if title_key:
            by_title[title_key].append(record)
    return {"by_key": by_key, "by_doi": by_doi, "by_title": by_title}


def resolve_candidates(
    candidates: list[CandidatePaper],
    records: list[NormalizedRecord],
) -> list[IdentityResolution]:
    index = _build_index(records)
    return [resolve_one(candidate, index) for candidate in candidates]


def resolve_one(
    candidate: CandidatePaper,
    index: dict[str, dict[str, Any]],
) -> IdentityResolution:
    doi = normalize_doi(candidate.doi)
    arxiv_id = _candidate_arxiv_id(candidate)
    title_key = _normalized_title_key(candidate.title) or None
    family = _candidate_first_family(candidate)
    merged = _source_ids(candidate, arxiv_id=arxiv_id, doi=doi)
    evidence: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    matched_key: str | None = None
    status: str = "not_in_library"
    canonical_id = _canonical_id_for(candidate, arxiv_id=arxiv_id, doi=doi)

    candidate_key = str(candidate.zotero_key or "").strip().casefold()
    if candidate_key and candidate_key in index["by_key"]:
        record = index["by_key"][candidate_key]
        matched_key = str(record.fact.get("zotero_key") or "")
        status = "in_library"
        canonical_id = record.id
        merged = _merge_library_ids(merged, record, arxiv_id=arxiv_id)
        evidence.append(
            {
                "signal": "zotero_key",
                "matched_by": "exact",
                "library_key": matched_key,
                "detail": "candidate carries a Zotero key already in library",
            }
        )
        return IdentityResolution(
            canonical_id=canonical_id,
            library_status=status,
            matched_zotero_key=matched_key,
            merged_source_ids=merged,
            conflicts=conflicts,
            evidence=evidence,
        )

    if doi:
        doi_matches = index["by_doi"].get(doi, [])
        if len(doi_matches) == 1:
            record = doi_matches[0]
            matched_key = str(record.fact.get("zotero_key") or "")
            status = "in_library"
            canonical_id = record.id
            merged = _merge_library_ids(merged, record, arxiv_id=arxiv_id)
            evidence.append(
                {
                    "signal": "doi",
                    "matched_by": "exact",
                    "library_key": matched_key,
                    "detail": "normalized DOI matches exactly one library item",
                }
            )
        elif len(doi_matches) > 1:
            status = "ambiguous"
            conflicts.append(
                {
                    "type": "multiple_doi_matches",
                    "doi": doi,
                    "library_keys": [
                        str(record.fact.get("zotero_key") or record.id)
                        for record in doi_matches
                    ],
                }
            )
            evidence.append({"signal": "doi", "matched_by": "exact", "count": len(doi_matches)})

    if status == "not_in_library" and title_key:
        title_matches = index["by_title"].get(title_key, [])
        strong = [
            record
            for record in title_matches
            if (family and _first_author_family(record) == family)
            or (doi and normalize_doi(record.fact.get("doi")) == doi)
        ]
        doi_conflicts: list[Any] = []
        if doi:
            # 候选带 DOI 且与库内记录 DOI 不一致 → DOI 冲突。自动合并会把库内
            # 真实 DOI 覆盖成候选值，也可能 create 出重复条目；禁止自动合并，
            # 标记 ambiguous，让上层按 conflict 处理。
            doi_conflicts = [
                record
                for record in strong
                if normalize_doi(record.fact.get("doi")) not in (None, doi)
            ]
        if doi_conflicts:
            status = "ambiguous"
            conflicts.append(
                {
                    "type": "doi_conflict",
                    "candidate_doi": doi,
                    "title": candidate.title,
                    "library_keys": [
                        str(record.fact.get("zotero_key") or record.id)
                        for record in doi_conflicts
                    ],
                }
            )
            evidence.append(
                {
                    "signal": "title_first_author",
                    "matched_by": "none",
                    "count": len(doi_conflicts),
                    "detail": "title + first author match but DOI differs; not auto-merged",
                }
            )
        elif len(strong) == 1:
            record = strong[0]
            matched_key = str(record.fact.get("zotero_key") or "")
            status = "in_library"
            canonical_id = record.id
            merged = _merge_library_ids(merged, record, arxiv_id=arxiv_id)
            evidence.append(
                {
                    "signal": "title_first_author",
                    "matched_by": "title + first author family",
                    "library_key": matched_key,
                    "detail": "normalized title and first author family match exactly one library item",
                }
            )
        elif len(strong) > 1:
            status = "ambiguous"
            conflicts.append(
                {
                    "type": "multiple_title_matches",
                    "title": candidate.title,
                    "library_keys": [
                        str(record.fact.get("zotero_key") or record.id)
                        for record in strong
                    ],
                }
            )
            evidence.append({"signal": "title_first_author", "matched_by": "title + first author", "count": len(strong)})
        elif title_matches:
            status = "ambiguous"
            conflicts.append(
                {
                    "type": "same_title_different_author",
                    "title": candidate.title,
                    "detail": "library has same normalized title but no author match; not auto-merged",
                    "library_keys": [
                        str(record.fact.get("zotero_key") or record.id)
                        for record in title_matches
                    ],
                }
            )
            evidence.append({"signal": "title_first_author", "matched_by": "none", "count": len(title_matches)})

    return IdentityResolution(
        canonical_id=canonical_id,
        library_status=status,
        matched_zotero_key=matched_key,
        merged_source_ids=merged,
        conflicts=conflicts,
        evidence=evidence,
    )
