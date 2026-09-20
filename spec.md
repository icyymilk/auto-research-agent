# Zotero → Obsidian 科研知识系统：目标 Spec

日期:2026-08-02

> 2026-09-20 现行用户约束：`research-workbench` 的 Zotero mutation 为 `LOCAL_ONLY`，仅允许 Zotero 10+ loopback Local API；Web API、Connector、GUI 和任何自动回退均禁止。当前 Zotero 9.0.6 且本地 writer 未经真实 E2E，因此只读/preview 可用，apply 必须零写入阻断。下文 Web API 写入内容只描述历史能力，不覆盖这一现行约束。

## 1. 项目目标

构建一个本地优先的 Zotero 与 Obsidian 科研知识系统。系统接收文献基础元数据和 PDF 原文，输出三类结果：

1. 一个结构清晰、可导入或可同步到 Zotero 的文献仓库。
2. 一个 HTML 展示页,用于浏览主题、文献、缺失字段和整理证据。
3. 一个 Obsidian Vault 投影，包含文献笔记、主题 MOC、双链和 JSON Canvas 思维导图。

Debug、Test、Diff 与人工判断继续作为产品质量原则，但不再限制产品范围。

### 1.1 长期系统定位（D038）

本 Spec 当前详细定义的是 PaperClean 文献编排模块，不代表未来所有科研能力都必须实现在本仓库内。长期系统由论文发现与筛选、PaperClean 文献整理、全文分析、综述、Idea、实验和写作等独立模块组成，由 AI Agent 通过稳定的 CLI、结构化 JSON、Python/HTTP API 或 MCP 接口组织和调用。

- PaperClean 继续负责可信文献事实、Zotero/Obsidian 编排、evidence、安全写入和人工数据保护。
- 新增科研能力时复用优先于自研：先评估成熟开源项目、官方 API、现有 Skill、CLI/API adapter 或 fork；仅在数据契约、安全边界或真实验收无法满足时实现最小自研补丁。
- 外部模块的输出先进入候选、建议或 evidence 层，不得绕过 PaperClean 直接覆盖事实或真实科研资产。
- 当前目标是个人、本地科研使用，不为商业化、SaaS 或多租户优化；许可证类型不作为本地集成的前置淘汰条件，但来源、版本、许可证和明确义务必须记录。未来若公开分发或商业化，重新进行依赖与许可证审查。
- 用户与 Codex 的日常对话是唯一高层编排入口；科研方法以 Skill 提供，Plugin 负责打包 Skill、PaperClean CLI/MCP adapter 与可选 UI。系统不再依赖独立 ResearchOrchestrator 或 LangGraph 总状态机。
- PaperClean 不承载对话规划，只提供版本化 CLI/JSON（必要时增加薄 MCP）和确定性副作用执行；Zotero、Obsidian 与不可变 CurationVersion 是跨会话事实和整理状态。
- 论文全文深读正文及原图以 ResearchTopics `topics/<topic>/literature/zotero-deep-readings/<date>/` 为版本化来源；PaperClean 通过 artifact-hash 绑定的 preview/apply/verify 将其投影到 Obsidian generated 区并保留 human 区。薄 MCP 可以暴露该稳定操作，但不得复制科研正文为新的事实数据库。
- Agent 可以自动选择和串联模块，并在 D052 边界内自主处理疑似重复和低风险整理；不得覆盖非空 Zotero 事实、Obsidian human 区、永久删除资料，或把未经验证的 Idea/实验结论写成事实。
- 具体课题的综述、Idea、数学推导、实验代码/结果、独立评审和经审查研究图谱必须位于外部 `ResearchTopics` 仓库或其它明确的课题模块，不再进入 PaperClean 产品仓库。
- PaperClean 可通过显式 CLI 路径读取外部课题图谱，但不得 import 课题实验代码、共享实验依赖，或将课题状态复制到 PaperClean 数据模型。
- 每次副作用仍绑定 operation、target 和 artifact/Diff hash，并执行 preview、策略校验、apply、verify。任何输入或 Diff 变化都会使旧计划失效；对话恢复不能取代写前重读、幂等、冲突零写入和可恢复回退。

## 2. 最小输入

单篇文献的最小输入:

```yaml
title: "paper title"
doi: "10.1145/3544548.3581171"
authors:
  - "Author A"
  - "Author B"
topics:
  - "agent debugging"
  - "software testing"
pdf_path: "./papers/example.pdf"
notes: "optional user note"
```

允许 DOI、PDF、主题其中部分缺失,但缺失字段必须被显式标记,不能由 AI 悄悄补成“看起来合理”的内容。

## 3. 输出

### 3.1 标准化文献记录

本项目文档中使用三层概念模型描述目标结构:

```yaml
id: "stable-local-id"
zotero_item:
  item_type: "journalArticle"
  title: "normalized title"
  creators:
    - creator_type: "author"
      family: "Surname"
      given: "Given"
  publication_title: "Machine Learning"
  publisher: null
  place: null
  date: "11/2002"
  year: 2002
  volume: "49"
  issue: "2-3"
  pages: "193-208"
  journal_abbreviation: "Machine Learning"
  doi: "verified-or-missing"
  url: "https://link.springer.com/10.1023/A:1017932429737"
  access_date: "2026-03-03T18:34:20"
  language: "en"
  library_catalog: "DOI.org (Crossref)"
  issn: "0885-6125, 1573-0565"
  abstract_note: null
  archive: null
  archive_location: null
  short_title: null
  extra: null
local_management:
  topics:
    - name: "agent debugging"
      source: "user"
  collections:
    - "AI Coding/Debugging"
  tags:
    - name: "debug"
      source: "manual"
  pdf:
    path: "./papers/example.pdf"
    status: "present"
  attachments:
    - kind: "pdf"
      path: "./papers/example.pdf"
      status: "present"
evidence:
  metadata_source: "user|doi|pdf|manual"
  classification_source: "rule|ai_suggestion|manual"
  warnings:
    - "missing abstract"
```

