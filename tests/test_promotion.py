from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from zotero_lit.agent_api.cli import main
from zotero_lit.agent_api.contracts import CandidatePaper
from zotero_lit.agent_api.errors import AgentError, ErrorCode, to_typed_error
from zotero_lit.agent_api.promotion import (
    candidate_to_zotero_item,
    load_candidates,
    promotion_apply,
    promotion_preview,
    promotion_verify,
)
from zotero_lit.model import NormalizedRecord
from zotero_lit.zotero_local import LocalZoteroError


class FakeZoteroClient:
    def __init__(self) -> None:
        self.created: list[dict] = []
        self.updated: list[dict] = []
        self._items: dict[str, dict] = {}

    def create_items(self, items):
        successful: dict[str, dict] = {}
        for index, item in enumerate(items):
            key = f"NEW{len(self.created) + 1:03d}"
            self.created.append({"key": key, **item})
            self._items[key] = {"key": key, "version": 1, **item}
            successful[str(index)] = {"key": key, "version": 1}
        return {"response": {"body": {"successful": successful, "failed": {}}}}

    def get_items(self, keys):
        return {"response": {"body": [self._items[k] for k in keys if k in self._items]}}

    def update_items(self, payloads):
        self.updated.extend(payloads)
        for payload in payloads:
            current = self._items.get(payload["key"])
            if current is not None:
                current.update({k: v for k, v in payload.items() if k not in ("key", "version")})


def _record(
    key: str,
    *,
    title: str,
    doi: str | None = None,
    family: str = "Vaswani",
    venue: str | None = None,
) -> NormalizedRecord:
    return NormalizedRecord(
        id=f"rec-{key}",
        fact={
            "zotero_key": key,
            "title": title,
            "doi": doi,
            "creators": [{"family": family, "given": "A"}],
            "publication_title": venue,
        },
        management={},
    )


def _candidate(
    cid: str,
    *,
    title: str | None = None,
    doi: str | None = None,
    arxiv_url: str | None = None,
    zotero_key: str | None = None,
    venue: str | None = None,
    creators: list[dict] | None = None,
) -> CandidatePaper:
    return CandidatePaper(
        candidate_id=cid,
        title=title,
        doi=doi,
        arxiv_url=arxiv_url,
        zotero_key=zotero_key,
        venue=venue,
        creators=creators or [{"family": "Vaswani", "given": "A"}],
    )


def test_preview_creates_create_skip_conflict() -> None:
    records = [
        _record("KEYA", title="Existing Paper", doi="10.1/existing", family="Smith", venue="Same Venue"),
        _record("KEYD1", title="Dup One", doi="10.dup/1", family="A"),
        _record("KEYD2", title="Dup Two", doi="10.dup/1", family="B"),
    ]
    candidates = [
        _candidate(
            "c1",
            zotero_key="KEYA",
            title="Existing Paper",
            doi="10.1/existing",
            venue="Same Venue",
            creators=[{"family": "Smith", "given": "J"}],
        ),
        _candidate("c2", title="Brand New Paper", doi="10.9/new"),
        _candidate("c3", title="Dup Paper", doi="10.dup/1"),
    ]
    plan = promotion_preview(candidates, records=records)
    by_id = {item.candidate_id: item for item in plan.items}
    assert by_id["c1"].action == "skip"
    assert by_id["c2"].action == "create"
    assert by_id["c2"].vault_diff.action == "create"
    assert by_id["c3"].action == "conflict"
    assert plan.stats == {"skip": 1, "create": 1, "conflict": 1}
    assert plan.artifact_hash
    assert plan.input_hash
    assert any(w.code == "identity_ambiguous" for w in plan.warnings)


def test_preview_doi_conflict_is_conflict_not_update() -> None:
    records = [_record("KEYC", title="Conflict Paper", doi="10.30/library", family="Lee", venue="V")]
    candidates = [
        _candidate("c1", title="Conflict Paper", doi="10.31/candidate", creators=[{"family": "Lee", "given": "M"}])
    ]
    plan = promotion_preview(candidates, records=records)
    item = plan.items[0]
    assert item.action == "conflict"
    assert item.zotero_diff.action == "conflict"
    assert any(w.code == "identity_ambiguous" for w in plan.warnings)


