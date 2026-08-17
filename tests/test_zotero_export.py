from pathlib import Path
from tempfile import TemporaryDirectory
import json

import pytest

from zotero_lit.build import build
from zotero_lit.exporters.zotero_api import records_to_zotero_items
from zotero_lit.zotero_sync import ZoteroSyncClient, create_write_plan, sync_from_records_file


class FakeZoteroHttpClient:
    def __init__(self):
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(
            {
                "url": request.full_url,
                "headers": dict(request.header_items()),
                "data": request.data.decode("utf-8") if request.data else None,
                "timeout": timeout,
            }
        )
        return FakeZoteroResponse({"successful": {"0": {"key": "ABCD1234"}}}, status=200)


class FakeZoteroPartialFailHttpClient:
    """create 响应部分成功部分失败，验证失败不再被记为成功。"""

    def __init__(self):
        self.requests = []

    def open(self, request, timeout):
        self.requests.append({"method": request.get_method(), "url": request.full_url})
        return FakeZoteroResponse(
            {"successful": {"0": {"key": "ABCD1234"}}, "failed": {"1": {"code": 400, "message": "invalid"}}},
            status=200,
        )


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


def test_maps_normalized_records_to_zotero_api_items():
    with TemporaryDirectory() as temp_dir:
        build("examples/good/zotero-export-sample.csv", temp_dir)
        records = json.loads((Path(temp_dir) / "records.normalized.json").read_text(encoding="utf-8"))

    items = records_to_zotero_items(records)

    assert items[0]["itemType"] == "preprint"
    assert items[0]["title"] == "A Survey of Reinforcement Learning for Large Reasoning Models"
    assert items[0]["creators"][0]["creatorType"] == "author"
    assert items[0]["creators"][3]["creatorType"] == "editor"
    assert items[0]["creators"][4]["creatorType"] == "translator"
    assert items[0]["DOI"] == "10.48550/arxiv.2509.08827"
    assert {"tag": "agent debugging"} in items[0]["tags"]


def test_zotero_sync_dry_run_writes_plan_without_http_requests():
    with TemporaryDirectory() as temp_dir:
        build("examples/good/minimal.yaml", temp_dir)
        records_path = Path(temp_dir) / "records.normalized.json"
        out_path = Path(temp_dir) / "zotero.write_plan.json"
        http_client = FakeZoteroHttpClient()

        plan = sync_from_records_file(
            records_path,
            library_id="12345",
            api_key="secret",
            out_path=out_path,
            dry_run=True,
            http_client=http_client,
        )

        assert plan["mode"] == "dry-run"
        assert plan["target"]["library_id"] == "12345"
        assert plan["items"][0]["action"] == "create_item"
        assert out_path.exists()
        assert http_client.requests == []


def test_zotero_sync_create_reports_failed_items():
    with TemporaryDirectory() as temp_dir:
        build("examples/good/minimal.yaml", temp_dir)
        http_client = FakeZoteroPartialFailHttpClient()
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_from_records_file(
            Path(temp_dir) / "records.normalized.json",
            library_id="12345",
            api_key="secret",
            out_path=Path(temp_dir) / "zotero.write_plan.json",
            dry_run=False,
            confirm_write=True,
            client=client,
        )

        assert plan["created"] == 1
        assert plan["failed"] == 1
        assert plan["failures"][0]["index"] == "1"


def test_zotero_sync_requires_confirm_for_real_write():
    with TemporaryDirectory() as temp_dir:
        build("examples/good/minimal.yaml", temp_dir)

        with pytest.raises(ValueError, match="confirm_write"):
            sync_from_records_file(
                Path(temp_dir) / "records.normalized.json",
                library_id="12345",
                api_key="secret",
                out_path=Path(temp_dir) / "zotero.write_plan.json",
                dry_run=False,
                confirm_write=False,
                http_client=FakeZoteroHttpClient(),
            )


def test_zotero_sync_real_write_logs_request_and_response_when_confirmed():
    with TemporaryDirectory() as temp_dir:
        build("examples/good/minimal.yaml", temp_dir)
        http_client = FakeZoteroHttpClient()
        client = ZoteroSyncClient(library_id="12345", api_key="secret", http_client=http_client)

        plan = sync_from_records_file(
            Path(temp_dir) / "records.normalized.json",
            library_id="12345",
            api_key="secret",
            out_path=Path(temp_dir) / "zotero.write_plan.json",
            dry_run=False,
            confirm_write=True,
            client=client,
        )

        assert plan["mode"] == "write"
        assert plan["sync_result"]["response"]["status_code"] == 200
        assert plan["sync_result"]["request"]["url"].endswith("/users/12345/items")
        assert http_client.requests
        assert "secret" not in json.dumps(plan, ensure_ascii=False)
