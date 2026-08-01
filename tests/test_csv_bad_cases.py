from pathlib import Path
from tempfile import TemporaryDirectory

from zotero_lit.build import build


def test_csv_missing_title_is_a_stable_error():
    with TemporaryDirectory() as temp_dir:
        summary = build("examples/bad/missing-title.csv", temp_dir)

    assert summary["records"] == 1
    assert summary["errors"] == 1
    assert summary["error_counts"] == {"missing_title": 1}


def test_csv_invalid_doi_is_a_stable_error():
    with TemporaryDirectory() as temp_dir:
        summary = build("examples/bad/invalid-doi.csv", temp_dir)

    assert summary["records"] == 1
    assert summary["errors"] == 1
    assert summary["error_counts"] == {"invalid_doi": 1}


def test_csv_duplicate_doi_is_case_insensitive_warning():
    with TemporaryDirectory() as temp_dir:
        summary = build("examples/bad/duplicate-doi.csv", temp_dir)

    assert summary["records"] == 2
    assert summary["errors"] == 0
    assert summary["warning_counts"]["duplicate_doi"] == 2


def test_csv_misaligned_row_is_reported_without_crashing():
    with TemporaryDirectory() as temp_dir:
        summary = build("examples/bad/misaligned-row.csv", temp_dir)

    assert summary["records"] == 1
    assert summary["errors"] == 0
    assert summary["warning_counts"]["csv_extra_columns"] == 1
    assert summary["input"]["row_format_warnings"][0]["row_number"] == 1
    assert summary["input"]["row_format_warnings"][0]["extra_values"] == ["unexpected-extra-value"]


def test_csv_missing_core_columns_are_visible_in_input_report():
    with TemporaryDirectory() as temp_dir:
        summary = build("examples/bad/missing-core-columns.csv", temp_dir)

    assert summary["records"] == 1
    assert summary["input"]["missing_core_columns"] == [
        "Author",
        "DOI",
        "Publication Title",
        "File Attachments",
    ]
    assert Path("examples/bad/missing-core-columns.csv").exists()