def test_preview_zotero_key_match_doi_conflict_is_conflict() -> None:
    records = [_record("KEYD", title="Keyed Paper", doi="10.32/library")]
    candidates = [_candidate("c1", zotero_key="KEYD", title="Keyed Paper", doi="10.33/candidate")]
    plan = promotion_preview(candidates, records=records)
    item = plan.items[0]
    assert item.action == "conflict"
    assert item.zotero_diff.reason.startswith("DOI differs")


def test_preview_does_not_overwrite_nonempty_venue() -> None:
    records = [_record("KEY1", title="Paper", doi="10.1/same", venue="Existing Venue")]
    candidate = _candidate("c1", title="Paper", doi="10.1/same", venue="Different Venue")

    plan = promotion_preview([candidate], records=records)

    assert plan.items[0].action == "skip"
    assert plan.items[0].zotero_diff.payload_fields == []


def test_preview_fills_empty_venue() -> None:
    records = [_record("KEY1", title="Paper", doi="10.1/same", venue=None)]
    candidate = _candidate("c1", title="Paper", doi="10.1/same", venue="Known Venue")

    plan = promotion_preview([candidate], records=records)

    assert plan.items[0].action == "update"
    assert plan.items[0].zotero_diff.payload_fields == ["publicationTitle"]


def test_preview_update_when_field_is_empty() -> None:
    records = [_record("KEYU", title="Update Paper", doi="10.7/u", venue=None, family="Lee")]
    candidates = [
        _candidate(
            "c1",
            zotero_key="KEYU",
            title="Update Paper",
            doi="10.7/u",
            venue="New Venue",
            creators=[{"family": "Lee", "given": "M"}],
        )
    ]
    plan = promotion_preview(candidates, records=records)
    item = plan.items[0]
    assert item.action == "update"
    assert item.matched_zotero_key == "KEYU"
    assert item.zotero_diff.payload_fields == ["publicationTitle"]
    assert item.vault_diff.action == "update"


def test_artifact_hash_stable_across_runs() -> None:
    candidates = [_candidate("c1", title="Stable Paper", doi="10.5/stable")]
    p1 = promotion_preview(candidates, records=[])
    p2 = promotion_preview(candidates, records=[])
    assert p1.operation_id != p2.operation_id
    assert p1.input_hash == p2.input_hash
    assert p1.artifact_hash == p2.artifact_hash


def test_apply_creates_and_builds_receipt() -> None:
    candidates = [_candidate("c1", title="Apply Paper", doi="10.8/apply")]
    plan = promotion_preview(candidates, records=[])
    client = FakeZoteroClient()
    receipt = promotion_apply(
        plan,
        approved_artifact_hash=plan.artifact_hash,
        idempotency_key="apply-test-1",
        zotero_client=client,
        records=[],
    )
    assert len(client.created) == 1
    assert receipt.result_summary["created"] == ["NEW001"]
    assert receipt.result_summary["skipped"] == 0
    assert receipt.side_effects == "applied"
    assert receipt.idempotency_key == "apply-test-1"
    assert receipt.approved_artifact_hash == plan.artifact_hash


def test_apply_ambiguous_create_outcome_raises() -> None:
    class AmbiguousClient:
        def create_items(self, items):
            return {"response": {"body": {"successful": {}, "failed": {"0": {"code": 400}}}}}

    candidates = [_candidate("c1", title="Ambiguous Paper", doi="10.16/amb")]
    plan = promotion_preview(candidates, records=[])
    with pytest.raises(AgentError) as exc:
        promotion_apply(
            plan,
            approved_artifact_hash=plan.artifact_hash,
            idempotency_key="amb-1",
            zotero_client=AmbiguousClient(),
            records=[],
        )
    assert exc.value.code == ErrorCode.WRITE_OUTCOME_AMBIGUOUS
    assert to_typed_error(exc.value).side_effects_may_have_occurred is True
    assert to_typed_error(exc.value).safe_to_retry is False


def test_apply_rejects_stale_approval() -> None:
    candidates = [_candidate("c1", title="Stale Paper", doi="10.6/stale")]
    plan = promotion_preview(candidates, records=[])
    with pytest.raises(AgentError) as exc:
        promotion_apply(
            plan,
            approved_artifact_hash="wrong-hash",
            idempotency_key="k",
            zotero_client=FakeZoteroClient(),
            records=[],
        )
    assert exc.value.code == ErrorCode.STALE_APPROVAL


