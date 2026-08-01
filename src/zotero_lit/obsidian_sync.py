from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .model import Decision, NormalizedRecord, WarningItem
from .obsidian import sync_obsidian_vault


def load_normalized_records(path: str | Path) -> list[NormalizedRecord]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("normalized records must be a JSON array")
    return [_record_from_dict(item) for item in data]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Safely synchronize normalized literature records to Obsidian.")
    parser.add_argument("records", help="Path to records.normalized.json.")
    parser.add_argument("--vault", required=True, help="Target Obsidian Vault directory.")
    parser.add_argument("--apply", action="store_true", help="Apply the plan. Default is dry-run.")
    args = parser.parse_args(argv)

    records = load_normalized_records(args.records)
    plan = sync_obsidian_vault(records, args.vault, apply=args.apply)
    print(json.dumps(plan.to_dict(mode="apply" if args.apply else "dry-run"), ensure_ascii=False, indent=2))
    return 2 if plan.counts["conflict"] else 0


def _record_from_dict(data: dict[str, Any]) -> NormalizedRecord:
    return NormalizedRecord(
        id=str(data["id"]),
        fact=dict(data.get("fact", {})),
        management=dict(data.get("management", {})),
        warnings=[WarningItem(**warning) for warning in data.get("warnings", [])],
        field_sources=dict(data.get("field_sources", {})),
        decisions=[Decision(**decision) for decision in data.get("decisions", [])],
        ai_suggestions=list(data.get("ai_suggestions", [])),
        external_candidates=list(data.get("external_candidates", [])),
    )


if __name__ == "__main__":
    raise SystemExit(main())
