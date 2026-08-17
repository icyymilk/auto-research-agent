from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .exporters.zotero_api import FACT_TO_ZOTERO_FIELDS, _zotero_tags, merge_zotero_tags, records_to_zotero_items
from .resolver import _body_preview, _safe_headers


class UrllibZoteroHttpClient:
    def open(self, request: Request, timeout: float):
        return urlopen(request, timeout=timeout)


def _api_library_segment(library_type: str) -> str:
    """把 user/group（Local API 风格，单数）与 users/groups（Web API 风格，复数）统一到 Web API 路径段。

    Zotero Web API 库路径必须是复数（users/<id>/... 与 groups/<id>/...），
    build --local 用单数 user|group，zotero_sync 直拼 URL，需在此归一。
    """
    t = (library_type or "users").strip().lower()
    if t in ("group", "groups", "group-library"):
        return "groups"
    if t in ("user", "users", "user-library"):
        return "users"
    return t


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
        self.library_type = _api_library_segment(library_type)
        self.http_client = http_client or UrllibZoteroHttpClient()
        self.timeout = timeout

    def _request(
        self,
        *,
        method: str,
        url: str,
        body: bytes | None = None,
        parse_json: bool = False,
        extra_headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        headers = {
            "Content-Type": "application/json",
            "Zotero-API-Key": self.api_key,
            "Zotero-API-Version": "3",
        }
        if extra_headers:
            headers.update(extra_headers)
        payload = body if body is not None else b""
        request = Request(url, data=None if method == "GET" else payload, method=method, headers=headers)
        request_log = {
            "method": method,
            "url": url,
            "headers": _safe_headers(dict(request.header_items())),
            "body_preview": _body_preview(payload),
            "timeout_seconds": self.timeout,
        }

        def _build_response(response_body: bytes, status_code: Any, response_headers: dict[str, Any]) -> dict[str, Any]:
            response_log: dict[str, Any] = {
                "status_code": status_code,
                "headers": _safe_headers(response_headers),
                "body_preview": _body_preview(response_body),
            }
            if parse_json:
                try:
                    response_log["body"] = json.loads(response_body)
                except (ValueError, TypeError):
                    response_log["body"] = None
            return response_log

        try:
            with self.http_client.open(request, timeout=self.timeout) as response:
                response_body = response.read()
                return {
                    "request": request_log,
                    "response": _build_response(
                        response_body,
                        getattr(response, "status", getattr(response, "code", None)),
                        dict(getattr(response, "headers", {}) or {}),
                    ),
                }
        except HTTPError as exc:
            return {
                "request": request_log,
                "response": _build_response(exc.read(), exc.code, dict(exc.headers or {})),
                "error": {"type": type(exc).__name__, "message": str(exc)},
            }
        except Exception as exc:  # pragma: no cover - network errors vary by platform
            return {"request": request_log, "error": {"type": type(exc).__name__, "message": str(exc)}}

    def create_items(self, items: list[dict[str, Any]]) -> dict[str, Any]:
        url = f"https://api.zotero.org/{self.library_type}/{self.library_id}/items"
        body = json.dumps(items, ensure_ascii=False).encode("utf-8")
        return self._request(method="POST", url=url, body=body, parse_json=True)

    def get_items(self, keys: list[str]) -> dict[str, Any]:
        url = (
            f"https://api.zotero.org/{self.library_type}/{self.library_id}/items"
            f"?itemKey={','.join(keys)}&format=json"
        )
        result = self._request(method="GET", url=url, parse_json=True)
        body = result.get("response", {}).get("body")
        if isinstance(body, list):
            result["response"]["items"] = body
        return result

    def update_items(self, payloads: list[dict[str, Any]]) -> dict[str, Any]:
        # Zotero Web API has no batch update endpoint; each item must be
        # PATCHed individually at /items/<key> with an optimistic-lock header.
        results: list[dict[str, Any]] = []
        for item_payload in payloads:
            payload = dict(item_payload)
            key = payload.pop("key", None)
            version = payload.pop("version", None)
            url = f"https://api.zotero.org/{self.library_type}/{self.library_id}/items/{key}"
            headers: dict[str, str] = {}
            if version is not None:
                headers["If-Unmodified-Since-Version"] = str(version)
            results.append(
                self._request(
                    method="PATCH",
                    url=url,
                    body=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                    extra_headers=headers,
                )
            )
        return {"mode": "per_item_patch", "count": len(results), "results": results}


def _update_payload_for_record(record: dict[str, Any]) -> dict[str, Any]:
    fact = record.get("fact", {})
    management = record.get("management", {})
    payload: dict[str, Any] = {}
    for decision in record.get("decisions", []):
        if not isinstance(decision, dict):
            continue
        if decision.get("kind") != "fact_enhancement" or decision.get("source") != "deterministic_enhancement":
            continue
        field = (decision.get("value") or {}).get("field")
        if not field or field not in FACT_TO_ZOTERO_FIELDS:
            continue
        current = fact.get(field)
        if current in (None, ""):
            continue
        payload[FACT_TO_ZOTERO_FIELDS[field]] = current
    tags = _zotero_tags(management)
    ai_abstract = management.get("ai_abstract")
    ai_text = ai_abstract.get("text") if isinstance(ai_abstract, dict) else None
    if ai_text:
        # AI 摘要写回 abstractNote 并显式标注；本地 fact.abstract_note 仍不写。
        payload["abstractNote"] = ai_text
        _add_tag_marker(tags, "ai:abstract")
        _add_tag_marker(tags, "ai-generated")
    if tags:
        payload["tags"] = tags
    return payload


def _add_tag_marker(tags: list[dict[str, str]], tag: str) -> None:
    if all(item.get("tag") != tag for item in tags):
        tags.append({"tag": tag})


def build_update_plan(records: list[dict[str, Any]], *, library_id: str, library_type: str = "users") -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for record in records:
        zotero_key = (record.get("fact") or {}).get("zotero_key")
        payload = _update_payload_for_record(record)
        if not zotero_key:
            skipped.append({"record_id": record.get("id"), "zotero_key": None, "reason": "missing_zotero_key"})
            continue
        if not payload:
            skipped.append({"record_id": record.get("id"), "zotero_key": zotero_key, "reason": "no_changes"})
            continue
        items.append(
            {
                "record_id": record.get("id"),
                "zotero_key": zotero_key,
                "payload": payload,
                "payload_fields": sorted(payload.keys()),
                "policy": "planned_only_not_written",
            }
        )
    return {
        "mode": "dry-run",
        "action": "update_item",
        "target": {"library_type": library_type, "library_id": library_id},
        "items": items,
        "skipped": skipped,
        "stats": {
            "to_update": len(items),
            "skipped_missing_key": sum(1 for skip in skipped if skip["reason"] == "missing_zotero_key"),
            "skipped_no_changes": sum(1 for skip in skipped if skip["reason"] == "no_changes"),
        },
    }


def _values_equal(a: Any, b: Any) -> bool:
    if isinstance(a, list) and isinstance(b, list):
        canonical = lambda xs: sorted(json.dumps(x, sort_keys=True, ensure_ascii=False) for x in xs)
        return canonical(a) == canonical(b)
    return a == b


def _write_failures(sync_result: dict[str, Any] | None) -> list[dict[str, Any]]:
    """从 update_items 的逐项 results 中提取失败明细（网络 error 或 HTTP >= 400）。

    统一判定点：任何"写失败但被当作成功"的地方都必须经过这里，确保失败能进入
    plan/log 并让 CLI 退出码非零。
    """
    if not isinstance(sync_result, dict):
        return []
    failures: list[dict[str, Any]] = []
    for result in sync_result.get("results", []):
        response = result.get("response", {})
        status = response.get("status_code")
        if result.get("error") or (status is not None and int(status) >= 400):
            failures.append(
                {
                    "status_code": status,
                    "error": result.get("error"),
                    "url": (result.get("request") or {}).get("url"),
                    "body_preview": response.get("body_preview"),
                }
            )
    return failures


def _parse_create_outcome(sync_result: dict[str, Any]) -> tuple[int, list[dict[str, Any]]]:
    """从 create_items 的单个响应提取成功数与被拒明细。

    Zotero Web API 写响应是 {"successful": {...}, "failed": {...}}（按索引），
    网络错误在 sync_result["error"]；统一在此解析，避免把失败误记为成功。
    """
    if sync_result.get("error"):
        return 0, [{"status_code": None, "error": sync_result["error"], "index": None}]
    response = sync_result.get("response", {})
    status = response.get("status_code")
    body = response.get("body")
    if isinstance(body, dict):
        successful = body.get("successful", {})
        failed = body.get("failed", {})
        successes = successful if isinstance(successful, dict) else {}
        failure_items = (
            [
                {"index": str(index), "error": reason, "status_code": status}
                for index, reason in failed.items()
            ]
            if isinstance(failed, dict)
            else []
        )
        return len(successes), failure_items
    if isinstance(body, list):
        successes = [item for item in body if isinstance(item, dict) and item.get("key")]
        return len(successes), []
    return 0, [{"status_code": status, "error": {"type": "unexpected_response", "message": "no parseable body"}, "index": None}]


def _item_field(item: dict[str, Any], zotero_field: str) -> Any:
    # Zotero Web API returns tags inside item.data.tags; older fake shapes put
    # them at the top level. Prefer data, fall back to top-level.
    data = item.get("data")
    if zotero_field == "tags":
        if isinstance(data, dict) and "tags" in data:
            return data.get("tags")
        return item.get("tags", [])
    if isinstance(data, dict) and zotero_field in data:
        return data.get(zotero_field)
    return item.get(zotero_field)


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)


