from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

import pytest

from zotero_lit.local_ingest import (
    BridgeError,
    BridgeRejected,
    IngestPaper,
    IngestRequest,
    LocalIngestBridgeClient,
    apply_plan,
    build_parser,
    build_plan,
    format_library_title,
    load_input,
    main,
    run_ingest,
    verify_receipt,
)
from zotero_lit.model import NormalizedRecord


def _pdf(path: Path, body: bytes = b"test-pdf") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"%PDF-1.7\n" + body)
    return path


def _record(
    *,
    key: str = "PARENT1",
    title: str = "Existing Paper",
    doi: str | None = "10.1000/existing",
    collections: list[str] | None = None,
    collection_keys: list[str] | None = None,
    attachments: list[dict] | None = None,
) -> NormalizedRecord:
    return NormalizedRecord(
        id=f"zotero:{key}",
        fact={
            "zotero_key": key,
            "item_type": "conferencePaper",
            "title": title,
            "doi": doi,
            "url": None,
            "extra": None,
            "creators": [{"creator_type": "author", "given": "Ada", "family": "Lovelace"}],
            "publication_title": "ICLR",
            "date": "2026",
            "year": 2026,
        },
        management={
            "zotero_collections": collections or [],
            "zotero_collection_keys": collection_keys or [],
            "attachments": attachments or [],
        },
    )


def _paper(pdf_path: Path | None = None, **overrides) -> IngestPaper:
    data = {
        "paper_id": "paper-1",
        "title": "Existing Paper",
        "year": 2026,
        "venue": "ICLR",
        "publication_status": "conference",
        "doi": "10.1000/existing",
        "creators": [{"given": "Ada", "family": "Lovelace", "creator_type": "author"}],
        "pdf_path": str(pdf_path) if pdf_path else None,
    }
    data.update(overrides)
    return IngestPaper(**data)


def test_format_library_title_replaces_old_prefix_without_stacking() -> None:
    assert format_library_title(2026, "ICLR", "Paper") == "【2026 ICLR】Paper"
    assert format_library_title(2025, "arXiv", "【2024 NeurIPS】Paper") == "【2025 arXiv】Paper"


