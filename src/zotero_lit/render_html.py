from __future__ import annotations

from html import escape

from .model import NormalizedRecord

# 人类可读的 warning / error code 说明；未知 code 回退为原文。
WARNING_LABELS = {
    "missing_title": "标题缺失",
    "missing_authors": "作者缺失",
    "missing_doi": "DOI 缺失",
    "invalid_doi": "DOI 格式非法",
    "missing_topics": "主题缺失",
    "missing_abstract": "摘要缺失",
    "missing_pdf": "PDF 缺失或不存在",
    "csv_row_format_warning": "CSV 行格式异常",
    "csv_extra_columns": "CSV 行值多于表头列",
    "doi_url_mismatch": "DOI 与链接不一致",
    "invalid_issn": "ISSN 格式非法",
    "date_year_mismatch": "日期与出版年份不一致",
    "duplicate_doi": "存在重复 DOI",
    "unmapped_topic": "主题无集合映射",
    "external_resolver_error": "外部元数据解析失败",
}

DECISION_LABELS = {
    "collection": "主题→集合规则映射",
    "deterministic_enhancement:suggested_field": "确定性增强：建议字段",
    "fact_enhancement": "事实字段增强",
    "suggested_field": "建议字段（不覆盖事实）",
}


def _warning_label(code: str) -> str:
    return f"{WARNING_LABELS.get(code, code)} · {code}"


# 前端交互脚本：折叠/展开与 warning code 筛选。独立于 f-string 模板，避免花括号冲突。
SCRIPT = """<script>
    const TRUNCATE_AT = 10;
    function setupTruncate(selector, toggleSelector) {
      const items = Array.from(document.querySelectorAll(selector));
      const toggle = document.querySelector(toggleSelector);
      if (items.length <= TRUNCATE_AT) {
        if (toggle) toggle.style.display = "none";
        return;
      }
      function update(expanded) {
        items.forEach((item, i) => {
          item.classList.toggle("collapsed", !expanded && i >= TRUNCATE_AT);
        });
        toggle.textContent = expanded
          ? `收起（共 ${items.length}）`
          : `展开全部（${items.length - TRUNCATE_AT}）`;
        toggle.dataset.expanded = expanded ? "1" : "0";
      }
      update(false);
      toggle.addEventListener("click", () => update(toggle.dataset.expanded !== "1"));
    }
    setupTruncate("#records-body tr", "#records-toggle");
    setupTruncate("#evidence-body .evidence-section", "#evidence-toggle");

    const buttons = document.querySelectorAll("[data-filter]");
    const rows = document.querySelectorAll("[data-warning-codes]");
    buttons.forEach((button) => {
      button.addEventListener("click", () => {
        const filter = button.dataset.filter;
        buttons.forEach((item) => item.classList.toggle("active", item === button));
        rows.forEach((row) => {
          const codes = row.dataset.warningCodes.split(" ").filter(Boolean);
          row.classList.toggle("hidden-by-filter", filter !== "all" && !codes.includes(filter));
        });
      });
    });
  </script>"""