def sync_updates_from_records_file(
    records_path: str | Path,
    *,
    library_id: str,
    api_key: str,
    out_path: str | Path,
    library_type: str = "users",
    dry_run: bool = True,
    confirm_write: bool = False,
    confirm_tags: bool = False,
    client: ZoteroSyncClient | None = None,
    http_client: Any | None = None,
) -> dict[str, Any]:
    records = json.loads(Path(records_path).read_text(encoding="utf-8"))
    plan = build_update_plan(records, library_id=library_id, library_type=library_type)
    if dry_run:
        Path(out_path).write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return plan

    if not confirm_write:
        raise ValueError("confirm_write is required for real Zotero updates.")
    if any("tags" in item["payload"] for item in plan["items"]) and not confirm_tags:
        raise ValueError("confirm_tags is required when the update payload includes tags.")

    client = client or ZoteroSyncClient(
        library_id=library_id,
        api_key=api_key,
        library_type=library_type,
        http_client=http_client,
    )
    plan["mode"] = "write"

    if not plan["items"]:
        plan["updated"] = 0
        plan["unchanged"] = 0
        plan["sync_result"] = {"request": None, "response": {"status_code": None, "body_preview": "no_items_to_update"}}
        Path(out_path).write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return plan

    get_result = client.get_items([item["zotero_key"] for item in plan["items"]])
    if get_result.get("error"):
        plan["aborted"] = True
        plan["abort_reason"] = "get_failed"
        plan["get_result"] = get_result
        Path(out_path).write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return plan

    items_by_key = {
        item.get("key"): item
        for item in get_result["response"].get("items", [])
        if isinstance(item, dict) and item.get("key")
    }
    snapshots: list[dict[str, Any]] = []
    to_patch: list[dict[str, Any]] = []
    for item_plan in plan["items"]:
        item = items_by_key.get(item_plan["zotero_key"])
        if item is None:
            item_plan["policy"] = "skipped_key_not_found"
            continue
        changed_payload: dict[str, Any] = {}
        before: dict[str, Any] = {}
        for field, target in item_plan["payload"].items():
            current = _item_field(item, field)
            if field == "tags":
                # 库内现有 tags 优先保留，目标 tags 只补缺，绝不整体替换。
                target = merge_zotero_tags(current or [], target)
            if _values_equal(current, target):
                continue
            before[field] = current if current not in (None, []) else None
            changed_payload[field] = target
        if not changed_payload:
            item_plan["policy"] = "unchanged"
            continue
        version = item.get("version")
        item_plan["policy"] = "planned"
        item_plan["version_at_plan"] = version
        snapshots.append(
            {
                "zotero_key": item_plan["zotero_key"],
                "version": version,
                "before": before,
                "modified_fields": sorted(before.keys()),
            }
        )
        to_patch.append({"key": item_plan["zotero_key"], "version": version, **changed_payload})

    rollback_path = Path(out_path).with_name("zotero.rollback.json")
    if snapshots:
        _atomic_write(
            rollback_path,
            json.dumps(
                {
                    "schema": "zotero.rollback.v1",
                    "action": "update_item",
                    "library_type": library_type,
                    "library_id": library_id,
                    "entries": snapshots,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
        )
        plan["rollback_file"] = str(rollback_path)
    plan["unchanged"] = sum(1 for item in plan["items"] if item.get("policy") == "unchanged")
    if to_patch:
        plan["sync_result"] = client.update_items(to_patch)
        failures = _write_failures(plan["sync_result"])
        plan["updated"] = len(to_patch) - len(failures)
        if failures:
            plan["failed"] = len(failures)
            plan["failures"] = failures
    else:
        plan["updated"] = 0
        plan["sync_result"] = {"request": None, "response": {"status_code": None, "body_preview": "no_items_to_patch"}}
    Path(out_path).write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return plan


def rollback_from_snapshot_file(
    snapshot_path: str | Path,
    *,
    library_id: str,
    api_key: str,
    out_path: str | Path,
    library_type: str = "users",
    confirm_write: bool = False,
    client: ZoteroSyncClient | None = None,
    http_client: Any | None = None,
) -> dict[str, Any]:
    snapshot = json.loads(Path(snapshot_path).read_text(encoding="utf-8"))
    if not confirm_write:
        raise ValueError("confirm_write is required for Zotero rollback writes.")
    client = client or ZoteroSyncClient(
        library_id=library_id,
        api_key=api_key,
        library_type=library_type,
        http_client=http_client,
    )
    doc: dict[str, Any] = {"mode": "rollback", "rollback_file": str(snapshot_path)}

    entries = snapshot.get("entries", [])
    keys = [entry["zotero_key"] for entry in entries]
    if not keys:
        doc["restored"] = 0
        doc["sync_result"] = {"request": None, "response": {"status_code": None, "body_preview": "empty_rollback_file"}}
        Path(out_path).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return doc

    get_result = client.get_items(keys)
    if get_result.get("error"):
        doc["aborted"] = True
        doc["abort_reason"] = "get_failed"
        doc["get_result"] = get_result
        Path(out_path).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return doc

    items_by_key = {
        item.get("key"): item
        for item in get_result["response"].get("items", [])
        if isinstance(item, dict) and item.get("key")
    }
    array_fields = {"tags"}
    restore_payloads: list[dict[str, Any]] = []
    for entry in entries:
        item = items_by_key.get(entry["zotero_key"])
        version = (item or {}).get("version", entry.get("version"))
        payload: dict[str, Any] = {}
        for field, original in entry.get("before", {}).items():
            if original is None:
                payload[field] = [] if field in array_fields else ""
            else:
                payload[field] = original
        if payload:
            restore_payloads.append({"key": entry["zotero_key"], "version": version, **payload})

    if restore_payloads:
        doc["sync_result"] = client.update_items(restore_payloads)
        failures = _write_failures(doc["sync_result"])
        doc["restored"] = len(restore_payloads) - len(failures)
        if failures:
            doc["failed"] = len(failures)
            doc["failures"] = failures
    else:
        doc["restored"] = 0
        doc["sync_result"] = {"request": None, "response": {"status_code": None, "body_preview": "no_restore_needed"}}
    Path(out_path).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return doc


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
        created_count, failures = _parse_create_outcome(plan["sync_result"])
        plan["created"] = created_count
        if failures:
            plan["failed"] = len(failures)
            plan["failures"] = failures

    Path(out_path).write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return plan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create or update Zotero items via the Web API, with rollback protection."
    )
    parser.add_argument("records", nargs="?", help="Path to records.normalized.json (create/update mode).")
    parser.add_argument("--out", default=None, help="Output plan/log path.")
    parser.add_argument("--library-type", default=os.environ.get("ZOTERO_LIBRARY_TYPE", "users"))
    parser.add_argument("--library-id", default=os.environ.get("ZOTERO_LIBRARY_ID"))
    parser.add_argument("--api-key", default=os.environ.get("ZOTERO_API_KEY"))
    parser.add_argument("--sync-zotero", action="store_true", help="Write items to Zotero instead of dry-run.")
    parser.add_argument("--confirm-write", action="store_true", help="Required with --sync-zotero.")
    parser.add_argument("--update", action="store_true", help="Update existing items by zotero_key instead of creating.")
    parser.add_argument("--confirm-tags", action="store_true", help="Required when the update payload includes tags.")
    parser.add_argument("--rollback", default=None, help="Path to zotero.rollback.json; restore items from the snapshot.")
    args = parser.parse_args(argv)

    if not args.library_id:
        raise SystemExit("ZOTERO_LIBRARY_ID or --library-id is required.")
    if args.sync_zotero and not args.api_key:
        raise SystemExit("ZOTERO_API_KEY or --api-key is required for --sync-zotero.")

    if args.rollback:
        if not args.out:
            raise SystemExit("--out is required with --rollback.")
        doc = rollback_from_snapshot_file(
            args.rollback,
            library_id=args.library_id,
            api_key=args.api_key or "",
            library_type=args.library_type,
            out_path=args.out,
            confirm_write=args.confirm_write,
        )
        print(json.dumps({"mode": doc["mode"], "restored": doc.get("restored", 0)}, ensure_ascii=False, indent=2))
        return 1 if doc.get("failed") else 0

    if not args.records:
        raise SystemExit("records path is required (or --rollback).")

    if args.update:
        if not args.out:
            raise SystemExit("--out is required with --update.")
        plan = sync_updates_from_records_file(
            args.records,
            library_id=args.library_id,
            api_key=args.api_key or "",
            library_type=args.library_type,
            out_path=args.out,
            dry_run=not args.sync_zotero,
            confirm_write=args.confirm_write,
            confirm_tags=args.confirm_tags,
        )
        stats = plan["stats"]
        print(
            json.dumps(
                {
                    "mode": plan["mode"],
                    "to_update": stats["to_update"],
                    "skipped": stats["skipped_missing_key"] + stats["skipped_no_changes"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1 if plan.get("aborted") or plan.get("failed") else 0

    out_path = args.out or "zotero.write_plan.json"
    plan = sync_from_records_file(
        args.records,
        library_id=args.library_id,
        api_key=args.api_key or "",
        library_type=args.library_type,
        out_path=out_path,
        dry_run=not args.sync_zotero,
        confirm_write=args.confirm_write,
    )
    print(json.dumps({"mode": plan["mode"], "items": len(plan["items"])}, ensure_ascii=False, indent=2))
    return 1 if plan.get("failed") else 0


if __name__ == "__main__":
    raise SystemExit(main())