def test_repromotion_is_idempotent_by_reresolution() -> None:
    candidates = [_candidate("c1", title="Idem Paper", doi="10.11/idem")]
    plan1 = promotion_preview(candidates, records=[])
    client = FakeZoteroClient()
    promotion_apply(plan1, approved_artifact_hash=plan1.artifact_hash, idempotency_key="idem-1", zotero_client=client, records=[])
    assert len(client.created) == 1
    created_key = client.created[0]["key"]

    records_after = [_record(created_key, title="Idem Paper", doi="10.11/idem")]
    plan2 = promotion_preview(candidates, records=records_after)
    assert plan2.items[0].action == "skip"

    client2 = FakeZoteroClient()
    receipt = promotion_apply(
        plan2,
        approved_artifact_hash=plan2.artifact_hash,
        idempotency_key="idem-1",
        zotero_client=client2,
        records=records_after,
    )
    assert len(client2.created) == 0
    assert receipt.result_summary["created"] == []
    assert receipt.result_summary["skipped"] == 1


def test_reapplying_old_plan_after_create_is_stale() -> None:
    candidates = [_candidate("c1", title="Gate Paper", doi="10.12/gate")]
    plan1 = promotion_preview(candidates, records=[])
    client = FakeZoteroClient()
    promotion_apply(plan1, approved_artifact_hash=plan1.artifact_hash, idempotency_key="gate-1", zotero_client=client, records=[])
    created_key = client.created[0]["key"]
    records_after = [_record(created_key, title="Gate Paper", doi="10.12/gate")]
    with pytest.raises(AgentError) as exc:
        promotion_apply(
            plan1,
            approved_artifact_hash=plan1.artifact_hash,
            idempotency_key="gate-1",
            zotero_client=client,
            records=records_after,
        )
    assert exc.value.code == ErrorCode.STALE_APPROVAL


class MismatchTargetClient:
    library_id = "9999999"
    library_type = "group"

    def create_items(self, items):
        return {"response": {"body": {"successful": {}, "failed": {}}}}


class PatchFailClient:
    library_id = "0"
    library_type = "user"

    def get_items(self, keys):
        return {"response": {"body": [{"key": "KEYU", "version": 1, "DOI": None, "publicationTitle": "Old"}]}}

    def update_items(self, payloads):
        return {
            "mode": "per_item_patch",
            "count": 1,
            "results": [
                {
                    "request": {"url": "https://api.zotero.org/users/0/items/KEYU"},
                    "response": {"status_code": 412, "body_preview": None},
                    "error": {"type": "HTTPError", "message": "version conflict"},
                }
            ],
        }


def test_apply_update_failure_raises() -> None:
    records = [_record("KEYU", title="Upd Fail", doi=None, venue="Old")]
    candidates = [_candidate("c1", zotero_key="KEYU", title="Upd Fail", doi="10.34/new", venue="New")]
    plan = promotion_preview(candidates, records=records)
    assert plan.items[0].action == "update"
    with pytest.raises(AgentError) as exc:
        promotion_apply(
            plan,
            approved_artifact_hash=plan.artifact_hash,
            idempotency_key="uf-1",
            zotero_client=PatchFailClient(),
            records=records,
        )
    assert exc.value.code == ErrorCode.WRITE_VERIFICATION_FAILED
    assert to_typed_error(exc.value).side_effects_may_have_occurred is True


def test_apply_does_not_overwrite_nested_field_that_became_nonempty() -> None:
    records = [_record("KEYU", title="Race Safe", doi="10.8/race", venue=None)]
    candidate = _candidate(
        "c1",
        zotero_key="KEYU",
        title="Race Safe",
        doi="10.8/race",
        venue="Candidate Venue",
    )
    plan = promotion_preview([candidate], records=records)
    client = FakeZoteroClient()
    client._items["KEYU"] = {
        "key": "KEYU",
        "version": 2,
        "data": {"DOI": "10.8/race", "publicationTitle": "Human Venue"},
    }

    receipt = promotion_apply(
        plan,
        approved_artifact_hash=plan.artifact_hash,
        idempotency_key="race-safe-1",
        zotero_client=client,
        records=records,
    )

    assert client.updated == []
    assert receipt.result_summary["updated"] == []
    assert receipt.result_summary["skipped"] == 1


