"""OperationReceipt 构建：让上层 Agent 拿到可追踪的写入结果，而不是一句"同步成功"。"""
from __future__ import annotations

from typing import Any

from .capabilities import _software_versions
from .contracts import OperationReceipt, SideEffects


def build_receipt(
    *,
    operation: str,
    operation_id: str,
    idempotency_key: str | None = None,
    approved_artifact_hash: str | None = None,
    targets: list[str] | None = None,
    side_effects: SideEffects = "none",
    result_summary: dict[str, Any] | None = None,
    verify_summary: dict[str, Any] | None = None,
    rollback_ref: str | None = None,
) -> OperationReceipt:
    return OperationReceipt(
        operation=operation,
        operation_id=operation_id,
        idempotency_key=idempotency_key,
        approved_artifact_hash=approved_artifact_hash,
        targets=targets or [],
        side_effects=side_effects,
        result_summary=result_summary or {},
        verify_summary=verify_summary,
        rollback_ref=rollback_ref,
        software_versions=_software_versions(),
    )
