from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .exporters.zotero_api import records_to_zotero_items
from .resolver import _body_preview, _safe_headers


class UrllibZoteroHttpClient:
    def open(self, request: Request, timeout: float):
        return urlopen(request, timeout=timeout)


class ZoteroSyncClient:
    def __init__(
        self,
        *,
        library_id: str,
        api_key: str,
        library_type: str = "users",
        http_client: Any | None = None,
        timeout: float = 15.0,
    ) -> None:
        self.library_id = library_id
        self.api_key = api_key
        self.library_type = library_type
        self.http_client = http_client or UrllibZoteroHttpClient()
        self.timeout = timeout

    def create_items(self, items: list[dict[str, Any]]) -> dict[str, Any]:
        url = f"https://api.zotero.org/{self.library_type}/{self.library_id}/items"
        body = json.dumps(items, ensure_ascii=False).encode("utf-8")
        request = Request(
            url,
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Zotero-API-Key": self.api_key,
                "Zotero-API-Version": "3",
            },
        )
        request_log = {
            "method": "POST",
            "url": url,
            "headers": _safe_headers(dict(request.header_items())),
            "body_preview": _body_preview(body),
            "timeout_seconds": self.timeout,
        }
        try:
            with self.http_client.open(request, timeout=self.timeout) as response:
                response_body = response.read()
                return {
                    "request": request_log,
                    "response": {
                        "status_code": getattr(response, "status", getattr(response, "code", None)),
                        "headers": _safe_headers(dict(getattr(response, "headers", {}) or {})),
                        "body_preview": _body_preview(response_body),
                    },
                }
        except HTTPError as exc:
            response_body = exc.read()
            return {
                "request": request_log,
                "response": {
                    "status_code": exc.code,
                    "headers": _safe_headers(dict(exc.headers or {})),
                    "body_preview": _body_preview(response_body),
                },
                "error": {"type": type(exc).__name__, "message": str(exc)},
            }
        except Exception as exc:  # pragma: no cover - network errors vary by platform
            return {"request": request_log, "error": {"type": type(exc).__name__, "message": str(exc)}}


def create_write_plan(records: list[dict[str, Any]], *, library_id: str, library_type: str = "users") -> dict[str, Any]:
    items = records_to_zotero_items(records)
    return {
        "mode": "dry-run",
        "target": {"library_type": library_type, "library_id": library_id},
        "items": [
            {
                "action": "create_item",
                "record_id": record.get("id"),
                "zotero_item": item,
                "warnings": record.get("warnings", []),
                "policy": "planned_only_not_written",
            }
            for record, item in zip(records, items, strict=True)
        ],
    }


def sync_from_records_file(
    records_path: str | Path,
    *,
    library_id: str,
    api_key: str,
    out_path: str | Path,
    library_type: str = "users",
    dry_run: bool = True,
    confirm_write: bool = False,
    client: ZoteroSyncClient | None = None,
    http_client: Any | None = None,
) -> dict[str, Any]:
    records = json.loads(Path(records_path).read_text(encoding="utf-8"))
    plan = create_write_plan(records, library_id=library_id, library_type=library_type)
    if dry_run:
        plan["mode"] = "dry-run"
    else:
        if not confirm_write:
            raise ValueError("confirm_write is required for real Zotero writes.")
        plan["mode"] = "write"
        client = client or ZoteroSyncClient(
            library_id=library_id,
            api_key=api_key,
            library_type=library_type,
            http_client=http_client,
        )
        plan["sync_result"] = client.create_items([item["zotero_item"] for item in plan["items"]])

    Path(out_path).write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return plan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create or write Zotero Web API item sync plan.")
    parser.add_argument("records", help="Path to records.normalized.json.")
    parser.add_argument("--out", default="zotero.write_plan.json", help="Output write plan path.")
    parser.add_argument("--library-type", default=os.environ.get("ZOTERO_LIBRARY_TYPE", "users"))
    parser.add_argument("--library-id", default=os.environ.get("ZOTERO_LIBRARY_ID"))
    parser.add_argument("--api-key", default=os.environ.get("ZOTERO_API_KEY"))
    parser.add_argument("--sync-zotero", action="store_true", help="Write items to Zotero instead of dry-run.")
    parser.add_argument("--confirm-write", action="store_true", help="Required with --sync-zotero.")
    args = parser.parse_args(argv)

    if not args.library_id:
        raise SystemExit("ZOTERO_LIBRARY_ID or --library-id is required.")
    if args.sync_zotero and not args.api_key:
        raise SystemExit("ZOTERO_API_KEY or --api-key is required for --sync-zotero.")

    plan = sync_from_records_file(
        args.records,
        library_id=args.library_id,
        api_key=args.api_key or "",
        library_type=args.library_type,
        out_path=args.out,
        dry_run=not args.sync_zotero,
        confirm_write=args.confirm_write,
    )
    print(json.dumps({"mode": plan["mode"], "items": len(plan["items"])}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
