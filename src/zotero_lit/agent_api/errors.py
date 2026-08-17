"""PaperClean Agent Facade 标准错误。

错误分类 + 重试语义元数据，让上层 Agent 知道该重试、请求用户处理、还是停止。
"""
from __future__ import annotations

from enum import Enum
from typing import Any

from .contracts import TypedError


class ErrorCode(str, Enum):
    PAPER_NOT_FOUND = "PAPER_NOT_FOUND"
    IDENTITY_AMBIGUOUS = "IDENTITY_AMBIGUOUS"
    ZOTERO_UNAVAILABLE = "ZOTERO_UNAVAILABLE"
    ZOTERO_AUTH_FAILED = "ZOTERO_AUTH_FAILED"
    VAULT_CONFLICT = "VAULT_CONFLICT"
    STALE_APPROVAL = "STALE_APPROVAL"
    SCHEMA_INCOMPATIBLE = "SCHEMA_INCOMPATIBLE"
    WRITE_VERIFICATION_FAILED = "WRITE_VERIFICATION_FAILED"
    WRITE_OUTCOME_AMBIGUOUS = "WRITE_OUTCOME_AMBIGUOUS"
    RETRYABLE_PROVIDER_ERROR = "RETRYABLE_PROVIDER_ERROR"
    INPUT_VALIDATION_ERROR = "INPUT_VALIDATION_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"


_ERROR_METADATA: dict[ErrorCode, dict[str, bool]] = {
    ErrorCode.PAPER_NOT_FOUND: {"retryable": False, "safe_to_retry": True, "side_effects_may_have_occurred": False},
    ErrorCode.IDENTITY_AMBIGUOUS: {"retryable": False, "safe_to_retry": False, "side_effects_may_have_occurred": False},
    ErrorCode.ZOTERO_UNAVAILABLE: {"retryable": True, "safe_to_retry": True, "side_effects_may_have_occurred": False},
    ErrorCode.ZOTERO_AUTH_FAILED: {"retryable": False, "safe_to_retry": True, "side_effects_may_have_occurred": False},
    ErrorCode.VAULT_CONFLICT: {"retryable": False, "safe_to_retry": False, "side_effects_may_have_occurred": False},
    ErrorCode.STALE_APPROVAL: {"retryable": False, "safe_to_retry": True, "side_effects_may_have_occurred": False},
    ErrorCode.SCHEMA_INCOMPATIBLE: {"retryable": False, "safe_to_retry": False, "side_effects_may_have_occurred": False},
    ErrorCode.WRITE_VERIFICATION_FAILED: {"retryable": False, "safe_to_retry": False, "side_effects_may_have_occurred": True},
    ErrorCode.WRITE_OUTCOME_AMBIGUOUS: {"retryable": False, "safe_to_retry": False, "side_effects_may_have_occurred": True},
    ErrorCode.RETRYABLE_PROVIDER_ERROR: {"retryable": True, "safe_to_retry": True, "side_effects_may_have_occurred": False},
    ErrorCode.INPUT_VALIDATION_ERROR: {"retryable": False, "safe_to_retry": False, "side_effects_may_have_occurred": False},
    ErrorCode.INTERNAL_ERROR: {"retryable": False, "safe_to_retry": False, "side_effects_may_have_occurred": True},
}

_EXIT_CODES: dict[ErrorCode, int] = {
    ErrorCode.ZOTERO_UNAVAILABLE: 3,
    ErrorCode.INPUT_VALIDATION_ERROR: 4,
    ErrorCode.STALE_APPROVAL: 5,
    ErrorCode.WRITE_VERIFICATION_FAILED: 6,
}


class AgentError(Exception):
    def __init__(self, code: ErrorCode, message: str, *, context: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.context = context or {}


def to_typed_error(error: AgentError) -> TypedError:
    meta = _ERROR_METADATA.get(error.code, _ERROR_METADATA[ErrorCode.INTERNAL_ERROR])
    return TypedError(
        code=error.code.value,
        message=error.message,
        retryable=meta["retryable"],
        safe_to_retry=meta["safe_to_retry"],
        side_effects_may_have_occurred=meta["side_effects_may_have_occurred"],
        context=error.context,
    )


def exit_code_for(code: ErrorCode) -> int:
    return _EXIT_CODES.get(code, 1)


def raise_typed(code: ErrorCode, message: str, *, context: dict[str, Any] | None = None) -> None:
    raise AgentError(code, message, context=context)
