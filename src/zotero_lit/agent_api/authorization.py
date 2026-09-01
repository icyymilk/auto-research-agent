"""Promotion 写授权的加载与副作用前校验。"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from pydantic import ValidationError

from .contracts import (
    OperationReceipt,
    PromotionBundleReceipt,
    PromotionPlan,
    TargetExecutionReceipt,
    WriteAuthorization,
)
from .errors import ErrorCode, raise_typed


def load_write_authorization(path: str | Path) -> WriteAuthorization:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return WriteAuthorization.model_validate(payload)
    except (OSError, ValueError, ValidationError) as error:
        raise_typed(
            ErrorCode.INPUT_VALIDATION_ERROR,
            "cannot read write authorization",
            context={"detail": str(error)},
        )


def validate_write_authorization(
    plan: PromotionPlan,
    authorization: WriteAuthorization,
    *,
    now: datetime | None = None,
    require_unexpired: bool = True,
) -> None:
    current = now or datetime.now(timezone.utc)
    issued_at = authorization.issued_at
    expires_at = authorization.expires_at
    if issued_at.tzinfo is None or expires_at.tzinfo is None:
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "authorization timestamps must include timezone")
    if expires_at <= issued_at:
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "authorization expiry must be after issue time")
    if issued_at > current:
        raise_typed(ErrorCode.STALE_APPROVAL, "write authorization is not active yet")
    if require_unexpired and current >= expires_at:
        raise_typed(ErrorCode.STALE_APPROVAL, "write authorization has expired")
    if authorization.plan_operation_id != plan.operation_id:
        raise_typed(ErrorCode.STALE_APPROVAL, "authorized plan operation does not match current plan")
    if authorization.artifact_hash != plan.artifact_hash:
        raise_typed(ErrorCode.STALE_APPROVAL, "authorized artifact hash does not match current plan")
    target = authorization.target
    if (
        str(target.library_id) != str(plan.target.library_id)
        or target.library_type.strip().lower() != plan.target.library_type.strip().lower()
        or target.vault != plan.target.vault
    ):
        raise_typed(ErrorCode.STALE_APPROVAL, "authorized target does not match current plan")
    planned_writes = {item.action for item in plan.items if item.action in ("create", "update")}
    if not planned_writes.issubset(set(authorization.allowed_actions)):
        raise_typed(ErrorCode.STALE_APPROVAL, "authorized actions do not cover current plan")


def load_operation_receipt(path: str | Path) -> OperationReceipt:
    try:
        return OperationReceipt.model_validate_json(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, ValidationError) as error:
        raise_typed(
            ErrorCode.INPUT_VALIDATION_ERROR,
            "cannot read operation receipt",
            context={"detail": str(error)},
        )


def build_promotion_bundle_receipt(
    plan: PromotionPlan,
    authorization: WriteAuthorization,
    apply_receipt: OperationReceipt,
    verify_summary: dict,
) -> PromotionBundleReceipt:
    if apply_receipt.operation != "promotion.apply":
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "receipt is not from promotion.apply")
    if apply_receipt.approved_artifact_hash != authorization.artifact_hash:
        raise_typed(ErrorCode.STALE_APPROVAL, "apply receipt artifact hash does not match authorization")
    if apply_receipt.idempotency_key != authorization.idempotency_key:
        raise_typed(ErrorCode.STALE_APPROVAL, "apply receipt idempotency key does not match authorization")
    expected_target = f"zotero:{plan.target.library_type}/{plan.target.library_id}"
    if expected_target not in apply_receipt.targets:
        raise_typed(ErrorCode.STALE_APPROVAL, "apply receipt target does not match authorization")
    zotero_status = "verified" if verify_summary.get("verified") is True else "failed"
    vault_writes = any(item.vault_diff.action in ("create", "update") for item in plan.items)
    vault_status = "pending" if vault_writes else "not_applicable"
    status = (
        "failed"
        if zotero_status == "failed"
        else "promoted"
        if not vault_writes
        else "partially_applied"
    )
    return PromotionBundleReceipt(
        authorization_id=authorization.authorization_id,
        plan_operation_id=plan.operation_id,
        artifact_hash=plan.artifact_hash,
        idempotency_key=authorization.idempotency_key,
        status=status,
        targets=[
            TargetExecutionReceipt(
                target=expected_target,
                status=zotero_status,
                side_effects="applied",
                summary=verify_summary,
            ),
            TargetExecutionReceipt(
                target=f"vault:{plan.target.vault}" if plan.target.vault else "vault:none",
                status=vault_status,
                side_effects="none",
                summary={"reason": "Vault apply is not available"} if vault_writes else {},
            ),
        ],
        apply_receipt=apply_receipt,
        verify_summary=verify_summary,
    )
