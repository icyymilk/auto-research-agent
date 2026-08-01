import json
from urllib.error import HTTPError

from zotero_lit.loader import load_records
from zotero_lit.normalizer import normalize_record
from zotero_lit.resolver import ExternalResolver, resolve_external_candidates


class FakeResponse:
    def __init__(self, payload, status_code=200, headers=None):
        self.payload = payload
        self.status = status_code
        self.headers = headers or {"content-type": "application/json"}

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False


class FakeHttpClient:
    def __init__(self):
        self.requests = []

    def open(self, request, timeout):
        self.requests.append({"url": request.full_url, "headers": dict(request.header_items()), "timeout": timeout})
        return FakeResponse(
            {
                "status": "ok",
                "message": {
                    "title": ["Crossref Title"],
                    "author": [{"family": "Doe", "given": "Jane"}],
                    "container-title": ["Journal of Evidence"],
                    "published-print": {"date-parts": [[2024, 5]]},
                    "ISSN": ["1234-567X"],
                    "DOI": "10.5555/example",
                },
            }
        )


def test_crossref_resolver_logs_request_response_and_adds_candidate():
    raw = load_records("examples/good/minimal.yaml")[0]
    record = normalize_record(raw)
    record.fact["doi"] = "10.5555/example"
    client = FakeHttpClient()

    result = resolve_external_candidates([record], resolver=ExternalResolver(http_client=client))

    assert result.summary["enabled"] is True
    assert result.summary["requests"] == 1
    assert result.summary["candidates"] == 1
    assert result.logs[0]["request"]["method"] == "GET"
    assert result.logs[0]["request"]["url"].endswith("/works/10.5555%2Fexample")
    assert result.logs[0]["response"]["status_code"] == 200
    assert result.logs[0]["response"]["body_preview"]
    assert record.external_candidates[0]["source"] == "crossref"
    assert record.external_candidates[0]["fields"]["title"] == "Crossref Title"
    assert record.fact["title"] != "Crossref Title"


def test_external_resolver_is_skipped_when_disabled():
    record = normalize_record(load_records("examples/good/minimal.yaml")[0])

    result = resolve_external_candidates([record], enabled=False)

    assert result.summary == {"enabled": False, "requests": 0, "candidates": 0, "errors": 0}
    assert result.logs == []
    assert record.external_candidates == []


class FakeHttpErrorClient:
    def open(self, request, timeout):
        raise HTTPError(
            request.full_url,
            404,
            "Not Found",
            {"content-type": "application/json"},
            FakeBody({"status": "failed", "message": "DOI not found"}),
        )


class FakeBody:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def close(self):
        return None


def test_crossref_http_error_logs_response_preview():
    raw = load_records("examples/good/minimal.yaml")[0]
    record = normalize_record(raw)
    resolver = ExternalResolver(http_client=FakeHttpErrorClient())

    result = resolve_external_candidates([record], resolver=resolver)

    assert result.summary["errors"] == 1
    assert result.logs[0]["response"]["status_code"] == 404
    assert "DOI not found" in result.logs[0]["response"]["body_preview"]
    assert "external_resolver_error" in [warning.code for warning in record.warnings]