当前代码实现为了保持轻量, 输出 JSON 使用以下实现层 key。两套命名不是冲突关系, 而是概念层与实现层的对应关系:

| 概念层 | 当前实现层 | 说明 |
|---|---|---|
| `zotero_item` | `fact` | Zotero 事实字段, 如标题、作者、DOI、期刊、卷期页码 |
| `local_management` | `management` | 本地管理字段, 如 topics、collections、tags、PDF/attachments |
| `evidence.warnings` | `warnings` | 结构化 warning 列表 |
| `evidence.metadata_source` | `field_sources` | 每个事实字段的来源, 如 `csv:DOI:verified_format`、`derived_from_url`、`missing` |
| `evidence.classification_source` | `decisions` | 规则分类、deterministic enhancement、suggested field 等决策 |
| `ai_suggestions` | `ai_suggestions` | 本地 LLM advisor stub 或未来真实 LLM 的建议输出, 不覆盖事实字段 |

当前 `records.normalized.json` 的单条记录实现层结构如下:

```json
{
  "id": "paper-...",
  "fact": {
    "item_type": "journalArticle",
    "zotero_key": "...",
    "title": "...",
    "creators": [],
    "publication_title": "...",
    "doi": "...",
    "url": "...",
    "date": "...",
    "year": 2026,
    "volume": "49",
    "issue": "2-3",
    "pages": "193-208",
    "issn": "0885-6125, 1573-0565"
  },
  "management": {
    "topics": [],
    "collections": [],
    "tags": [],
    "pdf": {},
    "attachments": []
  },
  "warnings": [],
  "field_sources": {},
  "decisions": [],
  "ai_suggestions": []
}
```

后续如需统一命名, 应先更新测试和 `spec.md`, 再改代码;不要在未同步文档的情况下单独改输出结构。

### 3.2 Zotero 真实字段映射

根据当前 Zotero 条目侧栏截图,期刊文章条目至少要对齐以下字段。我们的系统内部可以用英文 key,但导入 / 同步时必须能映射回 Zotero 字段。

| Zotero 中文字段 | 内部字段 | 说明 |
|---|---|---|
| 条目类型 | `item_type` | 期刊文章对应 `journalArticle` |
| 标题 | `title` | 不允许 AI 擅自改写标题 |
| 作者 / 编辑 / 译者等 creator | `creators[]` | 保留顺序,区分 `creator_type` / `given` / `family` |
| 出版物 | `publication_title` | 期刊名,如 `Machine Learning` |
| 出版社 | `publisher` | 可空,空值必须显式保留 |
| 地点 | `place` | 可空 |
| 日期 | `date` | Zotero 原始日期字符串,如 `11/2002` |
| 卷次 | `volume` | 字符串保存,避免格式误判 |
| 期号 | `issue` | 字符串保存,如 `2-3` |
| 页码 | `pages` | 字符串保存,如 `193-208` |
| 系列 / 系列标题 / 系列描述 | `series*` | MVP 可保留为空 |
| 刊名简称 | `journal_abbreviation` | 可由 Zotero / Crossref 提供 |
| DOI | `doi` | 必须校验格式,不得编造 |
| 引用关键词 | `citation_key` | 可选,若使用 Better BibTeX 则生成 |
| 网址 | `url` | DOI 落地页或出版商页面 |
| 访问时间 | `access_date` | 保存获取元数据时间 |
| PMID / PMCID | `pmid` / `pmcid` | 可空 |
| ISSN | `issn` | 可多个 |
| 档案编号 / 档案位置 | `archive` / `archive_location` | 可空 |
| 短标题 | `short_title` | 可空 |
| 语言 | `language` | 如 `en` |
| 文库编目 | `library_catalog` | 如 `DOI.org (Crossref)` |
| 索书号 | `call_number` | 可空 |
| License | `license` | 可空 |
| 其他 | `extra` | 保存 Zotero 额外字段 |
| 摘要 | `abstract_note` | 空摘要要在 HTML 缺失视图中暴露 |
| 附件 | `attachments[]` | PDF 作为附件,记录路径和状态 |
| 添加日期 / 修改日期 | `date_added` / `date_modified` | Zotero 或本地仓库管理字段 |

这组字段带来一个重要设计原则:

> **Zotero 字段是事实层,主题、标签、课程分类是管理层,测试结果和 warning 是证据层。三层不要混在一起。**

### 3.3 Zotero 仓库输出

优先支持两种路径:

- **MVP 路径**:生成 Zotero 可导入的 CSL JSON / BibTeX / RDF 中至少一种格式,并保留附件路径。
- **增强路径**:通过 Zotero Web API 创建 item、collection 和 attachment。

PDF 附件写入必须使用版本化 bundle：以父条目身份、不可变的 arXiv `vN`（若适用）、
来源 URL 和内容哈希作为幂等依据，先检查已有子附件，再创建/上传，写后重读父子
关系和文件哈希。批量收录默认尝试合法开放版本：已有附件 → arXiv → 用户提供链接 →
出版社/Crossref/OpenAlex/Semantic Scholar 开放链接；不得绕过访问控制。Zotero 文件同步配额不足时，允许经具体 Diff 批准后回落为
Zotero Desktop 本机管理副本，但 receipt 必须显式区分“本机可用”和“云文件已同步”，
不得把前者误报为后者。

CSL JSON 的 `type` 使用 CSL 受控词表（`ZOTERO_TO_CSL_TYPE`：bookSection→chapter、
conferencePaper→paper-conference 等），Zotero `item_type` 不原样透传；未映射回落
generic `article`（D048）。

Zotero Web API 的接入要封装在单独模块中,便于测试时 mock。真实同步必须有人工确认开关,不能默认覆盖已有条目。

### 3.4 HTML 展示页

HTML 页面至少包含:

