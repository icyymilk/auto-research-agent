from __future__ import annotations

import json
from pathlib import Path

import yaml

from zotero_lit.classifier import load_topic_map
from zotero_lit.enhancer import load_enhance_config
from zotero_lit.model import NormalizedRecord
from zotero_lit.obsidian.exporter import load_keywords_config
from zotero_lit.panel import PanelApp


def _record(
    *,
    record_id: str,
    title: str,
    topics: tuple[str, ...] = ("llm",),
) -> NormalizedRecord:
    return NormalizedRecord(
        id=record_id,
        fact={"zotero_key": None, "title": title, "creators": [], "year": 2026},
        management={
            "topics": [{"name": topic, "source": "user"} for topic in topics],
            "collections": [],
            "tags": [],
            "attachments": [],
            "notes": None,
        },
        warnings=[],
        field_sources={},
        decisions=[],
        ai_suggestions=[],
        external_candidates=[],
    )


def _write_records(path: Path) -> None:
    records = [
        _record(record_id="a", title="Language Model Pretraining Methods"),
        _record(record_id="b", title="Language Model Evaluation Benchmarks"),
    ]
    path.write_text(
        json.dumps([record.to_dict() for record in records], ensure_ascii=False),
        encoding="utf-8",
    )


def _make_panel(tmp_path: Path, config_dir: Path | None = None) -> PanelApp:
    records = tmp_path / "records.normalized.json"
    _write_records(records)
    return PanelApp(
        config_dir=config_dir or tmp_path / "config",
        records=records,
        csv="examples/good/zotero-export-sample.csv",
        out_dir=tmp_path / "out",
    )


def test_index_returns_panel_html(tmp_path: Path):
    client = _make_panel(tmp_path).app.test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert "zotero-lit 控制面板" in response.data.decode("utf-8")
    assert "/api/config" in response.data.decode("utf-8")


def test_get_config_returns_effective_defaults(tmp_path: Path):
    client = _make_panel(tmp_path).app.test_client()

    data = client.get("/api/config").get_json()

    assert set(data) == {"keywords", "enhance", "topic_map"}
    assert data["keywords"]["min_cluster_size"] == 2
    assert data["keywords"]["lexicon"]["llm"]
    assert set(data["enhance"]["rules"]) == {
        "derive_doi_from_url",
        "suggest_url_from_doi",
        "check_doi_url_consistency",
        "normalize_issn_field",
        "check_issn",
        "check_date_year_consistency",
        "record_string_preservation",
        "extract_arxiv_from_url",
        "check_duplicate_dois",
    }
    assert data["enhance"]["rules"]["derive_doi_from_url"]["enabled"] is True


def test_put_keywords_writes_file_round_trip(tmp_path: Path):
    config_dir = tmp_path / "config"
    client = _make_panel(tmp_path, config_dir).app.test_client()
    payload = {
        "lexicon": {
            "llm": [{"label": "language model", "phrases": ["language model", "llm"]}]
        },
        "min_cluster_size": 2,
        "max_per_topic": 5,
        "max_per_paper": 2,
    }

    response = client.put("/api/config/keywords", json=payload)

    assert response.status_code == 200
    assert response.get_json()["ok"] is True
    loaded = load_keywords_config(config_dir / "keywords.yaml")
    assert [entry for entry in loaded["lexicon"]["llm"]] == [("language model", ["language model", "llm"])]
    assert loaded["max_per_topic"] == 5


def test_put_keywords_malformed_returns_400(tmp_path: Path):
    client = _make_panel(tmp_path).app.test_client()

    response = client.put("/api/config/keywords", json={"lexicon": {"llm": "oops"}})

    assert response.status_code == 400
    assert response.get_json()["ok"] is False


def test_put_enhance_writes_patch_file(tmp_path: Path):
    config_dir = tmp_path / "config"
    client = _make_panel(tmp_path, config_dir).app.test_client()
    payload = {
        "rules": {
            "derive_doi_from_url": {"enabled": False},
            "check_duplicate_dois": {"enabled": True, "min_group": 3},
        }
    }

    response = client.put("/api/config/enhance", json=payload)

    assert response.status_code == 200
    loaded = load_enhance_config(config_dir / "enhance.yaml")
    assert loaded["rules"]["derive_doi_from_url"]["enabled"] is False
    assert loaded["rules"]["check_duplicate_dois"]["min_group"] == 3
    assert loaded["rules"]["suggest_url_from_doi"]["enabled"] is True


