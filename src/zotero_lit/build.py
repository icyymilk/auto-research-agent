from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
from typing import Any

from .classifier import classify_record, load_topic_map
from .enhancer import enhance_records, load_enhance_config
from .exporters.csl_json import export_csl_json
from .llm_advisor import attach_stub_suggestions
from .loader import load_records
from .model import NormalizedRecord
from .normalizer import normalize_record
from .obsidian import sync_obsidian_vault
from .render_html import render_html
from .resolver import ResolverResult, resolve_external_candidates
from .validator import has_errors


def build(
    input_path: str | Path,
    out_dir: str | Path,
    *,
    resolve_external: bool = False,
    config_dir: str | Path = "config",
) -> dict[str, Any]:
    output = Path(out_dir)
    output.mkdir(parents=True, exist_ok=True)
    config_path = Path(config_dir)

    topic_map = load_topic_map(config_path / "topic_map.yaml")
    enhance_config = load_enhance_config(config_path / "enhance.yaml")
    raw_records = load_records(input_path)
    records = [classify_record(normalize_record(raw), topic_map) for raw in raw_records]
    records = enhance_records(records, enhance_config)
    resolver_result = resolve_external_candidates(records, enabled=resolve_external)
    records = attach_stub_suggestions(records)

    input_report = make_input_report(raw_records)
    summary = make_summary(records, input_report, resolver_result)
    obsidian_plan = sync_obsidian_vault(records, output / "obsidian", apply=True)
    summary["obsidian"] = {
        **obsidian_plan.artifact_counts,
        "root": "obsidian",
        "sync": obsidian_plan.counts,
        "applied": obsidian_plan.applied,
    }
    _write_json(output / "records.normalized.json", [record.to_dict() for record in records])
    _write_json(output / "zotero.csl.json", export_csl_json(records))
    _write_json(output / "evidence.json", make_evidence(records, input_report, resolver_result))
    _write_json(output / "summary.json", summary)
    (output / "index.html").write_text(render_html(records, summary), encoding="utf-8")
    return summary


def make_summary(
    records: list[NormalizedRecord],
    input_report: dict[str, Any] | None = None,
    resolver_result: ResolverResult | None = None,
) -> dict[str, Any]:
    collections = {
        collection
        for record in records
        for collection in record.management.get("collections", [])
    }
    warnings = sum(len(record.warnings) for record in records)
    errors = sum(1 for record in records if has_errors(record.warnings))
    warning_counts = Counter(
        warning.code
        for record in records
        for warning in record.warnings
        if warning.severity == "warning"
    )
    error_counts = Counter(
        warning.code
        for record in records
        for warning in record.warnings
        if warning.severity == "error"
    )
    decision_counts = Counter(
        f"{decision.source}:{decision.kind}"
        for record in records
        for decision in record.decisions
    )
    ai_suggestion_counts = Counter(
        suggestion.get("kind", "unknown")
        for record in records
        for suggestion in record.ai_suggestions
    )
    summary: dict[str, Any] = {
        "records": len(records),
        "errors": errors,
        "warnings": warnings,
        "collections": len(collections),
        "warning_counts": dict(sorted(warning_counts.items())),
        "error_counts": dict(sorted(error_counts.items())),
        "decision_counts": dict(sorted(decision_counts.items())),
        "ai_suggestion_counts": dict(sorted(ai_suggestion_counts.items())),
    }
    if input_report:
        summary["input"] = input_report
    if resolver_result:
        summary["external_resolution"] = resolver_result.summary
    return summary


def make_input_report(raw_records: list[Any]) -> dict[str, Any]:
    if not raw_records:
        return {"format": "unknown"}

    first = raw_records[0]
    report: dict[str, Any] = {"format": first.source_format, "source_path": first.source_path}
    if first.source_format == "csv":
        row_format_warnings = [
            {
                "row_number": record.source_meta.get("row_number"),
                **row_warning,
            }
            for record in raw_records
            for row_warning in record.source_meta.get("row_format_warnings", [])
        ]
        report.update(
            {
                "csv_columns": first.source_meta.get("columns", []),
                "column_mapping": first.source_meta.get("column_mapping", {}),
                "unmapped_columns": first.source_meta.get("unmapped_columns", []),
                "missing_core_columns": first.source_meta.get("missing_core_columns", []),
                "row_format_warnings": row_format_warnings,
            }
        )
    return report


def make_evidence(
    records: list[NormalizedRecord],
    input_report: dict[str, Any] | None = None,
    resolver_result: ResolverResult | None = None,
) -> dict[str, Any]:
    evidence = {
        "input": input_report or {"format": "unknown"},
        "records": [
            {
                "id": record.id,
                "source": "local_cli_pipeline",
                "field_sources": record.field_sources,
                "warnings": [warning.to_dict() for warning in record.warnings],
                "decisions": [decision.to_dict() for decision in record.decisions],
                "ai_suggestions": record.ai_suggestions,
                "external_candidates": record.external_candidates,
            }
            for record in records
        ]
    }
    if resolver_result:
        evidence["network_logs"] = resolver_result.logs
    return evidence


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build local Zotero literature artifacts.")
    parser.add_argument("input", help="Input YAML/CSV file or directory.")
    parser.add_argument("--out", default="dist", help="Output directory.")
    parser.add_argument(
        "--resolve-external",
        action="store_true",
        help="Enable external metadata lookup. Requests and response previews are logged in evidence.json.",
    )
    parser.add_argument(
        "--config-dir",
        default="config",
        help="Directory holding topic_map.yaml / enhance.yaml. Default: config.",
    )
    args = parser.parse_args(argv)
    summary = build(
        args.input,
        args.out,
        resolve_external=args.resolve_external,
        config_dir=args.config_dir,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    obsidian_conflicts = summary.get("obsidian", {}).get("sync", {}).get("conflict", 0)
    return 1 if summary["errors"] or obsidian_conflicts else 0


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
