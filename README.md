# Zotero Lit · 本地优先科研知识系统

> 把「AI 帮我整理文献」变成「每一次整理都有来源、有规则、有测试、有可审查 Diff、有人工确认点」。

一个本地优先的 **Zotero → Obsidian 科研文献整理与知识编排系统**。读取 Zotero 文献元数据（CSV 导出或 Zotero 7 本地 API），做保真规范化、确定性增强与证据化校验，输出标准化记录、HTML 审查页、Zotero-ready 导出，并把文献投影为可持续增量同步的 Obsidian 知识库（文献笔记、主题 MOC、关键词子核、带分色关系图谱、重点论文深度分析）。

项目最初来自「Debug / Test / Diff 与人工判断」课程，现已升级为长期维护的产品项目；教学材料保留为工程实践资产，不再决定产品范围。

**当前状态：** PaperClean 聚焦 Zotero/Obsidian 文献整理，并通过仓库内 `paperclean-research-workbench` Plugin v0.4.0 供 Codex 日常对话调用。用户已将该 Skill 的 Zotero 写入模式指定为 **LOCAL_ONLY**：禁止 Web API、Connector、GUI 及其他自动回退。当前本机 Zotero 9.0.6，且 PaperClean 尚无真实 E2E 验收的 Zotero 10+ 本地写客户端，因此 Zotero 自动 apply 必须以 `LOCAL_WRITE_UNSUPPORTED` 零写入退出。旧 Web API CLI 仅作历史实现，不得由 `research-workbench` 调用。

Zotero 本地流程的唯一凭据文件是 `/Users/cyx/Downloads/GIT仓库/PaperClean/.env`（`0600`，Git 忽略）。本地 key 名为 `ZOTERO_LOCAL_API_KEY`；旧 `ZOTERO_API_KEY` 是 zotero.org 远端 key，LOCAL_ONLY 流程不读取、不使用。

---

## 1. 项目方向

```text
Zotero 本地 API / Zotero CSV / YAML / 单篇 PDF
  → 保真规范化与 evidence
  → Zotero-ready 输出（CSL JSON / LOCAL_ONLY apply；当前写入阻断）
  → HTML 审查页
  → Obsidian 文献笔记、主题 MOC、关键词子核与带分色关系图谱
  → 单篇重点论文 PDF + DeepSeek 深度分析
```

### 核心原则

- **缺失就是缺失**：AI 或程序不得编造 DOI、摘要、作者、PDF 等事实字段来消除 warning。
- **建议永不覆盖事实**：suggestion、external candidate、模型分析只进 evidence，永不覆盖 `fact`。
- **Zotero 只允许本地写入**：写前必须通过 Skill 的 `local_zotero_preflight.py --require-write-ready`；任一本地门禁不满足时零写入退出，禁止改走 Web API。
- **冲突整轮零写入**：Obsidian 同步遇到任意 conflict 阻止整轮 apply；stale 只报告不删除。
- **联网边界明确**：普通 build 默认不联网；用户明确要求“收录/保存论文”时，视为授权为该批论文解析和下载合法开放 PDF，但不得绕过付费墙，请求、最终 URL 与文件哈希进入 evidence。
- **AI 推断只补缺、不覆盖已有事实**：AI 内容显式标注 `ai-generated`；写回 Zotero 走现有双重确认（`--confirm-write` / `--confirm-tags`）；AI 年份不写 Zotero date。

---

## 2. 三层边界（最重要的设计约束）

| 概念层 | 实现层 | 含义 |
|---|---|---|
| `zotero_item` | **`fact`** | Zotero 事实字段：title、creators、doi、volume、issue、pages… |
| `local_management` | **`management`** | 本地管理字段：topics、collections、tags、pdf、paper_analysis |
| `evidence` | **`warnings` / `field_sources` / `decisions` / `ai_suggestions` / `external_candidates`** | 结构化证据：从哪来、为什么 |

三层边界必须严格保持。从 `date` 派生 `year` 这种可证明字段可写回 `fact` 但必须标注来源；从 DOI 派生 URL、从标题猜主题、解释缺失字段，只能进 suggestion / evidence。

---

## 3. 分阶段进展

