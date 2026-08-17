from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import yaml

from zotero_lit.ai_enhance import AI_ENHANCE_VERSION, load_ai_enhance_config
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

    assert set(data) == {"keywords", "enhance", "topic_map", "ai_enhance"}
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
        json={"source": "csv", "csv": "examples/good/zotero-export-sample.csv", "out": str(out)},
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
        json={"source": "csv", "csv": str(input_file), "out": str(out), "config_dir": str(config_dir)},
    )

    assert response.status_code == 200
    records = yaml.safe_load((out / "records.normalized.json").read_text(encoding="utf-8"))
    assert records[0]["fact"]["doi"] is None


class _FakeZoteroClient:
    def __init__(self) -> None:
        self.children_calls: list[str] = []

    def top(self, **kwargs):
        return "top-query"

    def collections(self, **kwargs):
        return "collections-query"

    def collection_items_top(self, collection, **kwargs):
        return []

    def children(self, item, **kwargs):
        self.children_calls.append(item)
        return f"children:{item}"

    def items(self, **kwargs):
        return "annotations-query"

    def everything(self, query):
        return {
            "top-query": [
                {
                    "data": {
                        "key": "PAPER1",
                        "version": 7,
                        "itemType": "journalArticle",
                        "title": "Alpha Paper",
                        "creators": [
                            {
                                "creatorType": "author",
                                "firstName": "Ada",
                                "lastName": "Lovelace",
                            },
                        ],
                        "abstractNote": "Verified abstract",
                        "publicationTitle": "Reliable Systems",
                        "date": "2026-07-01",
                        "DOI": "10.1000/LOCAL",
                        "tags": [],
                        "collections": [],
                        "dateAdded": "2026-07-01T00:00:00Z",
                        "dateModified": "2026-07-02T00:00:00Z",
                    }
                }
            ],
            "collections-query": [],
            "children:PAPER1": [],
            "annotations-query": [],
        }[query]


def test_build_endpoint_local_source_runs_pipeline(tmp_path: Path):
    panel = PanelApp(config_dir=tmp_path / "config", records=tmp_path / "records.normalized.json")
    panel.local_params = {"client": _FakeZoteroClient()}
    client = panel.app.test_client()
    out = tmp_path / "built_local"

    response = client.post(
        "/api/build",
        json={"source": "local", "out": str(out)},
    )

    assert response.status_code == 200
    summary = response.get_json()["summary"]
    assert summary["input"]["format"] == "zotero"
    assert summary["records"] == 1
    assert (out / "summary.json").exists()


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

def _fake_ai_response(payload: dict) -> SimpleNamespace:
    return SimpleNamespace(
        id="response-1",
        usage=SimpleNamespace(
            model_dump=lambda **_: {
                "prompt_tokens": 100,
                "completion_tokens": 50,
                "total_tokens": 150,
            }
        ),
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=json.dumps(payload, ensure_ascii=False)
                )
            )
        ],
    )


def _fake_ai_client() -> PanelApp:
    def _base_item():
        return {
            "confidence": 0.9,
            "reason": "r",
            "topics": [],
            "tags": [],
            "ai_keywords": [],
            "abstract": None,
            "year": None,
            "metadata_candidates": [],
            "importance": None,
            "importance_reason": None,
        }

    payloads = [
        {"records": [_base_item(), _base_item()]},
        {
            "descriptions": [
                {"topic": "llm", "label": "language model", "description": "研究语言模型。"}
            ]
        },
    ]

    class _Completions:
        def __init__(self):
            self.calls = []

        def create(self, **kwargs):
            self.calls.append(kwargs)
            return _fake_ai_response(payloads.pop(0))

    chat_completions = _Completions()

    class _Chat:
        completions = chat_completions

    return SimpleNamespace(chat=_Chat())


def test_get_config_includes_ai_enhance_defaults(tmp_path: Path):
    client = _make_panel(tmp_path).app.test_client()

    data = client.get("/api/config").get_json()

    assert data["ai_enhance"]["thresholds"]["topics"] == 0.8
    assert data["ai_enhance"]["batch_size"] == 10


