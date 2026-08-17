from pathlib import Path
from tempfile import TemporaryDirectory
import json

import pytest
from urllib.error import HTTPError

from zotero_lit.zotero_sync import (
    ZoteroSyncClient,
    _api_library_segment,
    build_update_plan,
    rollback_from_snapshot_file,
    sync_updates_from_records_file,
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("users", "users"),
        ("user", "users"),
        ("groups", "groups"),
        ("group", "groups"),
        ("GROUP", "groups"),
        ("User-Library", "users"),
        ("", "users"),
    ],
)
def test_api_library_segment_maps_singular_and_plural(raw, expected):
    assert _api_library_segment(raw) == expected


def test_api_library_segment_passthrough_unknown_value():
    assert _api_library_segment("shared") == "shared"


def _if_unmodified(request_log):
    # urllib normalizes header names to title case; HTTP header names are
    # case-insensitive, so look up the optimistic-lock header case-insensitively.
    for key, value in (request_log["headers"] or {}).items():
        if key.lower() == "if-unmodified-since-version":
            return value
    return None


def _record(
    *,
    id="paper-1",
    zotero_key="ABC12345",
    doi=None,
    issn=None,
    decisions=None,
    topics=None,
    tags=None,
):
    return {
        "id": id,
        "fact": {"zotero_key": zotero_key, "title": "Test", "doi": doi, "issn": issn},
        "management": {"topics": topics or [], "tags": tags or []},
        "warnings": [],
        "field_sources": {},
        "decisions": decisions or [],
        "ai_suggestions": [],
        "external_candidates": [],
    }


def _enhancement(field, value):
    return {
        "kind": "fact_enhancement",
        "value": {"field": field, "value": value},
        "source": "deterministic_enhancement",
        "reason": "test",
    }


class FakeZoteroUpdateHttpClient:
    def __init__(self, library_items):
        self.library_items = {item["key"]: item for item in library_items}
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(
            {
                "method": request.get_method(),
                "url": request.full_url,
                "headers": dict(request.header_items()),
                "data": request.data.decode("utf-8") if request.data else None,
                "timeout": timeout,
            }
        )
        if request.get_method() == "GET":
            return FakeZoteroResponse(list(self.library_items.values()), status=200)
        return FakeZoteroResponse({"successful": {}}, status=200)


class FakeZoteroResponse:
    def __init__(self, payload, status=200, headers=None):
        self.payload = payload
        self.status = status
        self.headers = headers or {"content-type": "application/json"}

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False


class FakeZoteroGetFailHttpClient:
    def open(self, request, timeout):
        raise HTTPError(request.full_url, 500, "boom", {}, None)


class FakeZoteroPatchFailHttpClient:
    """GET 正常、PATCH 一律 412（乐观锁版本冲突）的假客户端。"""

    def __init__(self, library_items):
        self.library_items = {item["key"]: item for item in library_items}

    def open(self, request, timeout):
        if request.get_method() == "GET":
            return FakeZoteroResponse(list(self.library_items.values()), status=200)
        raise HTTPError(request.full_url, 412, "version conflict", {}, None)


def test_update_plan_builds_payloads_from_enhancement_decisions():
    record = _record(
        doi="10.1000/xyz",
        issn="1234-567X",
        decisions=[
            _enhancement("doi", "10.1000/xyz"),
            _enhancement("issn", "1234-567X"),
            {
                "kind": "suggested_field",
                "value": {"field": "arxiv_id", "value": "2405.12345"},
                "source": "deterministic_enhancement",
                "reason": "test",
            },
        ],
    )

    plan = build_update_plan([record], library_id="12345")

    assert plan["action"] == "update_item"
    assert plan["items"][0]["zotero_key"] == "ABC12345"
    assert plan["items"][0]["payload"] == {"DOI": "10.1000/xyz", "ISSN": "1234-567X"}
    assert plan["items"][0]["payload_fields"] == ["DOI", "ISSN"]
    assert plan["stats"] == {"to_update": 1, "skipped_missing_key": 0, "skipped_no_changes": 0}


def test_update_plan_skips_record_without_zotero_key():
    record = _record(zotero_key=None, doi="10.1000/xyz", decisions=[_enhancement("doi", "10.1000/xyz")])

    plan = build_update_plan([record], library_id="12345")

    assert plan["items"] == []
    assert plan["skipped"] == [{"record_id": "paper-1", "zotero_key": None, "reason": "missing_zotero_key"}]