| 阶段 | 日期 | 内容 | 状态 |
|---|---|---|---|
| 1 | 2026-07-23 | CLI pipeline：CSV/YAML loader、保真规范化、deterministic enhancement、LLM stub、HTML evidence dashboard、external resolver 骨架 | ✅ 已完成 |
| 2 | 2026-08-01/02 | Obsidian 增量同步：manifest、human 区保护、conflict/stale、原子替换；发布 v1.0.0 | ✅ 已完成 |
| 3 | 2026-08-02 | Pyzotero 本地 API 只读接入、ZotLit frontmatter、annotation 聚合、标题文件名安全迁移 | ✅ 已完成 |
| 4 | 2026-08-02/03 | 单篇 PDF + DeepSeek Flash 深度分析：全文/公式/图表证据、五维评分、成本审计 | ✅ 已完成 |
| 5 | 2026-08-07 | Flask 交互面板、配置数据化（关键词词表/增强策略/主题映射）、关键词子核图谱；旧 zotero-ops Skill 后由插件替代并删除 | ✅ 已完成 |
| 6 | 2026-08-14 | AI 字段增强：DeepSeek 批量推断（主题/标签/关键词/缺失摘要/年份/元数据候选/聚类描述/重要性）、置信度门禁、图谱节点重要性着色、Zotero 写回 ai-generated 标注 | ✅ 已完成 |
| 7 | 2026-08-15 | Research Cockpit MVP 验证后抽离为独立 ResearchOrchestrator；PaperClean 仅作为未来 adapter | ✅ 已解耦 |
| 8 | 2026-09-01 | 总编排收敛为 Codex 日常对话 + Plugin/Skill；ResearchOrchestrator 冻结为历史原型 | ✅ Plugin v1 |
| 9 | 2026-09-07 | 具体课题综述、Idea、推导、实验和研究图谱外置到 ResearchTopics | ✅ 已拆仓 |
| 10 | 2026-09-08 | Research Workbench fast ingest：单次预览、容错批次、精确卡片同步、紧凑回执、开放 PDF 默认获取 | ✅ Skill v0.3.0 |

**关键验收证据：**

- **真实 Zotero CSV**（184 条）：0 errors、368 warnings；62 条 deterministic suggested_field；离线写回 dry-run 184 条全 no_changes。
- **阶段 3**：Zotero 9.0.6 上 47 篇文献 / 58 附件 / 667 条 annotation 隔离 Vault 验收；二次 dry-run 49 skip、幂等。
- **阶段 4**：第一篇 35 页 111,762 字符 → 8.4/10、6 公式、6 裁剪图表；第二篇 TRPO 22,597 tokens ≈ 0.0321 元 → 8.6/10、6 公式、4 精准图表。
- **图谱**：184 → 168 篇笔记（16 去重）、6 主题、15 关键词子核、0 断链、0 节点回链首页。

---

## 4. 快速开始

```bash
# 一次性环境准备（Python 3.12 + Conda，环境名 zotero-lit）
conda env create -f environment.yml
conda activate zotero-lit
python -m pip install -e .
```

### 全量测试

```bash
conda run -n zotero-lit python -m pytest
# 编排器测试已从本仓库测试集中移除
```

### Research Orchestrator

Research Cockpit、LangGraph 和 Candidate Pool 的独立工程保留为历史原型。当前由 Codex 日常对话直接调度可自动发现的科研 Skill；`paperclean-research-workbench` Plugin 复用版本化 CLI/JSON adapter 提供 `preview/apply/rollback/verify`，不引入第二套状态数据库。

批量“收进 Zotero 和 Obsidian”走 fast ingest：完整 Diff/回执落盘，对话只显示计数；一次 preview 后进入一个逻辑 apply 阶段，写后按本批 Zotero keys 定向核验。Zotero apply 仅能在 Zotero 10+ Local API、server ID、本地 key 和已验收本地 writer 全部就绪后进行；当前只允许 preview/只读解析。PDF 只允许持久目录中的 `linked_file`，禁止 `auto`、stored/imported 附件和文件上传端点。

### 主工作流：Zotero key 读入 → 五类产物 + Obsidian Vault

先启动 Zotero 7（并在「设置 → 高级」启用「允许此计算机上的其他应用程序与 Zotero 通信」）：

```bash
# 从 Zotero 7 Local API 读取，跑与 CSV 相同的全流水线（含 AI 增强），产出 records.normalized.json + ai_enhancement.json
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real [--config-dir config]
# [--library-id 0] [--library-type user|group] [--collection <key>] [--limit N]
```

