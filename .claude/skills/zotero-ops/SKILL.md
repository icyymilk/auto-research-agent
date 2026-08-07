---
name: zotero-ops
description: 操作和维护 zotero-lit（Zotero → Obsidian 科研文献整理系统）。涉及 build（CSV/YAML → 规范化记录 + Obsidian Vault）、sync（records → Vault）、单篇 PDF + DeepSeek 分析、交互面板（调关键词词表/增强策略/主题映射）、测试与配置。当用户提到 文献/论文整理、关键词词表、增强策略、主题映射、Obsidian 同步、面板、构建 Vault、paper-analyze 时使用。
---

# zotero-ops：zotero-lit 系统操作技能

本地优先的 Zotero → Obsidian 科研知识系统。读取 Zotero 文献元数据，做保真规范化、确定性增强与证据化校验，输出标准记录与 Obsidian Vault（文献笔记、主题 MOC、关键词子核、Canvas、重点论文深度分析）。

## 环境与命令

```bash
# 全量测试（最新已知 128 passed）
conda run -n zotero-lit python -m pytest

# Build：CSV/YAML → 五类产物 + obsidian/
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real [--config-dir config]

# Obsidian 同步（records.normalized.json → Vault，默认 dry-run，--apply 才写）
conda run -n zotero-lit python -m zotero_lit.obsidian_sync dist_real/records.normalized.json --vault <vault> [--apply]

# Zotero 7 Local API → Obsidian（默认 dry-run）
conda run -n zotero-lit python -m zotero_lit.zotero_obsidian_sync --vault <vault> [--apply]

# 单篇重点论文 PDF + DeepSeek 分析（默认仅 source-check；--run-api 才付费，--apply 才写 Vault）
conda run -n zotero-lit python -m zotero_lit.paper_analyze --vault <vault> --zotero-key <KEY> [--storage-dir ~/Zotero/storage] [--run-api] [--apply]

# 交互面板
conda run -n zotero-lit python -m zotero_lit.panel \
  [--host 127.0.0.1] [--port 8787] [--config-dir config] \
  [--records dist_vault_demo/records.normalized.json] [--csv 我的文库.csv] [--vault <vault>]
# 浏览器打开 http://127.0.0.1:8787
```

## 配置文件（都在 `config/`，均可选；缺失时用内置默认）

| 文件 | 语义 | Schema |
|---|---|---|
| `config/topic_map.yaml` | 主题 → collection 映射，**文件缺失 → 空** | `topic:` 下 `  - "Collection"`（迷你 YAML，列表项缩进两格） |
| `config/enhance.yaml` | 增强策略安全旋钮，**逐条规则 patch 覆盖**默认，缺省规则回落默认 | `rules: {<规则名>: {enabled: bool}}`；参数仅 `check_duplicate_dois.min_group`(int)、`record_string_preservation.fields`(list[str]) |
| `config/keywords.yaml` | 关键词词表，**文件存在则整体替换**内置词表（文件为权威） | `lexicon: {<主题>: [{label, phrases}]}` + `min_cluster_size`/`max_per_topic`/`max_per_paper` |

9 条增强规则：`derive_doi_from_url`、`suggest_url_from_doi`、`check_doi_url_consistency`、`normalize_issn_field`、`check_issn`、`check_date_year_consistency`、`record_string_preservation`、`extract_arxiv_from_url`、`check_duplicate_dois`。

## 标准工作流（面板或命令行）

1. **改配置**：面板「配置区」三 tab（关键词词表 / 增强策略 / 主题映射）编辑并保存；或直接改 `config/*.yaml`。
2. **预览**（仅词表）：面板「预览区」点“预览聚类”，只读、不落盘，看每个子核覆盖篇数。
3. **Build**：面板「动作区」执行 build，或 `python -m zotero_lit.build ...`。
4. **Sync**：面板 sync dry-run → 确认无 conflict 再 apply；或 `obsidian_sync --vault <vault> [--apply]`。
5. **看 Vault**：在 Obsidian 中检查关系图谱（home→topic→keyword→paper 分层、跨主题桥、主题内互链）与人工区保留。

## 禁区

- 绝不写真实 Zotero，除非双重确认（`--sync-zotero --confirm-write`；写回 `--update` 还需 API key，payload 含 tags 时 `--confirm-tags`，写前落盘 `zotero.rollback.json`）。
- 不要修改 `我的文库.csv`（baseline / gold-ish sample，证明 pipeline 不读坏正确数据）。
- 面板只写 `config/`、build 输出目录与 Vault，不碰真实 Zotero；改配置后必须重新 build 才生效。
- stale 文件只报告不删除；conflict 阻止整轮 apply（零写入）。
- 默认不联网；联网必须是显式 `--resolve-external`，请求/响应预览进 `evidence.json`，候选只进 `external_candidates`。
- 缺失就是缺失：不让 AI 或程序编造 DOI、摘要、作者、PDF 等事实字段来消除 warning。
- AI/LLM 输出只能进 `ai_suggestions` 或 evidence；重点论文分析需经全文、schema 与单篇门禁验证才可进 `management.paper_analysis`。

## 三层边界

`fact`（Zotero 事实字段）／`management`（本地管理：topics、tags、pdf、paper_analysis）／evidence（`warnings`、`field_sources`、`decisions`、`ai_suggestions`、`external_candidates`）。suggestion 永不覆盖 fact。
