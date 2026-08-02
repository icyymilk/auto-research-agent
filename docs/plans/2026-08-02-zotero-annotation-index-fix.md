# Zotero Annotation 索引修复 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 修复 Zotero Local API annotation 漏抓，并建立项目文档系统的 Agent 强制工作协议。

**Architecture:** 不再调用 `children(PDF)` 获取 annotation。先读取本轮文献及其 attachment，再单次分页查询 `items(itemType="annotation")`，按 `parentItem` 过滤和分组，关联回对应 PDF。项目根目录新增 `AGENTS.md`，将 `docs/INDEX.md` 作为外部项目记忆入口，并规定开工读取、实施依据和完工回写流程。

**Tech Stack:** Python 3.12、Pyzotero 1.x、pytest、Markdown、JSONL

---

### Task 1: 用真实失败模式重写 annotation adapter 测试

**Files:**
- Modify: `tests/test_zotero_local.py`

**Steps:**
1. fake client 的 `children(PDF)` 返回空。
2. fake client 的 `items(itemType="annotation")` 返回目标 PDF annotation 和无关 annotation。
3. 断言只关联 `parentItem` 属于本轮 attachment 的 annotation。
4. 断言 annotation 查询只有一次，不再对 attachment 调用 `children()`。
5. 运行测试并确认旧实现失败。

### Task 2: 实现单次 annotation 索引

**Files:**
- Modify: `src/zotero_lit/zotero_local.py`

**Steps:**
1. 扩展只读 client protocol 的 `items()`。
2. 第一遍读取文献 children，收集 attachment key。
3. 单次执行 `everything(items(itemType="annotation"))`。
4. 按 `parentItem` 过滤、规范化、排序并关联回文献。
5. 运行 adapter、normalizer、Obsidian exporter/sync 测试。

### Task 3: 新增项目级 Agent 文档协议

**Files:**
- Create: `AGENTS.md`
- Modify: `docs/INDEX.md`

**Steps:**
1. 定义外部项目记忆文档的权威顺序和路由。
2. 定义每次开工必须读取 `HANDOFF.md`、`docs/INDEX.md`、`spec.md`、`memory.md` 和 `docs/decisions.jsonl`。
3. 定义多步骤开发先写计划、关键决策进入 JSONL。
4. 定义完工必须验证并同步 HANDOFF、spec、memory、decisions、INDEX、CHANGELOG/report 中受影响部分。
5. 明确真实 CSV/Vault/API key 不进入 Git。

### Task 4: 真实 annotation 复验与文档校正

**Files:**
- Modify: `docs/reports/2026-08-02-zotero-e2e-acceptance.md`
- Modify: `HANDOFF.md`
- Modify: `memory.md`
- Modify: `docs/decisions.jsonl`
- Modify: `CHANGELOG.md`

**Steps:**
1. 只读定位已确认带 24 条 annotation 的真实条目。
2. 将该条目同步到忽略的隔离测试 Vault。
3. 验证 24 条 annotation、页码、类型、PDF 深链和稳定 block id。
4. 更新首次验收报告，撤销“真实样本无 annotation”的错误结论。
5. 运行完整测试、compileall、Diff、JSONL 和 Git 隐私检查。

## 实施结果

- [x] fake client 已复现 Local API 的独立 annotation item 结构。
- [x] adapter 已单次查询 annotation 并按 `parentItem` 过滤关联。
- [x] 已新增 `AGENTS.md`，并由 `docs/INDEX.md` 建立入口。
- [x] 真实定向复验读取 24 条 annotation：19 highlight、5 text。
- [x] 24 个页码、PDF 深链和稳定 block id 已写入忽略的隔离 Vault。
- [x] 首次 apply 为 3 add，第二次 dry-run 为 3 skip。
