from __future__ import annotations

import json

from zotero_lit.model import RawRecord
from zotero_lit.zotero_local import LocalFetchResult, LocalZoteroError
from zotero_lit.zotero_obsidian_sync import main


def _fetch_result() -> LocalFetchResult:
    return LocalFetchResult(
        records=[
            RawRecord(
                data={
                    "zotero_key": "LOCAL123",
                    "item_type": "journalArticle",
                    "title": "Local Zotero Paper",
                    "creators": [
                        {
                            "creatorType": "author",
                            "firstName": "Ada",
                            "lastName": "Lovelace",
                        }
                    ],
                    "authors": ["Ada Lovelace"],
                    "doi": "10.1000/local",
                    "topics": ["agent debugging"],
                    "annotations": [
                        {
                            "key": "ANN1",
                            "attachment_key": "PDF1",
                            "type": "highlight",
                            "text": "Local highlight",
                            "comment": "",
                            "page_label": "1",
                            "sort_index": "00001",
                            "zotero_uri": "zotero://open-pdf/library/items/PDF1?page=1&annotation=ANN1",
                        }
                    ],
                    "attachments": [],
                    "notes": [],
                    "tags": [{"name": "agent debugging", "source": "manual"}],
                    "collections": [],
                    "collection_keys": [],
                },
                source_path="zotero://select/library/items/LOCAL123",
                source_format="zotero",
            )
        ],
        summary={
            "items": 1,
            "attachments": 0,
            "notes": 0,
            "annotations": 1,
            "collection": None,
        },
    )


def test_cli_defaults_to_dry_run_and_apply_is_explicit(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(
        "zotero_lit.zotero_obsidian_sync.fetch_local_records",
        lambda **kwargs: _fetch_result(),
    )
    vault = tmp_path / "Vault"

    assert main(["--vault", str(vault)]) == 0
    dry_run = json.loads(capsys.readouterr().out)
    assert dry_run["mode"] == "dry-run"
    assert dry_run["source"]["adapter"] == "pyzotero-local"
    assert dry_run["source"]["annotations"] == 1
    assert dry_run["obsidian"]["counts"]["add"] == 5
    assert not vault.exists()

    assert main(["--vault", str(vault), "--apply"]) == 0
    applied = json.loads(capsys.readouterr().out)
    assert applied["mode"] == "apply"
    assert applied["obsidian"]["applied"] is True
    paper = vault / "10 文献" / "Local Zotero Paper.md"
    note = paper.read_text(encoding="utf-8")
    assert "Local highlight" not in note
    assert "## 阅读批注概览" in note
    assert "共 1 条：highlight 1" in note
    assert "[在 Zotero PDF 中打开]" in note


def test_cli_reports_local_api_error_without_writing(tmp_path, capsys, monkeypatch):
    def fail(**kwargs):
        raise LocalZoteroError("connection refused")

    monkeypatch.setattr("zotero_lit.zotero_obsidian_sync.fetch_local_records", fail)
    vault = tmp_path / "Vault"

    assert main(["--vault", str(vault)]) == 3
    output = json.loads(capsys.readouterr().out)
    assert output["error"]["code"] == "zotero_local_api_unavailable"
    assert "Allow other applications" in output["error"]["hint"]
    assert not vault.exists()
