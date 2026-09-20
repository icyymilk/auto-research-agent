#!/usr/bin/env python3
"""Read-only fail-closed preflight for PaperClean's LOCAL_ONLY Zotero workflow."""

from __future__ import annotations

import argparse
import json
import os
import plistlib
import stat
import sys
import urllib.error
import urllib.request
from pathlib import Path


LOCAL_API_BASE = "http://127.0.0.1:23119/api"
LOCAL_LIBRARY = "users/0"
MINIMUM_MAJOR = 10
LOCAL_WRITER_IMPLEMENTED_AND_E2E_VALIDATED = False


def repo_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "pyproject.toml").is_file() and (parent / ".gitignore").is_file():
            return parent
    raise RuntimeError("PaperClean repository root not found from script location")


def nonempty_env_names(path: Path) -> set[str]:
    names: set[str] = set()
    if not path.is_file():
        return names
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, value = stripped.split("=", 1)
        if name.strip() and value.strip():
            names.add(name.strip())
    return names


def app_version() -> str | None:
    plist = Path("/Applications/Zotero.app/Contents/Info.plist")
    if not plist.is_file():
        return None
    with plist.open("rb") as handle:
        data = plistlib.load(handle)
    value = data.get("CFBundleShortVersionString")
    return str(value) if value else None


def major(version: str | None) -> int | None:
    if not version:
        return None
    first = version.split(".", 1)[0]
    return int(first) if first.isdigit() else None


def probe_local_api() -> tuple[bool, dict[str, str], str | None]:
    request = urllib.request.Request(
        LOCAL_API_BASE + "/",
        headers={"Zotero-API-Version": "3"},
        method="GET",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=2) as response:
            headers = {key.lower(): value for key, value in response.headers.items()}
            return response.status == 200, headers, None
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as error:
        return False, {}, f"{type(error).__name__}: {error}"


def build_status() -> dict[str, object]:
    root = repo_root()
    credential_file = root / ".env"
    declared = nonempty_env_names(credential_file)
    mode = stat.S_IMODE(credential_file.stat().st_mode) if credential_file.exists() else None
    version = app_version()
    version_major = major(version)
    api_ok, headers, api_error = probe_local_api()
    server_id_present = bool(headers.get("zotero-server-id"))
    local_key_present = "ZOTERO_LOCAL_API_KEY" in declared or bool(os.environ.get("ZOTERO_LOCAL_API_KEY"))
    blockers: list[str] = []
    if not LOCAL_WRITER_IMPLEMENTED_AND_E2E_VALIDATED:
        blockers.append("LOCAL_WRITER_NOT_IMPLEMENTED_OR_E2E_VALIDATED")
    if version_major is None or version_major < MINIMUM_MAJOR:
        blockers.append("LOCAL_WRITE_UNSUPPORTED: Zotero 10+ required")
    if not api_ok:
        blockers.append("LOCAL_API_UNAVAILABLE")
    if not server_id_present:
        blockers.append("ZOTERO_SERVER_ID_MISSING")
    if not local_key_present:
        blockers.append("ZOTERO_LOCAL_API_KEY_MISSING")
    if mode != 0o600:
        blockers.append("CREDENTIAL_FILE_MODE_MUST_BE_0600")
    return {
        "write_mode": "LOCAL_ONLY",
        "local_write_ready": not blockers,
        "status": "ok" if not blockers else "blocked",
        "blockers": blockers,
        "local_api_base": LOCAL_API_BASE,
        "local_user_library": LOCAL_LIBRARY,
        "zotero_version": version,
        "minimum_zotero_major": MINIMUM_MAJOR,
        "local_writer_implemented_and_e2e_validated": LOCAL_WRITER_IMPLEMENTED_AND_E2E_VALIDATED,
        "local_api_reachable": api_ok,
        "local_api_error": api_error,
        "server_id_present": server_id_present,
        "credential_file": str(credential_file),
        "credential_file_mode": f"{mode:04o}" if mode is not None else None,
        "local_key_present": local_key_present,
        "legacy_web_key_present_but_unused": "ZOTERO_API_KEY" in declared,
        "remote_fallback": False,
        "forbidden_remote_host": "api.zotero.org",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-write-ready", action="store_true")
    args = parser.parse_args()
    status_payload = build_status()
    print(json.dumps(status_payload, ensure_ascii=False, indent=2))
    if args.require_write_ready and not status_payload["local_write_ready"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
