from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
from typing import Any

from .ai_enhance import (
    AiEnhancementResult,
    apply_ai_enhance,
    load_ai_enhance_config,
    run_ai_enhance,
)
from .classifier import classify_record, load_topic_map
from .enhancer import enhance_records, load_enhance_config
from .exporters.csl_json import export_csl_json
from .llm_advisor import attach_stub_suggestions
from .loader import load_records
from .model import NormalizedRecord
from .normalizer import normalize_record
from .obsidian import sync_obsidian_vault
from .obsidian.exporter import load_keywords_config
from .render_html import render_html
from .resolver import ResolverResult, resolve_external_candidates
from .validator import has_errors
from .zotero_local import LocalZoteroError, fetch_local_records


def build(
    input_path: str | Path | None,
    out_dir: str | Path,
    *,
    resolve_external: bool = False,
    config_dir: str | Path = "config",
    ai_enhance: str = "off",
    zotero_local: dict[str, Any] | None = None,
) -> dict[str, Any]:
    output = Path(out_dir)
    output.mkdir(parents=True, exist_ok=True)
    config_path = Path(config_dir)

    topic_map = load_topic_map(config_path / "topic_map.yaml")
    enhance_config = load_enhance_config(config_path / "enhance.yaml")
    keywords_config = load_keywords_config(config_path / "keywords.yaml")
    ai_config = load_ai_enhance_config(config_path / "ai_enhance.yaml")
    if zotero_local:
        fetched = fetch_local_records(**zotero_local)
        raw_records = fetched.records
        local_summary = fetched.summary
    else:
        if input_path is None:
            raise ValueError("input_path 或 zotero_local 必须提供其一")
        raw_records = load_records(input_path)
        local_summary = None
    records = [classify_record(normalize_record(raw), topic_map) for raw in raw_records]
    records = enhance_records(records, enhance_config)

    ai_result = None
    if ai_enhance == "run":
        ai_result = run_ai_enhance(records, ai_config, keywords_config=keywords_config)
        _write_json(output / "ai_enhancement.json", ai_result.to_dict())
    elif ai_enhance == "reuse":
        cache_path = output / "ai_enhancement.json"
        if not cache_path.exists():
            raise FileNotFoundError(
                f"AI 增强缓存不存在: {cache_path}。请先以 --ai-enhance 生成。"
            )
        ai_result = AiEnhancementResult.from_dict(
            json.loads(cache_path.read_text(encoding="utf-8"))
        )
    if ai_result is not None:
        apply_ai_enhance(records, ai_result, ai_config)

    resolver_result = resolve_external_candidates(records, enabled=resolve_external)
    records = attach_stub_suggestions(records)

    input_report = make_input_report(raw_records, local_summary)
    summary = make_summary(records, input_report, resolver_result, ai_result, ai_enhance)
    obsidian_plan = sync_obsidian_vault(
        records,
        output / "obsidian",
        apply=True,
        keywords_config=keywords_config,
        cluster_descriptions=ai_result.cluster_descriptions if ai_result else None,
    )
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
    ai_result: AiEnhancementResult | None = None,
    ai_enhance_mode: str = "off",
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
    if ai_result is not None:
        summary["ai_enhancement"] = {
            **ai_result.summary_counts(records),
            "mode": ai_enhance_mode,
            "model": (ai_result.meta or {}).get("model"),
        }
    return summary


def make_input_report(
    raw_records: list[Any],
    local_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not raw_records:
        return {"format": "unknown"}

    first = raw_records[0]
    report: dict[str, Any] = {"format": first.source_format, "source_path": first.source_path}
    if first.source_format == "zotero":
        report.update(
            {
                "library_id": first.source_meta.get("library_id"),
                "library_type": first.source_meta.get("library_type"),
                "collection": first.source_meta.get("collection"),
                "items": local_summary.get("items") if local_summary else None,
                "attachments": local_summary.get("attachments") if local_summary else None,
                "notes": local_summary.get("notes") if local_summary else None,
                "annotations": local_summary.get("annotations") if local_summary else None,
            }
        )
        return report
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
    parser.add_argument("input", nargs="?", help="Input YAML/CSV file or directory.")
    parser.add_argument(
        "--local",
        action="store_true",
        help="Read Zotero 7 Local API (key-based) instead of a CSV/YAML input.",
    )
    parser.add_argument("--library-id", default="0", help="Zotero Local API library ID (default: 0).")
    parser.add_argument(
        "--library-type",
        choices=("user", "group"),
        default="user",
        help="Zotero Local API library type.",
    )
    parser.add_argument("--collection", help="Optional Zotero collection key.")
    parser.add_argument("--limit", type=int, help="Optional maximum number of top-level items.")
    parser.add_argument("--out", default="dist", help="Output directory.")
    parser.add_argument(
        "--resolve-external",
        action="store_true",
        help="Enable external metadata lookup. Requests and response previews are logged in evidence.json.",
    )
    parser.add_argument(
        "--config-dir",
        default="config",
        help="Directory holding topic_map.yaml / enhance.yaml / keywords.yaml / ai_enhance.yaml. Default: config.",
    )
    ai_group = parser.add_mutually_exclusive_group()
    ai_group.add_argument(
        "--ai-enhance",
        dest="ai_enhance",
        action="store_const",
        const="run",
        help="调用 DeepSeek 批量推断字段并写 management/ai_suggestions（付费，需 DEEPSEEK_API_KEY）。",
    )
    ai_group.add_argument(
        "--ai-enhance-reuse",
        dest="ai_enhance",
        action="store_const",
        const="reuse",
        help="复用已有 ai_enhancement.json 缓存重建（零 API）。",
    )
    args = parser.parse_args(argv)
    if args.local and args.input:
        raise SystemExit("--local 与输入文件互斥：使用 --local 读 Zotero Local API，或传 CSV/YAML 输入。")
    if not args.local and not args.input:
        raise SystemExit("必须提供输入文件或 --local。")
    zotero_local = None
    if args.local:
        zotero_local = {
            "library_id": args.library_id,
            "library_type": args.library_type,
            "collection": args.collection,
            "limit": args.limit,
        }
    try:
        summary = build(
            args.input,
            args.out,
            resolve_external=args.resolve_external,
            config_dir=args.config_dir,
            ai_enhance=args.ai_enhance or "off",
            zotero_local=zotero_local,
        )
    except LocalZoteroError as error:
        print(
            json.dumps(
                {
                    "error": {
                        "code": "zotero_local_api_unavailable",
                        "message": str(error),
                        "hint": (
                            "启动 Zotero 7，并在 设置 → 高级 启用 "
                            "'允许此计算机上的其他应用程序与 Zotero 通信'。"
                        ),
                    }
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 3
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    obsidian_conflicts = summary.get("obsidian", {}).get("sync", {}).get("conflict", 0)
    return 1 if summary["errors"] or obsidian_conflicts else 0


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
