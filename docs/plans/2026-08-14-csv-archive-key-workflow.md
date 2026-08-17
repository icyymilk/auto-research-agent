# 计划：封存 CSV，主工作流切换为 Zotero key 读入/写入

日期: 2026-08-14 · 状态: 已实施 · 决策: docs/decisions.jsonl D037

## 目标

用户要求「把我的文库的csv整理封存起来，以后都走key读入和写入，不要再去管csv数据了」。

- `我的文库.csv` 封存到 `archives/我的文库.csv`（冻结基线，内容零改动），仅 `tests/test_real_csv_contract.py` 回归引用。
- **key 读入**：`build.py` 新增 `--local` 源模式，走 Zotero 7 Local API（`fetch_local_records`，RawRecord 自带 `zotero_key`）跑与 CSV build 相同的全流水线，产出 `records.normalized.json` + `ai_enhancement.json`，打通「key 读入 → 增强 → Web API 按 key 写回」闭环。
- **key 写入**：`zotero_sync --update` 不变（按 `zotero_key` PATCH，`--confirm-write` / `--confirm-tags` 双重确认 + write-ahead `zotero.rollback.json` + `--rollback`）。
- **tags 写回改合并**：修复真实写回时 tags 整体替换导致库内已有 tags 丢失的 bug。`exporters/zotero_api.merge_zotero_tags(existing, target)` 按 tag 名 union（existing 在前、target 补缺），绝不整体替换。
- **面板默认源切 Local API**：`POST /api/build` 加 `source`（默认 `local`），`panel_html.py` build 表单加数据源下拉；`zotero_obsidian_sync.py` 保留为 Vault-only 快捷同步。

## 实现

- `src/zotero_lit/build.py`：`build()` 加 `zotero_local` kwarg；`make_input_report` 加 `zotero` 分支；`main()` 加 `--local/--library-id/--library-type/--collection/--limit`，input 改 `nargs="?"` 并与 `--local` 互斥。
- `src/zotero_lit/exporters/zotero_api.py`：新增 `merge_zotero_tags`。
- `src/zotero_lit/zotero_sync.py`：`sync_updates_from_records_file` 字段循环对 `tags` 先合并再比对。
- `src/zotero_lit/panel.py` + `panel_html.py`：build 源切换 + library 参数。
- `.gitignore`：加 `archives/`。
- `我的文库.csv` → `archives/我的文库.csv`；`tests/test_real_csv_contract.py` 改指。
- 测试：`tests/test_build_local.py`（新，5 例）、`tests/test_zotero_update.py`（+4 合并用例）、`tests/test_panel.py`（+1 local 源）。

## 验证

```bash
conda run -n zotero-lit python -m pytest            # 196 passed
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real_local [--ai-enhance-reuse]   # key 读入（需 Zotero 运行）
conda run -n zotero-lit python -m zotero_lit.zotero_sync dist_real_local/records.normalized.json --update \
  --library-id "$ZOTERO_LIBRARY_ID" --out dist_real_local/zotero.update_plan.json   # 写回 dry-run
conda run -n zotero-lit python -m zotero_lit.build archives/我的文库.csv --out dist_archived_regression  # 归档回归
```
