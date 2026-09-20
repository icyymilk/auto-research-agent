#!/usr/bin/env python3
"""Safely apply a versioned collection/PDF bundle to one Zotero user library."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from pyzotero import zotero


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _md5(path: Path) -> str:
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _pdf_path(pdf_dir: Path, item: dict[str, Any]) -> Path:
    if item.get("pdf_filename"):
        return pdf_dir / str(item["pdf_filename"])
    return pdf_dir / f"{item['item_key']}--{item['arxiv_id']}{item['arxiv_version']}.pdf"


def _is_pdf_attachment(child: dict[str, Any]) -> bool:
    data = child.get("data") or {}
    return not data.get("deleted") and data.get("itemType") == "attachment" and (
        data.get("contentType") == "application/pdf"
        or str(data.get("filename") or "").lower().endswith(".pdf")
    )


def _matches_version(child: dict[str, Any], entry: dict[str, Any]) -> bool:
    if entry.get("reuse_attachment_key") == child.get("key"):
        return True
    data = child.get("data") or {}
    if entry.get("pdf_filename"):
        expected = str(entry["pdf_filename"])
        return (
            str(data.get("filename") or "") == expected
            or Path(str(data.get("path") or "")).name == expected
        )
    marker = f"{entry['arxiv_id']}{entry['arxiv_version']}"
    return marker in str(data.get("filename") or "") or marker in str(data.get("url") or "")


def _items_by_key(client: Any, keys: list[str]) -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    for start in range(0, len(keys), 50):
        query = client.items(itemKey=",".join(keys[start : start + 50]))
        for item in client.everything(query):
            key = str(item.get("key") or (item.get("data") or {}).get("key") or "")
            if key:
                found[key] = item
    return found


def _quota_error(error: Exception) -> bool:
    message = f"{type(error).__name__}: {error}".lower()
    return "requestentitytoolarge" in message or "exceed quota" in message or "413" in message


def _persistent_link_path(
    source: Path,
    *,
    linked_root: Path | None,
    bundle_id: str,
    sha256: str,
) -> Path:
    if linked_root is None:
        raise RuntimeError("linked attachment mode requires --linked-root")
    root = linked_root.expanduser().resolve()
    destination = root / bundle_id / source.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if not destination.is_file() or _sha256(destination) != sha256:
            raise RuntimeError(f"refusing to overwrite linked PDF: {destination}")
    else:
        shutil.copy2(source, destination)
    return destination


def _create_linked_attachment(client: Any, *, key: str, path: Path) -> dict[str, Any]:
    result = client.create_items(
        [
            {
                "itemType": "attachment",
                "linkMode": "linked_file",
                "title": "PDF",
                "path": str(path),
                "contentType": "application/pdf",
                "parentItem": key,
            }
        ]
    )
    if result.get("failed"):
        raise RuntimeError(f"linked attachment creation failed for {key}")
    return {
        "success": len(result.get("successful") or result.get("success") or {}),
        "unchanged": 0,
    }


def _trash_failed_upload_shells(
    client: Any,
    *,
    key: str,
    before_keys: set[str],
    filename: str,
) -> None:
    for child in client.children(key):
        data = child.get("data") or {}
        if (
            str(child.get("key") or data.get("key") or "") not in before_keys
            and data.get("linkMode") == "imported_file"
            and str(data.get("filename") or "") == filename
        ):
            data["deleted"] = 1
            client.update_item(child)


def _apply_entry(
    *,
    client: Any,
    current: dict[str, Any],
    children_before: list[dict[str, Any]],
    entry: dict[str, Any],
    collection_key: str | None,
    pdf_dir: Path,
    bundle_id: str,
    apply: bool,
    attachment_mode: str,
    linked_root: Path | None,
) -> dict[str, Any]:
    key = str(entry["item_key"])
    data = current.get("data") or {}
    pdf_before = [child for child in children_before if _is_pdf_attachment(child)]
    attachment_action = "reuse" if pdf_before else "attach"
    effective_mode = attachment_mode
    attachment_result: dict[str, Any] | None = None
    path: Path | None = None
    sha256: str | None = None
    md5: str | None = None
    size: int | None = None
    quota_fallback = False

    if attachment_action == "attach":
        path = _pdf_path(pdf_dir, entry)
        if not path.is_file() or path.stat().st_size < 10_000 or path.read_bytes()[:5] != b"%PDF-":
            raise RuntimeError(f"invalid PDF for {key}: {path}")
        sha256 = _sha256(path)
        md5 = _md5(path)
        size = path.stat().st_size

    metadata_filled: dict[str, Any] = {}
    for field, value in (entry.get("fill_if_empty") or {}).items():
        if data.get(field) in (None, "", []):
            data[field] = value
            metadata_filled[field] = value
    if apply and metadata_filled:
        updated = client.update_item(current)
        if updated is not True and getattr(updated, "status_code", None) not in (200, 204):
            raise RuntimeError(f"metadata update failed for {key}")

    old_collections = list(data.get("collections") or [])
    membership_action = "skip" if collection_key and collection_key in old_collections else "add"
    if apply and membership_action == "add":
        response = client.addto_collection(str(collection_key), current)
        if response is not True and getattr(response, "status_code", None) != 204:
            raise RuntimeError(f"collection membership failed for {key}")

    if attachment_action == "attach":
        if apply:
            if effective_mode == "linked":
                path = _persistent_link_path(
                    path,
                    linked_root=linked_root,
                    bundle_id=bundle_id,
                    sha256=sha256,
                )
                attachment_result = _create_linked_attachment(client, key=key, path=path)
            else:
                try:
                    result = client.attachment_simple([str(path)], parentid=key)
                    if result.get("failure"):
                        raise RuntimeError(f"attachment upload failed for {key}")
                    attachment_result = {
                        "success": len(result.get("success") or []),
                        "unchanged": len(result.get("unchanged") or []),
                    }
                    effective_mode = "stored"
                except Exception as error:
                    if attachment_mode != "auto" or not _quota_error(error):
                        raise
                    _trash_failed_upload_shells(
                        client,
                        key=key,
                        before_keys={str(child.get("key") or "") for child in children_before},
                        filename=path.name,
                    )
                    path = _persistent_link_path(
                        path,
                        linked_root=linked_root,
                        bundle_id=bundle_id,
                        sha256=sha256,
                    )
                    attachment_result = _create_linked_attachment(client, key=key, path=path)
                    effective_mode = "linked"
                    quota_fallback = True

    children_after = client.children(key) if apply and attachment_action == "attach" else children_before
    pdf_after = [child for child in children_after if _is_pdf_attachment(child)]
    matching_after = pdf_after if attachment_action == "reuse" else [
        child for child in pdf_after if _matches_version(child, {**entry, "pdf_filename": path.name if path else entry.get("pdf_filename")})
    ]
    md5_after = [str((child.get("data") or {}).get("md5") or "") for child in matching_after]
    linked_path_verified = bool(path) and any(
        Path(str((child.get("data") or {}).get("path") or "")).resolve() == path.resolve()
        for child in matching_after
        if (child.get("data") or {}).get("linkMode") == "linked_file"
    )
    pdf_status = "present" if attachment_action == "reuse" else f"attached_{effective_mode}"
    return {
        "item_key": key,
        "title": data.get("title"),
        "identity": entry.get("identity") or entry.get("arxiv_id"),
        "resolved_url": entry.get("source_url") or (
            f"https://arxiv.org/pdf/{entry['arxiv_id']}{entry['arxiv_version']}"
            if entry.get("arxiv_id") and entry.get("arxiv_version")
            else None
        ),
        "status": "ok",
        "pdf_status": pdf_status,
        "metadata_filled": metadata_filled,
        "membership_action": membership_action,
        "attachment_action": attachment_action,
        "attachment_mode": effective_mode,
        "attachment_result": attachment_result,
        "quota_fallback": quota_fallback,
        "pdf_sha256": sha256,
        "pdf_md5": md5,
        "pdf_bytes": size,
        "pdf_attachment_keys_before": [child["key"] for child in pdf_before],
        "pdf_attachment_keys_after": [child["key"] for child in pdf_after],
        "matching_attachment_keys_after": [child["key"] for child in matching_after],
        "remote_md5_after": md5_after,
        "content_verified": (
            attachment_action == "reuse"
            or not apply
            or (effective_mode == "linked" and linked_path_verified)
            or bool(md5 and md5 in md5_after)
        ),
    }


def apply_bundle(
    *,
    manifest: dict[str, Any],
    pdf_dir: Path,
    library_id: str,
    api_key: str,
    apply: bool,
    attachment_mode: str = "stored",
    linked_root: Path | None = None,
    checkpoint: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    if attachment_mode not in {"auto", "stored", "linked"}:
        raise ValueError("attachment_mode must be 'auto', 'stored' or 'linked'")
    client = zotero.Zotero(library_id, "user", api_key)
    bundle_id = str(manifest["bundle_id"])
    entries = list(manifest["items"])
    keys = [str(entry["item_key"]) for entry in entries]
    if not keys or len(keys) != len(set(keys)):
        raise ValueError("manifest item keys must be non-empty and unique")
    for entry in entries:
        path = _pdf_path(pdf_dir, entry)
        if path.exists() and (
            not path.is_file()
            or path.stat().st_size < 10_000
            or path.read_bytes()[:5] != b"%PDF-"
        ):
            raise ValueError(f"invalid PDF before apply: {path}")
    collection_name = str(manifest["collections"]["ensure"][0]["name"])
    collections = client.everything(client.collections())
    matches = [entry for entry in collections if (entry.get("data") or {}).get("name") == collection_name]
    if len(matches) > 1:
        raise RuntimeError(f"duplicate collection name: {collection_name}")

    collection_action = "reuse"
    collection_key = matches[0]["key"] if matches else None
    if collection_key is None:
        collection_action = "create"
        if apply:
            result = client.create_collections([{"name": collection_name, "parentCollection": ""}])
            created = result.get("successful") or result.get("success") or {}
            if not created:
                raise RuntimeError(f"collection creation failed: {result.get('failed')}")
            created_value = next(iter(created.values()))
            if isinstance(created_value, dict):
                collection_key = created_value.get("key") or (created_value.get("data") or {}).get("key")
            else:
                collection_key = created_value
            if not collection_key:
                raise RuntimeError(f"collection creation returned no key: {created_value}")

    receipt: dict[str, Any] = {
        "schema_version": "paperclean.promotion-bundle-receipt.v1",
        "bundle_id": bundle_id,
        "mode": "apply" if apply else "dry-run",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "target": {"library_type": "users", "library_id": library_id},
        "collection": {"name": collection_name, "key": collection_key, "action": collection_action},
        "items": [],
    }

    parents = _items_by_key(client, keys)
    children = {
        key: client.children(key)
        for key in keys
        if key in parents
    }
    quota_seen = False
    for entry in entries:
        key = str(entry["item_key"])
        try:
            current = parents.get(key)
            if current is None:
                raise RuntimeError(f"parent item not found: {key}")
            mode = "linked" if attachment_mode == "auto" and quota_seen else attachment_mode
            row = _apply_entry(
                client=client,
                current=current,
                children_before=children[key],
                entry=entry,
                collection_key=collection_key,
                pdf_dir=pdf_dir,
                bundle_id=bundle_id,
                apply=apply,
                attachment_mode=mode,
                linked_root=linked_root,
            )
            quota_seen = quota_seen or bool(row.get("quota_fallback"))
        except Exception as error:
            row = {
                "item_key": key,
                "identity": entry.get("identity") or entry.get("arxiv_id"),
                "status": "failed",
                "pdf_status": "failed",
                "error_type": type(error).__name__,
                "error": str(error),
                "matching_attachment_keys_after": [],
                "content_verified": False,
            }
        receipt["items"].append(row)
        if checkpoint:
            checkpoint(receipt)

    if apply:
        verified_collection = next(
            (
                entry
                for entry in client.everything(client.collections())
                if entry.get("key") == collection_key and (entry.get("data") or {}).get("name") == collection_name
            ),
            None,
        )
        verified_parents = _items_by_key(client, keys)
        for row in receipt["items"]:
            parent = verified_parents.get(row["item_key"], {})
            row["verified"] = (
                row.get("status") == "ok"
                and collection_key in (parent.get("data") or {}).get("collections", [])
                and bool(row.get("matching_attachment_keys_after"))
                and bool(row.get("content_verified"))
            )
        receipt["verified"] = bool(verified_collection) and all(
            row.get("verified") for row in receipt["items"]
        )
    else:
        receipt["verified"] = False
    receipt["summary"] = {
        "items": len(receipt["items"]),
        "ok": sum(row.get("status") == "ok" for row in receipt["items"]),
        "failed": sum(row.get("status") == "failed" for row in receipt["items"]),
        "pdf": {
            state: sum(row.get("pdf_status") == state for row in receipt["items"])
            for state in (
                "present",
                "attached_stored",
                "attached_linked",
                "downloaded_unattached",
                "unavailable",
                "failed",
            )
        },
        "verified": receipt["verified"],
    }
    if checkpoint:
        checkpoint(receipt)
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--pdf-dir", type=Path, required=True)
    parser.add_argument("--library-id", default=os.environ.get("ZOTERO_LIBRARY_ID"))
    parser.add_argument("--api-key", default=os.environ.get("ZOTERO_API_KEY"))
    parser.add_argument("--apply", action="store_true")
    parser.add_argument(
        "--attachment-mode",
        choices=("auto", "stored", "linked"),
        default="auto",
        help="auto falls back once from quota failure to a persistent linked attachment.",
    )
    parser.add_argument(
        "--linked-root",
        type=Path,
        default=os.environ.get("ZOTERO_LINKED_ATTACHMENT_DIR"),
        help="Persistent directory used by linked/auto fallback; task and temporary directories are not used directly.",
    )
    parser.add_argument("--confirm-bundle-id")
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--verbose-receipt", action="store_true")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if not args.library_id or not args.api_key:
        raise SystemExit("ZOTERO_LIBRARY_ID and ZOTERO_API_KEY are required")
    if args.apply and args.confirm_bundle_id != manifest.get("bundle_id"):
        raise SystemExit("--confirm-bundle-id must match manifest bundle_id")
    if args.apply and args.receipt is None:
        raise SystemExit("--receipt is required for apply so partial progress is recoverable")

    def checkpoint(value: dict[str, Any]) -> None:
        if args.receipt:
            args.receipt.parent.mkdir(parents=True, exist_ok=True)
            args.receipt.write_text(
                json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

    receipt = apply_bundle(
        manifest=manifest,
        pdf_dir=args.pdf_dir,
        library_id=str(args.library_id),
        api_key=str(args.api_key),
        apply=args.apply,
        attachment_mode=args.attachment_mode,
        linked_root=args.linked_root,
        checkpoint=checkpoint,
    )
    rendered = json.dumps(receipt, ensure_ascii=False, indent=2)
    checkpoint(receipt)
    if args.verbose_receipt or args.receipt is None:
        print(rendered)
    else:
        print(json.dumps(receipt["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