- 主题 / collection 导航。
- 文献列表:标题、作者、年份、期刊、卷期页码、DOI、PDF 状态。
- 缺失字段视图:缺 DOI、缺 PDF、缺主题、缺年份、缺摘要、缺期刊。
- 整理证据视图:每篇文献的元数据来源、分类来源、warning。
- Zotero 字段视图:显示哪些字段来自 Zotero / DOI.org / Crossref,哪些字段为空。
- 本次构建摘要:输入数量、成功数量、失败数量、warning 数量。
- warning code 筛选、creator 类型展示、CSV column mapping、row format warnings。

展示页应优先服务审查和教学,不要做成纯宣传页。

## 4. 数据流

```text
raw input
  → validate input
  → normalize metadata
  → local deterministic enhancement
  → verify DOI / enrich metadata
  → local LLM advisor stub
  → classify topics and collections
  → attach PDF evidence
  → export Zotero format
  → project Obsidian notes and knowledge graph
  → render topic MOCs and JSON Canvas
  → render HTML
  → run tests and generate evidence summary
```

每一步都要保留中间结果,方便 debug 和课堂演示。

## 5. 系统模块

| 模块 | 职责 |
|---|---|
| input loader | 读取 YAML / JSON / CSV 输入 |
| validator | 校验必填字段、DOI 格式、PDF 是否存在 |
| normalizer | 规范标题、creator、日期、卷期页码、主题 |
| metadata resolver | 后续使用 DOI 或用户输入补全可验证字段;MVP 不联网 |
| enhancement layer | 本地 deterministic 增强, 只派生可证明字段或生成 suggestion |
| external resolver | 显式开关下查询 Crossref/arXiv/OpenAlex 等外部源,只生成候选证据和 request/response 日志 |
| llm advisor stub | 本地 deterministic summary / topic / missing-field suggestion, 不接真实 LLM |
| classifier | 将主题映射到 Zotero collection |
| zotero exporter | 生成 Zotero 可导入格式 |
| zotero sync | 从 `records.normalized.json` 生成 Zotero Web API 写入计划;显式确认后才真实写入 |
| obsidian exporter | 从可信事实和已确认主题生成 Markdown、MOC 与 JSON Canvas |
| html renderer | 生成展示页 |
| evidence logger | 记录每个决策的来源和 warning |
| test harness | 提供单测、集成测试、示例失败用例 |

## 6. Debug / Test / Diff 的内建要求

### 6.1 Debug

- 每条输入都生成 trace-like evidence:读到什么、验证了什么、修改了什么、为什么 warning。
- 每个失败都输出可复现错误:输入文件、文献 id、失败模块、错误原因。
- 外部依赖如 Zotero API、DOI 查询、PDF 解析必须可 mock。

### 6.2 Test

必须有以下测试层:

- 单元测试:DOI 校验、creator 类型保留、日期解析、卷期页码保留、主题映射、缺失字段 warning。
- 集成测试:一组样例输入生成标准化记录和 HTML。
- 回归测试:针对已发现 bug 的最小复现样例。
- 负例测试:伪 DOI、缺 PDF、重复文献、同名作者、错误主题、空摘要、期号被误当数字。
- CSV 扰动测试:无标题、非法 DOI、重复 DOI、错位 CSV、缺核心列。
- 增强层测试:DOI URL 派生 DOI、DOI URL 与 DOI 不一致 warning、ISSN 格式、date/year 一致性、重复 DOI、`issue=2-3` 保持字符串。
- LLM stub 测试:summary/topic/missing-field suggestion 只能进入 `ai_suggestions` 或 evidence, 不得覆盖 `zotero_item` / `fact` 字段。

### 6.3 Diff

系统要刻意产出适合课堂审查的 Diff:

- 小步提交:输入解析、规范化、分类、导出、HTML 分开实现。
- HTML 输出和数据输出分离,避免页面样式变化淹没数据变化。
- 所有自动分类变更要在 evidence 中记录旧值、新值和来源。
- 修改测试文件属于高风险 Diff,课堂中重点审查。

## 7. 人工确认点

以下动作必须设计为人工确认:

- 向真实 Zotero library 写入。
- 覆盖已有 Zotero 条目。
- 合并可能重复的作者或论文。
- 接受 AI 建议的主题分类。
- 删除 collection、标签或附件。

当前 Zotero sync 边界:

- 默认 dry-run,只生成 `zotero.write_plan.json`。
- 真实写入必须同时满足 `--sync-zotero` 和 `--confirm-write`。
- 真实写入需要 `ZOTERO_LIBRARY_ID` / `ZOTERO_API_KEY` 或等价 CLI 参数。
- API key 不能进入写入日志或 plan 明文。
- PR / CLI 输出必须保留 request/response 日志,但敏感 header 脱敏。
- 普通 `zotero_sync` 仍以 item 字段写回为主；collection/PDF 使用已验收的版本化 bundle 或等价受管执行器，不在 item payload 中伪造本地附件路径。

## 7.1 增强与 LLM 建议边界

本地增强和 LLM 建议必须遵守:

- CSV / Zotero 中已有的事实字段优先, 不得被增强层覆盖。
- 从 `date` 派生 `year` 这种可证明字段可以写入事实层, 但必须标注来源。
- 从 DOI 派生 DOI URL、从标题推测主题、对缺失摘要做解释, 只能进入 suggestion / evidence。
- 真实 LLM 暂不接入;本阶段只允许 deterministic stub, 用于测试数据流和教学演示。
- 缺失 DOI、摘要、作者、PDF 时, 不允许编造内容来消除 warning。
- AI 字段增强（D036）原则：AI 推断只补缺、不覆盖已有事实；AI 内容显式标注
  `ai-generated`；写回 Zotero 走现有双重确认；AI 年份不写 Zotero date。

## 7.2 外部元数据解析边界

联网查询必须显式开启,默认 build 不联网。外部解析遵守:

