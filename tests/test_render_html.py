from zotero_lit.build import make_summary, make_input_report
from zotero_lit.classifier import classify_record
from zotero_lit.loader import load_records
from zotero_lit.normalizer import normalize_record
from zotero_lit.render_html import render_html


def test_html_dashboard_exposes_filters_creator_types_and_mapping():
    raw_records = load_records("examples/good/zotero-export-sample.csv")
    records = [classify_record(normalize_record(raw), {}) for raw in raw_records]
    input_report = make_input_report(raw_records)
    summary = make_summary(records, input_report)

    html = render_html(records, summary)

    assert 'data-filter="missing_pdf"' in html
    assert "Creator Type" in html
    assert "editor" in html
    assert "translator" in html
    assert "CSV Column Mapping" in html
    assert "Editor" in html
    assert "editors" in html
    assert "Row Format Warnings" in html


def test_html_dashboard_renders_csv_row_format_warnings():
    raw_records = load_records("examples/bad/misaligned-row.csv")
    records = [normalize_record(raw) for raw in raw_records]
    input_report = make_input_report(raw_records)
    summary = make_summary(records, input_report)

    html = render_html(records, summary)

    assert "csv_extra_columns" in html
    assert "unexpected-extra-value" in html
