from __future__ import annotations

from zotero_lit.agent_api.contracts import CandidatePaper
from zotero_lit.agent_api.identity import resolve_candidates
from zotero_lit.model import NormalizedRecord


def _zotero_record(
    key: str,
    *,
    title: str,
    doi: str | None = None,
    family: str = "Vaswani",
) -> NormalizedRecord:
    return NormalizedRecord(
        id=f"rec-{key}",
        fact={
            "zotero_key": key,
            "title": title,
            "doi": doi,
            "creators": [{"family": family, "given": "A"}],
        },
        management={},
    )


def _candidate(
    cid: str,
    *,
    title: str | None = None,
    doi: str | None = None,
    arxiv_url: str | None = None,
    arxiv_id: str | None = None,
    zotero_key: str | None = None,
    openreview_id: str | None = None,
    creators: list[dict] | None = None,
) -> CandidatePaper:
    return CandidatePaper(
        candidate_id=cid,
        title=title,
        doi=doi,
        arxiv_url=arxiv_url,
        arxiv_id=arxiv_id,
        openreview_id=openreview_id,
        zotero_key=zotero_key,
        creators=creators or [{"family": "Vaswani", "given": "A"}],
    )


def test_matches_by_zotero_key_case_insensitive() -> None:
    records = [_zotero_record("AB12CD34", title="Some Paper", doi="10.1/x")]
    candidate = _candidate("c1", title="Some Paper", zotero_key="ab12cd34")
    resolution = resolve_candidates([candidate], records)[0]
    assert resolution.library_status == "in_library"
    assert resolution.matched_zotero_key == "AB12CD34"
    assert resolution.canonical_id == "rec-AB12CD34"
    assert resolution.evidence[0]["signal"] == "zotero_key"


def test_matches_by_normalized_doi() -> None:
    records = [_zotero_record("KEY1", title="Some Paper", doi="10.1000/xyz")]
    candidate = _candidate("c1", title="Some Paper", doi="https://doi.org/10.1000/xyz")
    resolution = resolve_candidates([candidate], records)[0]
    assert resolution.library_status == "in_library"
    assert resolution.matched_zotero_key == "KEY1"
    assert resolution.evidence[0]["signal"] == "doi"


def test_matches_by_title_and_first_author_family() -> None:
    records = [_zotero_record("KEY2", title="Attention Is All You Need", doi="10.2/attn")]
    candidate = _candidate("c1", title="Attention Is All You Need!", creators=[{"family": "Vaswani", "given": "A"}])
    resolution = resolve_candidates([candidate], records)[0]
    assert resolution.library_status == "in_library"
    assert resolution.matched_zotero_key == "KEY2"
    assert resolution.evidence[0]["signal"] == "title_first_author"


def test_title_match_ignores_managed_year_venue_prefix() -> None:
    records = [_zotero_record("KEYP", title="【2024 NeurIPS】 Pareto Alignment", family="Chen")]
    candidate = _candidate(
        "c1",
        title="Pareto Alignment",
        creators=[{"family": "Chen", "given": "A"}],
    )
    resolution = resolve_candidates([candidate], records)[0]
    assert resolution.library_status == "in_library"
    assert resolution.matched_zotero_key == "KEYP"


def test_not_in_library_when_no_match() -> None:
    resolution = resolve_candidates([_candidate("c1", title="Brand New", doi="10.9/new")], [])[0]
    assert resolution.library_status == "not_in_library"
    assert resolution.matched_zotero_key is None
    assert resolution.canonical_id == "doi:10.9/new"
    assert resolution.conflicts == []


def test_ambiguous_on_multiple_doi_matches() -> None:
    records = [
        _zotero_record("KEYA", title="Dup One", doi="10.dup/1", family="A"),
        _zotero_record("KEYB", title="Dup Two", doi="10.dup/1", family="B"),
    ]
    candidate = _candidate("c1", title="Dup Paper", doi="10.dup/1")
    resolution = resolve_candidates([candidate], records)[0]
    assert resolution.library_status == "ambiguous"
    assert resolution.conflicts[0]["type"] == "multiple_doi_matches"
    assert set(resolution.conflicts[0]["library_keys"]) == {"KEYA", "KEYB"}


def test_same_title_different_author_not_merged() -> None:
    records = [_zotero_record("KEY3", title="Shared Title", doi=None, family="Smith")]
    candidate = _candidate("c1", title="Shared Title", creators=[{"family": "Jones", "given": "B"}])
    resolution = resolve_candidates([candidate], records)[0]
    assert resolution.library_status == "ambiguous"
    assert resolution.conflicts[0]["type"] == "same_title_different_author"
    assert resolution.matched_zotero_key is None
    assert resolution.conflicts[0]["library_keys"] == ["KEY3"]


def test_doi_conflict_prevents_merge() -> None:
    records = [_zotero_record("KEY5", title="Attention Is All You Need", doi="10.2/attn")]
    candidate = _candidate(
        "c1",
        title="Attention Is All You Need",
        doi="10.9999/other",
        creators=[{"family": "Vaswani", "given": "A"}],
    )
    resolution = resolve_candidates([candidate], records)[0]
    assert resolution.library_status == "ambiguous"
    assert resolution.conflicts[0]["type"] == "doi_conflict"
    assert resolution.matched_zotero_key is None


def test_missing_doi_still_allows_title_merge() -> None:
    records = [_zotero_record("KEY6", title="Fill Me", doi=None, family="Vaswani")]
    candidate = _candidate("c1", title="Fill Me", doi="10.3/fill", creators=[{"family": "Vaswani", "given": "A"}])
    resolution = resolve_candidates([candidate], records)[0]
    assert resolution.library_status == "in_library"
    assert resolution.matched_zotero_key == "KEY6"
    assert resolution.evidence[0]["signal"] == "title_first_author"


def test_merged_source_ids_from_arxiv_url() -> None:
    records = [_zotero_record("KEYX", title="Paper X", doi="10.1234/x", family="Doe")]
    candidate = _candidate(
        "c1",
        title="Paper X",
        doi="10.1234/x",
        arxiv_url="https://arxiv.org/abs/2310.00001",
        creators=[{"family": "Doe", "given": "J"}],
    )
    resolution = resolve_candidates([candidate], records)[0]
    assert resolution.library_status == "in_library"
    assert resolution.merged_source_ids["doi"] == ["10.1234/x"]
    assert resolution.merged_source_ids["arxiv"] == ["2310.00001"]
    assert resolution.merged_source_ids["zotero"] == ["KEYX"]
