"""本地 Zotero/Bridge、Vault 与 DeepSeek 健康检查。"""
from __future__ import annotations

import os
from pathlib import Path

from ..local_ingest import LocalIngestBridgeClient
from ..zotero_local import _make_local_client
from .contracts import HealthCheck, HealthReport


def _probe_zotero_local(library_id: str, library_type: str) -> HealthCheck:
    try:
        client = _make_local_client(library_id, library_type)
        client.top(limit=1)
        return HealthCheck(name="zotero_local", status="ok", detail=f"Local API reachable ({library_type}/{library_id})")
    except Exception as error:
        return HealthCheck(name="zotero_local", status="error", detail=f"Local API unavailable: {error}")


def _probe_local_bridge() -> HealthCheck:
    try:
        result = LocalIngestBridgeClient().ping()
        return HealthCheck(
            name="zotero_local_bridge",
            status="ok",
            detail=f"PaperClean Bridge {result.get('bridgeVersion')} on Zotero {result.get('zoteroVersion')}; no API key",
        )
    except Exception as error:
        return HealthCheck(name="zotero_local_bridge", status="error", detail=str(error))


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
        _probe_local_bridge(),
        _probe_vault(vault),
        _probe_deepseek(),
    ]
    statuses = [check.status for check in checks]
    overall = "error" if "error" in statuses else "degraded" if "warning" in statuses else "ok"
    bridge_ready = checks[0].status == "ok" and checks[1].status == "ok"
    return HealthReport(checks=checks, write_mode="applied" if bridge_ready else "read_only", overall=overall)
