"""PaperClean Agent Facade 数据契约（Pydantic v2）。

上层 Agent 与 PaperClean 的所有机器接口统一走这些 schema；``schema_version``
即契约版本，双方升级时据此判断兼容性（SCHEMA_INCOMPATIBLE）。
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SCHEMA_ENVELOPE = "paperclean.agent.v1"
SCHEMA_CANONICAL_PAPER = "paperclean.canonical-paper.v1"
SCHEMA_IDENTITY_RESOLUTION = "paperclean.identity-resolution.v1"
SCHEMA_PROMOTION_PLAN = "paperclean.promotion-plan.v1"
SCHEMA_RECEIPT = "paperclean.operation-receipt.v1"
SCHEMA_WRITE_AUTHORIZATION = "paperclean.write-authorization.v1"
SCHEMA_PROMOTION_BUNDLE_RECEIPT = "paperclean.promotion-bundle-receipt.v1"
SCHEMA_AI_DUPLICATE_DECISION = "paperclean.ai-duplicate-decision.v1"
SCHEMA_CURATION_POLICY = "paperclean.curation-policy.v1"
SCHEMA_CURATION_VERSION = "paperclean.curation-version.v1"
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
    """稳定的文献对象：身份 + 可信事实，是上层发现/综述模块的输入契约。"""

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
    """``identity resolve`` 输出：候选文献在库中的身份判定。"""

    schema_version: str = SCHEMA_IDENTITY_RESOLUTION
    canonical_id: str
    library_status: LibraryStatus = "unknown"
    matched_zotero_key: str | None = None
    merged_source_ids: dict[str, list[str]] = Field(default_factory=dict)
    conflicts: list[dict[str, Any]] = Field(default_factory=list)
    evidence: list[dict[str, Any]] = Field(default_factory=list)


class OperationReceipt(StrictModel):
    schema_version: str = SCHEMA_RECEIPT
    operation: str
    operation_id: str
    idempotency_key: str | None = None
    approved_artifact_hash: str | None = None
    targets: list[str] = Field(default_factory=list)
    side_effects: SideEffects = "none"
    result_summary: dict[str, Any] = Field(default_factory=dict)
    verify_summary: dict[str, Any] | None = None
    rollback_ref: str | None = None
    software_versions: dict[str, str] = Field(default_factory=dict)


class AuthorizationTarget(StrictModel):
    library_type: str
    library_id: str
    vault: str | None = None


class WriteAuthorization(StrictModel):
    """上层编排器对某一不可变 PromotionPlan 签发的限时写授权。"""

    schema_version: Literal["paperclean.write-authorization.v1"] = SCHEMA_WRITE_AUTHORIZATION
    authorization_id: str
    operation: Literal["promotion.apply"] = "promotion.apply"
    plan_operation_id: str
    artifact_hash: str
    target: AuthorizationTarget
    allowed_actions: list[Literal["create", "update"]] = Field(default_factory=list)
    idempotency_key: str
    approved_by: str
    issued_at: datetime
    expires_at: datetime


class AIDuplicateDecision(StrictModel):
    schema_version: Literal["paperclean.ai-duplicate-decision.v1"] = SCHEMA_AI_DUPLICATE_DECISION
    candidate_id: str
    decision: Literal["reuse_existing", "create_new"]
    matched_zotero_key: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str
    evidence: list[str] = Field(default_factory=list)
    decided_by: str
    decided_at: datetime

    @model_validator(mode="after")
    def validate_match_key(self) -> "AIDuplicateDecision":
        if self.decided_at.tzinfo is None:
            raise ValueError("decided_at must include timezone")
        if self.decision == "reuse_existing" and not str(self.matched_zotero_key or "").strip():
            raise ValueError("reuse_existing requires matched_zotero_key")
        if self.decision == "create_new" and self.matched_zotero_key is not None:
            raise ValueError("create_new must not carry matched_zotero_key")
        return self


class CurationPolicy(StrictModel):
    schema_version: Literal["paperclean.curation-policy.v1"] = SCHEMA_CURATION_POLICY
    auto_apply_safe_actions: bool = True
    allow_create: bool = True
    allow_reuse: bool = True
    fill_empty_fields_only: bool = True
    preserve_obsidian_human_content: bool = True
    allow_delete: bool = False


class TargetExecutionReceipt(StrictModel):
    target: str
    status: Literal["pending", "applied", "verified", "failed", "not_applicable"]
    side_effects: SideEffects = "none"
    summary: dict[str, Any] = Field(default_factory=dict)


class PromotionBundleReceipt(StrictModel):
    """Zotero/Vault saga 的联合状态；不承诺跨目标原子性。"""

    schema_version: Literal["paperclean.promotion-bundle-receipt.v1"] = (
        SCHEMA_PROMOTION_BUNDLE_RECEIPT
    )
    authorization_id: str
    plan_operation_id: str
    artifact_hash: str
    idempotency_key: str
    status: Literal["promoted", "partially_applied", "failed"]
    targets: list[TargetExecutionReceipt] = Field(default_factory=list)
    apply_receipt: OperationReceipt | None = None
    verify_summary: dict[str, Any] | None = None


class OperationEnvelope(StrictModel):
    """所有操作的统一返回信封：Agent 只解析这一种结构，不读日志/HTML。"""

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
    receipt: OperationReceipt | None = None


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
    """promotion/identity 的输入候选（发现模块输出的轻量文献对象）。"""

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


class PromotionInput(StrictModel):
    candidates: list[CandidatePaper] = Field(default_factory=list)
    library_type: str = "user"
    library_id: str = "0"
    vault: str | None = None


class ZoteroDiff(StrictModel):
    action: Literal["create", "update", "skip", "conflict"]
    zotero_key: str | None = None
    payload_fields: list[str] = Field(default_factory=list)
    reason: str = ""
    evidence: list[dict[str, Any]] = Field(default_factory=list)


class VaultDiff(StrictModel):
    action: Literal["create", "update", "skip", "conflict"]
    path: str | None = None
    reason: str = ""


class PromotionItem(StrictModel):
    candidate_id: str
    canonical_id: str
    action: Literal["create", "update", "skip", "conflict"]
    library_status: LibraryStatus = "unknown"
    matched_zotero_key: str | None = None
    zotero_diff: ZoteroDiff
    vault_diff: VaultDiff
    evidence: list[dict[str, Any]] = Field(default_factory=list)


class PromotionPlan(StrictModel):
    """promotion preview 的产物：待审批的 Zotero/Vault 联合 Diff。"""

    schema_version: str = SCHEMA_PROMOTION_PLAN
    operation: Literal["promotion.preview"] = "promotion.preview"
    operation_id: str
    input_hash: str
    artifact_hash: str
    target: PromotionInput
    items: list[PromotionItem] = Field(default_factory=list)
    stats: dict[str, int] = Field(default_factory=dict)
    warnings: list[AgentWarning] = Field(default_factory=list)


class CurationVersion(StrictModel):
    schema_version: Literal["paperclean.curation-version.v1"] = SCHEMA_CURATION_VERSION
    version: int = Field(ge=1)
    previous_version: int | None = None
    created_at: datetime
    source_plan_hash: str
    resolved_plan: PromotionPlan
    decisions: list[AIDuplicateDecision] = Field(default_factory=list)
    policy: CurationPolicy = Field(default_factory=CurationPolicy)
    outcome: dict[str, Any] | None = None


CONTRACT_MODELS: dict[str, type[BaseModel]] = {
    SCHEMA_ENVELOPE: OperationEnvelope,
    SCHEMA_CANONICAL_PAPER: CanonicalPaper,
    SCHEMA_IDENTITY_RESOLUTION: IdentityResolution,
    SCHEMA_PROMOTION_PLAN: PromotionPlan,
    SCHEMA_RECEIPT: OperationReceipt,
    SCHEMA_WRITE_AUTHORIZATION: WriteAuthorization,
    SCHEMA_PROMOTION_BUNDLE_RECEIPT: PromotionBundleReceipt,
    SCHEMA_AI_DUPLICATE_DECISION: AIDuplicateDecision,
    SCHEMA_CURATION_POLICY: CurationPolicy,
    SCHEMA_CURATION_VERSION: CurationVersion,
    SCHEMA_CAPABILITIES: CapabilityReport,
    SCHEMA_HEALTH: HealthReport,
}


def contract_schemas() -> dict[str, dict[str, Any]]:
    """导出全部契约的 JSON Schema（供 ``paperclean schema`` 命令）。"""
    return {name: model.model_json_schema() for name, model in CONTRACT_MODELS.items()}
