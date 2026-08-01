from pathlib import Path

from zotero_lit.loader import load_records


def test_loads_zotero_csv_and_maps_columns():
    records = load_records(Path("examples/good/zotero-export-sample.csv"))

    assert len(records) == 2
    assert records[0].source_format == "csv"
    assert records[0].data["title"] == "A Survey of Reinforcement Learning for Large Reasoning Models"
    assert records[0].data["authors"] == ["Zhang, Kaiyan", "Zuo, Yuxin", "Zhou, Bowen"]
    assert records[0].data["doi"] == "10.48550/arXiv.2509.08827"
    assert records[0].data["topics"] == ["agent debugging", "software testing"]
    assert records[0].source_meta["column_mapping"]["Title"] == "title"
    assert records[0].source_meta["missing_core_columns"] == []
    assert records[0].source_meta["unmapped_columns"] == ["Link Attachments"]


def test_loads_zotero_creator_columns():
    records = load_records(Path("examples/good/zotero-export-sample.csv"))

    assert records[0].data["editors"] == ["Editor, Example"]
    assert records[0].data["translators"] == ["Translator, Example"]
    assert records[0].data["contributors"] == ["Contributor, Example"]
    assert records[0].data["book_authors"] == ["BookAuthor, Example"]
    assert records[0].source_meta["column_mapping"]["Editor"] == "editors"
    assert "Editor" not in records[0].source_meta["unmapped_columns"]


def test_reports_malformed_csv_rows():
    records = load_records(Path("examples/bad/misaligned-row.csv"))

    assert records[0].source_meta["row_format_warnings"][0]["code"] == "csv_extra_columns"
