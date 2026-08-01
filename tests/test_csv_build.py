from pathlib import Path
from tempfile import TemporaryDirectory
import json

from zotero_lit.build import build


def test_csv_build_generates_artifacts_and_mapping_report():
    with TemporaryDirectory() as temp_dir:
        summary = build("examples/good/zotero-export-sample.csv", temp_dir)
        out = Path(temp_dir)

        assert summary["records"] == 2
        assert summary["input"]["format"] == "csv"
        assert summary["input"]["column_mapping"]["DOI"] == "doi"
        assert summary["warning_counts"] == {"missing_pdf": 2}
        assert summary["decision_counts"]["deterministic_enhancement:suggested_field"] == 1
        assert summary["ai_suggestion_counts"]["summary_suggestion"] == 2
        assert summary["input"]["column_mapping"]["Editor"] == "editors"
        assert "Editor" not in summary["input"]["unmapped_columns"]
        for name in [
            "records.normalized.json",
            "zotero.csl.json",
            "evidence.json",
            "index.html",
            "summary.json",
            "obsidian",
        ]:
            assert (out / name).exists(), name

        evidence = json.loads((out / "evidence.json").read_text(encoding="utf-8"))
        normalized = json.loads((out / "records.normalized.json").read_text(encoding="utf-8"))
        csl = json.loads((out / "zotero.csl.json").read_text(encoding="utf-8"))
        assert evidence["input"]["format"] == "csv"
        assert evidence["input"]["missing_core_columns"] == []
        assert evidence["records"][0]["field_sources"]["creators"] == (
            "csv:Author+csv:Editor+csv:Translator+csv:Contributor+csv:Book Author"
        )
        assert normalized[0]["fact"]["creators"][3]["creator_type"] == "editor"
        assert csl[0]["editor"][0]["family"] == "Editor"
        assert csl[0]["translator"][0]["family"] == "Translator"
        assert csl[0]["container-author"][0]["family"] == "BookAuthor"
        assert evidence["records"][1]["decisions"][-1]["source"] == "deterministic_enhancement"
        assert evidence["records"][1]["ai_suggestions"][0]["source"] == "local_stub"
        assert summary["obsidian"]["notes"] == 2
