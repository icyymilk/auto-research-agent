from zotero_lit.enhancer import enhance_records
from zotero_lit.loader import load_records
from zotero_lit.model import RawRecord
from zotero_lit.normalizer import normalize_record


def test_derives_missing_doi_from_doi_url_with_source():
    record = normalize_record(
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

    enhanced = enhance_records([record])[0]

    assert enhanced.fact["doi"] == "10.5555/example.doi"
    assert enhanced.field_sources["doi"] == "derived_from_url"
    assert "missing_doi" not in [warning.code for warning in enhanced.warnings]
    assert enhanced.decisions[0].source == "deterministic_enhancement"


def test_suggests_doi_url_without_overwriting_fact_url():
    record = normalize_record(
        RawRecord(
            data={
                "title": "DOI Only",
                "authors": ["Doe, Jane"],
                "doi": "10.5555/example",
                "topics": ["software testing"],
            },
            source_path="inline.yaml",
        )
    )

    enhanced = enhance_records([record])[0]

    assert enhanced.fact["url"] is None
    assert enhanced.decisions[0].value == {"field": "url", "value": "https://doi.org/10.5555/example"}


def test_warns_for_duplicate_doi_and_doi_url_mismatch():
    first = normalize_record(
        RawRecord(
            data={
                "title": "First",
                "authors": ["Doe, Jane"],
                "doi": "10.5555/DUP",
                "url": "https://doi.org/10.5555/other",
                "topics": ["software testing"],
            },
            source_path="inline.yaml",
        )
    )
    second = normalize_record(
        RawRecord(
            data={
                "title": "Second",
                "authors": ["Doe, Jane"],
                "doi": "10.5555/dup",
                "topics": ["software testing"],
            },
            source_path="inline.yaml",
        )
    )

    records = enhance_records([first, second])
    first_codes = [warning.code for warning in records[0].warnings]
    second_codes = [warning.code for warning in records[1].warnings]

    assert "doi_url_mismatch" in first_codes
    assert "duplicate_doi" in first_codes
    assert "duplicate_doi" in second_codes


def test_warns_for_invalid_issn_and_date_year_mismatch():
    record = normalize_record(
        RawRecord(
            data={
                "title": "Bad Facts",
                "authors": ["Doe, Jane"],
                "doi": "10.5555/example",
                "issn": "0885-6125, bad-issn",
                "date": "2025-10-09",
                "year": "2024",
                "topics": ["software testing"],
            },
            source_path="inline.yaml",
        )
    )

    enhanced = enhance_records([record])[0]
    codes = [warning.code for warning in enhanced.warnings]

    assert "invalid_issn" in codes
    assert "date_year_mismatch" in codes


def test_normalizes_issn_separators_and_uppercases_check_digit():
    record = normalize_record(
        RawRecord(
            data={
                "title": "ISSN Norm",
                "authors": ["Doe, Jane"],
                "doi": "10.5555/example",
                "issn": "08856125, 1234-567x",
                "topics": ["software testing"],
            },
            source_path="inline.yaml",
        )
    )

    enhanced = enhance_records([record])[0]

    assert enhanced.fact["issn"] == "0885-6125, 1234-567X"
    assert enhanced.field_sources["issn"].endswith(":normalized_issn")
    issn_decisions = [
        d for d in enhanced.decisions if d.kind == "fact_enhancement" and d.value.get("field") == "issn"
    ]
    assert issn_decisions
    assert issn_decisions[0].value["value"] == "0885-6125, 1234-567X"


def test_issn_unchanged_produces_no_normalization_decision():
    record = normalize_record(
        RawRecord(
            data={
                "title": "ISSN Already Normal",
                "authors": ["Doe, Jane"],
                "doi": "10.5555/example",
                "issn": "0885-6125, 1573-0565",
                "topics": ["software testing"],
            },
            source_path="inline.yaml",
        )
    )

    enhanced = enhance_records([record])[0]

    assert enhanced.fact["issn"] == "0885-6125, 1573-0565"
    assert not [d for d in enhanced.decisions if d.kind == "fact_enhancement"]


def test_extracts_arxiv_id_from_url_as_suggestion_without_writing_fact():
    record = normalize_record(
        RawRecord(
            data={
                "title": "ArXiv Paper",
                "authors": ["Doe, Jane"],
                "url": "https://arxiv.org/abs/2405.12345",
                "topics": ["software testing"],
            },
            source_path="inline.yaml",
        )
    )

    enhanced = enhance_records([record])[0]

    arxiv = [
        d for d in enhanced.decisions
        if d.kind == "suggested_field" and d.value.get("field") == "arxiv_id"
    ]
    assert arxiv
    assert arxiv[0].value["value"] == "2405.12345"
    assert "arxiv_id" not in enhanced.fact


def test_extracts_arxiv_id_from_arxiv_doi():
    record = normalize_record(
        RawRecord(
            data={
                "title": "ArXiv DOI",
                "authors": ["Doe, Jane"],
                "doi": "10.48550/arXiv.2405.12345",
                "topics": ["software testing"],
            },
            source_path="inline.yaml",
        )
    )

    enhanced = enhance_records([record])[0]

    arxiv = [
        d for d in enhanced.decisions
        if d.kind == "suggested_field" and d.value.get("field") == "arxiv_id"
    ]
    assert arxiv
    assert arxiv[0].value["value"] == "2405.12345"


def test_non_arxiv_url_produces_no_arxiv_suggestion():
    record = normalize_record(
        RawRecord(
            data={
                "title": "Regular URL",
                "authors": ["Doe, Jane"],
                "doi": "10.5555/example",
                "url": "https://link.springer.com/article/10.1007/xyz",
                "topics": ["software testing"],
            },
            source_path="inline.yaml",
        )
    )

    enhanced = enhance_records([record])[0]

    arxiv = [d for d in enhanced.decisions if d.value.get("field") == "arxiv_id"]
    assert not arxiv


def test_preserves_volume_issue_pages_as_strings():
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

    record = enhance_records([normalize_record(raw)])[0]

    assert record.fact["volume"] == "49"
    assert record.fact["issue"] == "2-3"
    assert record.fact["pages"] == "193-208"
    assert record.field_sources["issue"].endswith(":string_preserved")

