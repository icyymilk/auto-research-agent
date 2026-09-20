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
        self.item_by_key = {
            "ITEM1234": {
                "key": "ITEM1234",
                "version": 1,
                "data": {"title": "Example", "collections": ["RL123456"]},
            }
        }
        self.children_by_parent = {"ITEM1234": []}
        self.items_calls = []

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
        return self.item_by_key[key]

    def items(self, **kwargs):
        self.items_calls.append(kwargs)
        keys = str(kwargs["itemKey"]).split(",")
        return [self.item_by_key[key] for key in keys if key in self.item_by_key]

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

    def update_item(self, payload):
        self.item_by_key[payload["key"]] = payload
        return True

    def create_items(self, payloads):
        payload = payloads[0]
        child = {
            "key": "LINK1234",
            "data": {
                "itemType": "attachment",
                "contentType": payload["contentType"],
                "title": payload["title"],
                "linkMode": payload["linkMode"],
                "path": payload["path"],
                "parentItem": payload["parentItem"],
            },
        }
        self.children_by_parent[payload["parentItem"]].append(child)
        return {"successful": {"0": child}, "failed": {}}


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
    assert receipt["items"][0]["content_verified"] is True
    assert receipt["items"][0]["matching_attachment_keys_after"] == ["PDF12345"]
    assert fake.items_calls == [{"itemKey": "ITEM1234"}, {"itemKey": "ITEM1234"}]


def test_apply_bundle_supports_generic_pdf_and_fill_if_empty(tmp_path, monkeypatch):
    pdf_file = tmp_path / "ITEM1234.pdf"
    pdf_file.write_bytes(b"%PDF-" + b"x" * 10_000)
    fake = FakeZotero(pdf_file)
    fake.item_by_key["ITEM1234"]["data"]["publicationTitle"] = ""
    monkeypatch.setattr(MODULE.zotero, "Zotero", lambda *_args, **_kwargs: fake)

    receipt = MODULE.apply_bundle(
        manifest={
            "bundle_id": "generic-bundle-v1",
            "collections": {"ensure": [{"name": "Multi Objective"}]},
            "items": [
                {
                    "item_key": "ITEM1234",
                    "identity": "doi:10.1000/example",
                    "pdf_filename": "ITEM1234.pdf",
                    "source_url": "https://example.org/paper.pdf",
                    "fill_if_empty": {"publicationTitle": "Journal"},
                }
            ],
        },
        pdf_dir=tmp_path,
        library_id="123",
        api_key="secret",
        apply=True,
    )

    row = receipt["items"][0]
    assert row["identity"] == "doi:10.1000/example"
    assert row["resolved_url"] == "https://example.org/paper.pdf"
    assert row["metadata_filled"] == {"publicationTitle": "Journal"}
    assert row["matching_attachment_keys_after"] == ["PDF12345"]
    assert receipt["verified"] is True


def test_apply_bundle_supports_local_linked_pdf(tmp_path, monkeypatch):
    pdf_file = tmp_path / "ITEM1234.pdf"
    pdf_file.write_bytes(b"%PDF-" + b"x" * 10_000)
    fake = FakeZotero(pdf_file)
    fake.created = True
    monkeypatch.setattr(MODULE.zotero, "Zotero", lambda *_args, **_kwargs: fake)

    receipt = MODULE.apply_bundle(
        manifest={
            "bundle_id": "linked-bundle-v1",
            "collections": {"ensure": [{"name": "Multi Objective"}]},
            "items": [
                {
                    "item_key": "ITEM1234",
                    "identity": "doi:10.1000/example",
                    "pdf_filename": "ITEM1234.pdf",
                    "source_url": "https://example.org/paper.pdf",
                }
            ],
        },
        pdf_dir=tmp_path,
        library_id="123",
        api_key="secret",
        apply=True,
        attachment_mode="linked",
        linked_root=tmp_path / "linked",
    )

    row = receipt["items"][0]
    assert row["attachment_mode"] == "linked"
    assert row["matching_attachment_keys_after"] == ["LINK1234"]
    assert receipt["verified"] is True