def test_put_ai_enhance_writes_file_round_trip(tmp_path: Path):
    config_dir = tmp_path / "config"
    client = _make_panel(tmp_path, config_dir).app.test_client()
    payload = {"thresholds": {"topics": 0.5}, "max_records": 3}

    response = client.put("/api/config/ai_enhance", json=payload)

    assert response.status_code == 200
    assert response.get_json()["ok"] is True
    loaded = load_ai_enhance_config(config_dir / "ai_enhance.yaml")
    assert loaded["thresholds"]["topics"] == 0.5
    assert loaded["max_records"] == 3


def test_put_ai_enhance_preserves_thinking_and_retry(tmp_path: Path):
    # 面板保存 ai_enhance 不得静默丢弃 thinking/retry 配置块。
    config_dir = tmp_path / "config"
    client = _make_panel(tmp_path, config_dir).app.test_client()
    payload = {
        "thinking": {"mode": "enabled", "effort": "high"},
        "retry": {"max_attempts": 4, "backoff_seconds": 1.5, "max_backoff_seconds": 30},
    }

    response = client.put("/api/config/ai_enhance", json=payload)

    assert response.status_code == 200
    loaded = load_ai_enhance_config(config_dir / "ai_enhance.yaml")
    assert loaded["thinking"] == {"mode": "enabled", "effort": "high"}
    assert loaded["retry"] == {
        "max_attempts": 4,
        "backoff_seconds": 1.5,
        "max_backoff_seconds": 30,
    }


def test_put_ai_enhance_malformed_returns_400(tmp_path: Path):
    client = _make_panel(tmp_path).app.test_client()

    response = client.put(
        "/api/config/ai_enhance", json={"thresholds": {"topics": "bad"}}
    )

    assert response.status_code == 400
    assert response.get_json()["ok"] is False


def test_put_ai_enhance_out_of_range_returns_400(tmp_path: Path):
    client = _make_panel(tmp_path).app.test_client()

    response = client.put(
        "/api/config/ai_enhance", json={"thresholds": {"topics": 1.5}}
    )

    assert response.status_code == 400


def test_ai_enhance_endpoint_runs_with_injected_client(tmp_path: Path):
    records = tmp_path / "records.normalized.json"
    _write_records(records)
    out = tmp_path / "ai_out"
    client = PanelApp(
        config_dir=tmp_path / "config",
        records=records,
        csv="examples/good/zotero-export-sample.csv",
        out_dir=tmp_path / "out",
        ai_client=_fake_ai_client(),
    ).app.test_client()

    response = client.post(
        "/api/ai-enhance",
        json={"records": str(records), "out": str(out), "mode": "run"},
    )

    assert response.status_code == 200
    result = response.get_json()
    assert result["ok"] is True
    assert result["mode"] == "run"
    assert result["counts"]["records"] == 2
    assert (out / "ai_enhancement.json").exists()
    assert (out / "records.normalized.json").exists()
    written = json.loads((out / "records.normalized.json").read_text(encoding="utf-8"))
    assert written[0]["management"].get("ai_keywords") == []


def test_ai_enhance_reuse_requires_cache(tmp_path: Path):
    records = tmp_path / "records.normalized.json"
    _write_records(records)
    out = tmp_path / "ai_reuse"
    client = _make_panel(tmp_path).app.test_client()

    response = client.post(
        "/api/ai-enhance",
        json={"records": str(records), "out": str(out), "mode": "reuse"},
    )

    assert response.status_code == 400
    assert "缓存不存在" in response.get_json()["error"]


def test_ai_enhance_reuse_reads_cache(tmp_path: Path):
    records = tmp_path / "records.normalized.json"
    _write_records(records)
    out = tmp_path / "ai_run"
    out.mkdir(parents=True, exist_ok=True)
    cache = {
        "version": AI_ENHANCE_VERSION,
        "items": {},
        "order": [],
        "cluster_descriptions": [],
        "usage": [],
        "errors": [],
        "meta": {"model": "deepseek-test", "mode": "run"},
    }
    (out / "ai_enhancement.json").write_text(
        json.dumps(cache), encoding="utf-8"
    )
    client = _make_panel(tmp_path).app.test_client()

    response = client.post(
        "/api/ai-enhance",
        json={"records": str(records), "out": str(out), "mode": "reuse"},
    )

    assert response.status_code == 200
    assert response.get_json()["mode"] == "reuse"
    assert response.get_json()["usage"] == []