def test_put_topic_map_writes_mini_parser_readable_file(tmp_path: Path):
    config_dir = tmp_path / "config"
    client = _make_panel(tmp_path, config_dir).app.test_client()
    payload = {
        "agent debugging": ["AI Coding/Debugging"],
        "software testing": ["Software Engineering/Testing"],
    }

    response = client.put("/api/config/topic_map", json=payload)

    assert response.status_code == 200
    written = (config_dir / "topic_map.yaml").read_text(encoding="utf-8")
    assert '  - "AI Coding/Debugging"' in written
    loaded = load_topic_map(config_dir / "topic_map.yaml")
    assert loaded == {"agent debugging": ["AI Coding/Debugging"], "software testing": ["Software Engineering/Testing"]}


def test_preview_keywords_returns_cluster_counts(tmp_path: Path):
    client = _make_panel(tmp_path).app.test_client()
    payload = {
        "lexicon": {
            "llm": [{"label": "language model", "phrases": ["language model", "llm"]}]
        },
        "min_cluster_size": 1,
        "max_per_topic": 6,
        "max_per_paper": 3,
    }

    response = client.post("/api/preview/keywords", json=payload)

    assert response.status_code == 200
    clusters = response.get_json()["clusters"]
    assert clusters["llm"]["language model"] == 2


def test_preview_keywords_malformed_returns_400(tmp_path: Path):
    client = _make_panel(tmp_path).app.test_client()

    response = client.post("/api/preview/keywords", json={"lexicon": {"llm": "oops"}})

    assert response.status_code == 400


def test_build_endpoint_runs_pipeline(tmp_path: Path):
    client = _make_panel(tmp_path).app.test_client()
    out = tmp_path / "built"

    response = client.post(
        "/api/build",
        json={"csv": "examples/good/zotero-export-sample.csv", "out": str(out)},
    )

    assert response.status_code == 200
    summary = response.get_json()["summary"]
    assert summary["records"] >= 1
    assert (out / "summary.json").exists()


def test_build_endpoint_uses_enhance_config_from_config_dir(tmp_path: Path):
    config_dir = tmp_path / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "enhance.yaml").write_text(
        yaml.safe_dump({"rules": {"derive_doi_from_url": {"enabled": False}}}),
        encoding="utf-8",
    )
    input_file = tmp_path / "input.yaml"
    input_file.write_text(
        'title: "DOI from URL"\nauthors: ["Doe, Jane"]\n'
        'url: "https://doi.org/10.5555/Example.DOI"\ntopics: ["software testing"]\n',
        encoding="utf-8",
    )
    client = _make_panel(tmp_path, config_dir).app.test_client()
    out = tmp_path / "built2"

    response = client.post(
        "/api/build",
        json={"csv": str(input_file), "out": str(out), "config_dir": str(config_dir)},
    )

    assert response.status_code == 200
    records = yaml.safe_load((out / "records.normalized.json").read_text(encoding="utf-8"))
    assert records[0]["fact"]["doi"] is None


def test_sync_endpoint_dry_run_returns_plan(tmp_path: Path):
    records = tmp_path / "records.normalized.json"
    _write_records(records)
    client = _make_panel(tmp_path).app.test_client()
    vault = tmp_path / "vault"

    response = client.post(
        "/api/sync",
        json={"records": str(records), "vault": str(vault), "apply": False},
    )

    assert response.status_code == 200
    plan = response.get_json()["plan"]
    assert plan["mode"] == "dry-run"
    assert plan["applied"] is False
    assert plan["counts"]["add"] >= 2
    assert not (vault / "10 文献").exists()


def test_sync_endpoint_apply_writes_vault(tmp_path: Path):
    records = tmp_path / "records.normalized.json"
    _write_records(records)
    client = _make_panel(tmp_path).app.test_client()
    vault = tmp_path / "vault2"

    response = client.post(
        "/api/sync",
        json={"records": str(records), "vault": str(vault), "apply": True},
    )

    assert response.status_code == 200
    assert response.get_json()["plan"]["applied"] is True
    assert (vault / "10 文献").exists()


def test_sync_endpoint_missing_vault_returns_400(tmp_path: Path):
    client = _make_panel(tmp_path).app.test_client()

    response = client.post("/api/sync", json={"apply": False})

    assert response.status_code == 400
