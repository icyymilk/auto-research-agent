"""能力发现：只读 Agent Facade + 唯一本地导入器。"""
from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version as _pkg_version

from .contracts import (
    SCHEMA_CANONICAL_PAPER,
    SCHEMA_CAPABILITIES,
    SCHEMA_ENVELOPE,
    SCHEMA_HEALTH,
    SCHEMA_IDENTITY_RESOLUTION,
    CapabilityReport,
    OperationCapability,
)


_OPERATIONS = [
    OperationCapability(operation="capabilities", output_schema=SCHEMA_CAPABILITIES, description="列出能力与 schema。"),
    OperationCapability(operation="health", output_schema=SCHEMA_HEALTH, description="检查 Local API、bridge、Vault 和 DeepSeek。"),
    OperationCapability(operation="schema", output_schema=SCHEMA_ENVELOPE, description="导出只读 Facade schema。"),
    OperationCapability(operation="library.status", output_schema=SCHEMA_CANONICAL_PAPER, description="读取 Zotero 本地库状态。"),
    OperationCapability(operation="identity.resolve", output_schema=SCHEMA_IDENTITY_RESOLUTION, description="候选论文与本地库确定性查重。"),
    OperationCapability(operation="local-ingest.ingest", write_mode="applied", description="一条命令执行内部计划、本地写入和精确核验。"),
    OperationCapability(operation="local-ingest.preview", write_mode="preview", description="通过 paperclean-local-ingest 生成精确本地导入计划。"),
    OperationCapability(operation="local-ingest.apply", write_mode="applied", description="通过窄权限 Zotero bridge 写本地用户库，无 API key。"),
    OperationCapability(operation="local-ingest.verify", write_mode="read_only", description="按 apply 返回的精确 parent/attachment keys 核验。"),
]


def _software_versions() -> dict[str, str]:
    versions: dict[str, str] = {}
    for package in ("zotero-lit", "pydantic", "pyzotero", "flask"):
        try:
            versions[package] = _pkg_version(package)
        except PackageNotFoundError:
            versions[package] = "not-installed"
    return versions


def build_capabilities() -> CapabilityReport:
    return CapabilityReport(
        operations=list(_OPERATIONS),
        software_versions=_software_versions(),
        schema_versions={
            "envelope": SCHEMA_ENVELOPE,
            "canonical-paper": SCHEMA_CANONICAL_PAPER,
            "identity-resolution": SCHEMA_IDENTITY_RESOLUTION,
            "capabilities": SCHEMA_CAPABILITIES,
            "health": SCHEMA_HEALTH,
            "local-ingest-input": "paperclean.local-ingest-input.v1",
            "local-ingest-plan": "paperclean.local-ingest-plan.v1",
            "local-ingest-receipt": "paperclean.local-ingest-receipt.v1",
            "local-ingest-run": "paperclean.local-ingest-run.v1",
        },
        write_mode="applied",
    )