- 查询结果只进入 `external_candidates` / evidence, 不直接覆盖 `fact`。
- 每次请求必须记录 provider、method、url、headers、timeout。
- 每次响应必须记录 status code、headers、body preview。
- Authorization、Cookie、API key 等敏感 header 必须脱敏。
- 查询错误必须进入 warning 或 resolver summary, 不能让错误静默消失。
- Crossref / arXiv / Semantic Scholar / OpenAlex 可以作为候选源;Google Scholar 不作为自动化 pipeline 的默认数据源。
- promote candidate 到事实字段必须是后续人工确认步骤,不能在 resolver 阶段自动发生。

当前已实现状态:

- deterministic enhancement layer 已实现于 `src/zotero_lit/enhancer.py`。
- 本地 LLM advisor stub 已实现于 `src/zotero_lit/llm_advisor.py`。
- Zotero CSV creator 列已支持 `Author` / `Editor` / `Series Editor` / `Translator` / `Contributor` / `Book Author`。
- CSV bad cases 已覆盖无标题、非法 DOI、重复 DOI、错位 CSV、缺核心列。
- HTML evidence dashboard 已支持 warning code 筛选、creator 类型、CSV column mapping、row format warnings。
- External resolver 已有 Crossref DOI 查询骨架,通过 `--resolve-external` 显式开启;默认不联网,request/response 日志进入 `evidence.json`。
- 已用小规模联网测试验证 Crossref 成功路径和 Crossref 404 失败路径;失败响应也记录 status/header/body preview。
- Zotero sync 已支持 dry-run 写入计划和显式确认后的 Web API create item 请求。
- summary 已输出 `decision_counts` 和 `ai_suggestion_counts`。
- 当前测试覆盖增强层、LLM stub、creator 映射、CSV bad cases、HTML evidence dashboard、external resolver、Zotero sync、Pyzotero 本地 adapter、ZotLit frontmatter、两级文献笔记、Obsidian exporter 和增量同步，最新已知结果为 `56 passed`。

## 8. Obsidian 阶段 1 输出契约

每次 build 在输出目录下生成 `obsidian/`：

```text
obsidian/
  00 首页/文献知识库.md
  10 文献/<zotero-key-or-record-id>.md
  20 主题/<topic>.md
  90 地图/文献知识总览.canvas
  90 地图/<topic>.canvas
```

约束：

- 文件名优先使用 Zotero item key，否则使用稳定 `record.id`。
- frontmatter 只写入事实字段和已确认管理字段。
- AI topic suggestion 不得自动创建主题页或 Canvas。
- 自动内容位于 `zotero-lit:generated` 标记之间。
- 人工内容位于 `zotero-lit:human` 标记之间；同步时原样保留。
- `.canvas` 遵循 JSON Canvas 的 `nodes` / `edges` 开放格式。
- 同一输入重复导出必须得到字节一致的产物。

### 8.1 阶段 2 增量同步契约

真实 Vault 同步入口：

```bash
python -m zotero_lit.obsidian_sync records.normalized.json --vault <vault>
python -m zotero_lit.obsidian_sync records.normalized.json --vault <vault> --apply
```

规则：

- 默认 dry-run，不创建目录、不写文件。
- manifest 位于 `.zotero-lit/manifest.json`，当前版本为 1。
- manifest 以 Vault 相对路径为主键，记录程序管理内容的 SHA-256。
- 人工区不参与 managed hash，可以自由编辑。
- frontmatter、标题和 generated 区属于程序管理内容；若与 manifest 不符，产生 conflict。
- 未跟踪文件只有在内容完全相同，或带合法旧版 ownership marker 时才可接管。
- 未跟踪且内容不同的 Canvas、普通文件、目录和符号链接产生 conflict。
- 任意 conflict 会阻止整轮 apply，避免部分同步。
- 数据源中消失的已管理文件标记为 stale，阶段 2 不自动删除。
- add/update 使用同目录临时文件和原子替换；manifest 最后写入。
- CLI 遇到 conflict 返回非零退出码。
- 关键词子核路径做碰撞防护（D048）：两个 label 经 `_safe_filename` 清洗映射到同一
  `30 关键词/<topic>/<label>.md` 时抛 keyword path collision，不静默互相覆盖；
  `_safe_filename` 与 paper 文件名一致按 UTF-8 字节截断（≤200 字节，防 ENAMETOOLONG）。
- `.obsidian/graph.json` 为 symlink 时跳过写入（D048），不穿透也不覆盖用户的链接文件。

#### 8.1.1 经人工审查的语义图谱覆盖层（D049）

- 图谱输入必须是显式 YAML，只允许 `problem` / `method` / `experiment` / `idea`
  四类实体；关系必须有类型、事实文本、来源 episode 和可选证据 URL。
- 源文档路径必须位于 `source_root` 内，不得穿越目录、跟随 symlink
  或读取非普通文件；重复 ID、未知端点或未知来源直接失败。
- 默认输出 `40 知识图谱/00 来源|10 问题|20 方法|30 实验|40 Idea`，
  实体笔记保留 typed relation、provenance、`observed_at` 和独立 human 区。
- 源 document 可显式配置安全的相对 Markdown `vault_path`，将人需要
  直接阅读的综述输出到 `10_专题/<专题>/10 文献综述/`；绝对路径、
  `..`、`.` 片段、Windows 路径和非 `.md` 后缀必须拒绝。
- 受管 document 改变 `vault_path` 时使用 frontmatter `episode_id` 识别同一文档，
  preview 应输出 `move` 而非 `add + stale`；apply 保留 human 区、校验 managed hash
  并在成功写入新路径后移除旧文件。
- `--knowledge-graph-only` 必须与 `--knowledge-graph-config` 同用；此模式不读
  Zotero，不重建文献/主题/关键词笔记，不将图谱目录之外的 manifest 条目
  标为 stale，且 apply 时保留既有 manifest 条目。
