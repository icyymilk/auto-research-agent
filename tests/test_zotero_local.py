from __future__ import annotations

from zotero_lit.classifier import classify_record
from zotero_lit.normalizer import normalize_record
from zotero_lit.zotero_local import fetch_local_records


class FakeZotero:
    def __init__(self) -> None:
        self.children_calls: list[str] = []
        self.items_calls: list[dict[str, str]] = []

    def top(self, **kwargs):
        assert kwargs == {}
        return "top-query"

    def collections(self, **kwargs):
        assert kwargs == {}
        return "collections-query"

    def collection_items_top(self, collection, **kwargs):
        assert collection == "COLL1"
        assert kwargs == {"limit": 1}
        return [_item("PAPER1", title="Alpha Paper")]

    def children(self, item, **kwargs):
        assert kwargs == {}
        self.children_calls.append(item)
        return f"children:{item}"

    def items(self, **kwargs):
        self.items_calls.append(kwargs)
        assert kwargs == {"itemType": "annotation"}
        return "annotations-query"

    def everything(self, query):
        return {
            "top-query": [
                _item("PAPER2", title="Zeta Paper"),
                _item("PAPER1", title="Alpha Paper"),
                {"data": {"key": "ORPHAN", "itemType": "attachment"}},
            ],
            "collections-query": [
                {"data": {"key": "COLL1", "name": "Research/Methods"}},
            ],
            "children:PAPER1": [
                {
                    "data": {
                        "key": "NOTE1",
                        "itemType": "note",
                        "note": "<p>A child note.</p>",
                    }
                },
                {
                    "data": {
                        "key": "PDF1",
                        "itemType": "attachment",
                        "title": "Full Text PDF",
                        "contentType": "application/pdf",
                        "filename": "paper.pdf",
                    }
                },
            ],
            "annotations-query": [
                {
                    "data": {
                        "key": "ANN2",
                        "itemType": "annotation",
                        "parentItem": "PDF1",
                        "annotationType": "note",
                        "annotationText": "",
                        "annotationComment": "Second thought",
                        "annotationColor": "#ffd400",
                        "annotationPageLabel": "10",
                        "annotationSortIndex": "00010|000001|00000",
                        "annotationPosition": '{"pageIndex":9}',
                        "tags": [{"tag": "question", "type": 0}],
                    }
                },
                {
                    "data": {
                        "key": "ANN1",
                        "itemType": "annotation",
                        "parentItem": "PDF1",
                        "annotationType": "highlight",
                        "annotationText": "Verified quotation",
                        "annotationComment": "Important",
                        "annotationColor": "#2ea8e5",
                        "annotationPageLabel": "2",
                        "annotationSortIndex": "00002|000001|00000",
                        "annotationPosition": '{"pageIndex":1}',
                        "tags": [],
                    }
                },
                {
                    "data": {
                        "key": "UNRELATED",
                        "itemType": "annotation",
                        "parentItem": "OTHERPDF",
                        "annotationType": "highlight",
                        "annotationText": "Must not be attached to PAPER1",
                        "annotationComment": "",
                        "annotationPageLabel": "1",
                        "annotationSortIndex": "00001|000001|00000",
                        "tags": [],
                    }
                },
            ],
            "children:PAPER2": [],
        }[query]


def _item(key: str, *, title: str) -> dict:
    return {
        "data": {
            "key": key,
            "version": 7,
            "itemType": "journalArticle",
            "title": title,
            "creators": [
                {
                    "creatorType": "author",
                    "firstName": "Ada",
                    "lastName": "Lovelace",
                },
                {
                    "creatorType": "author",
                    "name": "Research Collective",
                },
            ],
            "abstractNote": "Verified abstract",
            "publicationTitle": "Reliable Systems",
            "date": "2026-07-01",
            "DOI": "10.1000/LOCAL",
            "url": "https://example.test/paper",
            "citationKey": "Lovelace2026Reliable",
            "tags": [
                {"tag": "agent debugging", "type": 0},
                {"tag": "automatic-keyword", "type": 1},
            ],
            "collections": ["COLL1"],
            "dateAdded": "2026-07-01T00:00:00Z",
            "dateModified": "2026-07-02T00:00:00Z",
        }
    }


def test_fetches_local_items_children_and_annotations_deterministically():
    client = FakeZotero()

    result = fetch_local_records(client=client)

    assert [record.data["zotero_key"] for record in result.records] == ["PAPER1", "PAPER2"]
    assert client.children_calls == ["PAPER1", "PAPER2"]
    assert client.items_calls == [{"itemType": "annotation"}]
    assert result.summary == {
        "items": 2,
        "attachments": 1,
        "notes": 1,
        "annotations": 2,
        "collection": None,
    }

    raw = result.records[0]
    assert raw.source_format == "zotero"
    assert raw.data["collections"] == ["Research/Methods"]
    assert raw.data["topics"] == ["agent debugging"]
    assert raw.data["tags"] == [
        {"name": "agent debugging", "source": "manual"},
        {"name": "automatic-keyword", "source": "automatic"},
    ]
    assert [annotation["key"] for annotation in raw.data["annotations"]] == ["ANN1", "ANN2"]


def test_zotero_record_normalizes_without_losing_roles_or_management_data():
    raw = fetch_local_records(client=FakeZotero(), collection="COLL1", limit=1).records[0]

    record = classify_record(normalize_record(raw), {})

    assert record.fact["zotero_key"] == "PAPER1"
    assert record.fact["citation_key"] == "Lovelace2026Reliable"
    assert record.fact["creators"] == [
        {
            "creator_type": "author",
            "given": "Ada",
            "family": "Lovelace",
        },
        {
            "creator_type": "author",
            "given": "",
            "family": "Research Collective",
        },
    ]
    assert record.field_sources["title"] == "zotero:title"
    assert record.management["topics"] == [
        {"name": "agent debugging", "source": "zotero_manual"},
    ]
    assert record.management["collections"] == []
    assert record.management["zotero_collections"] == ["Research/Methods"]
    assert record.management["tags"][1]["source"] == "automatic"
    assert record.management["attachments"][0]["key"] == "PDF1"
    assert record.management["notes"][0]["key"] == "NOTE1"
    assert record.management["annotations"][0]["text"] == "Verified quotation"
    assert record.management["annotations"][0]["zotero_uri"].endswith("?page=2&annotation=ANN1")
