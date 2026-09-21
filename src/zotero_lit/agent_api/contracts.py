"""PaperClean 只读 Agent Facade 数据契约。

Zotero 写入契约已收敛到 ``zotero_lit.local_ingest``，不再在这里
维护第二套 promotion/authorization/curation schema。
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


SCHEMA_ENVELOPE = "paperclean.agent.v1"
SCHEMA_CANONICAL_PAPER = "paperclean.canonical-paper.v1"
SCHEMA_IDENTITY_RESOLUTION = "paperclean.identity-resolution.v1"
SCHEMA_CAPABILITIES = "paperclean.capabilities.v1"
SCHEMA_HEALTH = "paperclean.health.v1"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


LibraryStatus = Literal["in_library", "not_in_library", "ambiguous", "unknown"]
SideEffects = Literal["none", "preview", "applied"]
WriteMode = Literal["read_only", "preview", "applied"]
OperationStatus = Literal["succeeded", "failed", "partial"]


class PaperIdentity(StrictModel):
    doi: str | None = None
    arxiv_id: str | None = None
    openreview_id: str | None = None
    zotero_key: str | None = None
    normalized_title: str | None = None


class AgentWarning(StrictModel):
    code: str
    message: str
    field: str | None = None


class TypedError(StrictModel):
    code: str
    message: str
    retryable: bool = False
    safe_to_retry: bool = False
    side_effects_may_have_occurred: bool = False
    context: dict[str, Any] = Field(default_factory=dict)


class CanonicalPaper(StrictModel):
    schema_version: str = SCHEMA_CANONICAL_PAPER
    canonical_id: str
    identity: PaperIdentity
    title: str | None = None
    creators: list[str] = Field(default_factory=list)
    year: int | None = None
    venue: str | None = None
    library_status: LibraryStatus = "unknown"
    source: str = "zotero"
    field_sources: dict[str, str] = Field(default_factory=dict)
    warnings: list[AgentWarning] = Field(default_factory=list)


class IdentityResolution(StrictModel):
    schema_version: str = SCHEMA_IDENTITY_RESOLUTION
    canonical_id: str
    library_status: LibraryStatus = "unknown"
    matched_zotero_key: str | None = None
    merged_source_ids: dict[str, list[str]] = Field(default_factory=dict)
    conflicts: list[dict[str, Any]] = Field(default_factory=list)
    evidence: list[dict[str, Any]] = Field(default_factory=list)


class OperationEnvelope(StrictModel):
    schema_version: str = SCHEMA_ENVELOPE
    operation: str
    operation_id: str
    status: OperationStatus = "succeeded"
    input_hash: str | None = None
    artifact_hash: str | None = None
    side_effects: SideEffects = "none"
    artifacts: list[str] = Field(default_factory=list)
    result: Any | None = None
    warnings: list[AgentWarning] = Field(default_factory=list)
    errors: list[TypedError] = Field(default_factory=list)


class OperationCapability(StrictModel):
    operation: str
    available: bool = True
    write_mode: WriteMode = "read_only"
    input_schema: str | None = None
    output_schema: str | None = None
    description: str = ""


class CapabilityReport(StrictModel):
    schema_version: str = SCHEMA_CAPABILITIES
    operations: list[OperationCapability] = Field(default_factory=list)
    software_versions: dict[str, str] = Field(default_factory=dict)
    schema_versions: dict[str, str] = Field(default_factory=dict)
    write_mode: WriteMode = "read_only"


class HealthCheck(StrictModel):
    name: str
    status: Literal["ok", "error", "warning"] = "ok"
    detail: str | None = None


class HealthReport(StrictModel):
    schema_version: str = SCHEMA_HEALTH
    checks: list[HealthCheck] = Field(default_factory=list)
    write_mode: WriteMode = "read_only"
    overall: Literal["ok", "degraded", "error"] = "ok"


class CandidatePaper(StrictModel):
    """只读 identity.resolve 的候选论文输入。"""

    candidate_id: str
    title: str | None = None
    doi: str | None = None
    arxiv_url: str | None = None
    arxiv_id: str | None = None
    openreview_id: str | None = None
    zotero_key: str | None = None
    year: int | None = None
    creators: list[dict[str, Any]] = Field(default_factory=list)
    venue: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


CONTRACT_MODELS: dict[str, type[BaseModel]] = {
    SCHEMA_ENVELOPE: OperationEnvelope,
    SCHEMA_CANONICAL_PAPER: CanonicalPaper,
    SCHEMA_IDENTITY_RESOLUTION: IdentityResolution,
    SCHEMA_CAPABILITIES: CapabilityReport,
    SCHEMA_HEALTH: HealthReport,
}


def contract_schemas() -> dict[str, dict[str, Any]]:
    return {name: model.model_json_schema() for name, model in CONTRACT_MODELS.items()}