历史上的 `zotero_sync --update` 是 Web API 写回，在当前 `research-workbench` LOCAL_ONLY 流程中禁止使用。

### 归档 CSV 回归基线（已封存，仅回归）

```bash
conda run -n zotero-lit python -m zotero_lit.build archives/我的文库.csv --out dist_archived_regression
```

### AI 字段增强（默认 off；显式付费调用或复用缓存）

```bash
# 付费调用 DeepSeek 批量推断（需 .env 有 DEEPSEEK_API_KEY；建议先 --ai-enhance + max_records 小批量）
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real_ai --ai-enhance
# 复用 ai_enhancement.json 缓存重建（零 API）
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real_ai --ai-enhance-reuse
```

产物含 `ai_enhancement.json`（evidence）与 `summary.ai_enhancement` 计数；`records.normalized.json` 的 management 会出现 `topics(source=ai)` / `importance` / `ai_abstract` / `ai_keywords`。

产物位于 `dist_real/`：

```text
records.normalized.json   # 规范化记录（fact / management / evidence 三层）
zotero.csl.json           # Zotero-ready CSL JSON
evidence.json             # warnings / field_sources / decisions / ai_suggestions
index.html                # HTML evidence dashboard
summary.json              # 本次构建摘要与 warning 分布
obsidian/                 # Vault 投影：00 首页 / 10 文献 / 20 主题 / 30 关键词
obsidian/.obsidian/graph.json   # 关系图谱 colorGroups（分层 + importance，apply 时合并写入）
```

### Obsidian 同步（默认 dry-run，`--apply` 才写）

```bash
conda run -n zotero-lit python -m zotero_lit.obsidian_sync dist_real/records.normalized.json \
  --vault "/path/to/Research Vault"                 # 先审查 add/update/skip/conflict/stale
conda run -n zotero-lit python -m zotero_lit.obsidian_sync dist_real/records.normalized.json \
  --vault "/path/to/Research Vault" --apply         # 无 conflict 再执行
```

### Zotero 7 本地 API → Obsidian（默认 dry-run）

先在 Zotero「设置 → 高级」启用「允许此计算机上的其他应用程序与 Zotero 通信」，并保持 Zotero 运行：

```bash
conda run -n zotero-lit python -m zotero_lit.zotero_obsidian_sync --vault "/path/to/Research Vault" [--limit 10]
conda run -n zotero-lit python -m zotero_lit.zotero_obsidian_sync --vault "/path/to/Research Vault" --apply
```

### 单篇重点论文 PDF + DeepSeek 分析

默认仅 source-check；`--run-api` 才调用付费端点，`--apply` 才写 Vault：

```bash
conda run -n zotero-lit python -m zotero_lit.paper_analyze --vault <vault> --zotero-key <KEY> \
  [--storage-dir ~/Zotero/storage] [--run-api] [--apply]
```

### Zotero Web API 写回（`--update`，默认 dry-run、零网络）

```bash
conda run -n zotero-lit python -m zotero_lit.zotero_sync dist_real/records.normalized.json --update \
  --library-id "$ZOTERO_LIBRARY_ID" --out dist_real/zotero.update_plan.json
# 真实写回需双重确认；写前落盘 zotero.rollback.json，--rollback 恢复
```

### 交互面板

```bash
conda run -n zotero-lit python -m zotero_lit.panel \
  [--host 127.0.0.1] [--port 8787] [--config-dir config] \
  [--records dist_vault_demo/records.normalized.json] [--vault <vault>]
# build 默认源为 Zotero Local API（Zotero 需运行）；CSV 仅 legacy 用（--csv <path>）
# 浏览器打开 http://127.0.0.1:8787
```

---

## 5. 配置（都在 `config/`，均可选；缺失时用内置默认）

| 文件 | 语义 | Schema 要点 |
|---|---|---|
| `config/topic_map.yaml` | 主题 → collection 映射 | `topic:` 下 `  - "Collection"`（文件缺失 → 空） |
| `config/enhance.yaml` | 9 条增强规则安全旋钮 | `rules: {规则名: {enabled: bool}}`；参数仅 `min_group` / `fields`（逐条 patch 覆盖，缺省回落默认） |
| `config/keywords.yaml` | 关键词词表 | `lexicon: {主题: [{label, phrases}]}` + `min_cluster_size / max_per_topic / max_per_paper`（文件存在则整体替换） |
| `config/ai_enhance.yaml` | AI 字段增强 | `model` / `base_url` / `batch_size` / `max_records` / `thresholds{topics,tags,keywords,abstract,year,importance,metadata: 0–1}` / `cluster_descriptions{enabled,batch_size}` / `apply_topics_to_management` / `retry{max_attempts,backoff_seconds,max_backoff_seconds}`（失败批指数退避重试）（逐键 patch 覆盖，缺省回落默认） |