def test_apply_rejects_client_target_mismatch() -> None:
    candidates = [_candidate("c1", title="Mismatch Paper", doi="10.26/mm")]
    plan = promotion_preview(candidates, records=[])
    with pytest.raises(AgentError) as exc:
        promotion_apply(
            plan,
            approved_artifact_hash=plan.artifact_hash,
            idempotency_key="mm-1",
            zotero_client=MismatchTargetClient(),
            records=[],
        )
    assert exc.value.code == ErrorCode.INPUT_VALIDATION_ERROR
    assert "plan target" in exc.value.message


def test_cli_promotion_apply_rejects_mismatched_target(capsys, monkeypatch, tmp_path) -> None:
    records = [_record("KEY1", title="Existing", doi="10.27/existing", family="Lee")]
    monkeypatch.setattr("zotero_lit.agent_api.promotion._load_library", lambda **kw: records)
    candidates = [_candidate("c1", title="Existing", doi="10.27/existing", creators=[{"family": "Lee", "given": "M"}])]
    plan = promotion_preview(candidates, records=records)
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    assert main(
        [
            "promotion", "apply",
            "--plan", str(plan_file),
            "--approved-hash", plan.artifact_hash,
            "--idempotency-key", "cli-mm-1",
            "--library-id", "9999999",
            "--library-type", "group",
        ]
    ) == 4
    env = json.loads(capsys.readouterr().out)
    assert env["status"] == "failed"
    assert env["errors"][0]["code"] == "INPUT_VALIDATION_ERROR"


def test_cli_promotion_verify_rejects_mismatched_target(capsys, monkeypatch, tmp_path) -> None:
    candidates = [_candidate("c1", title="Verify MM", doi="10.28/vmm")]
    plan = promotion_preview(candidates, records=[])
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    monkeypatch.setattr("zotero_lit.agent_api.promotion._load_library", lambda **kw: [])
    assert main(
        ["promotion", "verify", "--plan", str(plan_file), "--library-id", "9999999", "--library-type", "group"]
    ) == 4
    env = json.loads(capsys.readouterr().out)
    assert env["status"] == "failed"
    assert env["errors"][0]["code"] == "INPUT_VALIDATION_ERROR"


def test_verify_success() -> None:
    candidates = [_candidate("c1", title="Verify Paper", doi="10.13/verify")]
    plan = promotion_preview(candidates, records=[])
    records = [_record("NEWV1", title="Verify Paper", doi="10.13/verify")]
    result = promotion_verify(plan, records=records)
    assert result["verified"] is True
    assert result["checked"] == 1
    assert result["failures"] == []


def test_verify_update_checks_field_values_success() -> None:
    records_before = [_record("KEYU", title="Verify Upd", doi="10.40/u", venue=None)]
    candidates = [_candidate("c1", zotero_key="KEYU", title="Verify Upd", doi="10.40/u", venue="New")]
    plan = promotion_preview(candidates, records=records_before)
    assert plan.items[0].action == "update"
    records_after = [_record("KEYU", title="Verify Upd", doi="10.40/u", venue="New")]
    result = promotion_verify(plan, records=records_after)
    assert result["verified"] is True
    assert result["checked"] == 1


def test_verify_update_detects_unwritten_field() -> None:
    records_before = [_record("KEYU", title="Verify Upd", doi="10.40/u", venue=None)]
    candidates = [_candidate("c1", zotero_key="KEYU", title="Verify Upd", doi="10.40/u", venue="New")]
    plan = promotion_preview(candidates, records=records_before)
    records_after = [_record("KEYU", title="Verify Upd", doi="10.40/u", venue=None)]
    with pytest.raises(AgentError) as exc:
        promotion_verify(plan, records=records_after)
    assert exc.value.code == ErrorCode.WRITE_VERIFICATION_FAILED
    context = exc.value.context["failures"]
    assert context[0]["field"] == "publicationTitle"
    assert context[0]["expected"] == "New"
    assert context[0]["actual"] == ""


def test_verify_failure_raises() -> None:
    candidates = [_candidate("c1", title="Verify Fail", doi="10.14/fail")]
    plan = promotion_preview(candidates, records=[])
    with pytest.raises(AgentError) as exc:
        promotion_verify(plan, records=[])
    assert exc.value.code == ErrorCode.WRITE_VERIFICATION_FAILED


