"""只读库查询：把 Zotero Local API 读入投影为 CanonicalPaper 列表。"""
from __future__ import annotations

from typing import Any

from ..model import NormalizedRecord
from ..normalizer import normalize_record
from ..zotero_local import fetch_local_records
from .canonical import record_to_canonical


def library_status(
    *,
    library_id: str | int = "0",
    library_type: str = "user",
    collection: str | None = None,
    limit: int | None = None,
    include_papers: bool = True,
) -> dict[str, Any]:
    result = fetch_local_records(
        library_id=library_id,
        library_type=library_type,
        collection=collection,
        limit=limit,
    )
    papers: list[dict[str, Any]] = []
    if include_papers:
        for raw in result.records:
            normalized = normalize_record(raw)
            papers.append(record_to_canonical(normalized).model_dump(mode="json", exclude_none=True))
    return {
        "library_type": library_type,
        "library_id": str(library_id),
        "collection": collection,
        "counts": dict(result.summary),
        "papers": papers,
    }


def load_normalized_records(
    *,
    library_id: str | int = "0",
    library_type: str = "user",
    collection: str | None = None,
    limit: int | None = None,
) -> list[NormalizedRecord]:
    """读入并规范化整个库，供 identity/promotion 查重复用。"""
    result = fetch_local_records(
        library_id=library_id,
        library_type=library_type,
        collection=collection,
        limit=limit,
    )
    return [normalize_record(raw) for raw in result.records]
