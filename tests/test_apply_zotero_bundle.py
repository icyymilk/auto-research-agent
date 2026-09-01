from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path


MODULE_PATH = Path(__file__).parents[1] / "scripts" / "apply_zotero_bundle.py"
SPEC = importlib.util.spec_from_file_location("apply_zotero_bundle", MODULE_PATH)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class _Response:
    status_code = 204


class FakeZotero:
    def __init__(self, pdf_file: Path) -> None:
        self.pdf_file = pdf_file
        self.collection_key = "COLL1234"
        self.items = {
            "ITEM1234": {
                "key": "ITEM1234",
                "version": 1,
                "data": {"title": "Example", "collections": ["RL123456"]},
            }
        }
        self.children_by_parent = {"ITEM1234": []}

    @staticmethod
    def everything(value):
        return value

    def collections(self):
        if not hasattr(self, "created"):
            return []
        return [
            {
                "key": self.collection_key,
                "data": {"name": "Multi Objective", "parentCollection": False},
            }
        ]

    def create_collections(self, payload):
        self.created = payload
        return {
            "successful": {
                "0": {
                    "key": self.collection_key,
                    "data": {"key": self.collection_key, "name": "Multi Objective"},
                }
            }
        }

    def item(self, key):
        return self.items[key]

    def addto_collection(self, collection, payload):
        payload["data"]["collections"].append(collection)
        payload["version"] += 1
        return True

    def children(self, parent):
        return self.children_by_parent[parent]

    def attachment_simple(self, files, parentid=None):
        filename = Path(files[0]).name
        child = {
            "key": "PDF12345",
            "data": {
                "itemType": "attachment",
                "contentType": "application/pdf",
                "filename": filename,
                "url": "",
                "md5": hashlib.md5(self.pdf_file.read_bytes(), usedforsecurity=False).hexdigest(),
            },
        }
        self.children_by_parent[parentid].append(child)
        return {"success": [child], "failure": [], "unchanged": []}


def test_apply_bundle_accepts_full_collection_object_and_boolean_patch(tmp_path, monkeypatch):
    pdf_file = tmp_path / "ITEM1234--1234.56789v2.pdf"
    pdf_file.write_bytes(b"%PDF-" + b"x" * 10_000)
    fake = FakeZotero(pdf_file)
    monkeypatch.setattr(MODULE.zotero, "Zotero", lambda *_args, **_kwargs: fake)

    receipt = MODULE.apply_bundle(
        manifest={
            "bundle_id": "bundle-v1",
            "collections": {"ensure": [{"name": "Multi Objective"}]},
            "items": [
                {"item_key": "ITEM1234", "arxiv_id": "1234.56789", "arxiv_version": "v2"}
            ],
        },
        pdf_dir=tmp_path,
        library_id="123",
        api_key="secret",
        apply=True,
    )

    assert receipt["collection"] == {
        "name": "Multi Objective",
        "key": "COLL1234",
        "action": "create",
    }
    assert receipt["verified"] is True
    assert receipt["items"][0]["md5_verified"] is True
    assert receipt["items"][0]["matching_attachment_keys_after"] == ["PDF12345"]
