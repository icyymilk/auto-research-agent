"""健康检查探针：Zotero Local/Web API 配置、Vault 路径、DeepSeek。"""
from __future__ import annotations

import os
from pathlib import Path

from ..zotero_local import _make_local_client
from .contracts import HealthCheck, HealthReport


def _probe_zotero_local(library_id: str, library_type: str) -> HealthCheck:
    try:
        client = _make_local_client(library_id, library_type)
        client.top(limit=1)
        return HealthCheck(
            name="zotero_local",
            status="ok",
            detail=f"Local API reachable ({library_type}/{library_id})",
        )
    except Exception as error:
        return HealthCheck(
            name="zotero_local",
            status="error",
            detail=f"Local API unavailable: {error}",
        )


def _probe_web_api_config() -> HealthCheck:
    key = os.environ.get("ZOTERO_API_KEY")
    library_id = os.environ.get("ZOTERO_LIBRARY_ID")
    if key and library_id:
        return HealthCheck(
            name="web_api_write_config",
            status="ok",
            detail="ZOTERO_API_KEY + ZOTERO_LIBRARY_ID configured",
        )
    missing = [
        name
        for name, value in (("ZOTERO_API_KEY", key), ("ZOTERO_LIBRARY_ID", library_id))
        if not value
    ]
    return HealthCheck(
        name="web_api_write_config",
        status="warning",
        detail=f"missing env: {', '.join(missing)}",
    )


def _probe_vault(vault: str | None) -> HealthCheck:
    if not vault:
        return HealthCheck(name="vault_path", status="warning", detail="no --vault provided")
    path = Path(vault).expanduser()
    if path.is_dir():
        return HealthCheck(name="vault_path", status="ok", detail=str(path))
    return HealthCheck(name="vault_path", status="error", detail=f"not a directory: {path}")


def _probe_deepseek() -> HealthCheck:
    if os.environ.get("DEEPSEEK_API_KEY"):
        return HealthCheck(name="deepseek", status="ok", detail="DEEPSEEK_API_KEY configured")
    return HealthCheck(name="deepseek", status="warning", detail="DEEPSEEK_API_KEY not set")


def run_health(
    *,
    library_id: str = "0",
    library_type: str = "user",
    vault: str | None = None,
) -> HealthReport:
    checks = [
        _probe_zotero_local(library_id, library_type),
        _probe_web_api_config(),
        _probe_vault(vault),
        _probe_deepseek(),
    ]
    statuses = [check.status for check in checks]
    if "error" in statuses:
        overall = "error"
    elif "warning" in statuses:
        overall = "degraded"
    else:
        overall = "ok"
    return HealthReport(checks=checks, write_mode="read_only", overall=overall)