9 条增强规则：`derive_doi_from_url`、`suggest_url_from_doi`、`check_doi_url_consistency`、`normalize_issn_field`、`check_issn`、`check_date_year_consistency`、`record_string_preservation`、`extract_arxiv_from_url`、`check_duplicate_dois`。

> 面板只写 `config/`、build 输出目录与 Vault，绝不写真实 Zotero；改配置后必须重新 build 才生效。

---

## 6. 项目结构

```text
src/zotero_lit/
  build.py                    # CLI pipeline 入口
  model.py                    # fact / management / evidence 数据模型
  loader.py                   # YAML / CSV loader 与 Zotero column mapping
  normalizer.py               # 字段规范化与来源标注
  enhancer.py                 # deterministic enhancement（9 条规则，可配置）
  ai_enhance.py               # AI 字段增强轨道（DeepSeek 批量推断 + 置信度门禁 + 聚类描述 + 缓存）
  classifier.py               # topic → collection 规则分类
  llm_advisor.py              # 本地 LLM advisor stub（只写 ai_suggestions）
  resolver.py                 # external resolver（Crossref DOI，显式开启）
  render_html.py              # HTML evidence dashboard
  zotero_local.py             # Pyzotero 本地 API 只读 adapter
  zotero_obsidian_sync.py     # Local API → Obsidian 同步 CLI
  obsidian/exporter.py        # Obsidian 导出（笔记/MOC/关键词子核/去重/关系图谱配色）
  obsidian/sync.py            # manifest 增量同步（conflict/stale/human 保护）
  paper_analysis.py           # PDF 全文/图片证据提取
  paper_analyze.py            # DeepSeek 深度分析 + schema/评分门禁
  panel.py / panel_html.py    # Flask 交互面板
  zotero_sync.py              # Zotero Web API dry-run/write + 写回 + 回滚 CLI
  exporters/zotero_api.py     # normalized records → Zotero API payload
tests/                        # 按模块分层测试（最新 214 passed）
config/                       # topic_map / enhance / keywords 配置
examples/                     # good / bad 样例输入
plugins/paperclean-research-workbench/  # 当前 Codex Plugin / Skill / MCP 入口
```

---

## 7. 文档入口

| 文档 | 作用 |
|---|---|
| [docs/项目进度展示.html](docs/项目进度展示.html) | 面向展示的项目进度 HTML 总览 |
| [docs/INDEX.md](docs/INDEX.md) | 全部文档索引与阅读顺序 |
| [HANDOFF.md](HANDOFF.md) | 主会话交接文档（当前状态、验收命令、禁区） |
| [spec.md](spec.md) | 目标 spec、数据结构、概念层 ↔ 实现层映射、各阶段契约 |
| [problem.md](problem.md) | 项目问题定义 |
| [memory.md](memory.md) | 历史决策索引 |
| [CHANGELOG.md](CHANGELOG.md) | 版本历史与未发布变更 |
| [docs/mac-dev-environment.md](docs/mac-dev-environment.md) | Mac / Conda / 密钥配置说明 |
| [AGENTS.md](AGENTS.md) | 跨会话项目工作规约 |
| [CONTRIBUTING.md](CONTRIBUTING.md) | main / feat/* 分支、验证与发布规范 |

---

## 8. 路线图

- **近期**：真实 Zotero 库写回 + 回滚人工验收（含 AI 字段与 `ai-generated` 标注）；AI 增强真实小批量验收（DeepSeek key + `--ai-enhance`）；会议/专利/法律/媒体条目专用字段；HTML 审查页组合筛选与 record detail。
- **中期**：external resolver 扩展（arXiv fallback → Semantic Scholar → OpenAlex）；candidate promote / manual confirmation；Zotero PDF attachment 上传；多模型评分稳定性评估。
- **长期**：group library 与超大文库性能测试；stale 回收站；manifest 备份恢复与重建审计。
