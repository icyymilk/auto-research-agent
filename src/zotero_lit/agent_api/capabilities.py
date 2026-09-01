"""能力发现：上层 Agent 不应猜测 PaperClean 当前能做什么。"""
from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version as _pkg_version

from .contracts import (
    SCHEMA_CANONICAL_PAPER,
    SCHEMA_AI_DUPLICATE_DECISION,
    SCHEMA_CAPABILITIES,
    SCHEMA_ENVELOPE,
    SCHEMA_HEALTH,
    SCHEMA_IDENTITY_RESOLUTION,
    SCHEMA_PROMOTION_PLAN,
    SCHEMA_PROMOTION_BUNDLE_RECEIPT,
    SCHEMA_CURATION_POLICY,
    SCHEMA_CURATION_VERSION,
    SCHEMA_RECEIPT,
    SCHEMA_WRITE_AUTHORIZATION,
    CapabilityReport,
    OperationCapability,
)

_OPERATIONS: list[OperationCapability] = [
    OperationCapability(
        operation="capabilities",
        available=True,
        write_mode="read_only",
        output_schema=SCHEMA_CAPABILITIES,
        description="列出当前支持的 Agent 操作、版本与 schema。",
    ),
    OperationCapability(
        operation="health",
        available=True,
        write_mode="read_only",
        output_schema=SCHEMA_HEALTH,
        description="探测 Zotero/Vault/DeepSeek 等环境健康状态。",
    ),
    OperationCapability(
        operation="schema",
        available=True,
        write_mode="read_only",
        output_schema=SCHEMA_ENVELOPE,
        description="导出全部数据契约的 JSON Schema。",
    ),
    OperationCapability(
        operation="library.status",
        available=True,
        write_mode="read_only",
        output_schema=SCHEMA_CANONICAL_PAPER,
        description="读取 Zotero 库计数并投影为 CanonicalPaper 列表。",
    ),
    OperationCapability(
        operation="identity.resolve",
        available=True,
        write_mode="read_only",
        output_schema=SCHEMA_IDENTITY_RESOLUTION,
        description="候选文献与 Zotero 库做确定性身份匹配与查重。",
    ),
    OperationCapability(
        operation="promotion.preview",
        available=True,
        write_mode="preview",
        output_schema=SCHEMA_PROMOTION_PLAN,
        description="为候选集生成 Zotero/Vault 联合 Diff 与 artifact_hash。",
    ),
    OperationCapability(
        operation="promotion.apply",
        available=True,
        write_mode="applied",
        output_schema=SCHEMA_RECEIPT,
        description="针对已审批 Diff 执行写入（优先使用版本化 WriteAuthorization）。",
    ),
    OperationCapability(
        operation="promotion.verify",
        available=True,
        write_mode="read_only",
        output_schema=SCHEMA_RECEIPT,
        description="重读 Zotero/Vault 验证写入结果。",
    ),
    OperationCapability(
        operation="promotion.finalize",
        available=True,
        write_mode="read_only",
        input_schema=SCHEMA_WRITE_AUTHORIZATION,
        output_schema=SCHEMA_PROMOTION_BUNDLE_RECEIPT,
        description="验证 apply 回执并生成 Zotero/Vault 联合 saga 回执。",
    ),
    OperationCapability(
        operation="curation.resolve",
        available=True,
        write_mode="preview",
        input_schema=SCHEMA_AI_DUPLICATE_DECISION,
        output_schema=SCHEMA_CURATION_VERSION,
        description="应用 AI 对 ambiguous 文献的判重决定并保存不可变整理版本。",
    ),
]

_PACKAGES = ("zotero-lit", "pydantic", "pyzotero", "flask")


def _software_versions() -> dict[str, str]:
    versions: dict[str, str] = {}
    for package in _PACKAGES:
        try:
            versions[package] = _pkg_version(package)
        except PackageNotFoundError:
            versions[package] = "not-installed"
    return versions


def _schema_versions() -> dict[str, str]:
    return {
        "envelope": SCHEMA_ENVELOPE,
        "canonical-paper": SCHEMA_CANONICAL_PAPER,
        "ai-duplicate-decision": SCHEMA_AI_DUPLICATE_DECISION,
        "curation-policy": SCHEMA_CURATION_POLICY,
        "curation-version": SCHEMA_CURATION_VERSION,
        "identity-resolution": SCHEMA_IDENTITY_RESOLUTION,
        "promotion-plan": SCHEMA_PROMOTION_PLAN,
        "receipt": SCHEMA_RECEIPT,
        "write-authorization": SCHEMA_WRITE_AUTHORIZATION,
        "promotion-bundle-receipt": SCHEMA_PROMOTION_BUNDLE_RECEIPT,
        "capabilities": SCHEMA_CAPABILITIES,
        "health": SCHEMA_HEALTH,
    }


def build_capabilities() -> CapabilityReport:
    return CapabilityReport(
        operations=list(_OPERATIONS),
        software_versions=_software_versions(),
        schema_versions=_schema_versions(),
        write_mode="read_only",
    )
