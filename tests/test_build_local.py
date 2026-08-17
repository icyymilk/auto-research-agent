from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from zotero_lit.ai_enhance import AI_ENHANCE_VERSION
from zotero_lit.build import build, main


class FakeZotero:
    def __init__(self) -> None:
        self.children_calls: list[str] = []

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
        assert kwargs == {"itemType": "annotation"}
        return "annotations-query"

    def everything(self, query):
        return {
            "top-query": [
                _item("PAPER2", title="Zeta Paper"),
                _item("PAPER1", title="Alpha Paper"),
            ],
            "collections-query": [
                {"data": {"key": "COLL1", "name": "Research/Methods"}},
            ],
            "children:PAPER1": [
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
            "children:PAPER2": [],
            "annotations-query": [],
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
            ],
            "abstractNote": "Verified abstract",
            "publicationTitle": "Reliable Systems",
            "date": "2026-07-01",
            "DOI": "10.1000/LOCAL",
            "tags": [
                {"tag": "agent debugging", "type": 0},
            ],
            "collections": ["COLL1"],
            "dateAdded": "2026-07-01T00:00:00Z",
            "dateModified": "2026-07-02T00:00:00Z",
        }
    }


def test_build_local_produces_full_artifacts_without_csv():
    with TemporaryDirectory() as temp_dir:
        out = Path(temp_dir) / "dist"
        summary = build(
            None,
            out,
            zotero_local={"client": FakeZotero()},
        )

        assert summary["records"] == 2
        assert summary["input"]["format"] == "zotero"
        assert summary["input"]["library_id"] == "0"
        assert summary["input"]["items"] == 2
        for filename in (
            "records.normalized.json",
            "zotero.csl.json",
            "evidence.json",
            "summary.json",
            "index.html",
        ):
            assert (out / filename).exists()
        assert (out / "obsidian").is_dir()

        records = json.loads((out / "records.normalized.json").read_text(encoding="utf-8"))
        keys = [record["fact"].get("zotero_key") for record in records]
        assert set(keys) == {"PAPER1", "PAPER2"}


def test_build_local_reuse_reads_ai_cache_without_api():
    with TemporaryDirectory() as temp_dir:
        out = Path(temp_dir) / "dist"
        out.mkdir()
        empty_cache = {
            "version": AI_ENHANCE_VERSION,
            "items": {},
            "order": [],
            "cluster_descriptions": [],
            "usage": [],
            "errors": [],
            "meta": {"model": "fake"},
        }
        (out / "ai_enhancement.json").write_text(
            json.dumps(empty_cache), encoding="utf-8"
        )

        summary = build(
            None,
            out,
            zotero_local={"client": FakeZotero()},
            ai_enhance="reuse",
        )

        assert summary["ai_enhancement"]["mode"] == "reuse"
        assert summary["ai_enhancement"]["usage_calls"] == 0
        assert (out / "ai_enhancement.json").exists()


def test_build_local_reuse_raises_when_cache_missing():
    with TemporaryDirectory() as temp_dir:
        out = Path(temp_dir) / "dist"
        with pytest.raises(FileNotFoundError, match="AI 增强缓存不存在"):
            build(
                None,
                out,
                zotero_local={"client": FakeZotero()},
                ai_enhance="reuse",
            )


def test_build_local_requires_input_or_local():
    with pytest.raises(SystemExit):
        main([])


def test_build_local_rejects_input_with_local_flag():
    with pytest.raises(SystemExit):
        main(["--local", "examples/good/minimal.yaml"])