def test_load_input_defaults_missing_venue_to_arxiv(tmp_path: Path) -> None:
    source = tmp_path / "papers.json"
    source.write_text(
        json.dumps(
            {
                "collection": "多目标优化问题",
                "linked_root": "/Users/cyx/Documents/ZoteroLinkedPapers/test-batch",
                "papers": [
                    {
                        "paper_id": "a",
                        "title": "A Preprint",
                        "year": 2026,
                        "arxiv_id": "2601.00001",
                        "publication_status": "preprint",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    request = load_input(source)

    assert request.papers[0].venue == "arXiv"
    assert request.papers[0].item_type == "preprint"


def test_load_input_rejects_linked_root_outside_fixed_local_store(tmp_path: Path) -> None:
    source = tmp_path / "papers.json"
    source.write_text(
        json.dumps(
            {
                "linked_root": str(tmp_path),
                "papers": [{"paper_id": "a", "title": "A", "year": 2026}],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="linked_root must stay under"):
        load_input(source)


def test_load_input_rejects_duplicate_candidate_identity(tmp_path: Path) -> None:
    source = tmp_path / "papers.json"
    source.write_text(
        json.dumps(
            {
                "papers": [
                    {
                        "paper_id": "a",
                        "title": "Same Paper",
                        "year": 2026,
                        "arxiv_id": "2601.00001v1",
                        "creators": [{"family": "Chen"}],
                    },
                    {
                        "paper_id": "b",
                        "title": "Same Paper!",
                        "year": 2026,
                        "arxiv_id": "arXiv: 2601.00001v2",
                        "creators": [{"family": "Chen"}],
                    },
                ]
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplicate candidate papers"):
        load_input(source)


def test_load_input_rejects_duplicate_title_when_authors_missing(tmp_path: Path) -> None:
    source = tmp_path / "papers.json"
    source.write_text(
        json.dumps(
            {
                "papers": [
                    {"paper_id": "a", "title": "Same Paper", "year": 2026},
                    {"paper_id": "b", "title": "Same Paper!", "year": 2026},
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate candidate papers"):
        load_input(source)


def test_load_input_rejects_unknown_schema_version(tmp_path: Path) -> None:
    source = tmp_path / "papers.json"
    source.write_text(
        json.dumps(
            {
                "schema_version": "paperclean.local-ingest-input.v0",
                "papers": [{"paper_id": "a", "title": "A", "year": 2026}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="local-ingest-input.v1"):
        load_input(source)


def test_invalid_doi_is_rejected() -> None:
    with pytest.raises(ValueError, match="doi is invalid"):
        _paper(doi="not-a-doi")


def test_preview_reuses_by_doi_adds_collection_prefix_and_linked_pdf(tmp_path: Path) -> None:
    pdf = _pdf(tmp_path / "linked" / "paper.pdf")
    paper = _paper(pdf)

    plan = build_plan(
        [paper],
        collection_name="多目标优化问题",
        linked_root=tmp_path / "linked",
        records=[_record()],
        collections=[{"key": "BGF4D8T9", "name": "多目标优化问题"}],
    )

    item = plan["items"][0]
    assert item["action"] == "reuse"
    assert item["parent_key"] == "PARENT1"
    assert item["desired_title"] == "【2026 ICLR】Existing Paper"
    assert item["collection_action"] == "add"
    assert item["pdf"]["action"] == "link"
    assert item["pdf"]["sha256"] == hashlib.sha256(pdf.read_bytes()).hexdigest()
    assert plan["artifact_hash"]


def test_preview_detects_prefixed_title_duplicate(tmp_path: Path) -> None:
    paper = _paper(doi=None)
    record = _record(title="【2025 NeurIPS】Existing Paper", doi=None)

    plan = build_plan(
        [paper],
        collection_name="多目标优化问题",
        linked_root=tmp_path,
        records=[record],
        collections=[{"key": "COLL", "name": "多目标优化问题"}],
    )

    assert plan["items"][0]["action"] == "reuse"
    assert plan["items"][0]["matched_by"] == "title_author"


@pytest.mark.parametrize("bad_body", [b"not pdf", b""])
def test_preview_blocks_invalid_pdf(tmp_path: Path, bad_body: bytes) -> None:
    path = tmp_path / "linked" / "paper.pdf"
    path.parent.mkdir(parents=True)
    path.write_bytes(bad_body)

    plan = build_plan(
        [_paper(path)],
        collection_name="多目标优化问题",
        linked_root=tmp_path / "linked",
        records=[],
        collections=[{"key": "COLL", "name": "多目标优化问题"}],
    )

    assert plan["items"][0]["action"] == "conflict"
    assert plan["items"][0]["pdf"]["status"] == "failed"


def test_preview_blocks_pdf_outside_linked_root(tmp_path: Path) -> None:
    outside = _pdf(tmp_path / "outside.pdf")
    (tmp_path / "linked").mkdir()

    plan = build_plan(
        [_paper(outside)],
        collection_name="多目标优化问题",
        linked_root=tmp_path / "linked",
        records=[],
        collections=[{"key": "COLL", "name": "多目标优化问题"}],
    )

    assert plan["items"][0]["action"] == "conflict"
    assert "linked root" in plan["items"][0]["reason"]


class FakeBridge:
    def __init__(self) -> None:
        self.requests: list[dict] = []

    def ping(self) -> dict:
        return {"bridgeVersion": "1.0.0", "zoteroVersion": "9.0.6"}

    def ingest(self, payload: dict) -> dict:
        self.requests.append(payload)
        return {
            "parentKey": payload.get("parentKey") or "NEWPARENT",
            "parentCreated": not bool(payload.get("parentKey")),
            "updatedFields": ["title"],
            "collectionAdded": True,
            "attachment": {"status": "linked", "key": "PDFKEY"} if payload.get("pdfPath") else None,
        }


def test_apply_requires_exact_hash_and_uses_only_safe_items(tmp_path: Path) -> None:
    pdf = _pdf(tmp_path / "linked" / "paper.pdf")
    plan = build_plan(
        [_paper(pdf)],
        collection_name="多目标优化问题",
        linked_root=tmp_path / "linked",
        records=[],
        collections=[{"key": "COLL", "name": "多目标优化问题"}],
    )
    bridge = FakeBridge()

    with pytest.raises(ValueError, match="STALE_APPROVAL"):
        apply_plan(plan, approved_hash="wrong", bridge=bridge, current_plan=plan)

    receipt = apply_plan(plan, approved_hash=plan["artifact_hash"], bridge=bridge, current_plan=plan)

    assert receipt["summary"] == {"created": 1, "reused": 0, "skipped": 0, "conflicts": 0, "failed": 0}
    assert bridge.requests[0]["collectionKey"] == "COLL"
    assert bridge.requests[0]["pdfPath"] == str(pdf.resolve())
    assert bridge.requests[0]["fields"]["title"] == "【2026 ICLR】Existing Paper"


def test_apply_refuses_when_current_preview_changed(tmp_path: Path) -> None:
    plan = build_plan(
        [_paper()],
        collection_name="多目标优化问题",
        linked_root=tmp_path,
        records=[],
        collections=[{"key": "COLL", "name": "多目标优化问题"}],
    )
    changed = json.loads(json.dumps(plan))
    changed["items"][0]["action"] = "skip"
    changed["artifact_hash"] = "changed"

    with pytest.raises(ValueError, match="STALE_PLAN"):
        apply_plan(plan, approved_hash=plan["artifact_hash"], bridge=FakeBridge(), current_plan=changed)


def test_apply_reports_conflict_separately_and_no_side_effects(tmp_path: Path) -> None:
    plan = build_plan(
        [_paper(doi="10.1000/different")],
        linked_root=tmp_path,
        records=[_record()],
        collections=[{"key": "COLL", "name": "多目标优化问题"}],
    )
    # Force a conservative title/author identity conflict with different DOI.
    assert plan["items"][0]["action"] == "conflict"
    receipt = apply_plan(plan, approved_hash=plan["artifact_hash"], bridge=FakeBridge(), current_plan=plan)
    assert receipt["summary"]["conflicts"] == 1
    assert receipt["summary"]["skipped"] == 0
    assert receipt["side_effects"] == "none"


def test_strong_identifier_match_rejects_different_title_body(tmp_path: Path) -> None:
    plan = build_plan(
        [_paper(title="Different Paper")],
        linked_root=tmp_path,
        records=[_record()],
        collections=[{"key": "COLL", "name": "多目标优化问题"}],
    )
    assert plan["items"][0]["action"] == "conflict"
    assert "different title body" in plan["items"][0]["reason"]


def test_verify_checks_exact_keys_collection_title_and_link_path(tmp_path: Path) -> None:
    pdf = _pdf(tmp_path / "linked" / "paper.pdf")
    plan = build_plan(
        [_paper(pdf)],
        collection_name="多目标优化问题",
        linked_root=tmp_path / "linked",
        records=[],
        collections=[{"key": "COLL", "name": "多目标优化问题"}],
    )
    # Use the actual requested name in the plan for this isolated test.
    plan["collection"]["name"] = "多目标优化问题"
    receipt = {
        "schema_version": "paperclean.local-ingest-receipt.v1",
        "artifact_hash": plan["artifact_hash"],
        "results": [
            {"paper_id": "paper-1", "status": "created", "parent_key": "PARENT1", "attachment_key": "PDF1"}
        ],
    }
    record = _record(
        title="【2026 ICLR】Existing Paper",
        collections=["多目标优化问题"],
        collection_keys=["COLL"],
        attachments=[
            {
                "key": "PDF1",
                "kind": "pdf",
                "link_mode": "linked_file",
                "path": str(pdf.resolve()),
            }
        ],
    )

    result = verify_receipt(
        plan,
        receipt,
        records=[record],
        bridge_items={
            "PARENT1": {
                "parentKey": "PARENT1",
                "collectionKeys": ["COLL"],
                "attachments": record.management["attachments"],
            }
        },
    )

    assert result == {
        "schema_version": "paperclean.local-ingest-verify.v1",
        "verified": 1,
        "total": 1,
        "failures": [],
    }


def test_verify_detects_linked_pdf_content_change(tmp_path: Path) -> None:
    pdf = _pdf(tmp_path / "linked" / "paper.pdf")
    plan = build_plan(
        [_paper(pdf)],
        linked_root=tmp_path / "linked",
        records=[],
        collections=[{"key": "COLL", "name": "多目标优化问题"}],
    )
    receipt = {
        "schema_version": "paperclean.local-ingest-receipt.v1",
        "artifact_hash": plan["artifact_hash"],
        "results": [
            {"paper_id": "paper-1", "status": "created", "parent_key": "PARENT1", "attachment_key": "PDF1"}
        ],
    }
    pdf.write_bytes(b"%PDF-1.7\nchanged")
    record = _record(title="【2026 ICLR】Existing Paper", collection_keys=["COLL"])
    result = verify_receipt(
        plan,
        receipt,
        records=[record],
        bridge_items={
            "PARENT1": {
                "parentKey": "PARENT1",
                "collectionKeys": ["COLL"],
                "attachments": [
                    {
                        "key": "PDF1",
                        "content_type": "application/pdf",
                        "link_mode": "linked_file",
                        "path": str(pdf.resolve()),
                    }
                ],
            }
        },
    )

    assert result["verified"] == 0
    assert result["failures"][0]["field"] == "linked_pdf_hash"


def test_verify_includes_existing_skip_item(tmp_path: Path) -> None:
    plan = build_plan(
        [_paper()],
        linked_root=tmp_path,
        records=[
            _record(
                title="【2026 ICLR】Existing Paper",
                collection_keys=["COLL"],
            )
        ],
        collections=[{"key": "COLL", "name": "多目标优化问题"}],
    )
    assert plan["items"][0]["action"] == "skip"
    receipt = apply_plan(plan, approved_hash=plan["artifact_hash"], bridge=FakeBridge(), current_plan=plan)
    result = verify_receipt(
        plan,
        receipt,
        records=[_record(title="【2026 ICLR】Existing Paper", collection_keys=["COLL"])],
        bridge_items={
            "PARENT1": {"parentKey": "PARENT1", "collectionKeys": ["COLL"], "attachments": []}
        },
    )
    assert result == {
        "schema_version": "paperclean.local-ingest-verify.v1",
        "verified": 1,
        "total": 1,
        "failures": [],
    }


def test_one_command_ingest_writes_internal_evidence_and_compact_summary(tmp_path: Path) -> None:
    request = IngestRequest(
        linked_root="/Users/cyx/Documents/ZoteroLinkedPapers/test-batch",
        papers=[_paper()],
    )
    applied: list[str] = []

    def builder(papers, *, collection_name, linked_root):
        return build_plan(
            papers,
            collection_name=collection_name,
            linked_root=tmp_path,
            records=[],
            collections=[{"key": "COLL", "name": "多目标优化问题"}],
        )

    def applier(plan, *, approved_hash):
        applied.append(approved_hash)
        return apply_plan(
            plan,
            approved_hash=approved_hash,
            bridge=FakeBridge(),
            current_plan=plan,
        )

    def verifier(plan, receipt):
        return {
            "schema_version": "paperclean.local-ingest-verify.v1",
            "verified": 1,
            "total": 1,
            "failures": [],
        }

    result = run_ingest(
        request,
        artifacts_root=tmp_path / "artifacts",
        plan_builder=builder,
        apply_runner=applier,
        verify_runner=verifier,
    )

    assert result["schema_version"] == "paperclean.local-ingest-run.v1"
    assert result["status"] == "ok"
    assert result["summary"] == {
        "created": 1,
        "reused": 0,
        "skipped": 0,
        "conflicts": 0,
        "failed": 0,
    }
    assert result["verify"] == {"verified": 1, "total": 1, "failures": []}
    assert result["api_key_required"] is False
    assert applied == [result["artifact_hash"]]
    assert set(result["artifacts"]) == {"plan", "receipt", "verify"}
    assert all(Path(path).is_file() for path in result["artifacts"].values())
    assert Path(result["artifacts"]["plan"]).parent.parent == (tmp_path / "artifacts").resolve()


def test_one_command_ingest_reports_conflicts_as_partial(tmp_path: Path) -> None:
    request = IngestRequest(
        linked_root="/Users/cyx/Documents/ZoteroLinkedPapers/test-batch",
        papers=[_paper(doi="10.1000/different")],
    )

    def builder(papers, *, collection_name, linked_root):
        return build_plan(
            papers,
            collection_name=collection_name,
            linked_root=tmp_path,
            records=[_record()],
            collections=[{"key": "COLL", "name": "多目标优化问题"}],
        )

    def applier(plan, *, approved_hash):
        return apply_plan(
            plan,
            approved_hash=approved_hash,
            bridge=FakeBridge(),
            current_plan=plan,
        )

    result = run_ingest(
        request,
        artifacts_root=tmp_path / "artifacts",
        plan_builder=builder,
        apply_runner=applier,
        verify_runner=lambda plan, receipt: {
            "schema_version": "paperclean.local-ingest-verify.v1",
            "verified": 0,
            "total": 0,
            "failures": [],
        },
    )

    assert result["status"] == "partial"
    assert result["summary"]["conflicts"] == 1
    assert result["issues"] == [
        {
            "paper_id": "paper-1",
            "status": "conflict",
            "reason": "matched item has a different DOI",
            "write_outcome": None,
        }
    ]


def test_parser_exposes_one_command_ingest_without_approval_hash() -> None:
    args = build_parser().parse_args(["ingest", "--input", "papers.json"])

    assert args.command == "ingest"
    assert args.input == "papers.json"
    assert args.artifacts is None
    assert not hasattr(args, "approved_hash")


def test_one_command_ingest_keeps_error_evidence(tmp_path: Path) -> None:
    request = IngestRequest(
        linked_root="/Users/cyx/Documents/ZoteroLinkedPapers/test-batch",
        papers=[_paper()],
    )

    with pytest.raises(RuntimeError, match="evidence:"):
        run_ingest(
            request,
            artifacts_root=tmp_path / "artifacts",
            plan_builder=lambda *args, **kwargs: (_ for _ in ()).throw(ValueError("collection missing")),
        )

    errors = list((tmp_path / "artifacts").glob("*/error.json"))
    assert len(errors) == 1
    payload = json.loads(errors[0].read_text(encoding="utf-8"))
    assert payload["status"] == "failed"
    assert payload["error"] == "collection missing"


def test_one_command_cli_returns_nonzero_for_partial_result(tmp_path: Path, monkeypatch, capsys) -> None:
    source = tmp_path / "papers.json"
    source.write_text(
        json.dumps(
            {
                "linked_root": "/Users/cyx/Documents/ZoteroLinkedPapers/test-batch",
                "papers": [{"paper_id": "a", "title": "A", "year": 2026}],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "zotero_lit.local_ingest.run_ingest",
        lambda request, artifacts_root=None: {"status": "partial", "summary": {"conflicts": 1}},
    )

    assert main(["ingest", "--input", str(source)]) == 6
    assert json.loads(capsys.readouterr().out)["status"] == "partial"


def test_loopback_client_bypasses_environment_proxy(monkeypatch) -> None:
    calls: list[tuple] = []

    class Response:
        status = 200

        def read(self):
            return b'{"ok":true,"result":{"bridgeVersion":"1.0.0"}}'

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    class Opener:
        def open(self, request, timeout):
            calls.append((request.full_url, request.get_header("Zotero-allowed-request"), timeout))
            return Response()

    client = LocalIngestBridgeClient(opener=Opener())

    assert client.ping()["bridgeVersion"] == "1.0.0"
    assert calls == [("http://127.0.0.1:23119/paperclean-bridge/ping", "1", 5.0)]


def test_bridge_error_does_not_expose_request_payload() -> None:
    class Opener:
        def open(self, request, timeout):
            raise OSError("connection refused")

    client = LocalIngestBridgeClient(opener=Opener())

    with pytest.raises(BridgeError, match="unavailable") as exc:
        client.ingest({"secret": "must-not-appear"})
    assert "must-not-appear" not in str(exc.value)


def test_bridge_http_rejection_preserves_explicit_reason() -> None:
    class Opener:
        def open(self, request, timeout):
            raise __import__("urllib.error").error.HTTPError(
                request.full_url,
                409,
                "Conflict",
                {},
                io.BytesIO(b'{"ok":false,"error":"STALE_PARENT"}'),
            )

    with pytest.raises(BridgeRejected, match="STALE_PARENT"):
        LocalIngestBridgeClient(opener=Opener()).ingest({"paperID": "p"})