- 任何 conflict 仍整轮零写入；真实 Vault 必须先 dry-run，对具体 Diff
  获得确认后才能 apply 并复验幂等性。

#### 8.1.2 人可读专题目录（D054）

- 活跃科研专题的日常入口统一为 `10_专题/<专题>/00 专题首页.md`。
- 专题内部固定分为 `10 文献综述`、`20 论文精读`、`30 研究想法`和
  `40 实验设计`；首页给出推荐阅读顺序。
- `40 知识图谱` 保持为机器维护的关系层，实体节点不复制到专题目录；
  专题索引通过 Wikilink 连接所需问题、方法、Idea 和实验节点。
- 当前仅整理新建的多目标优化专题；Vault 中旧的嵌套 `论文阅读/`目录未经
  单独迁移设计不批量搬动。

### 8.2 阶段 3 Zotero 7 本地 API 与 ZotLit 兼容契约

本地同步入口：

```bash
python -m zotero_lit.zotero_obsidian_sync --vault <vault>
python -m zotero_lit.zotero_obsidian_sync --vault <vault> --apply
```

数据流：

```text
Zotero 7 Local API
  → Pyzotero read-only adapter
  → RawRecord(source_format=zotero)
  → normalizer / classifier / enhancer
  → Obsidian sync plan
```

规则：

- 默认使用本地 user library `0`，可显式指定 library type/id、collection key 和 limit。
- `limit`>100 时按 start/limit 自动翻页（Local API 单页上限 100），不再 `min(limit,100)` 静默截断（D048）。
- Local API 兼容基线原为 Zotero 7，并已在 Zotero 9.0.6 上完成 47 篇文献、667 条 annotation 的真实验收。
- 只读取 top-level bibliographic items、collections、child notes、attachments 和 attachment annotations。
- annotation 不依赖 `children(PDF)`；先收集本轮 attachment key，再单次分页查询 `items(itemType="annotation")`，只按 `parentItem` 关联本轮附件，避免漏抓与跨文献污染。
- 不直接读取 Zotero SQLite，不在阶段 3 写入 Zotero。
- Zotero creators 保留 `creatorType`；事实字段的 `field_sources` 使用 `zotero:<field>`。
- manual tags 作为已确认 topic，automatic tags 只进入 tags，不创建 MOC 或 Canvas。
- Zotero 原集合名保存在 `management.zotero_collections`；规则生成集合继续保存在 `management.collections`，两者不混写。
- annotation 保存 Zotero key、attachment key、类型、原文、评论、颜色、页码、位置、排序、tags 和 PDF 深链。
- 原始 annotation 只保留在数据层和 Zotero；Obsidian 正文不得逐条复制 highlight、ink 或 text 原文。
- 默认阅读卡片只输出 annotation 类型/数量/页码聚合和 Zotero PDF 入口；highlight/ink/text 原文与人工 comment 均不进入 Obsidian。
- 文献笔记保留 v1.0 frontmatter，同时提供 `citekey`、`item-type`、`publication-title`、`zotero-key`、`zoteroSelectURI`、`aliases` 和 `tags` 等 ZotLit 常用属性。
- frontmatter 中 Zotero 身份与跳转属性只保留一套：
  `zotero-key` 与 `zoteroSelectURI`；不得同时输出同义的
  `zotero_key` 或 `zotero_uri`。同步器读取旧笔记时仍兼容两种 Key 名。
- 文献笔记文件名默认使用清理后的论文标题；仅在标题冲突时追加 Zotero Key 或 record id。标题变化通过 manifest 身份匹配执行受控重命名：优先使用 Zotero Key，无 Key 时回退到 record id，不得遗留重复笔记或丢失 human 区。已存在的目标路径必须身份一致；标题互换等占用场景产生 conflict 并整轮零写入。
- annotation 聚合、Zotero child notes 和可信 `paper_analysis` 属于 generated 区；人工区仍由 manifest/human ownership 协议保护。
- Local API 不可用时 CLI 返回结构化错误和非零退出码；自动化测试使用 fake client，不依赖真实文库。

### 8.3 两级科研文献笔记契约

Level 1 研究阅读卡片对所有文献生成：

- `note_type: paper-reading-card`；
- `analysis_status: reading-card`；
- 核心信息、摘要、Zotero 阅读笔记；
- annotation 总数、类型和页码概览；
- 未分析时明确显示“待深度分析”。

Level 2 只对显式提供 `management.paper_analysis` 的重点论文生成，可包含：

- `research_problem`、`background_motivation`、`method`；
- `experiments`、`contributions`、`limitations`；
- `related_work`、`future_work`、`assessment`、`quality_score`。

renderer 只渲染实际存在的可信字段，不生成空章节内容，不把摘要或 annotation 自动冒充全文分析。human 区面向“我的理解、研究启发、与我的课题关系、待验证问题”；既有 Vault 的旧 human 区必须原样保留。

Obsidian 格式规则：

- frontmatter tags 中 whitespace 必须转为 `-`，并去重；例如 `Monte Carlo` → `Monte-Carlo`。
- Zotero HTML notes 必须转换为 Markdown，不直接输出 `<p>` 等展示标签。
- `\\(...\\)` 转换为 `$...$`；`\\[...\\]` 转换为独立行的 `$$...$$`。
- 完整 `paper_analysis` 主章节与 `paper-analyze` 对齐。
- 分项评分固定为创新性、技术质量、实验充分性、写作质量、实用性，均为 0–10 分并附理由。
- 未完成全文分析时不生成 `--/10` 等伪评分，只说明未来采用的评分维度。
- 论文文件名需清理文件系统及 Obsidian 链接非法字符，stem 最长 120 字符且不超过 200 个 UTF-8 字节；大小写不敏感冲突必须使用稳定后缀消歧。

### 8.4 重点论文 PDF 与 DeepSeek 分析契约

- 只允许通过 Zotero Key 显式选择单篇论文，不默认批量分析文库。
- PDF 路径优先读取 attachment 路径；stored-file 可从
  `ZOTERO_STORAGE_DIR/<attachment-key>/<filename>` 回退解析。
