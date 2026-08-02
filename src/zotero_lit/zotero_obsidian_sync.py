from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .classifier import classify_record, load_topic_map
from .enhancer import enhance_records
from .normalizer import normalize_record
from .obsidian import sync_obsidian_vault
from .paper_analysis import hydrate_cached_analyses
from .validator import has_errors
from .zotero_local import LocalZoteroError, fetch_local_records


def sync_local_library(
    vault: str | Path,
    *,
    library_id: str = "0",
    library_type: str = "user",
    collection: str | None = None,
    limit: int | None = None,
    apply: bool = False,
) -> tuple[dict[str, Any], int]:
    fetched = fetch_local_records(
        library_id=library_id,
        library_type=library_type,
        collection=collection,
        limit=limit,
    )
    topic_map = load_topic_map()
    records = [
        classify_record(normalize_record(raw), topic_map)
        for raw in fetched.records
    ]
    records = enhance_records(records)
    hydrate_cached_analyses(records, vault)
    plan = sync_obsidian_vault(records, vault, apply=apply)
    error_records = sum(has_errors(record.warnings) for record in records)
    warning_count = sum(len(record.warnings) for record in records)
    output = {
        "mode": "apply" if apply else "dry-run",
        "source": {
            "adapter": "pyzotero-local",
            "read_only": True,
            **fetched.summary,
        },
        "records": {
            "normalized": len(records),
            "with_errors": error_records,
            "warnings": warning_count,
        },
        "obsidian": plan.to_dict(mode="apply" if apply else "dry-run"),
    }
    if plan.counts["conflict"]:
        return output, 2
    if error_records:
        return output, 1
    return output, 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read Zotero 7 Local API with Pyzotero and safely synchronize Obsidian."
    )
    parser.add_argument("--vault", required=True, help="Target Obsidian Vault directory.")
    parser.add_argument(
        "--library-id",
        default="0",
        help="Zotero library ID. Local My Library normally uses 0.",
    )
    parser.add_argument(
        "--library-type",
        choices=("user", "group"),
        default="user",
        help="Zotero library type.",
    )
    parser.add_argument("--collection", help="Optional Zotero collection key.")
    parser.add_argument("--limit", type=int, help="Optional maximum number of top-level items.")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply the Obsidian plan. Default is dry-run.",
    )
    args = parser.parse_args(argv)

    try:
        output, status = sync_local_library(
            args.vault,
            library_id=args.library_id,
            library_type=args.library_type,
            collection=args.collection,
            limit=args.limit,
            apply=args.apply,
        )
    except LocalZoteroError as error:
        output = {
            "mode": "apply" if args.apply else "dry-run",
            "error": {
                "code": "zotero_local_api_unavailable",
                "message": str(error),
                "hint": (
                    "Start Zotero 7 and enable Settings > Advanced > "
                    "'Allow other applications on this computer to communicate with Zotero'."
                ),
            },
        }
        status = 3
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
