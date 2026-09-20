from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .classifier import classify_record, load_topic_map
from .enhancer import enhance_records
from .normalizer import normalize_record
from .obsidian import sync_knowledge_graph_vault, sync_obsidian_cards, sync_obsidian_vault
from .obsidian.knowledge_graph import load_knowledge_graph_config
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
    item_keys: list[str] | None = None,
    apply: bool = False,
    knowledge_graph_config: str | Path | None = None,
) -> tuple[dict[str, Any], int]:
    fetched = fetch_local_records(
        library_id=library_id,
        library_type=library_type,
        collection=collection,
        limit=limit,
        item_keys=item_keys,
    )
    topic_map = load_topic_map()
    records = [
        classify_record(normalize_record(raw), topic_map)
        for raw in fetched.records
    ]
    records = enhance_records(records)
    hydrate_cached_analyses(records, vault)
    knowledge_graph = (
        load_knowledge_graph_config(knowledge_graph_config)
        if knowledge_graph_config is not None
        else None
    )
    plan = (
        sync_obsidian_cards(records, vault, apply=apply)
        if item_keys
        else sync_obsidian_vault(
            records,
            vault,
            apply=apply,
            knowledge_graph=knowledge_graph,
        )
    )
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


def sync_knowledge_graph_only(
    vault: str | Path,
    knowledge_graph_config: str | Path,
    *,
    apply: bool = False,
) -> tuple[dict[str, Any], int]:
    knowledge_graph = load_knowledge_graph_config(knowledge_graph_config)
    plan = sync_knowledge_graph_vault(knowledge_graph, vault, apply=apply)
    output = {
        "mode": "apply" if apply else "dry-run",
        "source": {
            "adapter": "reviewed-yaml-overlay",
            "read_only": True,
            "config": str(knowledge_graph_config),
        },
        "obsidian": plan.to_dict(mode="apply" if apply else "dry-run"),
    }
    return output, 2 if plan.counts["conflict"] else 0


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
        "--item-key",
        action="append",
        dest="item_keys",
        help="Refresh only this exact reading card; repeat for multiple Zotero keys.",
    )
    parser.add_argument(
        "--knowledge-graph-config",
        help="Optional reviewed YAML overlay for typed Obsidian knowledge graph nodes.",
    )
    parser.add_argument(
        "--knowledge-graph-only",
        action="store_true",
        help="Synchronize only the reviewed graph overlay; do not read Zotero or regenerate paper notes.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply the Obsidian plan. Default is dry-run.",
    )
    parser.add_argument(
        "--receipt",
        type=Path,
        help="Write the full JSON result here; stdout becomes a compact summary.",
    )
    parser.add_argument(
        "--verbose-receipt",
        action="store_true",
        help="Print the full JSON even when --receipt is used.",
    )
    args = parser.parse_args(argv)

    if args.knowledge_graph_only and not args.knowledge_graph_config:
        parser.error("--knowledge-graph-only requires --knowledge-graph-config")
    if args.item_keys and (args.collection or args.limit or args.knowledge_graph_config):
        parser.error("--item-key cannot be combined with --collection, --limit, or graph options")

    try:
        if args.knowledge_graph_only:
            output, status = sync_knowledge_graph_only(
                args.vault,
                args.knowledge_graph_config,
                apply=args.apply,
            )
        else:
            output, status = sync_local_library(
                args.vault,
                library_id=args.library_id,
                library_type=args.library_type,
                collection=args.collection,
                limit=args.limit,
                item_keys=args.item_keys,
                apply=args.apply,
                knowledge_graph_config=args.knowledge_graph_config,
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
    except ValueError as error:
        output = {
            "mode": "apply" if args.apply else "dry-run",
            "error": {
                "code": "knowledge_graph_config_invalid",
                "message": str(error),
            },
        }
        status = 4
    if args.receipt:
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        args.receipt.write_text(
            json.dumps(output, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    if args.receipt and not args.verbose_receipt and "obsidian" in output:
        rendered = {
            "mode": output["mode"],
            "source": output["source"],
            "records": output.get("records"),
            "obsidian": {
                "counts": output["obsidian"]["counts"],
                "applied": output["obsidian"].get("applied"),
            },
        }
    else:
        rendered = output
    print(json.dumps(rendered, ensure_ascii=False, indent=2))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
