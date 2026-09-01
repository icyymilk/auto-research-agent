"""promotion 纵向切片：候选 → 联合 Diff → 审批绑定 → apply → verify → receipt。

设计约束：
- 幂等靠"重新解析当前状态"：apply 前重算 preview，同一 idempotency_key 重复
  apply 时二次 identity 查重命中"已在库" → 变 skip，不会重复创建。
- 审批绑定：approved_artifact_hash 必须等于当前 Diff 的 artifact_hash，否则
  STALE_APPROVAL。artifact_hash 对 operation_id 不敏感（稳定、可复现）。
- VaultDiff 在 preview 中规划；真实 Vault 写入仍走既有 obsidian_sync 流程
  （conflict 零写入 / human 区保护），promotion apply 只处理 Zotero 写入。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from ..model import NormalizedRecord
from ..normalizer import normalize_doi
from ..obsidian.exporter import PAPERS_DIR, _safe_paper_filename
from ..zotero_local import LocalZoteroError
from ..zotero_sync import _write_failures
from .contracts import (
    AgentWarning,
    CandidatePaper,
    PromotionInput,
    PromotionItem,
    PromotionPlan,
    VaultDiff,
    ZoteroDiff,
)
from .envelope import artifact_hash, input_hash, new_operation_id
from .errors import ErrorCode, raise_typed
from .identity import resolve_candidates
from .library import load_normalized_records
from .receipts import build_receipt

_CREATOR_TYPES = ("author", "editor", "translator", "seriesEditor", "bookAuthor", "contributor")


def _web_library_type(value: str | None) -> str:
    """把 user/user-library 与 group/group-library 等别名归一到 Zotero Web API 库路径段。"""
    normalized = (value or "").strip().lower()
    if normalized in ("group", "groups", "group-library"):
        return "groups"
    if normalized in ("user", "users", "user-library"):
        return "users"
    return normalized


def _check_client_target(plan: PromotionPlan, client: Any) -> None:
    """防御性检查：传入的写客户端必须与 plan.target 指向同一库，禁止审批 A 库写 B 库。"""
    client_id = getattr(client, "library_id", None)
    client_type = getattr(client, "library_type", None)
    if client_id is None or client_type is None:
        return
    if str(client_id) != str(plan.target.library_id) or _web_library_type(str(client_type)) != _web_library_type(
        plan.target.library_type
    ):
        raise_typed(
            ErrorCode.INPUT_VALIDATION_ERROR,
            "promotion.apply write target must match plan target",
            context={
                "client_target": f"zotero:{client_type}/{client_id}",
                "plan_target": f"zotero:{plan.target.library_type}/{plan.target.library_id}",
            },
        )


def load_candidates(path: str | Path) -> list[CandidatePaper]:
    source = Path(path)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, f"cannot read candidates: {source}", context={"detail": str(error)})
    if isinstance(data, dict):
        data = data.get("candidates", data)
    if not isinstance(data, list):
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "candidates input must be a list or {candidates: [...]}")
    try:
        return [CandidatePaper(**item) for item in data]
    except ValidationError as error:
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "invalid candidate entry", context={"detail": error.errors()[:3]})


def _load_library(
    *,
    library_id: str | int,
    library_type: str,
    collection: str | None,
) -> list[NormalizedRecord]:
    try:
        return load_normalized_records(
            library_id=library_id,
            library_type=library_type,
            collection=collection,
        )
    except LocalZoteroError as error:
        raise_typed(ErrorCode.ZOTERO_UNAVAILABLE, "cannot read Zotero library for resolution", context={"detail": str(error)})


def _candidate_first_creators(candidate: CandidatePaper) -> list[dict[str, str]]:
    creators: list[dict[str, str]] = []
    for creator in candidate.creators or []:
        if not isinstance(creator, dict):
            continue
        creator_type = str(creator.get("creator_type") or creator.get("creatorType") or "author")
        if creator_type not in _CREATOR_TYPES:
            creator_type = "author"
        creators.append(
            {
                "creatorType": creator_type,
                "firstName": str(creator.get("given") or creator.get("firstName") or ""),
                "lastName": str(creator.get("family") or creator.get("lastName") or ""),
            }
        )
    return creators


def candidate_to_zotero_item(candidate: CandidatePaper) -> dict[str, Any]:
    item: dict[str, Any] = {
        "itemType": "journalArticle",
        "title": candidate.title or "",
        "creators": _candidate_first_creators(candidate),
    }
    if candidate.doi:
        item["DOI"] = candidate.doi
    if candidate.venue:
        item["publicationTitle"] = candidate.venue
    return item


def _candidate_delta(candidate: CandidatePaper, record: NormalizedRecord) -> list[str]:
    fields: list[str] = []
    candidate_doi = normalize_doi(candidate.doi)
    record_doi = normalize_doi(record.fact.get("doi"))
    if candidate_doi and not record_doi:
        fields.append("DOI")
    if candidate.venue and not str(record.fact.get("publication_title") or "").strip():
        fields.append("publicationTitle")
    return fields


_ZOTERO_FIELD_TO_FACT = {"DOI": "doi", "publicationTitle": "publication_title"}


def _field_expected(candidate: CandidatePaper, zotero_field: str) -> Any:
    if zotero_field == "DOI":
        return normalize_doi(candidate.doi)
    if zotero_field == "publicationTitle":
        return str(candidate.venue or "")
    return None


def _field_actual(record: NormalizedRecord, zotero_field: str) -> Any:
    if zotero_field == "DOI":
        return normalize_doi(record.fact.get("doi"))
    if zotero_field == "publicationTitle":
        return str(record.fact.get("publication_title") or "")
    return None


def _note_path(candidate: CandidatePaper) -> str:
    stem = _safe_paper_filename(candidate.title or candidate.candidate_id)
    return f"{PAPERS_DIR}/{stem}.md"


def _plan_item(
    candidate: CandidatePaper,
    resolution: Any,
    library_records: list[NormalizedRecord],
) -> PromotionItem:
    note_path = _note_path(candidate)
    if resolution.library_status == "ambiguous":
        conflict_evidence = {
            "signal": "identity_conflict_options",
            "conflicts": resolution.conflicts,
        }
        return PromotionItem(
            candidate_id=candidate.candidate_id,
            canonical_id=resolution.canonical_id,
            action="conflict",
            library_status="ambiguous",
            zotero_diff=ZoteroDiff(action="conflict", reason="identity ambiguous; AI decision required"),
            vault_diff=VaultDiff(action="conflict", path=note_path, reason="identity ambiguous"),
            evidence=[*resolution.evidence, conflict_evidence],
        )

    if resolution.library_status == "in_library":
        record = next(
            (r for r in library_records if str(r.fact.get("zotero_key") or "") == resolution.matched_zotero_key),
            None,
        )
        if record is not None:
            candidate_doi = normalize_doi(candidate.doi)
            record_doi = normalize_doi(record.fact.get("doi"))
            if candidate_doi and record_doi and candidate_doi != record_doi:
                # 防御性门禁：候选与库内记录 DOI 不一致（如 zotero_key 命中但 DOI
                # 不同），拒绝把库内真实 DOI 覆盖成候选值，标 conflict。
                return PromotionItem(
                    candidate_id=candidate.candidate_id,
                    canonical_id=resolution.canonical_id,
                    action="conflict",
                    library_status="in_library",
                    matched_zotero_key=resolution.matched_zotero_key,
                    zotero_diff=ZoteroDiff(
                        action="conflict",
                        zotero_key=resolution.matched_zotero_key,
                        reason=f"DOI differs from library item ({record_doi} vs {candidate_doi}); refusing to overwrite",
                    ),
                    vault_diff=VaultDiff(action="conflict", reason="DOI conflict"),
                    evidence=resolution.evidence,
                )
        fields = _candidate_delta(candidate, record) if record is not None else []
        action = "update" if fields else "skip"
        return PromotionItem(
            candidate_id=candidate.candidate_id,
            canonical_id=resolution.canonical_id,
            action=action,
            library_status="in_library",
            matched_zotero_key=resolution.matched_zotero_key,
            zotero_diff=ZoteroDiff(
                action=action,
                zotero_key=resolution.matched_zotero_key,
                payload_fields=fields,
                reason=("fields differ from library item" if fields else "already present, no changes"),
            ),
            vault_diff=VaultDiff(action="skip" if action == "skip" else "update", path=note_path, reason="in vault after existing sync"),
            evidence=resolution.evidence,
        )

    return PromotionItem(
        candidate_id=candidate.candidate_id,
        canonical_id=resolution.canonical_id,
        action="create",
        library_status="not_in_library",
        zotero_diff=ZoteroDiff(action="create", payload_fields=[f for f in ("DOI", "publicationTitle") if candidate.doi or candidate.venue], reason="not in Zotero library"),
        vault_diff=VaultDiff(action="create", path=note_path, reason="paper note to create on next vault sync"),
        evidence=resolution.evidence,
    )


def _diff_content(plan: PromotionPlan) -> dict[str, Any]:
    """artifact_hash 的稳定输入：排除 operation_id / artifact_hash，保证同输入同 hash。"""
    return {
        "schema_version": plan.schema_version,
        "operation": plan.operation,
        "target": plan.target.model_dump(mode="json", exclude_none=True),
        "items": [item.model_dump(mode="json", exclude_none=True) for item in plan.items],
        "stats": plan.stats,
    }


def promotion_preview(
    candidates: list[CandidatePaper],
    *,
    library_id: str | int = "0",
    library_type: str = "user",
    collection: str | None = None,
    vault: str | None = None,
    records: list[NormalizedRecord] | None = None,
) -> PromotionPlan:
    target = PromotionInput(
        candidates=candidates,
        library_type=library_type,
        library_id=str(library_id),
        vault=vault,
    )
    library_records = records if records is not None else _load_library(
        library_id=library_id, library_type=library_type, collection=collection
    )
    resolutions = resolve_candidates(candidates, library_records)
    items = [ _plan_item(candidate, resolution, library_records) for candidate, resolution in zip(candidates, resolutions) ]

    stats: dict[str, int] = {}
    warnings: list[AgentWarning] = []
    for item in items:
        stats[item.action] = stats.get(item.action, 0) + 1
        if item.action == "conflict":
            warnings.append(
                AgentWarning(code="identity_ambiguous", message=f"candidate {item.candidate_id} cannot be auto-merged; review needed", field="identity")
            )

    plan = PromotionPlan(
        operation="promotion.preview",
        operation_id=new_operation_id(),
        input_hash=input_hash(target),
        artifact_hash="",
        target=target,
        items=items,
        stats=stats,
        warnings=warnings,
    )
    plan.artifact_hash = artifact_hash(_diff_content(plan))
    return plan


def _extract_created_keys(response: dict[str, Any]) -> list[str]:
    body = response.get("response", {}).get("body")
    if isinstance(body, dict):
        successful = body.get("successful", {})
        if isinstance(successful, dict):
            return [
                str(item.get("key"))
                for item in successful.values()
                if isinstance(item, dict) and item.get("key")
            ]
    if isinstance(body, list):
        return [str(item.get("key")) for item in body if isinstance(item, dict) and item.get("key")]
    return []


def _extract_items(response: dict[str, Any]) -> list[dict[str, Any]]:
    body = response.get("response", {}).get("body")
    if isinstance(body, list):
        return [item for item in body if isinstance(item, dict)]
    return []


def _apply_create(candidate: CandidatePaper, client: Any) -> str:
    response = client.create_items([candidate_to_zotero_item(candidate)])
    keys = _extract_created_keys(response)
    if not keys:
        raise_typed(
            ErrorCode.WRITE_OUTCOME_AMBIGUOUS,
            "create_items returned no item key; write outcome unconfirmed",
            context={"response": response.get("error") or response.get("response", {}).get("body")},
        )
    return keys[0]


def _current_zotero_field(item: dict[str, Any], field: str) -> Any:
    data = item.get("data")
    if isinstance(data, dict) and field in data:
        return data.get(field)
    return item.get(field)


def _apply_update(candidate: CandidatePaper, key: str, client: Any, *, rollback_ref: str | None) -> bool:
    response = client.get_items([key])
    items = _extract_items(response)
    if not items:
        raise_typed(ErrorCode.PAPER_NOT_FOUND, f"matched library item {key} disappeared", context={"key": key})
    current = items[0]
    payload: dict[str, Any] = {"key": key, "version": current.get("version")}
    if candidate.doi and not str(_current_zotero_field(current, "DOI") or "").strip():
        payload["DOI"] = candidate.doi
    if candidate.venue and not str(_current_zotero_field(current, "publicationTitle") or "").strip():
        payload["publicationTitle"] = candidate.venue
    if len(payload) == 2:
        return False
    if rollback_ref:
        _write_update_snapshot(rollback_ref, key, current)
    result = client.update_items([payload])
    failures = _write_failures(result)
    if failures:
        raise_typed(
            ErrorCode.WRITE_VERIFICATION_FAILED,
            "update PATCH did not succeed for matched library item; verify before retrying",
            context={"key": key, "failures": failures},
        )
    return True


def _write_update_snapshot(path: str | Path, key: str, current: dict[str, Any]) -> None:
    target = Path(path)
    snapshot: dict[str, Any] = {"schema": "zotero.promotion.rollback.v1", "entries": []}
    if target.exists():
        try:
            snapshot = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            snapshot = {"schema": "zotero.promotion.rollback.v1", "entries": []}
    snapshot.setdefault("entries", []).append(
        {
            "zotero_key": key,
            "version": current.get("version"),
            "before": {"DOI": current.get("DOI"), "publicationTitle": current.get("publicationTitle")},
        }
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def promotion_apply(
    plan: PromotionPlan,
    *,
    approved_artifact_hash: str,
    idempotency_key: str,
    zotero_client: Any,
    records: list[NormalizedRecord] | None = None,
    rollback_out: str | Path | None = None,
) -> Any:
    """重算 preview（当前库状态）→ 校验审批 hash → 执行 Diff → 返回 receipt。"""
    _check_client_target(plan, zotero_client)
    current = promotion_preview(
        plan.target.candidates,
        library_id=plan.target.library_id,
        library_type=plan.target.library_type,
        vault=plan.target.vault,
        records=records,
    )
    if current.artifact_hash != approved_artifact_hash:
        raise_typed(
            ErrorCode.STALE_APPROVAL,
            "approved artifact hash does not match current diff",
            context={"approved": approved_artifact_hash, "current": current.artifact_hash},
        )

    created: list[str] = []
    updated: list[str] = []
    skipped: int = 0
    conflicts: list[str] = []
    for item, candidate in zip(current.items, plan.target.candidates):
        if item.action == "create":
            key = _apply_create(candidate, zotero_client)
            created.append(key)
        elif item.action == "update":
            applied = _apply_update(
                candidate,
                item.matched_zotero_key or "",
                zotero_client,
                rollback_ref=str(rollback_out) if rollback_out else None,
            )
            if applied:
                updated.append(item.matched_zotero_key or "")
            else:
                skipped += 1
        elif item.action == "skip":
            skipped += 1
        else:
            conflicts.append(item.candidate_id)

    receipt = build_receipt(
        operation="promotion.apply",
        operation_id=new_operation_id(),
        idempotency_key=idempotency_key,
        approved_artifact_hash=approved_artifact_hash,
        targets=[f"zotero:{plan.target.library_type}/{plan.target.library_id}"],
        side_effects="applied",
        result_summary={
            "created": created,
            "updated": updated,
            "skipped": skipped,
            "conflicts": conflicts,
            "planned": dict(plan.stats),
        },
        rollback_ref=str(rollback_out) if rollback_out else None,
    )
    return receipt


def promotion_verify(
    plan: PromotionPlan,
    *,
    library_id: str | int | None = None,
    library_type: str | None = None,
    records: list[NormalizedRecord] | None = None,
) -> dict[str, Any]:
    """重读当前库，逐项核对 create/update 目标是否已按预期身份存在，update 再核对字段值。"""
    records = records if records is not None else _load_library(
        library_id=library_id or plan.target.library_id,
        library_type=library_type or plan.target.library_type,
        collection=None,
    )
    resolutions = resolve_candidates(plan.target.candidates, records)
    failures: list[dict[str, Any]] = []
    checked = 0
    for item, candidate, resolution in zip(plan.items, plan.target.candidates, resolutions):
        if item.action not in ("create", "update"):
            continue
        checked += 1
        if resolution.library_status != "in_library":
            failures.append(
                {
                    "candidate_id": item.candidate_id,
                    "expected": item.action,
                    "expected_library_status": "in_library",
                    "actual_library_status": resolution.library_status,
                }
            )
            continue
        if item.action == "update":
            record = next(
                (
                    r
                    for r in records
                    if str(r.fact.get("zotero_key") or "") == resolution.matched_zotero_key
                ),
                None,
            )
            if record is None:
                failures.append(
                    {
                        "candidate_id": item.candidate_id,
                        "expected": "update",
                        "detail": "matched library item not found in records",
                    }
                )
                continue
            for field in item.zotero_diff.payload_fields:
                if field not in _ZOTERO_FIELD_TO_FACT:
                    continue
                expected = _field_expected(candidate, field)
                actual = _field_actual(record, field)
                if expected != actual:
                    failures.append(
                        {
                            "candidate_id": item.candidate_id,
                            "matched_zotero_key": resolution.matched_zotero_key,
                            "field": field,
                            "expected": expected,
                            "actual": actual,
                        }
                    )
    if failures:
        raise_typed(
            ErrorCode.WRITE_VERIFICATION_FAILED,
            "promotion verify failed for some targets",
            context={"failures": failures},
        )
    return {"verified": True, "checked": checked, "failures": []}
