from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile
from typing import Any

from dotenv import load_dotenv

from .classifier import classify_record, load_topic_map
from .enhancer import enhance_records
from .normalizer import normalize_record
from .obsidian import sync_obsidian_vault
from .paper_analysis import (
    PaperAnalysisError,
    attach_figure_assets,
    copy_assets_atomically,
    extract_pdf_evidence,
    generate_compatible_analysis,
    hydrate_cached_analyses,
    render_figure_pages,
    resolve_pdf_path,
    write_analysis_cache,
)
from .zotero_local import LocalZoteroError, fetch_local_records


def analyze_local_paper(
    vault: str | Path,
    *,
    zotero_key: str,
    storage_dir: str | Path | None = None,
    library_id: str = "0",
    library_type: str = "user",
    run_api: bool = False,
    apply: bool = False,
    client: Any = None,
) -> tuple[dict[str, Any], int]:
    if apply and not run_api:
        raise PaperAnalysisError("--apply 必须与 --run-api 一起使用。")

    fetched = fetch_local_records(
        library_id=library_id,
        library_type=library_type,
    )
    topic_map = load_topic_map()
    records = enhance_records(
        [
            classify_record(normalize_record(raw), topic_map)
            for raw in fetched.records
        ]
    )
    hydrate_cached_analyses(records, vault)
    selected = next(
        (
            record
            for record in records
            if str(record.fact.get("zotero_key") or "") == zotero_key
        ),
        None,
    )
    if selected is None:
        raise PaperAnalysisError("Zotero 中找不到指定的文献 key。")

    source = resolve_pdf_path(selected, storage_dir=storage_dir)
    with tempfile.TemporaryDirectory(prefix="zotero-lit-analysis-") as name:
        work_dir = Path(name)
        pdf_evidence = extract_pdf_evidence(source.path, work_dir / "evidence")
        output: dict[str, Any] = {
            "mode": (
                "apply"
                if apply
                else "api-preview"
                if run_api
                else "source-check"
            ),
            "selection": {
                "zotero_key": zotero_key,
                "title": selected.fact.get("title"),
                "attachment_key": source.attachment_key,
                "pdf_filename": source.path.name,
            },
            "pdf_evidence": pdf_evidence.summary(),
            "api_called": False,
            "vault_written": False,
        }
        if not run_api:
            return output, 0

        analysis, api_evidence = generate_compatible_analysis(
            pdf_evidence,
            selected,
            client=client,
        )
        output["api_called"] = True
        output["api_evidence"] = api_evidence
        output["analysis"] = analysis
        selected.management["paper_analysis"] = analysis

        pages = [
            int(figure.get("page") or 0)
            for figure in analysis.get("figures", [])
            if isinstance(figure, dict)
        ]
        rendered = render_figure_pages(
            source.path,
            pages,
            work_dir / "figure-pages",
        )
        copies = attach_figure_assets(
            analysis,
            rendered,
            vault=vault,
            zotero_key=zotero_key,
        )

        plan = sync_obsidian_vault(records, vault, apply=False)
        output["obsidian"] = plan.to_dict(mode="dry-run")
        if plan.counts["conflict"]:
            return output, 2
        if not apply:
            return output, 0

        copy_assets_atomically(copies)
        write_analysis_cache(vault, zotero_key, analysis)
        applied = sync_obsidian_vault(records, vault, apply=True)
        output["obsidian"] = applied.to_dict(mode="apply")
        output["vault_written"] = applied.applied
        output["assets_written"] = len(copies)
        return output, 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Analyze one local Zotero PDF through an OpenAI-compatible endpoint "
            "and safely synchronize its Level 2 Obsidian note."
        )
    )
    parser.add_argument("--vault", required=True)
    parser.add_argument("--zotero-key", required=True)
    parser.add_argument("--storage-dir")
    parser.add_argument("--library-id", default="0")
    parser.add_argument(
        "--library-type",
        choices=("user", "group"),
        default="user",
    )
    parser.add_argument(
        "--run-api",
        action="store_true",
        help="Call the configured paid OpenAI-compatible API.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write validated analysis to the Vault; requires --run-api.",
    )
    args = parser.parse_args(argv)
    load_dotenv(Path.cwd() / ".env", override=False)

    try:
        output, status = analyze_local_paper(
            args.vault,
            zotero_key=args.zotero_key,
            storage_dir=args.storage_dir,
            library_id=args.library_id,
            library_type=args.library_type,
            run_api=args.run_api,
            apply=args.apply,
        )
    except (PaperAnalysisError, LocalZoteroError) as error:
        output = {
            "mode": "error",
            "error": {
                "code": (
                    "paper_analysis_failed"
                    if isinstance(error, PaperAnalysisError)
                    else "zotero_local_api_unavailable"
                ),
                "message": str(error),
            },
            "api_called": False,
            "vault_written": False,
        }
        status = 3
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
