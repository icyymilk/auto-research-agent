#!/usr/bin/env python3
"""Safely apply a versioned collection/PDF bundle to one Zotero user library."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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
    return pdf_dir / f"{item['item_key']}--{item['arxiv_id']}{item['arxiv_version']}.pdf"


def _is_pdf_attachment(child: dict[str, Any]) -> bool:
    data = child.get("data") or {}
    return data.get("itemType") == "attachment" and (
        data.get("contentType") == "application/pdf"
        or str(data.get("filename") or "").lower().endswith(".pdf")
    )


def _matches_version(child: dict[str, Any], entry: dict[str, Any]) -> bool:
    if entry.get("reuse_attachment_key") == child.get("key"):
        return True
    data = child.get("data") or {}
    marker = f"{entry['arxiv_id']}{entry['arxiv_version']}"
    return marker in str(data.get("filename") or "") or marker in str(data.get("url") or "")


def apply_bundle(
    *,
    manifest: dict[str, Any],
    pdf_dir: Path,
    library_id: str,
    api_key: str,
    apply: bool,
) -> dict[str, Any]:
    client = zotero.Zotero(library_id, "user", api_key)
    bundle_id = str(manifest["bundle_id"])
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

    for entry in manifest["items"]:
        key = str(entry["item_key"])
        current = client.item(key)
        data = current.get("data") or {}
        old_collections = list(data.get("collections") or [])
        membership_action = "skip" if collection_key and collection_key in old_collections else "add"
        if apply and membership_action == "add":
            response = client.addto_collection(str(collection_key), current)
            if response is not True and getattr(response, "status_code", None) != 204:
                raise RuntimeError(
                    f"collection membership failed for {key}: HTTP {getattr(response, 'status_code', None)}"
                )

        children_before = client.children(key)
        pdf_before = [child for child in children_before if _is_pdf_attachment(child)]
        matching_before = [child for child in pdf_before if _matches_version(child, entry)]
        attachment_action = "reuse" if matching_before else "upload"
        attachment_result: dict[str, Any] | None = None
        path: Path | None = None
        sha256: str | None = None
        md5: str | None = None
        size: int | None = None
        if attachment_action == "upload":
            path = _pdf_path(pdf_dir, entry)
            if not path.is_file() or path.stat().st_size < 10_000 or path.read_bytes()[:5] != b"%PDF-":
                raise RuntimeError(f"invalid PDF for {key}: {path}")
            sha256 = _sha256(path)
            md5 = _md5(path)
            size = path.stat().st_size
            if pdf_before:
                raise RuntimeError(f"unexpected existing PDF for {key}; refusing duplicate upload")
            if apply:
                raw_result = client.attachment_simple([str(path)], parentid=key)
                if raw_result.get("failure"):
                    raise RuntimeError(f"attachment upload failed for {key}: {raw_result['failure']}")
                attachment_result = {
                    "success": len(raw_result.get("success") or []),
                    "unchanged": len(raw_result.get("unchanged") or []),
                }

        children_after = client.children(key) if apply else children_before
        pdf_after = [child for child in children_after if _is_pdf_attachment(child)]
        matching_after = [child for child in pdf_after if _matches_version(child, entry)]
        md5_after = [str((child.get("data") or {}).get("md5") or "") for child in matching_after]
        receipt["items"].append(
            {
                "item_key": key,
                "title": data.get("title"),
                "arxiv_id": entry["arxiv_id"],
                "arxiv_version": entry["arxiv_version"],
                "resolved_url": f"https://arxiv.org/pdf/{entry['arxiv_id']}{entry['arxiv_version']}",
                "membership_action": membership_action,
                "attachment_action": attachment_action,
                "attachment_result": attachment_result,
                "pdf_sha256": sha256,
                "pdf_md5": md5,
                "pdf_bytes": size,
                "pdf_attachment_keys_before": [child["key"] for child in pdf_before],
                "pdf_attachment_keys_after": [child["key"] for child in pdf_after],
                "matching_attachment_keys_after": [child["key"] for child in matching_after],
                "remote_md5_after": md5_after,
                "md5_verified": md5 is None or md5 in md5_after,
            }
        )

    if apply:
        verified_collection = next(
            (
                entry
                for entry in client.everything(client.collections())
                if entry.get("key") == collection_key and (entry.get("data") or {}).get("name") == collection_name
            ),
            None,
        )
        receipt["verified"] = bool(verified_collection) and all(
            collection_key in (client.item(row["item_key"]).get("data") or {}).get("collections", [])
            and len(row["matching_attachment_keys_after"]) >= 1
            and row["md5_verified"]
            for row in receipt["items"]
        )
    else:
        receipt["verified"] = False
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--pdf-dir", type=Path, required=True)
    parser.add_argument("--library-id", default=os.environ.get("ZOTERO_LIBRARY_ID"))
    parser.add_argument("--api-key", default=os.environ.get("ZOTERO_API_KEY"))
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm-bundle-id")
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if not args.library_id or not args.api_key:
        raise SystemExit("ZOTERO_LIBRARY_ID and ZOTERO_API_KEY are required")
    if args.apply and args.confirm_bundle_id != manifest.get("bundle_id"):
        raise SystemExit("--confirm-bundle-id must match manifest bundle_id")
    receipt = apply_bundle(
        manifest=manifest,
        pdf_dir=args.pdf_dir,
        library_id=str(args.library_id),
        api_key=str(args.api_key),
        apply=args.apply,
    )
    rendered = json.dumps(receipt, ensure_ascii=False, indent=2)
    if args.receipt:
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        args.receipt.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