def test_update_plan_skips_record_without_changes():
    record = _record(zotero_key="ABC12345")

    plan = build_update_plan([record], library_id="12345")

    assert plan["items"] == []
    assert plan["skipped"] == [{"record_id": "paper-1", "zotero_key": "ABC12345", "reason": "no_changes"}]


def test_update_plan_includes_tags_from_topics_and_tags():
    record = _record(doi="10.1000/xyz", decisions=[_enhancement("doi", "10.1000/xyz")], topics=["rl"], tags=["paper"])

    plan = build_update_plan([record], library_id="12345")

    assert plan["items"][0]["payload"]["DOI"] == "10.1000/xyz"
    assert plan["items"][0]["payload"]["tags"] == [{"tag": "rl"}, {"tag": "paper"}]


def test_update_plan_without_tags_has_no_tags_key():
    record = _record(doi="10.1000/xyz", decisions=[_enhancement("doi", "10.1000/xyz")])

    plan = build_update_plan([record], library_id="12345")

    assert "tags" not in plan["items"][0]["payload"]


def test_update_dry_run_writes_plan_without_http_requests():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps([_record(doi="10.1000/xyz", decisions=[_enhancement("doi", "10.1000/xyz")])]),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_plan.json"
        http_client = FakeZoteroUpdateHttpClient([])

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=True,
            http_client=http_client,
        )

        assert plan["mode"] == "dry-run"
        assert out_path.exists()
        assert http_client.requests == []


def test_update_real_write_requires_confirm_write():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(json.dumps([_record(doi="10.1000/xyz", decisions=[_enhancement("doi", "10.1000/xyz")])]), encoding="utf-8")

        with pytest.raises(ValueError, match="confirm_write"):
            sync_updates_from_records_file(
                records_path,
                library_id="12345",
                api_key="secret",
                out_path=Path(temp_dir) / "zotero.update_plan.json",
                dry_run=False,
                confirm_write=False,
                http_client=FakeZoteroUpdateHttpClient([]),
            )


def test_update_real_write_requires_confirm_tags_when_tags_in_payload():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps([_record(topics=["rl"], decisions=[_enhancement("doi", "10.1000/xyz")])]),
            encoding="utf-8",
        )

        with pytest.raises(ValueError, match="confirm_tags"):
            sync_updates_from_records_file(
                records_path,
                library_id="12345",
                api_key="secret",
                out_path=Path(temp_dir) / "zotero.update_plan.json",
                dry_run=False,
                confirm_write=True,
                confirm_tags=False,
                http_client=FakeZoteroUpdateHttpClient([]),
            )


def test_update_real_write_snapshots_before_patching():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps(
                [
                    _record(
                        doi="10.1000/xyz",
                        issn="1234-567X",
                        decisions=[_enhancement("doi", "10.1000/xyz"), _enhancement("issn", "1234-567X")],
                    )
                ]
            ),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_log.json"
        http_client = FakeZoteroUpdateHttpClient(
            [{"key": "ABC12345", "version": 7, "data": {"DOI": None, "ISSN": "9999-9999"}, "tags": []}]
        )
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            client=client,
        )

        methods = [req["method"] for req in http_client.requests]
        assert methods == ["GET", "PATCH"]
        assert plan["mode"] == "write"
        assert plan["updated"] == 1
        assert plan["sync_result"]["count"] == 1
        assert plan["sync_result"]["results"][0]["request"]["url"].endswith("/users/12345/items/ABC12345")

        patch_body = json.loads(http_client.requests[1]["data"])
        assert patch_body == {"DOI": "10.1000/xyz", "ISSN": "1234-567X"}
        assert _if_unmodified(http_client.requests[1]) == "7"

        rollback_path = Path(temp_dir) / "zotero.rollback.json"
        assert rollback_path.exists()
        snapshot = json.loads(rollback_path.read_text(encoding="utf-8"))
        assert snapshot["schema"] == "zotero.rollback.v1"
        assert snapshot["entries"] == [
            {
                "zotero_key": "ABC12345",
                "version": 7,
                "before": {"DOI": None, "ISSN": "9999-9999"},
                "modified_fields": ["DOI", "ISSN"],
            }
        ]