- PDF 全文和图片在本地提取。DeepSeek OpenAI-compatible
  `/chat/completions` 只接收全文文本，不声称直接读取图片像素。
- 默认 CLI 仅做 source-check；`--run-api` 才调用付费 API，
  `--apply` 才将通过 schema 验证的结果写入 Vault。
- API 使用 JSON Output，结果必须通过 Pydantic schema 和五维 0–10
  评分范围验证；失败、空结果或超长输入均不得写 Vault。
- API 响应中的输入、输出、总 token 以及缓存命中/未命中 token（端点提供时）
  必须原样进入 `source_evidence.usage` 和私有分析缓存，供成本审计使用。
- `paper_analysis` 只进入管理/分析层，不覆盖 Zotero 事实字段。
- 通过验证的分析保存在 Vault 的 `.zotero-lit/analysis/<zotero-key>.json`
  私有缓存中；普通 Zotero 增量同步必须先恢复缓存，不能把 Level 2 笔记
  降级回阅读卡片。
- 关键图表依据正文图注与页码选择，由本地 PDF 渲染后写入
  `90 资源/<zotero-key>/` 并以 Obsidian embed 展示。
- PDF 内容视为不可信数据；模型必须忽略论文内试图改变系统行为的指令。
- 默认兼容模型为 `deepseek-v4-flash`，不得默认使用 Pro；用户可通过
  `OPENAI_MODEL` 显式覆盖。
- 深度分析包含 `key_equations[]`，每项记录页码、标题、LaTeX 本体和解释；
  renderer 必须输出独立 `$$...$$`，不得放入代码块。
- 关键图表优先按 Figure 编号与图注位置裁剪，不使用整页截图；同页多个
  Figure 必须生成不同资源，Table 与双栏 caption 也必须定位到对应栏位；
  模型图表标题应保留原始 `Figure N` / `Table N` 标签，embed 统一使用
  `|800` 宽度。
- 单篇分析同步以现有 manifest 中的文献身份为范围，并加入所选论文；
  不得因为读取完整 Zotero 文库而意外扩容已有 Vault。

### 8.5 AI 批量增强契约（D036）

AI 字段增强是继 `deterministic` / `external` 之后的第三条来源轨道 `ai`
（`ai_source`），由 `src/zotero_lit/ai_enhance.py` 实现。默认关闭，需显式
`--ai-enhance`（付费调用）或 `--ai-enhance-reuse`（读缓存，零 API）才生效；
build 无该开关时行为与之前完全一致。

- **模型输出契约**：Pydantic schema（`extra="forbid"`，`confidence ∈ [0,1]`）。
  批调用 `response_format={"type":"json_object"}`，数组顺序必须与输入记录
  一一对应；单条记录 schema 失败按记录回退进 `errors`，不丢整批。
- **主题三键兼容（D043）**：每条 `topics[]` 元素以 `name` / `label` / `topic`
  任一键读取（取最先非空者），修复旧缓存 74% 标签因键名失配被丢弃的问题；
  `parent_topic` 字段输出 1 个聚合主主题（粗粒度稳定大类，如
  LLM / Reinforcement Learning / Robotics / Mathematics / Statistics /
  Optimization / Vision / Systems / Drug Discovery），`topics` 只保留细分标签。
- **主题同义词归一（D045）**：Obsidian 导出把 AI 细粒度自由标签的同义拼写
  归一到规范名（`TOPIC_ALIASES`：Large Language Models/LLMs→LLM、
  MCTS/Monte-Carlo Tree Search/tree search→Monte Carlo Tree Search），
  避免同一概念在图谱里分裂成互不相连的小簇；paper note 主题链接同步归一，
  不产生指向已合并主题的死链。
- **置信度门禁**：每字段独立阈值（topics .8 / tags .8 / keywords .7 /
  abstract .6 / year .9 / importance .7 / metadata .6）。≥ 阈值写
  management / fact（仅 year），< 阈值一律进 `ai_suggestions`。
- **AI 推断只补缺、不覆盖已有事实**：
  - topics/tags：append-only 写 `management.topics/.tags`（元素带
    `{"source":"ai"}`），已有同名不重复。
  - parent_topic：按 `thresholds.topics`（0.8）门禁写 `management.parent_topics`
    （`[{"name", "source":"ai"}]`，append-only）；未过门禁进
    `ai_suggestions.parent_topic_suggestion`；无 `parent_topic` 则优雅降级
    （该篇细分独立成主题）。
  - ai_keywords：写 `management.ai_keywords`（纯文本，不生成 wiki 文件）。
  - abstract：`fact.abstract_note` 缺失时写 `management.ai_abstract`
    （`{text, confidence, model}`）；**绝不写 `fact.abstract_note`**，
    `missing_abstract` 警告保留。
  - year：仅 `fact.year is None` 且 conf≥0.9 → 写 `fact.year` +
    `field_sources["year"]="ai_source"` + Decision；不覆盖已有年份。
  - metadata_candidates：**绝不写 fact**，一律进 ai_suggestions。
  - importance：写 `management.importance` + `importance_reason`（1–5）。
- **聚类描述**：确定性 `preview_keyword_clusters` 得子核后让模型写一句话
  中文描述，渲染进关键词子核 note 的 generated 区。
- **Obsidian 图谱着色**：frontmatter 写 `importance`；Canvas 论文节点按
  importance 着色（5→`#e74c3c`、4→`#f39c12`、3→`#2ecc71`、2→`#3498db`、
  1→`#95a5a6`，无 importance 不着色）；首页 featured = paper_analysis 非空
  或 importance ≥ 4。不自动写 `.obsidian/`，图视图 Color groups 靠文档一次性设置。
