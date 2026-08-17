---
name: zotero-ops
description: 操作和维护 zotero-lit（Zotero → Obsidian 科研文献整理系统）。涉及 build（CSV/YAML → 规范化记录 + Obsidian Vault）、sync（records → Vault）、单篇 PDF + DeepSeek 分析、交互面板（调关键词词表/增强策略/主题映射）、测试与配置。当用户提到 文献/论文整理、关键词词表、增强策略、主题映射、Obsidian 同步、面板、构建 Vault、paper-analyze 时使用。
---

# zotero-ops：zotero-lit 系统操作技能

本地优先的 Zotero → Obsidian 科研知识系统。读取 Zotero 文献元数据，做保真规范化、确定性增强与证据化校验，输出标准记录与 Obsidian Vault（文献笔记、主题 MOC、关键词子核、带分色关系图谱、重点论文深度分析）。

## 环境与命令

```bash
# 全量测试（最新已知 214 passed）
conda run -n zotero-lit python -m pytest

# Build：默认 Zotero key 读入（Local API）→ 五类产物 + obsidian/（需 Zotero 运行）
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real [--config-dir config] \
  [--library-id 0] [--library-type user|group] [--collection <key>] [--limit N]

# 归档 CSV 回归基线（已封存 archives/，仅回归）
conda run -n zotero-lit python -m zotero_lit.build archives/我的文库.csv --out dist_archived_regression

# AI 字段增强（默认 off；--ai-enhance 付费调用 DeepSeek，--ai-enhance-reuse 读缓存零 API）
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real_ai --ai-enhance
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real_ai --ai-enhance-reuse

# Obsidian 同步（records.normalized.json → Vault，默认 dry-run，--apply 才写）
conda run -n zotero-lit python -m zotero_lit.obsidian_sync dist_real/records.normalized.json --vault <vault> [--apply]

# Zotero 7 Local API → Obsidian（默认 dry-run）
conda run -n zotero-lit python -m zotero_lit.zotero_obsidian_sync --vault <vault> [--apply]

# 单篇重点论文 PDF + DeepSeek 分析（默认仅 source-check；--run-api 才付费，--apply 才写 Vault）
conda run -n zotero-lit python -m zotero_lit.paper_analyze --vault <vault> --zotero-key <KEY> [--storage-dir ~/Zotero/storage] [--run-api] [--apply]

# 交互面板
conda run -n zotero-lit python -m zotero_lit.panel \
  [--host 127.0.0.1] [--port 8787] [--config-dir config] \
  [--records dist_vault_demo/records.normalized.json] [--vault <vault>]
# build 默认源为 Zotero Local API（Zotero 需运行）；CSV 仅 legacy 用（--csv <path>）
# 浏览器打开 http://127.0.0.1:8787
```

## 配置文件（都在 `config/`，均可选；缺失时用内置默认）

| 文件 | 语义 | Schema |
|---|---|---|
| `config/topic_map.yaml` | 主题 → collection 映射，**文件缺失 → 空** | `topic:` 下 `  - "Collection"`（迷你 YAML，列表项缩进两格） |
| `config/enhance.yaml` | 增强策略安全旋钮，**逐条规则 patch 覆盖**默认，缺省规则回落默认 | `rules: {<规则名>: {enabled: bool}}`；参数仅 `check_duplicate_dois.min_group`(int)、`record_string_preservation.fields`(list[str]) |
| `config/keywords.yaml` | 关键词词表，**文件存在则整体替换**内置词表（文件为权威） | `lexicon: {<主题>: [{label, phrases}]}` + `min_cluster_size`/`max_per_topic`/`max_per_paper` |
| `config/ai_enhance.yaml` | AI 字段增强，**逐键 patch 覆盖**默认，缺省回落默认 | `model`/`base_url`/`batch_size`/`max_records`/`thresholds{topics,tags,keywords,abstract,year,importance,metadata: 0–1}`/`cluster_descriptions{enabled,batch_size}`/`apply_topics_to_management`/`retry{max_attempts,backoff_seconds,max_backoff_seconds}` |

9 条增强规则：`derive_doi_from_url`、`suggest_url_from_doi`、`check_doi_url_consistency`、`normalize_issn_field`、`check_issn`、`check_date_year_consistency`、`record_string_preservation`、`extract_arxiv_from_url`、`check_duplicate_dois`。

## 标准工作流（面板或命令行）

1. **改配置**：面板「配置区」三 tab（关键词词表 / 增强策略 / 主题映射）编辑并保存；或直接改 `config/*.yaml`。
2. **预览**（仅词表）：面板「预览区」点“预览聚类”，只读、不落盘，看每个子核覆盖篇数。
3. **Build**：面板「动作区」执行 build（默认 Zotero Local API 源），或 `python -m zotero_lit.build --local --out <dir> ...`。
4. **AI 增强**（可选）：build 加 `--ai-enhance`（付费）或 `--ai-enhance-reuse`（复用 `ai_enhancement.json` 缓存零 API），产物见 `ai_enhancement.json` 与 `management.topics(source=ai)` / `importance` / `ai_abstract`。
5. **Sync**：面板 sync dry-run → 确认无 conflict 再 apply；或 `obsidian_sync --vault <vault> [--apply]`。
6. **看 Vault**：在 Obsidian 中检查关系图谱颜色（home 黄 / topic 紫 / keyword 青 / paper importance 红≥5 橙≥4 绿≥3，canvas 路线已废弃）与分层结构（home→topic→keyword→paper、跨主题桥、主题内互链）及人工区保留；apply 会合并写 `.obsidian/graph.json` colorGroups 并删除废弃 `90 地图/*.canvas`。

## 禁区

- 绝不写真实 Zotero，除非双重确认（`--sync-zotero --confirm-write`；写回 `--update` 还需 API key，payload 含 tags 时 `--confirm-tags`，写前落盘 `zotero.rollback.json`）。
- 不要修改 `archives/我的文库.csv`（封存冻结基线，仅回归测试用；主工作流走 key 读入/写入，不再维护 CSV 数据）。
- 面板只写 `config/`、build 输出目录与 Vault，不碰真实 Zotero；改配置后必须重新 build 才生效。
- stale 文件只报告不删除；conflict 阻止整轮 apply（零写入）。
- 默认不联网；联网必须是显式 `--resolve-external`，请求/响应预览进 `evidence.json`，候选只进 `external_candidates`。
- 缺失就是缺失：不让 AI 或程序编造 DOI、摘要、作者、PDF 等事实字段来消除 warning。
- AI/LLM 输出只能进 `ai_suggestions` 或 evidence；重点论文分析需经全文、schema 与单篇门禁验证才可进 `management.paper_analysis`。
- AI 字段增强（`--ai-enhance` / `--ai-enhance-reuse`）：AI 推断只补缺、不覆盖已有事实；AI 内容显式标注 `ai-generated`；写回 Zotero 走现有双重确认（`--confirm-write` / `--confirm-tags`）；AI 年份不写 Zotero date。

## 三层边界

`fact`（Zotero 事实字段）／`management`（本地管理：topics、tags、pdf、importance、ai_abstract、paper_analysis）／evidence（`warnings`、`field_sources`、`decisions`、`ai_suggestions`、`external_candidates`）。suggestion 永不覆盖 fact。