def test_update_prunes_fields_already_unchanged_after_get():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps([_record(doi="10.1000/xyz", issn="1234-567X", decisions=[_enhancement("doi", "10.1000/xyz"), _enhancement("issn", "1234-567X")])]),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_log.json"
        http_client = FakeZoteroUpdateHttpClient(
            [{"key": "ABC12345", "version": 7, "data": {"DOI": "10.1000/xyz"}, "tags": []}]
        )
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            client=client,
        )

        patch_body = json.loads(http_client.requests[1]["data"])
        assert patch_body == {"ISSN": "1234-567X"}
        assert _if_unmodified(http_client.requests[1]) == "7"
        snapshot = json.loads((Path(temp_dir) / "zotero.rollback.json").read_text(encoding="utf-8"))
        assert snapshot["entries"][0]["before"] == {"ISSN": None}


def test_update_marks_fully_unchanged_item_as_unchanged():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps([_record(doi="10.1000/xyz", decisions=[_enhancement("doi", "10.1000/xyz")])]),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_log.json"
        http_client = FakeZoteroUpdateHttpClient(
            [{"key": "ABC12345", "version": 7, "data": {"DOI": "10.1000/xyz"}, "tags": []}]
        )
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            client=client,
        )

        methods = [req["method"] for req in http_client.requests]
        assert methods == ["GET"]
        assert plan["items"][0]["policy"] == "unchanged"
        assert plan["updated"] == 0
        assert plan["unchanged"] == 1
        assert not (Path(temp_dir) / "zotero.rollback.json").exists()


def test_update_compares_tags_inside_data_ignoring_order():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps(
                [_record(topics=["rl", "paper"], decisions=[_enhancement("doi", "10.1000/xyz")])]
            ),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_log.json"
        # Zotero Web API returns tags inside data.tags, in arbitrary order.
        http_client = FakeZoteroUpdateHttpClient(
            [
                {
                    "key": "ABC12345",
                    "version": 7,
                    "data": {"DOI": "10.1000/xyz", "tags": [{"tag": "paper"}, {"tag": "rl"}]},
                }
            ]
        )
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            confirm_tags=True,
            client=client,
        )

        methods = [req["method"] for req in http_client.requests]
        assert methods == ["GET"]
        assert plan["updated"] == 0
        assert plan["unchanged"] == 1


def test_update_aborts_round_when_get_fails():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps([_record(doi="10.1000/xyz", decisions=[_enhancement("doi", "10.1000/xyz")])]),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_log.json"

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            client=ZoteroSyncClient(library_id="12345", api_key="secret", http_client=FakeZoteroGetFailHttpClient()),
        )

        assert plan["aborted"] is True
        assert plan["abort_reason"] == "get_failed"
        assert not (Path(temp_dir) / "zotero.rollback.json").exists()


def test_update_reports_patch_failures():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps([_record(doi="10.1000/xyz", decisions=[_enhancement("doi", "10.1000/xyz")])]),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_log.json"
        http_client = FakeZoteroPatchFailHttpClient([{"key": "ABC12345", "version": 7, "data": {"DOI": None}, "tags": []}])
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            client=client,
        )

        assert plan["updated"] == 0
        assert plan["failed"] == 1
        assert plan["failures"][0]["status_code"] == 412


