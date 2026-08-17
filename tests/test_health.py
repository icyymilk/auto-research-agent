from __future__ import annotations

import json

from zotero_lit.agent_api.cli import main
from zotero_lit.agent_api.health import (
    _probe_deepseek,
    _probe_vault,
    _probe_web_api_config,
    _probe_zotero_local,
    run_health,
)


class _FakeClient:
    def top(self, limit: int = 1):
        return []


def test_probe_vault(tmp_path, monkeypatch) -> None:
    assert _probe_vault(None).status == "warning"
    assert _probe_vault(str(tmp_path)).status == "ok"
    assert _probe_vault(str(tmp_path / "missing")).status == "error"


def test_probe_deepseek(monkeypatch) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "secret")
    assert _probe_deepseek().status == "ok"
    monkeypatch.delenv("DEEPSEEK_API_KEY")
    assert _probe_deepseek().status == "warning"


def test_probe_web_api_config(monkeypatch) -> None:
    monkeypatch.setenv("ZOTERO_API_KEY", "k")
    monkeypatch.setenv("ZOTERO_LIBRARY_ID", "0")
    assert _probe_web_api_config().status == "ok"
    monkeypatch.delenv("ZOTERO_LIBRARY_ID")
    check = _probe_web_api_config()
    assert check.status == "warning"
    assert "ZOTERO_LIBRARY_ID" in check.detail


def test_probe_zotero_local(monkeypatch) -> None:
    monkeypatch.setattr("zotero_lit.agent_api.health._make_local_client", lambda *a, **k: _FakeClient())
    assert _probe_zotero_local("0", "user").status == "ok"

    def bad(*a, **k):
        raise ConnectionError("refused")

    monkeypatch.setattr("zotero_lit.agent_api.health._make_local_client", bad)
    assert _probe_zotero_local("0", "user").status == "error"


def test_run_health_overall_ok(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("zotero_lit.agent_api.health._make_local_client", lambda *a, **k: _FakeClient())
    monkeypatch.setenv("ZOTERO_API_KEY", "k")
    monkeypatch.setenv("ZOTERO_LIBRARY_ID", "0")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "d")
    report = run_health(vault=str(tmp_path))
    assert report.overall == "ok"
    assert len(report.checks) == 4
    assert all(check.status == "ok" for check in report.checks)
    assert report.write_mode == "read_only"


def test_run_health_degraded_when_no_vault(monkeypatch) -> None:
    monkeypatch.setattr("zotero_lit.agent_api.health._make_local_client", lambda *a, **k: _FakeClient())
    monkeypatch.setenv("ZOTERO_API_KEY", "k")
    monkeypatch.setenv("ZOTERO_LIBRARY_ID", "0")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "d")
    report = run_health(vault=None)
    assert report.overall == "degraded"
    assert report.checks[2].status == "warning"


def test_run_health_error_when_local_api_down(monkeypatch) -> None:
    def bad(*a, **k):
        raise RuntimeError("refused")

    monkeypatch.setattr("zotero_lit.agent_api.health._make_local_client", bad)
    monkeypatch.setenv("ZOTERO_API_KEY", "k")
    monkeypatch.setenv("ZOTERO_LIBRARY_ID", "0")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "d")
    report = run_health(vault="/tmp")
    assert report.overall == "error"


def test_cli_health_ok(capsys, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr("zotero_lit.agent_api.health._make_local_client", lambda *a, **k: _FakeClient())
    monkeypatch.setenv("ZOTERO_API_KEY", "k")
    monkeypatch.setenv("ZOTERO_LIBRARY_ID", "0")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "d")
    assert main(["health", "--vault", str(tmp_path)]) == 0
    env = json.loads(capsys.readouterr().out)
    assert env["operation"] == "health"
    assert env["status"] == "succeeded"
    assert env["result"]["overall"] == "ok"
