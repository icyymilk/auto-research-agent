from __future__ import annotations

from pathlib import Path

import yaml

from zotero_lit.build import build
from zotero_lit.enhancer import (
    DEFAULT_ENHANCE_CONFIG,
    enhance_records,
    load_enhance_config,
)
from zotero_lit.loader import load_records
from zotero_lit.model import RawRecord
from zotero_lit.normalizer import normalize_record


def _record_with_doi_url() -> object:
    return normalize_record(
        RawRecord(
            data={
                "title": "URL DOI",
                "authors": ["Doe, Jane"],
                "url": "https://doi.org/10.5555/Example.DOI",
                "topics": ["software testing"],
            },
            source_path="inline.yaml",
        )
    )


def _write_enhance(tmp_path: Path, rules: dict) -> Path:
    path = tmp_path / "enhance.yaml"
    path.write_text(yaml.safe_dump({"rules": rules}, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def test_load_enhance_config_returns_defaults_when_file_missing(tmp_path: Path):
    config = load_enhance_config(tmp_path / "enhance.yaml")

    assert set(config["rules"]) == set(DEFAULT_ENHANCE_CONFIG["rules"])
    assert all(rule["enabled"] for rule in config["rules"].values())
    assert config["rules"]["check_duplicate_dois"]["min_group"] == 2
    assert config["rules"]["record_string_preservation"]["fields"] == ["volume", "issue", "pages"]


def test_enhance_records_default_config_unchanged_behavior():
    record = _record_with_doi_url()

    enhanced = enhance_records([record])[0]

    assert enhanced.fact["doi"] == "10.5555/example.doi"
    assert enhanced.field_sources["doi"] == "derived_from_url"


def test_disabling_rule_stops_its_effect():
    config = {
        "rules": {
            "derive_doi_from_url": {"enabled": False},
        }
    }

    enhanced = enhance_records([_record_with_doi_url()], config)[0]

    assert enhanced.fact["doi"] is None
    assert "missing_doi" in [warning.code for warning in enhanced.warnings]


def test_load_enhance_config_merges_patch_and_falls_back_to_defaults(tmp_path: Path):
    _write_enhance(
        tmp_path,
        {"derive_doi_from_url": {"enabled": False}},
    )

    config = load_enhance_config(tmp_path / "enhance.yaml")

    assert config["rules"]["derive_doi_from_url"]["enabled"] is False
    assert config["rules"]["suggest_url_from_doi"]["enabled"] is True
    assert config["rules"]["check_duplicate_dois"]["min_group"] == 2


def test_duplicate_min_group_param_controls_threshold(tmp_path: Path):
    first = normalize_record(
        RawRecord(
            data={"title": "First", "authors": ["Doe, Jane"], "doi": "10.5555/DUP", "topics": ["software testing"]},
            source_path="inline.yaml",
        )
    )
    second = normalize_record(
        RawRecord(
            data={"title": "Second", "authors": ["Doe, Jane"], "doi": "10.5555/dup", "topics": ["software testing"]},
            source_path="inline.yaml",
        )
    )

    config_three = {"rules": {"check_duplicate_dois": {"enabled": True, "min_group": 3}}}
    records = enhance_records([first, second], config_three)
    assert not [w for r in records for w in r.warnings if w.code == "duplicate_doi"]

    config_two = {"rules": {"check_duplicate_dois": {"enabled": True, "min_group": 2}}}
    records = enhance_records([first, second], config_two)
    assert len([w for r in records for w in r.warnings if w.code == "duplicate_doi"]) == 2


def test_string_preservation_fields_param(tmp_path: Path):
    raw = RawRecord(
        data={
            "title": "Issue Range",
            "authors": ["Doe, Jane"],
            "doi": "10.5555/example",
            "volume": 49,
            "issue": "2-3",
            "pages": "193-208",
            "topics": ["software testing"],
        },
        source_path="inline.yaml",
    )
    config = {"rules": {"record_string_preservation": {"enabled": True, "fields": ["volume"]}}}

    record = enhance_records([normalize_record(raw)], config)[0]

    assert record.field_sources["volume"].endswith(":string_preserved")
    assert "string_preserved" not in record.field_sources.get("issue", "")
    assert "string_preserved" not in record.field_sources.get("pages", "")


def test_unknown_rule_names_are_ignored(tmp_path: Path):
    _write_enhance(
        tmp_path,
        {
            "derive_doi_from_url": {"enabled": False},
            "not_a_real_rule": {"enabled": True},
        },
    )

    config = load_enhance_config(tmp_path / "enhance.yaml")

    assert "not_a_real_rule" not in config["rules"]
    assert config["rules"]["derive_doi_from_url"]["enabled"] is False


def test_build_reads_enhance_config_from_config_dir(tmp_path: Path):
    input_file = tmp_path / "input.yaml"
    input_file.write_text(
        'title: "DOI from URL"\nauthors: ["Doe, Jane"]\n'
        'url: "https://doi.org/10.5555/Example.DOI"\ntopics: ["software testing"]\n',
        encoding="utf-8",
    )
    _write_enhance(tmp_path, {"derive_doi_from_url": {"enabled": False}})
    out_dir = tmp_path / "out"

    summary = build(input_file, out_dir, config_dir=tmp_path)

    assert summary["records"] == 1
    records = yaml.safe_load((out_dir / "records.normalized.json").read_text(encoding="utf-8"))
    assert records[0]["fact"]["doi"] is None