def test_rollback_reports_patch_failures():
    with TemporaryDirectory() as temp_dir:
        snapshot_path = Path(temp_dir) / "zotero.rollback.json"
        snapshot_path.write_text(
            json.dumps(
                {
                    "schema": "zotero.rollback.v1",
                    "entries": [
                        {
                            "zotero_key": "ABC12345",
                            "version": 7,
                            "before": {"DOI": "10.original/doi"},
                            "modified_fields": ["DOI"],
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.rollback.log.json"
        http_client = FakeZoteroPatchFailHttpClient([{"key": "ABC12345", "version": 9, "data": {}, "tags": []}])
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        doc = rollback_from_snapshot_file(
            snapshot_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            confirm_write=True,
            client=client,
        )

        assert doc["restored"] == 0
        assert doc["failed"] == 1
        assert doc["failures"][0]["status_code"] == 412


def test_cli_update_exits_nonzero_when_aborted(capsys, monkeypatch, tmp_path):
    import zotero_lit.zotero_sync as zs

    def fake(*args, **kw):
        return {
            "mode": "write",
            "stats": {"to_update": 1, "skipped_missing_key": 0, "skipped_no_changes": 0},
            "aborted": True,
            "abort_reason": "get_failed",
        }

    monkeypatch.setattr(zs, "sync_updates_from_records_file", fake)
    records_path = tmp_path / "records.normalized.json"
    records_path.write_text("[]", encoding="utf-8")
    out_path = tmp_path / "zotero.update_log.json"

    assert (
        zs.main(
            [
                str(records_path), "--out", str(out_path), "--library-id", "12345",
                "--update", "--sync-zotero", "--confirm-write", "--api-key", "k",
            ]
        )
        == 1
    )


def test_cli_rollback_exits_nonzero_when_failed(capsys, monkeypatch, tmp_path):
    import zotero_lit.zotero_sync as zs

    def fake(*args, **kw):
        return {"mode": "rollback", "restored": 0, "failed": 1, "failures": []}

    monkeypatch.setattr(zs, "rollback_from_snapshot_file", fake)
    snapshot_path = tmp_path / "zotero.rollback.json"
    snapshot_path.write_text("{}", encoding="utf-8")
    out_path = tmp_path / "zotero.rollback.log.json"

    assert (
        zs.main(
            ["--rollback", str(snapshot_path), "--out", str(out_path), "--library-id", "12345", "--confirm-write"]
        )
        == 1
    )


def test_rollback_restores_original_values_and_clears_absent_fields():
    with TemporaryDirectory() as temp_dir:
        snapshot_path = Path(temp_dir) / "zotero.rollback.json"
        snapshot_path.write_text(
            json.dumps(
                {
                    "schema": "zotero.rollback.v1",
                    "entries": [
                        {
                            "zotero_key": "ABC12345",
                            "version": 7,
                            "before": {"DOI": "10.original/doi", "ISSN": "9999-9999"},
                            "modified_fields": ["DOI", "ISSN"],
                        },
                        {
                            "zotero_key": "DEF67890",
                            "version": 3,
                            "before": {"DOI": None, "tags": None},
                            "modified_fields": ["DOI", "tags"],
                        },
                    ],
                }
            ),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.rollback.log.json"
        http_client = FakeZoteroUpdateHttpClient(
            [
                {"key": "ABC12345", "version": 9, "data": {}, "tags": []},
                {"key": "DEF67890", "version": 5, "data": {}, "tags": []},
            ]
        )
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        doc = rollback_from_snapshot_file(
            snapshot_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            confirm_write=True,
            client=client,
        )

        assert doc["mode"] == "rollback"
        assert doc["restored"] == 2
        methods = [req["method"] for req in http_client.requests]
        assert methods == ["GET", "PATCH", "PATCH"]
        patch_bodies = [json.loads(req["data"]) for req in http_client.requests if req["method"] == "PATCH"]
        assert patch_bodies == [
            {"DOI": "10.original/doi", "ISSN": "9999-9999"},
            {"DOI": "", "tags": []},
        ]
        assert http_client.requests[1]["url"].endswith("/items/ABC12345")
        assert _if_unmodified(http_client.requests[1]) == "9"
        assert http_client.requests[2]["url"].endswith("/items/DEF67890")
        assert _if_unmodified(http_client.requests[2]) == "5"
        assert out_path.exists()


def test_rollback_requires_confirm_write():
    with TemporaryDirectory() as temp_dir:
        snapshot_path = Path(temp_dir) / "zotero.rollback.json"
        snapshot_path.write_text(json.dumps({"schema": "zotero.rollback.v1", "entries": []}), encoding="utf-8")

        with pytest.raises(ValueError, match="confirm_write"):
            rollback_from_snapshot_file(
                snapshot_path,
                library_id="12345",
                api_key="secret",
                out_path=Path(temp_dir) / "zotero.rollback.log.json",
                confirm_write=False,
                http_client=FakeZoteroUpdateHttpClient([]),
            )


def test_api_key_not_in_update_plan_or_write_log_plaintext():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps([_record(doi="10.1000/xyz", decisions=[_enhancement("doi", "10.1000/xyz")])]),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_log.json"
        http_client = FakeZoteroUpdateHttpClient([{"key": "ABC12345", "version": 7, "data": {}, "tags": []}])
        client = ZoteroSyncClient(library_id="12345", api_key="hunter2-secret", http_client=http_client)

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="hunter2-secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            client=client,
        )

        assert "hunter2-secret" not in json.dumps(plan, ensure_ascii=False)
        assert "hunter2-secret" not in (Path(temp_dir) / "zotero.rollback.json").read_text(encoding="utf-8")
        assert "hunter2-secret" not in out_path.read_text(encoding="utf-8")


def test_update_plan_ai_topics_get_ai_generated_markers():
    record = _record(
        doi="10.1000/xyz",
        decisions=[_enhancement("doi", "10.1000/xyz")],
        topics=[{"name": "rl", "source": "ai"}],
    )

    plan = build_update_plan([record], library_id="12345")

    tags = plan["items"][0]["payload"]["tags"]
    assert tags == [{"tag": "rl"}, {"tag": "ai-generated"}, {"tag": "ai:tags"}]


def test_update_plan_maps_ai_abstract_to_abstractNote_with_markers():
    record = _record(doi="10.1000/xyz", decisions=[_enhancement("doi", "10.1000/xyz")])
    record["management"]["ai_abstract"] = {"text": "AI abstract.", "confidence": 0.9}

    plan = build_update_plan([record], library_id="12345")

    payload = plan["items"][0]["payload"]
    assert payload["abstractNote"] == "AI abstract."
    assert payload["tags"] == [{"tag": "ai:abstract"}, {"tag": "ai-generated"}]


def test_update_plan_ai_year_never_writes_date():
    record = _record(
        doi="10.1000/xyz",
        decisions=[
            _enhancement("doi", "10.1000/xyz"),
            {
                "kind": "fact_enhancement",
                "value": {"field": "year", "value": 2019},
                "source": "ai_source",
                "reason": "ai inferred",
            },
        ],
    )
    record["fact"]["year"] = 2019
    record["field_sources"]["year"] = "ai_source"

    plan = build_update_plan([record], library_id="12345")

    payload = plan["items"][0]["payload"]
    assert "date" not in payload
    assert "year" not in payload
    assert payload["DOI"] == "10.1000/xyz"


def test_ai_markers_trigger_confirm_tags_gate():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps(
                [
                    _record(
                        doi="10.1000/xyz",
                        decisions=[_enhancement("doi", "10.1000/xyz")],
                        topics=[{"name": "rl", "source": "ai"}],
                    )
                ]
            ),
            encoding="utf-8",
        )

        with pytest.raises(ValueError, match="confirm_tags"):
            sync_updates_from_records_file(
                records_path,
                library_id="12345",
                api_key="secret",
                out_path=Path(temp_dir) / "zotero.update_plan.json",
                dry_run=False,
                confirm_write=True,
                confirm_tags=False,
                http_client=FakeZoteroUpdateHttpClient([]),
            )


def test_update_merges_existing_library_tags_before_patching():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps([_record(topics=["rl"], decisions=[_enhancement("doi", "10.1000/xyz")])]),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_log.json"
        http_client = FakeZoteroUpdateHttpClient(
            [{"key": "ABC12345", "version": 7, "data": {"DOI": None, "tags": [{"tag": "manual"}]}}]
        )
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            confirm_tags=True,
            client=client,
        )

        methods = [req["method"] for req in http_client.requests]
        assert methods == ["GET", "PATCH"]
        patch_body = json.loads(http_client.requests[1]["data"])
        # 库内现有 manual tag 保留，新增 rl 补在后面，绝不整体替换
        assert patch_body["tags"] == [{"tag": "manual"}, {"tag": "rl"}]
        # rollback 记录写前原 tags，可精确恢复
        snapshot = json.loads((Path(temp_dir) / "zotero.rollback.json").read_text(encoding="utf-8"))
        assert snapshot["entries"][0]["before"]["tags"] == [{"tag": "manual"}]


def test_update_preserves_existing_tag_type_and_skips_redundant_patch():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps([_record(topics=["rl"], decisions=[_enhancement("doi", "10.1000/xyz")])]),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_log.json"
        # 库内已有带 type 的目标 tag（manual=1）→ 合并后应与库内等价，不再重复 PATCH
        http_client = FakeZoteroUpdateHttpClient(
            [{"key": "ABC12345", "version": 7, "data": {"DOI": "10.1000/xyz", "tags": [{"tag": "rl", "type": 1}]}}]
        )
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            confirm_tags=True,
            client=client,
        )

        methods = [req["method"] for req in http_client.requests]
        assert methods == ["GET"]
        assert plan["updated"] == 0
        assert plan["unchanged"] == 1


def test_update_merge_preserves_existing_tag_type():
    from zotero_lit.exporters.zotero_api import merge_zotero_tags

    merged = merge_zotero_tags([{"tag": "manual", "type": 1}], [{"tag": "rl"}])
    assert merged == [{"tag": "manual", "type": 1}, {"tag": "rl"}]


def test_update_adds_tag_preserving_existing_type_in_payload():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps([_record(topics=["rl"], decisions=[_enhancement("doi", "10.1000/xyz")])]),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_log.json"
        http_client = FakeZoteroUpdateHttpClient(
            [{"key": "ABC12345", "version": 7, "data": {"DOI": None, "tags": [{"tag": "manual", "type": 1}]}}]
        )
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            confirm_tags=True,
            client=client,
        )

        patch_body = json.loads(http_client.requests[1]["data"])
        assert patch_body["tags"] == [{"tag": "manual", "type": 1}, {"tag": "rl"}]
        snapshot = json.loads((Path(temp_dir) / "zotero.rollback.json").read_text(encoding="utf-8"))
        assert snapshot["entries"][0]["before"]["tags"] == [{"tag": "manual", "type": 1}]


def test_update_with_all_target_tags_already_present_is_unchanged():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps([_record(topics=["rl"], decisions=[_enhancement("doi", "10.1000/xyz")])]),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_log.json"
        # 库内已有全部目标 tag，merge 后与当前相等 → 不 PATCH
        http_client = FakeZoteroUpdateHttpClient(
            [
                {
                    "key": "ABC12345",
                    "version": 7,
                    "data": {"DOI": "10.1000/xyz", "tags": [{"tag": "rl"}, {"tag": "manual"}]},
                }
            ]
        )
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            confirm_tags=True,
            client=client,
        )

        methods = [req["method"] for req in http_client.requests]
        assert methods == ["GET"]
        assert plan["items"][0]["policy"] == "unchanged"
        assert plan["updated"] == 0


