from __future__ import annotations

import json
from pathlib import Path
from zipfile import ZipFile

from scripts.build_zotero_bridge import build


ROOT = Path(__file__).parents[1]
SOURCE = ROOT / "zotero-plugin" / "paperclean-bridge"


def test_bridge_is_narrow_and_has_no_remote_or_eval_surface() -> None:
    source = (SOURCE / "bootstrap.js").read_text(encoding="utf-8")

    assert 'register("/ping"' in source
    assert 'register("/ingest"' in source
    assert 'register("/verify"' in source
    assert "linkFromFile" in source
    assert 'const LINKED_ROOT = "/Users/cyx/Documents/ZoteroLinkedPapers"' in source
    assert "pdfSha256 does not match" in source
    assert "nsICryptoHash" in source
    assert "await Zotero.initializationPromise" in source
    assert "before.fields = {}" in source
    assert "Object.entries(before.fields || {})" in source
    assert source.count("await attachment.getFilePathAsync()") == 2
    assert "attachment.attachmentPath" not in source
    assert "api.zotero.org" not in source
    assert "new Function" not in source
    assert "eval(" not in source
    assert "importFromFile" not in source
    assert "eraseTx" in source  # create/attachment failure rollback only; no delete endpoint


def test_bridge_xpi_build_is_deterministic_and_minimal(tmp_path: Path) -> None:
    first = build(tmp_path / "first.xpi")
    second = build(tmp_path / "second.xpi")

    assert first.read_bytes() == second.read_bytes()
    with ZipFile(first) as archive:
        assert archive.namelist() == ["manifest.json", "bootstrap.js"]
        manifest = json.loads(archive.read("manifest.json"))
    assert manifest["applications"]["zotero"]["strict_min_version"] == "7.0"
    assert manifest["applications"]["zotero"]["strict_max_version"] == "10.0.*"
    assert manifest["applications"]["zotero"]["update_url"].startswith("https://127.0.0.1:")
