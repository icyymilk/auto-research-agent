import json
from pathlib import Path
from tempfile import TemporaryDirectory

from zotero_lit.build import build


def test_build_marks_external_resolution_disabled_by_default():
    with TemporaryDirectory() as temp_dir:
        summary = build("examples/good/minimal.yaml", temp_dir)

    assert "external_resolution" in summary
    assert summary["external_resolution"] == {"enabled": False, "requests": 0, "candidates": 0, "errors": 0}


def test_build_writes_external_candidates_and_network_logs_when_enabled(monkeypatch):
    def fake_resolve(records, enabled=True):
        records[0].external_candidates.append(
            {
                "source": "crossref",
                "matched_by": "doi",
                "confidence": "high",
                "fields": {"title": "Candidate Title"},
                "conflicts": [{"field": "title", "fact": records[0].fact["title"], "candidate": "Candidate Title"}],
            }
        )

        class Result:
            summary = {"enabled": True, "requests": 1, "candidates": 1, "errors": 0}
            logs = [
                {
                    "record_id": records[0].id,
                    "provider": "crossref",
                    "request": {"method": "GET", "url": "https://api.crossref.org/works/example"},
                    "response": {"status_code": 200, "body_preview": "{}"},
                }
            ]

        return Result()

    monkeypatch.setattr("zotero_lit.build.resolve_external_candidates", fake_resolve)

    with TemporaryDirectory() as temp_dir:
        summary = build("examples/good/minimal.yaml", temp_dir, resolve_external=True)
        evidence = json.loads((Path(temp_dir) / "evidence.json").read_text(encoding="utf-8"))

    assert summary["external_resolution"] == {"enabled": True, "requests": 1, "candidates": 1, "errors": 0}
    assert evidence["network_logs"][0]["request"]["method"] == "GET"
    assert evidence["records"][0]["external_candidates"][0]["source"] == "crossref"
