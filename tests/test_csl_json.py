from zotero_lit.exporters.csl_json import export_csl_json
from zotero_lit.model import NormalizedRecord


def _record(item_type: str) -> NormalizedRecord:
    return NormalizedRecord(
        id=f"id-{item_type}",
        fact={
            "item_type": item_type,
            "title": "Title",
            "creators": [],
            "year": 2026,
        },
        management={},
    )


def test_csl_type_maps_zotero_item_types_to_csl_vocabulary():
    csl = export_csl_json([_record("journalArticle"), _record("bookSection"), _record("conferencePaper")])

    assert [item["type"] for item in csl] == ["article-journal", "chapter", "paper-conference"]


def test_csl_type_falls_back_to_generic_article_for_unknown():
    csl = export_csl_json([_record("someUnknownType")])

    assert csl[0]["type"] == "article"