def test_candidate_to_zotero_item() -> None:
    candidate = _candidate(
        "c1",
        title="Item Paper",
        doi="10.15/item",
        venue="NeurIPS",
        creators=[{"family": "Doe", "given": "Jane"}],
    )
    item = candidate_to_zotero_item(candidate)
    assert item["itemType"] == "journalArticle"
    assert item["title"] == "Item Paper"
    assert item["DOI"] == "10.15/item"
    assert item["publicationTitle"] == "NeurIPS"
    assert item["creators"] == [{"creatorType": "author", "firstName": "Jane", "lastName": "Doe"}]


def test_load_candidates(tmp_path) -> None:
    plain = tmp_path / "plain.json"
    plain.write_text(json.dumps([{"candidate_id": "c1", "title": "X"}]), encoding="utf-8")
    assert load_candidates(plain)[0].candidate_id == "c1"

    wrapped = tmp_path / "wrapped.json"
    wrapped.write_text(json.dumps({"candidates": [{"candidate_id": "c2", "title": "Y"}]}), encoding="utf-8")
    assert load_candidates(wrapped)[0].candidate_id == "c2"

    bad = tmp_path / "bad.json"
    bad.write_text("not json", encoding="utf-8")
    with pytest.raises(AgentError) as exc:
        load_candidates(bad)
    assert exc.value.code == ErrorCode.INPUT_VALIDATION_ERROR

    missing_id = tmp_path / "missing-id.json"
    missing_id.write_text(json.dumps([{"title": "no id"}]), encoding="utf-8")
    with pytest.raises(AgentError) as exc:
        load_candidates(missing_id)
    assert exc.value.code == ErrorCode.INPUT_VALIDATION_ERROR


def test_cli_capabilities(capsys) -> None:
    assert main(["capabilities"]) == 0
    env = json.loads(capsys.readouterr().out)
    assert env["schema_version"] == "paperclean.agent.v1"
    assert env["operation"] == "capabilities"
    assert env["status"] == "succeeded"
    assert env["side_effects"] == "none"
    ops = {op["operation"] for op in env["result"]["operations"]}
    assert "promotion.preview" in ops


def test_cli_schema_writes_files(tmp_path, capsys) -> None:
    out = tmp_path / "schemas"
    assert main(["schema", "--out", str(out)]) == 0
    env = json.loads(capsys.readouterr().out)
    assert len(env["artifacts"]) == 12
    assert all(Path(a).exists() for a in env["artifacts"])


def test_cli_identity_resolve(capsys, monkeypatch, tmp_path) -> None:
    records = [_record("KEY1", title="Attention Is All You Need", doi="10.1000/attn", family="Vaswani")]
    monkeypatch.setattr("zotero_lit.agent_api.cli.load_normalized_records", lambda **kw: records)
    candidates = tmp_path / "candidates.json"
    candidates.write_text(
        json.dumps(
            [{"candidate_id": "c1", "title": "Attention Is All You Need", "doi": "10.1000/attn",
              "creators": [{"family": "Vaswani", "given": "Ashish"}]}]
        ),
        encoding="utf-8",
    )
    assert main(["identity", "resolve", "--input", str(candidates)]) == 0
    env = json.loads(capsys.readouterr().out)
    assert env["operation"] == "identity.resolve"
    assert env["status"] == "succeeded"
    assert env["input_hash"]
    resolution = env["result"][0]
    assert resolution["library_status"] == "in_library"
    assert resolution["matched_zotero_key"] == "KEY1"


def test_cli_identity_resolve_zotero_unavailable_exit_3(capsys, monkeypatch, tmp_path) -> None:
    def fail(**kw):
        raise LocalZoteroError("cannot reach local api")

    monkeypatch.setattr("zotero_lit.agent_api.cli.load_normalized_records", fail)
    candidates = tmp_path / "candidates.json"
    candidates.write_text(json.dumps([{"candidate_id": "c1", "title": "X"}]), encoding="utf-8")
    assert main(["identity", "resolve", "--input", str(candidates)]) == 3
    env = json.loads(capsys.readouterr().out)
    assert env["status"] == "failed"
    assert env["errors"][0]["code"] == "ZOTERO_UNAVAILABLE"
    assert env["errors"][0]["retryable"] is True


