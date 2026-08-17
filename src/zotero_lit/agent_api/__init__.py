"""PaperClean Agent Facade：统一机器接口。"""
from .capabilities import build_capabilities
from .contracts import (
    SCHEMA_CANONICAL_PAPER,
    SCHEMA_CAPABILITIES,
    SCHEMA_ENVELOPE,
    SCHEMA_HEALTH,
    SCHEMA_IDENTITY_RESOLUTION,
    SCHEMA_PROMOTION_PLAN,
    SCHEMA_RECEIPT,
)
from .errors import AgentError, ErrorCode

__all__ = [
    "AgentError",
    "ErrorCode",
    "build_capabilities",
    "SCHEMA_ENVELOPE",
    "SCHEMA_CANONICAL_PAPER",
    "SCHEMA_IDENTITY_RESOLUTION",
    "SCHEMA_PROMOTION_PLAN",
    "SCHEMA_RECEIPT",
    "SCHEMA_CAPABILITIES",
    "SCHEMA_HEALTH",
]