def render_html(records: list[NormalizedRecord], summary: dict[str, int]) -> str:
    rows = "\n".join(_render_row(record) for record in records)
    warnings = "\n".join(_render_warnings(record) for record in records)
    warning_filters = _render_warning_filters(summary)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Zotero Literature Evidence Dashboard</title>
  <style>
    :root {{
      --bg: #f6f8fa;
      --card: #ffffff;
      --border: #d0d7de;
      --text: #1f2328;
      --muted: #57606a;
      --accent: #0969da;
      --accent-soft: #ddf4ff;
      --error: #d1242f;
      --error-soft: #ffebe9;
      --warning: #9a6700;
      --warning-soft: #fff8c5;
      --ok: #1a7f37;
      --radius: 10px;
      --shadow: 0 1px 3px rgba(31, 35, 40, 0.08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      margin: 0;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    .container {{ max-width: 1180px; margin: 0 auto; padding: 28px 24px 64px; }}
    header {{ margin-bottom: 20px; }}
    h1 {{ font-size: 22px; margin: 0 0 4px; }}
    .subtitle {{ color: var(--muted); font-size: 13px; margin: 0; }}
    h2 {{
      font-size: 15px;
      margin: 24px 0 0;
      padding-bottom: 10px;
      border-bottom: 1px solid var(--border);
    }}
    h3 {{ font-size: 13px; margin: 14px 0 8px; color: var(--text); }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      padding: 16px 18px;
      overflow-wrap: anywhere;
    }}
    .summary {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 12px;
      margin: 0 0 8px;
    }}
    .summary .stat {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      padding: 14px 16px;
      border-top: 3px solid var(--accent);
    }}
    .summary .stat b {{ display: block; font-size: 26px; line-height: 1.1; }}
    .summary .stat span {{ color: var(--muted); font-size: 12px; }}
    .summary .stat.errors {{ border-top-color: var(--error); }}
    .summary .stat.warnings {{ border-top-color: var(--warning); }}
    .stack {{ display: grid; gap: 12px; margin-top: 16px; }}
    .warning-list {{ list-style: none; margin: 10px 0 0; padding: 0; display: grid; gap: 8px; }}
    .warning-list li {{
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 9px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      font-size: 13px;
    }}
    .warning-list li.error {{ background: var(--error-soft); border-color: #ffaaa5; color: var(--error); }}
    .warning-list li.warning {{ background: var(--warning-soft); border-color: #eac54f; color: var(--warning); }}
    .count {{
      margin-left: auto;
      font-weight: 600;
      font-size: 14px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 1px 10px;
      white-space: nowrap;
    }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0 16px; }}
    .filters button {{
      border: 1px solid var(--border);
      background: var(--card);
      color: var(--text);
      border-radius: 999px;
      padding: 5px 12px;
      font-size: 12px;
      cursor: pointer;
      transition: all 0.12s ease;
    }}
    .filters button:hover {{ border-color: var(--accent); color: var(--accent); }}
    .filters button.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
    }}
    table {{ border-collapse: collapse; width: 100%; margin-top: 12px; table-layout: fixed; }}
    .table-wrap {{ overflow-x: auto; }}
    th, td {{
      border: 1px solid var(--border);
      padding: 7px 9px;
      text-align: left;
      vertical-align: top;
      font-size: 12px;
      word-break: break-word;
    }}
    th {{
      background: #f0f3f6;
      font-weight: 600;
      white-space: nowrap;
      position: sticky;
      top: 0;
      z-index: 1;
    }}
    tbody tr:nth-child(even) {{ background: #fafbfc; }}
    tbody tr:hover {{ background: var(--accent-soft); }}
    th:nth-child(1) {{ width: 30%; }}
    th:nth-child(2) {{ width: 14%; }}
    th:nth-child(3) {{ width: 9%; }}
    th:nth-child(4) {{ width: 5%; }}
    th:nth-child(5) {{ width: 13%; }}
    th:nth-child(6) {{ width: 7%; }}
    th:nth-child(7) {{ width: 10%; }}
    th:nth-child(8) {{ width: 4%; }}
    th:nth-child(9) {{ width: 8%; }}
    code {{
      background: #eff2f5;
      border: 1px solid var(--border);
      border-radius: 5px;
      padding: 1px 5px;
      font-size: 11px;
    }}
    .badge {{
      display: inline-block;
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 1px 8px;
      margin: 1px 3px 1px 0;
      font-size: 11px;
      background: #f0f3f6;
      white-space: nowrap;
    }}
    .creator-name {{ display: block; margin-bottom: 2px; }}
    .sev {{
      display: inline-block;
      min-width: 46px;
      text-align: center;
      border-radius: 999px;
      padding: 0 6px;
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
    }}
    .sev.error {{ background: var(--error); color: #fff; }}
    .sev.warning {{ background: var(--warning); color: #fff; }}
    .evidence-section {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      padding: 14px 16px;
      overflow-wrap: anywhere;
    }}
    .evidence-section h3 {{ margin-top: 0; font-size: 13px; }}
    .evidence-section ul {{ list-style: none; margin: 8px 0 0; padding: 0; display: grid; gap: 6px; font-size: 12px; }}
    .evidence-section ul li {{
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 7px 10px;
      background: #fafbfc;
    }}
    .evidence-section ul li.error {{ background: var(--error-soft); border-color: #ffaaa5; }}
    .evidence-section ul li.warning {{ background: var(--warning-soft); border-color: #eac54f; }}
    .evidence-section .decisions li {{ background: #f0f6ff; border-color: #cfe8ff; }}
    .muted {{ color: var(--muted); font-size: 12px; }}
    .hidden-by-filter {{ display: none; }}
    .collapsed {{ display: none; }}
    .collapse-wrap {{ margin: 12px 0 4px; text-align: center; }}
    .collapse-toggle {{
      border: 1px solid var(--border);
      background: var(--card);
      color: var(--text);
      border-radius: 999px;
      padding: 6px 20px;
      font-size: 12px;
      cursor: pointer;
      transition: all 0.12s ease;
    }}
    .collapse-toggle:hover {{ border-color: var(--accent); color: var(--accent); }}
    @media (max-width: 720px) {{
      .summary {{ grid-template-columns: repeat(2, 1fr); }}
    }}
  </style>
</head>
<body>
  <div class="container">
  <header>
    <h1>Zotero Literature Evidence Dashboard</h1>
    <p class="subtitle">文献证据审查面板 · 缺失就是缺失，来源可追溯</p>
  </header>
  <section class="summary">
    <div class="stat"><b>{summary["records"]}</b><span>记录数</span></div>
    <div class="stat errors"><b>{summary["errors"]}</b><span>错误</span></div>
    <div class="stat warnings"><b>{summary["warnings"]}</b><span>警告</span></div>
    <div class="stat"><b>{summary["collections"]}</b><span>集合</span></div>
  </section>
  {_render_warning_summary(summary)}
  {_render_external_resolution(summary)}
  {_render_input_report(summary)}
  <h2>Records · 文献记录</h2>
  {warning_filters}
  <div class="table-wrap">
  <table>
    <thead>
      <tr><th>Title</th><th>Creators</th><th>Creator Type</th><th>Year</th><th>Journal</th><th>Volume/Issue/Pages</th><th>DOI</th><th>PDF</th><th>Collections</th></tr>
    </thead>
    <tbody id="records-body">
      {rows}
    </tbody>
  </table>
  </div>
  <p class="collapse-wrap"><button id="records-toggle" class="collapse-toggle" type="button"></button></p>
  <h2>Warnings and Evidence · 警告与证据</h2>
  <div class="stack" id="evidence-body">
  {warnings}
  </div>
  <p class="collapse-wrap"><button id="evidence-toggle" class="collapse-toggle" type="button"></button></p>
  </div>
  {SCRIPT}
</body>
</html>
"""


def _render_warning_summary(summary: dict[str, int]) -> str:
    warning_counts = summary.get("warning_counts") if isinstance(summary, dict) else None
    error_counts = summary.get("error_counts") if isinstance(summary, dict) else None
    if not warning_counts and not error_counts:
        return ""
    warning_items = "".join(
        f'<li class="warning"><span class="sev warning">warning</span><span>{escape(_warning_label(str(code)))}</span><span class="count">{escape(str(count))}</span></li>'
        for code, count in sorted(dict(warning_counts or {}).items())
    )
    error_items = "".join(
        f'<li class="error"><span class="sev error">error</span><span>{escape(_warning_label(str(code)))}</span><span class="count">{escape(str(count))}</span></li>'
        for code, count in sorted(dict(error_counts or {}).items())
    )
    return f"""
  <h2>Warning Summary · 警告总览</h2>
  <ul class="warning-list">{warning_items or "<li>无 warning</li>"}</ul>
  <h3>Errors · 错误</h3>
  <ul class="warning-list">{error_items or "<li>无 error</li>"}</ul>
"""


def _render_warning_filters(summary: dict[str, int]) -> str:
    warning_counts = summary.get("warning_counts") if isinstance(summary, dict) else {}
    error_counts = summary.get("error_counts") if isinstance(summary, dict) else {}
    codes = sorted(set(dict(warning_counts or {})) | set(dict(error_counts or {})))
    if not codes:
        return ""
    buttons = ['<button class="active" data-filter="all" type="button">全部</button>']
    buttons.extend(
        f'<button data-filter="{escape(str(code))}" type="button">{escape(_warning_label(str(code)))}</button>'
        for code in codes
    )
    return f"""
  <div class="filters">{"".join(buttons)}</div>
"""


def _render_external_resolution(summary: dict[str, int]) -> str:
    external = summary.get("external_resolution") if isinstance(summary, dict) else None
    if not isinstance(external, dict):
        return ""
    enabled = external.get("enabled", False)
    return f"""
  <h2>External Resolution · 外部解析</h2>
  <div class="card">
    <p class="muted">Enabled: {escape(str(enabled))} · Requests: {escape(str(external.get("requests", 0)))} · Candidates: {escape(str(external.get("candidates", 0)))} · Errors: {escape(str(external.get("errors", 0)))}</p>
  </div>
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
  <h2>Input Mapping · 输入映射</h2>
  <div class="card stack">
    <p class="muted">Format: {escape(str(input_report.get("format", "")))} · Missing core columns: {escape(missing or "None")}</p>
    <h3>Unmapped columns · 未映射列</h3>
    <div>{' '.join(f'<span class="badge">{escape(str(col))}</span>' for col in input_report.get("unmapped_columns", [])) or '<span class="muted">None</span>'}</div>
    <h3>CSV Column Mapping · CSV 列映射</h3>
    <div class="table-wrap">
    <table>
      <thead><tr><th>Source Column</th><th>Internal Field</th></tr></thead>
      <tbody>{mapping_rows or '<tr><td colspan="2">No CSV mapping</td></tr>'}</tbody>
    </table>
    </div>
    <h3>Row Format Warnings · 行格式警告</h3>
    <ul class="warning-list">{row_warning_items or "<li>无</li>"}</ul>
  </div>
"""


def _render_row(record: NormalizedRecord) -> str:
    fact = record.fact
    title = str(fact.get("title") or "")
    doi = str(fact.get("doi") or "")
    year = str(fact.get("year") or "")
    journal = str(fact.get("publication_title") or "")
    pdf_status = str(record.management.get("pdf", {}).get("status") or "")
    creator_cells = [_creator_display(creator) for creator in fact.get("creators", [])]
    full_authors = ", ".join(name for name, _creator_type in creator_cells)
    creators = "".join(f'<span class="creator-name">{escape(name)}</span>' for name, _creator_type in creator_cells[:1])
    if len(creator_cells) > 1:
        creators += f'<span class="badge" title="{escape(full_authors)}">+{len(creator_cells) - 1}</span>'
    type_counts: dict[str, int] = {}
    for _name, creator_type in creator_cells:
        type_counts[creator_type] = type_counts.get(creator_type, 0) + 1
    creator_types = "".join(
        f'<span class="badge">{escape(creator_type)}' + (f" ×{count}" if count > 1 else "") + "</span>"
        for creator_type, count in sorted(type_counts.items())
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
        f'<td title="{escape(title)}">{escape(title)}</td>'
        f'<td title="{escape(full_authors)}">{creators}</td>'
        f"<td>{creator_types}</td>"
        f"<td>{escape(year)}</td>"
        f"<td>{escape(journal)}</td>"
        f"<td>{escape(pages)}</td>"
        f'<td title="{escape(doi)}">{escape(doi)}</td>'
        f"<td>{escape(pdf_status)}</td>"
        f"<td>{escape(collections)}</td>"
        "</tr>"
    )


def _creator_display(creator: dict[str, str]) -> tuple[str, str]:
    name = ", ".join(part for part in [creator.get("family"), creator.get("given")] if part)
    return name, creator.get("creator_type", "unknown")


def _render_warnings(record: NormalizedRecord) -> str:
    items = "".join(
        f'<li class="{escape(warning.severity)}"><span class="sev {escape(warning.severity)}">{escape(warning.severity)}</span><span>{escape(_warning_label(str(warning.code)))}: {escape(warning.message)}</span></li>'
        for warning in record.warnings
    )
    decisions = "".join(
        f"<li>{escape(DECISION_LABELS.get(decision.kind, decision.kind))} = {escape(str(decision.value))} ({escape(decision.source)})</li>"
        for decision in record.decisions
    )
    return f"""
  <section class="evidence-section">
    <h3>{escape(record.id)}: {escape(str(record.fact.get("title") or ""))}</h3>
    <ul>{items or "<li>无 warning</li>"}</ul>
    <h3>Decisions · 决策</h3>
    <ul class="decisions">{decisions or "<li>无决策</li>"}</ul>
  </section>
"""