def test_cli_promotion_preview(capsys, monkeypatch, tmp_path) -> None:
    records = [_record("KEY1", title="Existing", doi="10.20/existing", family="Lee")]
    monkeypatch.setattr("zotero_lit.agent_api.promotion._load_library", lambda **kw: records)
    candidates = tmp_path / "candidates.json"
    candidates.write_text(
        json.dumps(
            [
                {"candidate_id": "c1", "title": "Existing", "doi": "10.20/existing",
                 "creators": [{"family": "Lee", "given": "M"}]},
                {"candidate_id": "c2", "title": "New Paper", "doi": "10.21/new"},
            ]
        ),
        encoding="utf-8",
    )
    out = tmp_path / "preview.json"
    assert main(["promotion", "preview", "--input", str(candidates), "--out", str(out)]) == 0
    env = json.loads(capsys.readouterr().out)
    assert env["operation"] == "promotion.preview"
    assert env["artifact_hash"]
    assert env["side_effects"] == "preview"
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["artifact_hash"] == env["artifact_hash"]
    assert saved["stats"] == {"skip": 1, "create": 1}


def test_cli_promotion_apply_skip(capsys, monkeypatch, tmp_path) -> None:
    records = [_record("KEY1", title="Existing", doi="10.22/existing", family="Lee")]
    monkeypatch.setattr("zotero_lit.agent_api.promotion._load_library", lambda **kw: records)
    candidates = [_candidate("c1", title="Existing", doi="10.22/existing", creators=[{"family": "Lee", "given": "M"}])]
    plan = promotion_preview(candidates, records=records)
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    out = tmp_path / "receipt.json"
    assert main(
        [
            "promotion", "apply",
            "--plan", str(plan_file),
            "--approved-hash", plan.artifact_hash,
            "--idempotency-key", "cli-skip-1",
            "--out", str(out),
        ]
    ) == 0
    env = json.loads(capsys.readouterr().out)
    assert env["operation"] == "promotion.apply"
    assert env["status"] == "succeeded"
    assert env["side_effects"] == "applied"
    assert env["receipt"]["result_summary"]["skipped"] == 1
    assert env["receipt"]["result_summary"]["created"] == []
    assert env["receipt"]["idempotency_key"] == "cli-skip-1"


def test_cli_promotion_apply_accepts_versioned_authorization(capsys, monkeypatch, tmp_path) -> None:
    records = [_record("KEY1", title="Existing", doi="10.22/auth", family="Lee")]
    monkeypatch.setattr("zotero_lit.agent_api.promotion._load_library", lambda **kw: records)
    candidates = [_candidate("c1", title="Existing", doi="10.22/auth", creators=[{"family": "Lee"}])]
    plan = promotion_preview(candidates, records=records)
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    now = datetime.now(timezone.utc)
    authorization = tmp_path / "authorization.json"
    authorization.write_text(
        json.dumps(
            {
                "schema_version": "paperclean.write-authorization.v1",
                "authorization_id": "auth-cli-1",
                "operation": "promotion.apply",
                "plan_operation_id": plan.operation_id,
                "artifact_hash": plan.artifact_hash,
                "target": {"library_type": "user", "library_id": "0", "vault": None},
                "allowed_actions": [],
                "idempotency_key": "auth-idem-1",
                "approved_by": "researcher",
                "issued_at": now.isoformat(),
                "expires_at": (now + timedelta(minutes=10)).isoformat(),
            }
        ),
        encoding="utf-8",
    )

    assert main(["promotion", "apply", "--plan", str(plan_file), "--authorization", str(authorization)]) == 0
    env = json.loads(capsys.readouterr().out)

    assert env["receipt"]["approved_artifact_hash"] == plan.artifact_hash
    assert env["receipt"]["idempotency_key"] == "auth-idem-1"


