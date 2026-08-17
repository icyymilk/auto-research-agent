"""OperationEnvelope 构造与确定性 hash 工具。

所有 hash 都是对"规范化 JSON"（sort_keys、无空格、UTF-8）的 sha256，
保证同一输入跨进程稳定，供审批绑定（artifact_hash）与幂等复用。
"""
from __future__ import annotations

import hashlib
import json
from typing import Any
from uuid import uuid4

from .contracts import AgentWarning, OperationEnvelope, OperationReceipt, SideEffects
from .errors import AgentError, to_typed_error


def _canonical_json(data: Any) -> str:
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _dump(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json", exclude_none=True)
    if isinstance(value, dict):
        return {str(k): _dump(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_dump(item) for item in value]
    return value


def input_hash(params: Any) -> str:
    return hashlib.sha256(_canonical_json(_dump(params)).encode("utf-8")).hexdigest()


def artifact_hash(payload: Any) -> str:
    return hashlib.sha256(_canonical_json(_dump(payload)).encode("utf-8")).hexdigest()


def new_operation_id() -> str:
    return f"op-{uuid4().hex}"


def envelope_succeeded(
    *,
    operation: str,
    operation_id: str | None = None,
    input_hash: str | None = None,
    artifact_hash: str | None = None,
    side_effects: SideEffects = "none",
    artifacts: list[str] | None = None,
    result: Any = None,
    warnings: list[AgentWarning] | None = None,
    receipt: OperationReceipt | None = None,
) -> OperationEnvelope:
    return OperationEnvelope(
        operation=operation,
        operation_id=operation_id or new_operation_id(),
        status="succeeded",
        input_hash=input_hash,
        artifact_hash=artifact_hash,
        side_effects=side_effects,
        artifacts=artifacts or [],
        result=result,
        warnings=warnings or [],
        errors=[],
        receipt=receipt,
    )


def envelope_partial(
    *,
    operation: str,
    operation_id: str | None = None,
    input_hash: str | None = None,
    artifact_hash: str | None = None,
    side_effects: SideEffects = "preview",
    artifacts: list[str] | None = None,
    result: Any = None,
    warnings: list[AgentWarning] | None = None,
    errors: list[Any] | None = None,
    receipt: OperationReceipt | None = None,
) -> OperationEnvelope:
    return OperationEnvelope(
        operation=operation,
        operation_id=operation_id or new_operation_id(),
        status="partial",
        input_hash=input_hash,
        artifact_hash=artifact_hash,
        side_effects=side_effects,
        artifacts=artifacts or [],
        result=result,
        warnings=warnings or [],
        errors=errors or [],
        receipt=receipt,
    )


def envelope_failed(
    *,
    operation: str,
    error: AgentError,
    operation_id: str | None = None,
    input_hash: str | None = None,
    side_effects: SideEffects = "none",
    warnings: list[AgentWarning] | None = None,
) -> OperationEnvelope:
    return OperationEnvelope(
        operation=operation,
        operation_id=operation_id or new_operation_id(),
        status="failed",
        input_hash=input_hash,
        artifact_hash=None,
        side_effects=side_effects,
        artifacts=[],
        result=None,
        warnings=warnings or [],
        errors=[to_typed_error(error)],
        receipt=None,
    )
