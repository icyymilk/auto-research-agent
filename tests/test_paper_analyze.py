from __future__ import annotations

import json
from pathlib import Path

import pymupdf
import pytest

from zotero_lit.model import RawRecord
from zotero_lit.paper_analysis import PaperAnalysisError
from zotero_lit.paper_analyze import analyze_local_paper, scope_records_to_vault
from zotero_lit.zotero_local import LocalFetchResult


def _pdf(path: Path) -> Path:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "A complete paper body.")
    document.save(path)
    document.close()
    return path


def _fetch_result(pdf: Path) -> LocalFetchResult:
    return LocalFetchResult(
        records=[
            RawRecord(
                data={
                    "zotero_key": "PAPER1",
                    "item_type": "journalArticle",
                    "title": "Selected Paper",
                    "creators": [],
                    "attachments": [
                        {
                            "key": "PDF1",
                            "kind": "pdf",
                            "filename": pdf.name,
                            "path": str(pdf),
                            "content_type": "application/pdf",
                        }
                    ],
                    "notes": [],
                    "annotations": [],
                    "tags": [],
                    "topics": [],
                    "collections": [],
                },
                source_path="zotero://select/library/items/PAPER1",
                source_format="zotero",
            )
        ],
        summary={
            "items": 1,
            "attachments": 1,
            "notes": 0,
            "annotations": 0,
            "collection": None,
        },
    )


def test_analyze_cli_boundary_defaults_to_source_check(
    tmp_path: Path,
    monkeypatch,
):
    pdf = _pdf(tmp_path / "paper.pdf")
    monkeypatch.setattr(
        "zotero_lit.paper_analyze.fetch_local_records",
        lambda **kwargs: _fetch_result(pdf),
    )
    vault = tmp_path / "Vault"

    output, status = analyze_local_paper(
        vault,
        zotero_key="PAPER1",
    )

    assert status == 0
    assert output["mode"] == "source-check"
    assert output["pdf_evidence"]["page_count"] == 1
    assert output["api_called"] is False
    assert output["vault_written"] is False
    assert not vault.exists()


def test_apply_requires_explicit_api_gate(tmp_path: Path):
    with pytest.raises(PaperAnalysisError, match="--run-api"):
        analyze_local_paper(
            tmp_path / "Vault",
            zotero_key="PAPER1",
            apply=True,
        )


def test_single_paper_analysis_reuses_existing_vault_scope(tmp_path: Path):
    vault = tmp_path / "Vault"
    papers = vault / "10 文献"
    papers.mkdir(parents=True)
    (papers / "Existing.md").write_text(
        "---\nzotero-key: PAPER1\n---\n",
        encoding="utf-8",
    )
    manifest = vault / ".zotero-lit" / "manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(
        json.dumps(
            {
                "version": 1,
                "files": {
                    "10 文献/Existing.md": {"managed_hash": "test"}
                },
            }
        ),
        encoding="utf-8",
    )
    records = [
        type("Record", (), {"fact": {"zotero_key": "PAPER1"}})(),
        type("Record", (), {"fact": {"zotero_key": "PAPER2"}})(),
        type("Record", (), {"fact": {"zotero_key": "PAPER3"}})(),
    ]

    scoped = scope_records_to_vault(
        records,
        vault,
        selected_key="PAPER2",
    )

    assert [record.fact["zotero_key"] for record in scoped] == [
        "PAPER1",
        "PAPER2",
    ]
