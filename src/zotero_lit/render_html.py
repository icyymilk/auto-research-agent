from __future__ import annotations

from html import escape

from .model import NormalizedRecord


def render_html(records: list[NormalizedRecord], summary: dict[str, int]) -> str:
    rows = "\n".join(_render_row(record) for record in records)
    warnings = "\n".join(_render_warnings(record) for record in records)
    warning_filters = _render_warning_filters(summary)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>Zotero Literature Evidence Dashboard</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 28px; color: #202124; background: #ffffff; }}
    table {{ border-collapse: collapse; width: 100%; margin-top: 16px; }}
    th, td {{ border: 1px solid #d8dee4; padding: 8px; text-align: left; vertical-align: top; }}
    th {{ background: #f6f8fa; }}
    code {{ background: #f6f8fa; border: 1px solid #d8dee4; border-radius: 4px; padding: 1px 4px; }}
    .warning {{ color: #8a4b00; }}
    .error {{ color: #b42318; }}
    .summary {{ display: flex; gap: 16px; margin: 16px 0; flex-wrap: wrap; }}
    .summary div {{ border: 1px solid #d8dee4; padding: 8px 12px; border-radius: 6px; }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0 18px; }}
    .filters button {{ border: 1px solid #8c959f; background: #fff; border-radius: 6px; padding: 6px 10px; cursor: pointer; }}
    .filters button.active {{ background: #0969da; border-color: #0969da; color: #fff; }}
    .badge {{ display: inline-block; border: 1px solid #d8dee4; border-radius: 999px; padding: 1px 7px; margin: 1px 3px 1px 0; font-size: 12px; background: #f6f8fa; white-space: nowrap; }}
    .creator-name {{ display: block; margin-bottom: 3px; }}
    .evidence-section {{ border-top: 1px solid #d8dee4; padding-top: 12px; margin-top: 16px; }}
    .hidden-by-filter {{ display: none; }}
  </style>
</head>
<body>
  <h1>Zotero Literature Evidence Dashboard</h1>
  <section class="summary">
    <div>Records: {summary["records"]}</div>
    <div>Errors: {summary["errors"]}</div>
    <div>Warnings: {summary["warnings"]}</div>
    <div>Collections: {summary["collections"]}</div>
  </section>
  {_render_warning_summary(summary)}
  {_render_external_resolution(summary)}
  {_render_input_report(summary)}
  <h2>Records</h2>
  {warning_filters}
  <table>
    <thead>
      <tr><th>Title</th><th>Creators</th><th>Creator Type</th><th>Year</th><th>Journal</th><th>Volume/Issue/Pages</th><th>DOI</th><th>PDF</th><th>Collections</th></tr>
    </thead>
    <tbody>
      {rows}
    </tbody>
  </table>
  <h2>Warnings and Evidence</h2>
  {warnings}
  <script>
    const buttons = document.querySelectorAll("[data-filter]");
    const rows = document.querySelectorAll("[data-warning-codes]");
    buttons.forEach((button) => {{
      button.addEventListener("click", () => {{
        const filter = button.dataset.filter;
        buttons.forEach((item) => item.classList.toggle("active", item === button));
        rows.forEach((row) => {{
          const codes = row.dataset.warningCodes.split(" ").filter(Boolean);
          row.classList.toggle("hidden-by-filter", filter !== "all" && !codes.includes(filter));
        }});
      }});
    }});
  </script>
</body>
</html>
"""


def _render_warning_summary(summary: dict[str, int]) -> str:
    warning_counts = summary.get("warning_counts") if isinstance(summary, dict) else None
    error_counts = summary.get("error_counts") if isinstance(summary, dict) else None
    if not warning_counts and not error_counts:
        return ""
    warning_items = "".join(
        f"<li>{escape(str(code))}: {escape(str(count))}</li>"
        for code, count in sorted(dict(warning_counts or {}).items())
    )
    error_items = "".join(
        f"<li>{escape(str(code))}: {escape(str(count))}</li>"
        for code, count in sorted(dict(error_counts or {}).items())
    )
    return f"""
  <h2>Warning Summary</h2>
  <strong>Warnings</strong>
  <ul>{warning_items or "<li>None</li>"}</ul>
  <strong>Errors</strong>
  <ul>{error_items or "<li>None</li>"}</ul>
"""


def _render_warning_filters(summary: dict[str, int]) -> str:
    warning_counts = summary.get("warning_counts") if isinstance(summary, dict) else {}
    error_counts = summary.get("error_counts") if isinstance(summary, dict) else {}
    codes = sorted(set(dict(warning_counts or {})) | set(dict(error_counts or {})))
    if not codes:
        return ""
    buttons = ['<button class="active" data-filter="all" type="button">All</button>']
    buttons.extend(
        f'<button data-filter="{escape(str(code))}" type="button">{escape(str(code))}</button>'
        for code in codes
    )
    return f"""
  <h2>Warning Filters</h2>
  <div class="filters">{"".join(buttons)}</div>
"""


def _render_external_resolution(summary: dict[str, int]) -> str:
    external = summary.get("external_resolution") if isinstance(summary, dict) else None
    if not isinstance(external, dict):
        return ""
    return f"""
  <h2>External Resolution</h2>
  <p>Enabled: {escape(str(external.get("enabled", False)))}</p>
  <p>Requests: {escape(str(external.get("requests", 0)))}</p>
  <p>Candidates: {escape(str(external.get("candidates", 0)))}</p>
  <p>Errors: {escape(str(external.get("errors", 0)))}</p>
"""


def _render_input_report(summary: dict[str, int]) -> str:
    input_report = summary.get("input") if isinstance(summary, dict) else None
    if not isinstance(input_report, dict):
        return ""
    unmapped = ", ".join(input_report.get("unmapped_columns", []))
    missing = ", ".join(input_report.get("missing_core_columns", []))
    mapping_rows = "".join(
        "<tr>"
        f"<td>{escape(str(column))}</td>"
        f"<td>{escape(str(target))}</td>"
        "</tr>"
        for column, target in sorted(dict(input_report.get("column_mapping", {})).items())
    )
    row_warnings = input_report.get("row_format_warnings", [])
    row_warning_items = "".join(
        "<li>"
        f"row {escape(str(item.get('row_number', '')))}: "
        f"{escape(str(item.get('code', '')))} "
        f"{escape(str(item.get('extra_values', [])))}"
        "</li>"
        for item in row_warnings
        if isinstance(item, dict)
    )
    return f"""
  <h2>Input Mapping</h2>
  <p>Format: {escape(str(input_report.get("format", "")))}</p>
  <p>Unmapped columns: {escape(unmapped or "None")}</p>
  <p>Missing core columns: {escape(missing or "None")}</p>
  <h3>CSV Column Mapping</h3>
  <table>
    <thead><tr><th>Source Column</th><th>Internal Field</th></tr></thead>
    <tbody>{mapping_rows or '<tr><td colspan="2">No CSV mapping</td></tr>'}</tbody>
  </table>
  <h3>Row Format Warnings</h3>
  <ul>{row_warning_items or "<li>None</li>"}</ul>
"""


def _render_row(record: NormalizedRecord) -> str:
    fact = record.fact
    creator_cells = [_creator_display(creator) for creator in fact.get("creators", [])]
    creators = "".join(f'<span class="creator-name">{escape(name)}</span>' for name, _creator_type in creator_cells)
    creator_types = "".join(
        f'<span class="badge">{escape(creator_type)}</span>'
        for _name, creator_type in creator_cells
    )
    pages = " / ".join(
        value
        for value in [fact.get("volume"), fact.get("issue"), fact.get("pages")]
        if value
    )
    collections = "; ".join(record.management.get("collections", []))
    warning_codes = " ".join(sorted({warning.code for warning in record.warnings}))
    return (
        f'<tr data-warning-codes="{escape(warning_codes)}">'
        f"<td>{escape(str(fact.get('title') or ''))}</td>"
        f"<td>{creators}</td>"
        f"<td>{creator_types}</td>"
        f"<td>{escape(str(fact.get('year') or ''))}</td>"
        f"<td>{escape(str(fact.get('publication_title') or ''))}</td>"
        f"<td>{escape(pages)}</td>"
        f"<td>{escape(str(fact.get('doi') or ''))}</td>"
        f"<td>{escape(str(record.management.get('pdf', {}).get('status') or ''))}</td>"
        f"<td>{escape(collections)}</td>"
        "</tr>"
    )


def _creator_display(creator: dict[str, str]) -> tuple[str, str]:
    name = ", ".join(part for part in [creator.get("family"), creator.get("given")] if part)
    return name, creator.get("creator_type", "unknown")


def _render_warnings(record: NormalizedRecord) -> str:
    items = "".join(
        f"<li class=\"{escape(warning.severity)}\">[{escape(warning.severity)}] {escape(warning.code)}: {escape(warning.message)}</li>"
        for warning in record.warnings
    )
    decisions = "".join(
        f"<li>{escape(decision.kind)} = {escape(str(decision.value))} ({escape(decision.source)})</li>"
        for decision in record.decisions
    )
    return f"""
  <section class="evidence-section">
    <h3>{escape(record.id)}: {escape(str(record.fact.get("title") or ""))}</h3>
    <ul>{items or "<li>No warnings</li>"}</ul>
    <strong>Decisions</strong>
    <ul>{decisions or "<li>No decisions</li>"}</ul>
  </section>
"""