def test_existing_pdf_is_reused_even_when_filename_differs(tmp_path, monkeypatch):
    fake = FakeZotero(tmp_path / "unused.pdf")
    fake.created = True
    fake.children_by_parent["ITEM1234"] = [
        {
            "key": "EXISTING",
            "data": {
                "itemType": "attachment",
                "contentType": "application/pdf",
                "filename": "publisher-copy.pdf",
            },
        }
    ]
    monkeypatch.setattr(MODULE.zotero, "Zotero", lambda *_args, **_kwargs: fake)

    receipt = MODULE.apply_bundle(
        manifest={
            "bundle_id": "reuse-v1",
            "collections": {"ensure": [{"name": "Multi Objective"}]},
            "items": [{"item_key": "ITEM1234", "pdf_filename": "expected.pdf"}],
        },
        pdf_dir=tmp_path,
        library_id="123",
        api_key="secret",
        apply=True,
    )

    assert receipt["items"][0]["pdf_status"] == "present"
    assert receipt["items"][0]["matching_attachment_keys_after"] == ["EXISTING"]
    assert receipt["verified"] is True


def test_one_bad_item_does_not_hide_prior_success(tmp_path, monkeypatch):
    first_pdf = tmp_path / "ITEM1234.pdf"
    first_pdf.write_bytes(b"%PDF-" + b"x" * 10_000)
    fake = FakeZotero(first_pdf)
    fake.created = True
    fake.item_by_key["ITEM5678"] = {
        "key": "ITEM5678",
        "version": 1,
        "data": {"title": "Second", "collections": [fake.collection_key]},
    }
    fake.children_by_parent["ITEM5678"] = []
    monkeypatch.setattr(MODULE.zotero, "Zotero", lambda *_args, **_kwargs: fake)
    checkpoints = []

    receipt = MODULE.apply_bundle(
        manifest={
            "bundle_id": "partial-v1",
            "collections": {"ensure": [{"name": "Multi Objective"}]},
            "items": [
                {"item_key": "ITEM1234", "pdf_filename": "ITEM1234.pdf"},
                {"item_key": "ITEM5678", "pdf_filename": "missing.pdf"},
            ],
        },
        pdf_dir=tmp_path,
        library_id="123",
        api_key="secret",
        apply=True,
        checkpoint=lambda value: checkpoints.append(len(value["items"])),
    )

    assert [row["status"] for row in receipt["items"]] == ["ok", "failed"]
    assert receipt["summary"]["ok"] == 1
    assert receipt["summary"]["failed"] == 1
    assert checkpoints[:2] == [1, 2]


def test_auto_mode_switches_whole_remaining_batch_to_persistent_links(tmp_path, monkeypatch):
    for key in ("ITEM1234", "ITEM5678"):
        (tmp_path / f"{key}.pdf").write_bytes(b"%PDF-" + key.encode() * 2000)
    fake = FakeZotero(tmp_path / "ITEM1234.pdf")
    fake.created = True
    fake.item_by_key["ITEM5678"] = {
        "key": "ITEM5678",
        "version": 1,
        "data": {"title": "Second", "collections": [fake.collection_key]},
    }
    fake.children_by_parent["ITEM5678"] = []
    upload_calls = []

    def quota_failure(files, parentid=None):
        upload_calls.append(parentid)
        ghost = {
            "key": "GHOST123",
            "data": {
                "key": "GHOST123",
                "itemType": "attachment",
                "linkMode": "imported_file",
                "contentType": "application/pdf",
                "filename": Path(files[0]).name,
            },
        }
        fake.children_by_parent[parentid].append(ghost)
        raise RuntimeError("413 file would exceed quota")

    fake.attachment_simple = quota_failure
    monkeypatch.setattr(MODULE.zotero, "Zotero", lambda *_args, **_kwargs: fake)
    linked_root = tmp_path / "persistent"

    receipt = MODULE.apply_bundle(
        manifest={
            "bundle_id": "auto-v1",
            "collections": {"ensure": [{"name": "Multi Objective"}]},
            "items": [
                {"item_key": "ITEM1234", "pdf_filename": "ITEM1234.pdf"},
                {"item_key": "ITEM5678", "pdf_filename": "ITEM5678.pdf"},
            ],
        },
        pdf_dir=tmp_path,
        library_id="123",
        api_key="secret",
        apply=True,
        attachment_mode="auto",
        linked_root=linked_root,
    )

    assert upload_calls == ["ITEM1234"]
    assert [row["pdf_status"] for row in receipt["items"]] == [
        "attached_linked",
        "attached_linked",
    ]
    assert receipt["items"][0]["quota_fallback"] is True
    assert (linked_root / "auto-v1" / "ITEM1234.pdf").is_file()
    assert (linked_root / "auto-v1" / "ITEM5678.pdf").is_file()
    assert receipt["verified"] is True