def test_update_merges_ai_markers_with_existing_tags():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps(
                [
                    _record(
                        doi="10.1000/xyz",
                        decisions=[_enhancement("doi", "10.1000/xyz")],
                        topics=[{"name": "rl", "source": "ai"}],
                    )
                ]
            ),
            encoding="utf-8",
        )
        out_path = Path(temp_dir) / "zotero.update_log.json"
        http_client = FakeZoteroUpdateHttpClient(
            [{"key": "ABC12345", "version": 7, "data": {"DOI": None, "tags": [{"tag": "manual"}]}}]
        )
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            confirm_tags=True,
            client=client,
        )

        patch_body = json.loads(http_client.requests[1]["data"])
        assert patch_body["tags"] == [
            {"tag": "manual"},
            {"tag": "rl"},
            {"tag": "ai-generated"},
            {"tag": "ai:tags"},
        ]


def test_update_merges_ai_abstract_markers_with_existing_tags():
    with TemporaryDirectory() as temp_dir:
        records_path = Path(temp_dir) / "records.normalized.json"
        records_path.write_text(
            json.dumps(
                [
                    _record(
                        doi="10.1000/xyz",
                        decisions=[_enhancement("doi", "10.1000/xyz")],
                    )
                ]
            ),
            encoding="utf-8",
        )
        records = json.loads(records_path.read_text(encoding="utf-8"))
        records[0]["management"]["ai_abstract"] = {"text": "AI abstract.", "confidence": 0.9}
        records_path.write_text(json.dumps(records), encoding="utf-8")
        out_path = Path(temp_dir) / "zotero.update_log.json"
        http_client = FakeZoteroUpdateHttpClient(
            [{"key": "ABC12345", "version": 7, "data": {"DOI": None, "tags": [{"tag": "manual"}]}}]
        )
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_updates_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=False,
            confirm_write=True,
            confirm_tags=True,
            client=client,
        )

        patch_body = json.loads(http_client.requests[1]["data"])
        assert patch_body["abstractNote"] == "AI abstract."
        assert patch_body["tags"] == [
            {"tag": "manual"},
            {"tag": "ai:abstract"},
            {"tag": "ai-generated"},
        ]