def test_cli_promotion_apply_rejects_expired_authorization(capsys, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr("zotero_lit.agent_api.promotion._load_library", lambda **kw: [])
    plan = promotion_preview([_candidate("c1", title="New", doi="10.22/expired")], records=[])
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    now = datetime.now(timezone.utc)
    authorization = tmp_path / "authorization.json"
    authorization.write_text(
        json.dumps(
            {
                "schema_version": "paperclean.write-authorization.v1",
                "authorization_id": "auth-expired",
                "operation": "promotion.apply",
                "plan_operation_id": plan.operation_id,
                "artifact_hash": plan.artifact_hash,
                "target": {"library_type": "user", "library_id": "0", "vault": None},
                "allowed_actions": ["create"],
                "idempotency_key": "expired-idem",
                "approved_by": "researcher",
                "issued_at": (now - timedelta(hours=2)).isoformat(),
                "expires_at": (now - timedelta(hours=1)).isoformat(),
            }
        ),
        encoding="utf-8",
    )

    assert main(["promotion", "apply", "--plan", str(plan_file), "--authorization", str(authorization)]) == 5
    env = json.loads(capsys.readouterr().out)
    assert env["errors"][0]["code"] == "STALE_APPROVAL"


def test_cli_promotion_verify_success(capsys, monkeypatch, tmp_path) -> None:
    candidates = [_candidate("c1", title="Verify CLI", doi="10.24/vcli")]
    plan = promotion_preview(candidates, records=[])
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    records = [_record("NEW9", title="Verify CLI", doi="10.24/vcli")]
    monkeypatch.setattr("zotero_lit.agent_api.promotion._load_library", lambda **kw: records)
    assert main(["promotion", "verify", "--plan", str(plan_file)]) == 0
    env = json.loads(capsys.readouterr().out)
    assert env["operation"] == "promotion.verify"
    assert env["result"]["verified"] is True
    assert env["result"]["checked"] == 1


def test_cli_promotion_verify_failure_exit_6(capsys, monkeypatch, tmp_path) -> None:
    candidates = [_candidate("c1", title="Verify Fail CLI", doi="10.25/fcli")]
    plan = promotion_preview(candidates, records=[])
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    monkeypatch.setattr("zotero_lit.agent_api.promotion._load_library", lambda **kw: [])
    assert main(["promotion", "verify", "--plan", str(plan_file)]) == 6
    env = json.loads(capsys.readouterr().out)
    assert env["status"] == "failed"
    assert env["errors"][0]["code"] == "WRITE_VERIFICATION_FAILED"


def test_cli_promotion_finalize_returns_bundle_receipt(capsys, monkeypatch, tmp_path) -> None:
    records = [_record("KEY1", title="Existing", doi="10.26/final", family="Lee")]
    monkeypatch.setattr("zotero_lit.agent_api.promotion._load_library", lambda **kw: records)
    candidates = [_candidate("c1", title="Existing", doi="10.26/final", creators=[{"family": "Lee"}])]
    plan = promotion_preview(candidates, records=records)
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    now = datetime.now(timezone.utc)
    authorization_file = tmp_path / "authorization.json"
    authorization_file.write_text(
        json.dumps(
            {
                "schema_version": "paperclean.write-authorization.v1",
                "authorization_id": "auth-final",
                "operation": "promotion.apply",
                "plan_operation_id": plan.operation_id,
                "artifact_hash": plan.artifact_hash,
                "target": {"library_type": "user", "library_id": "0", "vault": None},
                "allowed_actions": [],
                "idempotency_key": "final-idem",
                "approved_by": "researcher",
                "issued_at": now.isoformat(),
                "expires_at": (now + timedelta(minutes=10)).isoformat(),
            }
        ),
        encoding="utf-8",
    )
    apply_receipt = tmp_path / "apply-receipt.json"
    apply_receipt.write_text(
        json.dumps(
            {
                "schema_version": "paperclean.operation-receipt.v1",
                "operation": "promotion.apply",
                "operation_id": "op-apply",
                "idempotency_key": "final-idem",
                "approved_artifact_hash": plan.artifact_hash,
                "targets": ["zotero:user/0"],
                "side_effects": "applied",
                "result_summary": {"skipped": 1},
                "software_versions": {},
            }
        ),
        encoding="utf-8",
    )

    assert main(
        [
            "promotion", "finalize",
            "--plan", str(plan_file),
            "--authorization", str(authorization_file),
            "--apply-receipt", str(apply_receipt),
        ]
    ) == 0
    env = json.loads(capsys.readouterr().out)
    bundle = env["result"]
    assert bundle["schema_version"] == "paperclean.promotion-bundle-receipt.v1"
    assert bundle["status"] == "promoted"
    assert bundle["targets"][0]["status"] == "verified"
