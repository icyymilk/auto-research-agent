# Pyzotero 与 ZotLit 兼容阶段 3 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 从 Zotero 7 本地只读 API 获取文献、附件、笔记和 PDF annotations，并生成兼容 ZotLit 常用属性的安全 Obsidian 增量同步计划。

**Architecture:** 新增独立的 Pyzotero adapter，把 Zotero API JSON 转成现有 `RawRecord` 契约，再复用 normalizer、classifier、enhancer 和 Obsidian sync。Pyzotero 只负责 API 访问；字段可信边界、annotation 规范化、Markdown 渲染和冲突保护仍由本项目控制。CLI 默认 dry-run，只有 `--apply` 写 Obsidian，阶段 3 不写 Zotero。

**Tech Stack:** Python 3.12、Pyzotero 1.x、PyYAML、pytest、Obsidian Markdown、JSON Canvas

---

### Task 1: 定义 Zotero 本地 API adapter 契约

**Files:**
- Create: `src/zotero_lit/zotero_local.py`
- Create: `tests/test_zotero_local.py`
- Modify: `pyproject.toml`

**Steps:**
1. 用 fake Pyzotero client 写失败测试，覆盖 top-level items、collections、attachments、notes、attachment annotations 和确定性排序。
2. 运行 `pytest tests/test_zotero_local.py -q`，确认失败。
3. 实现 `fetch_local_records()` 和纯函数 JSON 映射；Pyzotero 延迟导入，错误信息说明如何启用 Zotero 7 Local API。
4. 只使用 `everything(top())`、`collections()` 和 `children()` 读取，排除独立 attachment/note/annotation 顶层条目。
5. 运行 adapter 测试，确认通过。

### Task 2: 扩展规范化模型以保存 Zotero 管理数据

**Files:**
- Modify: `src/zotero_lit/normalizer.py`
- Modify: `tests/test_zotero_local.py`

**Steps:**
1. 写失败断言，覆盖 `citation_key`、Zotero collections/tags、PDF attachment、child notes 和 annotations。
2. 将 API creator 对象无损映射为现有 creator 契约。
3. manual Zotero tags 作为已确认 topics，automatic tags 只进入 tags，不进入主题图。
4. annotations 保存 key、attachment key、type、text、comment、color、page label、position、sort index、tags 和 Zotero PDF URI。
5. 运行 normalizer 与 adapter 测试。

### Task 3: 生成 ZotLit 兼容 frontmatter 和 annotations Markdown

**Files:**
- Modify: `src/zotero_lit/obsidian/exporter.py`
- Modify: `tests/test_obsidian_exporter.py`
- Modify: `tests/test_obsidian_sync.py`

**Steps:**
1. 写失败测试，覆盖 `citekey`、`item-type`、`publication-title`、`zotero-key`、`zoteroSelectURI`、tags、aliases 和 annotations。
2. 在保留原有 snake_case 属性的同时增加兼容别名，避免破坏 v1.0 Vault。
3. annotations 按 page/sort index/key 确定性排序，在 generated 区渲染引用、评论、颜色、页码、Zotero PDF 深链和稳定 block id。
4. 验证 annotation 更新仍受 manifest managed hash 管理，human 区保持原样。
5. 运行 Obsidian exporter/sync 测试。

### Task 4: 增加本地同步 CLI 和完整回归

**Files:**
- Create: `src/zotero_lit/zotero_obsidian_sync.py`
- Create: `tests/test_zotero_obsidian_sync.py`
- Modify: `pyproject.toml`
- Modify: `README.md`
- Modify: `spec.md`
- Modify: `docs/INDEX.md`
- Modify: `docs/decisions.jsonl`
- Modify: `memory.md`
- Modify: `HANDOFF.md`
- Modify: `CHANGELOG.md`

**Steps:**
1. 写 CLI 失败测试：默认 dry-run、`--apply` 才写、API 连接错误返回非零。
2. 实现 `zotero-lit-local-sync`，参数包含 vault、library id/type、collection、limit 和 apply；默认 user library、本地只读。
3. 输出结构化 JSON，包含获取数量、annotation 数量和 Obsidian action counts。
4. 更新产品文档、决策记录、交接文档和版本变更说明。
5. 运行 `pytest -q`、`compileall`、JSONL 校验和示例 build。

## 阶段 3 非目标

- 不写入或删除 Zotero 条目。
- 不直接读取 Zotero SQLite。
- 不解析 PDF 正文。
- 不让 automatic tags 或 AI suggestions 自动进入主题图。
- 不绕过 Obsidian dry-run、manifest、冲突闸门或 human 区保护。
- 不要求真实 Zotero 文库参与自动化测试；真实库只做显式人工 smoke test。

## 实施结果

阶段 3 已于 2026-08-02 完成：

- Pyzotero 1.13.3 adapter、ZotLit frontmatter、annotations 和本地同步 CLI 已实现。
- 自动化测试 `55 passed`，`compileall`、`git diff --check` 和 decisions JSONL 校验通过。
- 旧 YAML build smoke test 通过。
- 真实 Local API dry-run 已尝试；禁用 localhost 代理后明确返回 connection refused。需要启动 Zotero 7 并启用本机通信后再次验证，不影响 fake-client API 契约测试。