- **Zotero 写回（带 AI 标注，走现有双重确认）**：
  - `_zotero_tags` 允许 AI 来源 topic/tag 进入 tags；任一 AI 字段写回时
    item 级统一加 `ai-generated`，AI topics/tags 另加 `ai:tags`。
  - `management.ai_abstract` 写回 payload `abstractNote`，并加
    `ai:abstract` + `ai-generated` 标注；本地 records 仍不写 `fact.abstract_note`。
  - **AI 年份不写 Zotero date**：`FACT_TO_ZOTERO_FIELDS` 无 `year` 键，
    AI year 只进本地 `fact.year`，天然不会写回；不改动。
  - 写回仍需 `--confirm-write`（payload 含 tags 时 `--confirm-tags`），
    写前落盘 `zotero.rollback.json`，`--rollback` 恢复。
- **缓存**：`<out>/ai_enhancement.json`（`AiEnhancementResult.to_dict`）作为
  evidence 产物，reuse 模式读取零 API 重建；`summary.ai_enhancement` 记计数。
- **thinking 控制（D043）**：DeepSeek 推理模型默认开 thinking，会把
  max_tokens 全部烧在 reasoning token 上、返回空 JSON 导致整批失败重试。
  配置 `thinking: {mode: disabled|enabled, effort: low|high|max}`，默认
  `disabled` + `low`（请求带 `reasoning_effort=low` +
  `extra_body.thinking.type=disabled`），结构化 JSON 直接返回；`enabled` 时
  仅传 `reasoning_effort` 保留推理。
- **面板配置不丢（D048）**：面板保存 ai_enhance 时 `thinking`/`retry` 校验透传，
  不静默剥块；`retry: {max_attempts≥1, backoff_seconds≥0, max_backoff_seconds≥0}`。

### 8.6 Agent Facade 契约（D046）

PaperClean 是上层 Agent 可信任的“文献基础设施 + 安全执行层”，不是科研 Agent
本身。所有机器接口统一走 `src/zotero_lit/agent_api/`（console script
`paperclean`）的 Pydantic v2 契约，Agent 只解析一种 `OperationEnvelope` 结构，
不读日志/HTML。

- **契约版本**（`schema_version`，升级据此判断 SCHEMA_INCOMPATIBLE）：
  - `paperclean.agent.v1`（OperationEnvelope，所有操作统一信封）
  - `paperclean.canonical-paper.v1`（CanonicalPaper：稳定文献对象 =
    身份 + 可信事实，上层发现/综述模块的输入）
  - `paperclean.identity-resolution.v1`（identity resolve 输出）
  - `paperclean.promotion-plan.v1`（待审批的 Zotero/Vault 联合 Diff）
  - `paperclean.operation-receipt.v1`（apply 后的可追踪写入结果）
  - `paperclean.write-authorization.v1`（限时、目标与动作受限的精确 Diff 授权）
  - `paperclean.promotion-bundle-receipt.v1`（Zotero/Vault saga 联合状态）
  - `paperclean.capabilities.v1` / `paperclean.health.v1`
- **三层边界映射（沿袭 §3.1）**：`CanonicalPaper` 的 `identity` 承载
  doi/arxiv_id/openreview_id/zotero_key/normalized_title；`library_status`
  （in_library / not_in_library / ambiguous / unknown）由 `fact.zotero_key`
  与身份匹配共同决定；`arxiv_id` 只进 `identity`，**绝不写回 fact**（无该事实
  字段）。`source` = zotero（有 key）/ external。
- **操作清单**（capabilities 可枚举）：`capabilities` / `health` / `schema`
  / `library status` / `identity resolve` 为只读；`promotion preview`（
  write_mode=preview，生成联合 Diff 与 artifact_hash）→ 审批 →
  `promotion apply`（write_mode=applied，优先接收 `--authorization`；旧
  `--approved-hash + --idempotency-key` 暂时兼容）→ `promotion verify`（重读库逐项核对）
  → `promotion finalize`（生成联合 bundle receipt）。
- **身份查重顺序**（`identity resolve`）：zotero_key 精确 → 归一 DOI 精确 →
  归一标题 + 首作者姓；同一层多个命中 → `ambiguous`（IDENTITY_AMBIGUOUS），
  证据不足不自动合并；同标题不同作者 → conflict 且不自动合并；**候选与库内
  记录都带归一 DOI 但不一致 → `doi_conflict`，标 ambiguous / conflict，禁止
  自动合并覆盖库内真实 DOI**（同标题同作者但 DOI 不同的改版/不同论文不自动
  当成同一篇 update）。
- **审批绑定与幂等**：apply 先重算当前库状态的 preview，`approved_artifact_hash`
  必须等于当前 Diff 的 artifact_hash，否则 `STALE_APPROVAL`（退出码 5）。
  artifact_hash 对 operation_id 不敏感（稳定、可复现）。**幂等不依赖 state
  store**（D041：PaperClean 不承载编排状态）：重复 promote 命中“已在库”→
  skip；Diff 变化后旧审批失效。审批绑定是 agent 级门禁，不替代既有
  `--sync-zotero --confirm-write` / `--confirm-tags` 人工确认。**apply/verify 的
  库目标必须与 plan.target 一致**：CLI 传的 `--library-id`/`--library-type` 与 plan
  不一致直接 `INPUT_VALIDATION_ERROR`（退出码 4），promotion_apply 内部对传入写
  客户端再校验目标，杜绝“审批 A 库的 Diff 却写入 B 库”。
  `WriteAuthorization` 还必须绑定 plan operation、目标和允许的 create/update 动作，
  并在 `expires_at` 前使用；任何不一致或过期均在副作用前以 `STALE_APPROVAL` 拒绝。
  Zotero 与 Vault 按 saga 记录，不承诺原子性；Vault 动作尚未执行时 bundle 状态必须是
  `partially_applied`，不得标为 `promoted`。
