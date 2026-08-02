from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile
from typing import Any

from dotenv import load_dotenv
import yaml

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
    render_figure_crops,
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
    records = scope_records_to_vault(records, vault, selected_key=zotero_key)
    selected = next(
        record
        for record in records
        if str(record.fact.get("zotero_key") or "") == zotero_key
    )
    hydrate_cached_analyses(records, vault)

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

        figures = [
            figure
            for figure in analysis.get("figures", [])
            if isinstance(figure, dict)
        ]
        rendered = render_figure_crops(
            source.path,
            figures,
            work_dir / "figure-crops",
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


def scope_records_to_vault(
    records: list[Any],
    vault: str | Path,
    *,
    selected_key: str,
) -> list[Any]:
    vault_path = Path(vault)
    manifest_path = vault_path / ".zotero-lit" / "manifest.json"
    existing_keys: set[str] = set()
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            tracked_paths = [
                str(path)
                for path in manifest.get("files", {})
                if str(path).startswith("10 文献/")
                and str(path).endswith(".md")
            ]
        except (OSError, json.JSONDecodeError, AttributeError) as error:
            raise PaperAnalysisError(
                "无法读取现有 Vault manifest，单篇分析已停止。"
            ) from error
        for relative_path in tracked_paths:
            path = vault_path / relative_path
            try:
                content = path.read_text(encoding="utf-8")
                frontmatter = yaml.safe_load(content.split("---", 2)[1])
            except (OSError, IndexError, yaml.YAMLError) as error:
                raise PaperAnalysisError(
                    "受管理文献笔记的 frontmatter 无法识别，单篇分析已停止。"
                ) from error
            if not isinstance(frontmatter, dict):
                raise PaperAnalysisError(
                    "受管理文献笔记缺少有效 frontmatter，单篇分析已停止。"
                )
            key = frontmatter.get("zotero-key") or frontmatter.get("zotero_key")
            if key:
                existing_keys.add(str(key))
    allowed = existing_keys | {selected_key}
    scoped = [
        record
        for record in records
        if str(record.fact.get("zotero_key") or "") in allowed
    ]
    return scoped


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
