# Zotero Lit：本地科研知识系统

这是一个本地优先的 Zotero → Obsidian 科研文献整理与知识编排系统。项目最初来自 Debug / Test / Diff 教学案例，目前已经转为长期维护的产品项目；教学材料保留为工程实践资产，不再决定产品范围。

当前项目方向:

```text
Zotero 7 本地 API / Zotero CSV / YAML
  → 规范化与 evidence
  → Zotero-ready 输出
  → HTML 审查页
  → Obsidian 文献笔记、主题 MOC 与 JSON Canvas
```

请从这里开始阅读:

- [HANDOFF.md](HANDOFF.md): 主会话交接文档。
- [docs/INDEX.md](docs/INDEX.md): 全部文档索引。
- [problem.md](problem.md): 项目问题定义。
- [spec.md](spec.md): 目标 spec。
- [docs/mac-dev-environment.md](docs/mac-dev-environment.md): Mac / Conda 本地开发环境。

当前 CLI pipeline 已可运行，支持 Pyzotero 只读接入 Zotero 7 本地 API、真实 Zotero CSV 构建、evidence dashboard、external resolver 日志、Zotero dry-run/write plan，以及确定性的 Obsidian Vault 导出。

运行：

```bash
conda run -n zotero-lit python -m zotero_lit.build examples/good/minimal.yaml --out dist
```

Obsidian 产物位于：

```text
dist/obsidian/
  00 首页/
  10 文献/
  20 主题/
  90 地图/
```

安全同步到已有 Vault 时默认只生成计划：

```bash
conda run -n zotero-lit python -m zotero_lit.obsidian_sync \
  dist/records.normalized.json \
  --vault "/path/to/Research Vault"
```

审查 `add/update/skip/conflict/stale` 后再显式执行：

```bash
conda run -n zotero-lit python -m zotero_lit.obsidian_sync \
  dist/records.normalized.json \
  --vault "/path/to/Research Vault" \
  --apply
```

同步器使用 `.zotero-lit/manifest.json` 识别程序管理内容。遇到任何 conflict 时，本轮 apply 零写入；stale 文件只报告、不删除。

直接从 Zotero 7 同步时，先在 Zotero 的“设置 → 高级”中启用“允许此计算机上的其他应用程序与 Zotero 通信”，并保持 Zotero 正在运行。首次只做 dry-run：

```bash
conda run -n zotero-lit python -m zotero_lit.zotero_obsidian_sync \
  --vault "/path/to/Research Vault" \
  --limit 10
```

输出会列出 Pyzotero 读取的文献、附件、笔记、annotations 数量和 Obsidian `add/update/skip/conflict/stale` 计划。审查无误后再添加 `--apply`。可用 `--collection <Zotero collection key>` 限定集合。

阶段 3 生成的文献笔记同时保留 v1.0 snake_case 属性，并增加 ZotLit 常用的 `citekey`、`item-type`、`publication-title`、`zotero-key`、`zoteroSelectURI`、`aliases`、`tags` 等 frontmatter。PDF annotations 位于 generated 区，人工笔记仍由 human 区保护。