- **退出码约定**：0=ok、3=Zotero 不可用、4=输入校验失败、5=审批失效、
  6=写验证失败、1=其它；错误统一 `TypedError`（code/message/retryable/
  safe_to_retry/side_effects_may_have_occurred/context）进 envelope。
  `WRITE_OUTCOME_AMBIGUOUS`（退出码 1）：create_items 响应未返回 item key，
  写结果未确认——此时 **side_effects_may_have_occurred=True、safe_to_retry=False**，
  上层 Agent 必须先 verify 再决定是否重试，避免重复 create。

### 8.7 自动去重与版本化整理（D052）

- 日常目标流程为“确定性查重 → AI 只判断 ambiguous 项 → 生成无冲突计划 → 保存整理版本”；不要求用户逐篇审批。
- AI 输出 `paperclean.ai-duplicate-decision.v1`，只能选择 `reuse_existing` 或 `create_new`，必须带 confidence、rationale、evidence、decided_by 和 decided_at。
- `curation resolve` 必须要求决定恰好覆盖全部 ambiguous 项，缺失、多余、重复或 reuse 无 Zotero key 均拒绝整轮解析。
- 每轮保存不可变 `paperclean.curation-version.v1`；`version / previous_version / source_plan_hash / decisions / resolved_plan / policy / outcome` 形成版本链，`latest.json` 只作最新版指针。
- 自动更新遵循 fill-only：已有非空 Zotero DOI、venue 等事实绝不被候选或 AI 覆盖；Obsidian 仍只更新 generated 区域，human 区域保持不变；不自动永久删除。
- 当前 v1 只完成 AI 决策消歧、CLI 和方案归档，真实自动 apply 尚未接入，不得描述为已经上线。
- **实现边界**：apply 只处理 Zotero 写入（create 走 `ZoteroSyncClient.create_items`，
  解析 Web API 的 `{"successful": {"0": {"key": ...}}, "failed": {}}` 写响应形状，
  提取不到 key 抛 `WRITE_OUTCOME_AMBIGUOUS`；update 走 `update_items` + 写前
  rollback 快照，**PATCH 返回失败（网络 error / HTTP ≥ 400，如 412 版本冲突）
  抛 `WRITE_VERIFICATION_FAILED`**）；VaultDiff 在 preview 中规划，真实 Vault
  写入仍走既有 obsidian_sync 流程（conflict 零写入 / human 区保护）。
  **verify 对 update 项核对实际字段值**（DOI / publicationTitle 与候选一致，
  不只查存在性）。Zotero 写响应统一核对（`zotero_sync` create/update/rollback
  均解析 successful/failed，失败进 plan 且 CLI 退出码非零）；tags 合并保留现有
  tag 的 type（0=automatic/1=manual），消除重复 PATCH 与 type 丢失。
- **日常对话对接**：`paperclean-research-workbench` Plugin 的 Skill 负责选择操作并消费
  CLI JSON Envelope；`docs/orchestrator-adapter-handoff.md` 保留为历史接口证据，不再是
  生产总调度入口。
- **批量收录 fast path（v0.3.0）**：用户要求“收录/保存”一批论文时，默认交付包含
  确定性查重、父条目 create/reuse、collection membership、开放 PDF best-effort、
  精确 key 范围的 Obsidian reading card 和定向写后核验。正常路径只运行一次 preview，
  随后进入一个可由多个内部调用组成的逻辑 apply 阶段；批次逐项 checkpoint，单项失败不
  丢失已完成回执。`--item-key` 只生成目标 reading cards，不规划全库首页、MOC、关键词页、
  stale 或 graph config。apply 后批量重读受影响 key、附件父子关系和笔记 frontmatter，
  不以第二次完整 dry-run代替 verify。只有输入/目标变化、冲突修复、写入结果不明确或专门
  的幂等性验收才重新 preview。完整 JSON 落盘，对话只消费聚合计数和失败项。

## 9. 当前验收标准

第一版完成即通过的标准:

- 能读取 3-5 篇样例论文元数据。
- 能检测缺失 DOI、缺失 PDF、无效 DOI、缺摘要。
- 能保留 Zotero 期刊文章的核心字段:条目类型、标题、作者、出版物、日期、卷次、期号、页码、DOI、URL、访问时间、语言、文库编目、ISSN、附件。
- 能根据规则生成 collection。
- 能输出 Zotero 可导入格式。
- 能生成一个 HTML 展示页。
- 能生成 Obsidian 文献笔记、主题 MOC、总览 Canvas 和主题 Canvas。
- Canvas 中的文件节点必须引用真实存在的 Vault 文件。
- summary 包含 `obsidian.notes/topics/canvases/root`。
- 能运行一条命令完成验证。
- 有至少 5 个单元测试和 1 个集成测试。
- 有可复现的 bad case 输入,用于说明项目如何把失败转成 evidence 和回归测试。

## 10. 推荐技术路径

默认建议使用 Python:

- 数据模型:`pydantic` 或标准 `dataclasses`
- 输入:`yaml` / `json`
- 测试:`pytest`
- HTML:`jinja2`
- Zotero API:阶段 2 起优先采用 Pyzotero adapter,真实请求与 mock 分离
- Canvas:遵循 `obsidianmd/jsoncanvas` 开放规范
- CI:GitHub Actions 或本地等价脚本

如果课堂更偏前端展示,可以在 MVP 后增加轻量 TypeScript 页面,但第一阶段不要让前端复杂度抢走 Debug/Test/Diff 主线。

## 11. 参考接口与资料

- Zotero Web API 文档:https://www.zotero.org/support/dev/web_api/v3/start
- Zotero item fields/types:https://api.zotero.org/itemTypes
- Zotero translators 与导入导出:https://www.zotero.org/support/dev/translators
- Better BibTeX 文档:https://retorque.re/zotero-better-bibtex/
- Pyzotero:https://github.com/urschrei/pyzotero
- JSON Canvas:https://github.com/obsidianmd/jsoncanvas
- ZotLit:https://github.com/PKM-er/obsidian-zotlit
