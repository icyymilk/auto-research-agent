# PaperClean AI 科研操作系统：架构蓝图与既有实践调研

日期：2026-08-14

状态：调研已完成；模块化方向已进入 Spec，具体总编排由 D039 与 2026-08-15 设计细化

方向补充：用户已在 D038 确认长期采用“独立科研模块 + Agent 编排”，现成开源项目、CLI/API、adapter 或 fork 优先于自研。本文中“暂不绑定”“不作为核心依赖”等判断应理解为需要先做适配与真实验收，不再表示因许可证或维护本项目差异化而拒绝整体复用。

2026-08-15 运行时补充：新增的持续自然语言交互、可视化工作流、人工审批和长任务恢复使运行时成为一级架构组件。D039 已选定 LangGraph 作为系统总编排、Pydantic v2 作为跨模块契约、Agent Chat UI/Next.js 作为第一版交互壳；PydanticAI/CrewAI 仅作为可替换的模块内实现。完整设计与恢复安全边界见 `docs/plans/2026-08-15-langgraph-research-cockpit-design.md`。

## 1. 执行摘要

PaperClean 已经具备一套难得的可信文献底座：Zotero 事实层、Obsidian 人工理解层、证据与建议隔离、增量同步、冲突零写入、单篇 PDF 深度分析、AI 字段增强、Zotero 写回与回滚。下一阶段不应推倒重来，也不应直接 fork 某个“全自动 AI Scientist”，而应把现有系统逐步升级为一套由研究者主导的 AI 科研操作系统。

建议的完整闭环为：

```text
持续发现论文
→ 候选去重与人工筛选
→ 全文解析与证据索引
→ 研究对象知识图谱
→ 方向综述与 Motivation
→ Idea 生成、撞车检索与评审
→ 最小实验、结果追踪与复现
→ 论文写作、引用审计与模拟审稿
→ HTML 研究驾驶舱 / Obsidian 人工研究空间
```

外部调研显示，既有优秀系统几乎都不是靠“一个更长的提示词”完成全部科研，而是分别解决一个关键瓶颈：Semantic Scholar 解决统一学术图谱，ResearchRabbit 解决种子论文扩展，ASReview 解决人机协同筛选，Elicit 解决结构化证据表，ORKG 解决研究贡献比较，PaperQA2/OpenScholar 解决带证据综合，STORM 解决多视角大纲，ResearchAgent 解决文献驱动 Idea 迭代，Agent Laboratory/AI Scientist 尝试端到端实验与写作。

PaperClean 最合理的路线是组合这些成熟模式，同时保留自己的核心优势：**事实、建议、证据分层；自动操作可审查；人工判断拥有最终权力。**

## 2. 调研问题与方法

本次调查聚焦两个问题：

1. 过去有哪些成熟工具或研究原型已经实现论文发现、筛选、知识图谱、综述、Idea、实验和写作中的部分闭环？
2. 这些系统真正做得好的机制是什么，哪些适合直接复用，哪些只能借鉴设计思想？

来源优先级如下：

- 官方产品文档和 API 文档；
- 官方 GitHub 仓库；
- 同行评审论文或项目论文；
- 项目团队的技术说明；
- 搜索结果中的二手文章只用于发现线索，不作为关键技术结论的唯一依据。

本报告区分：

- **成熟生产工具**：已有持续维护、稳定用户工作流或大规模基础设施；
- **开源可复用组件**：接口和边界清楚，可作为本项目依赖或 adapter；
- **研究原型**：展示了有价值的机制，但工程稳定性、许可证、数据获取或复现性仍需单独验证。

## 3. PaperClean 当前基础与真实缺口

### 3.1 已经具备的能力

当前仓库已经覆盖：

- Zotero CSV、YAML 与 Zotero Local API 数据入口；
- `fact / management / evidence` 三层数据边界；
- DOI、ISSN、年份等确定性增强；
- Zotero → Obsidian 增量同步；
- manifest、human 区保护、冲突整轮零写入；
- 阅读卡片、重点论文深度分析、公式和图表证据；
- 主题 MOC、关键词子核和 JSON Canvas；
- DeepSeek 批量主题、标签、关键词、摘要候选与重要性评级；
- 默认 dry-run 的 Zotero 写回、双重确认和回滚快照；
- Flask 配置与操作面板。

因此，PaperClean 当前的产品本质是：

> 一个本地优先、证据优先、可安全同步的科研文献编排器。

### 3.2 尚未形成闭环的能力

主要缺口不是“再生成一种摘要”，而是：

1. 没有稳定的持续发现、候选池和人工筛选闭环；
2. 没有跨 arXiv、OpenReview、DOI、OpenAlex、Semantic Scholar 的统一论文身份；
3. 当前图谱主要是主题、关键词和论文导航图，还不是研究贡献图；
4. 缺少 Claim、Method、Dataset、Benchmark、Metric、Limitation 等细粒度实体；
5. 缺少跨论文证据问答与引用完整性检查；
6. 缺少 Comparison Matrix、Claim Map、Gap Matrix 等综述中间产物；
7. Idea 尚未与文献缺口、撞车检索、最小实验和否证条件绑定；
8. 实验结果、研究主张和论文段落之间尚无可追溯关系；
9. 当前 Flask 面板偏配置与触发，不是完整研究驾驶舱。

## 4. 既有优秀实践：它们是怎么做的

### 4.1 Semantic Scholar：先建立统一学术图谱，再做搜索和推荐

Semantic Scholar 不只是论文搜索界面。它的核心是 Academic Graph：统一表示论文、作者、引用、参考文献、venue、外部标识和语义 embedding，并通过 Academic Graph、Recommendations 和 Datasets 三类 API 对外开放。

官方 API 说明显示，第三方可以获取论文、作者、引用、venue、SPECTER2 embedding，并基于单个或多组正负种子论文获得相关推荐。[Semantic Scholar API](https://www.semanticscholar.org/product/api)

它做得好的机制：

1. **Canonical identity 优先**：推荐和知识图谱之前，先解决同一论文的多来源身份归并。
2. **图结构与语义检索并用**：引用关系负责结构，embedding 负责内容相似。
3. **基础设施与产品分离**：Connected Papers、Litmaps 等工具可以建立在开放语料和 API 之上。
4. **同时支持在线 API 与批量数据集**：小规模产品调用 API，大规模分析可下载数据。

对 PaperClean 的启示：下一阶段必须先引入 `canonical_paper_id` 和 `source_ids`，再谈每日推荐和引用网络。候选论文至少要保留 arXiv ID、DOI、OpenReview forum ID、Semantic Scholar paper ID、OpenAlex work ID，以及每个匹配的依据和置信度。Semantic Scholar 应作为 discovery/citation provider，结果进入候选与 evidence 层，而不是成为唯一事实来源。

### 4.2 ResearchRabbit / Connected Papers：从种子论文迭代探索

这类工具帮助研究者从一两篇已知论文出发，通过引用、被引、共同引用、相似性和作者关系逐步理解一个方向。ResearchRabbit 的公开工作流强调：建立种子集合、查看引用图、选择新论文、继续扩展，形成循环式发现过程。[ResearchRabbit citation map](https://www.researchrabbit.ai/articles/build-citation-map-with-researchrabbit)

Semantic Scholar 官方也说明 Connected Papers 自早期起就建立在 Semantic Scholar Open Corpus 和 API 上。[Semantic Scholar API](https://www.semanticscholar.org/product/api)

它们做得好的机制：

1. 用少量高质量种子表达研究兴趣；
2. 每次扩展范围有限，避免一次返回几千篇无结构结果；
3. 将“收录到集合”视为新的反馈信号；
4. 同时展示基础论文、近期论文、引用路径和作者群；
5. 可视化服务于探索决策，而不只是画漂亮网络。

对 PaperClean 的启示：第一版发现器最好同时支持 `watch profile` 和 `expand seeds`。二者共享 Candidate Pool，但推荐理由应区分 `keyword_match`、`cites_seed`、`cited_by_seed`、`semantic_neighbor`、`same_author` 和 `same_benchmark`。

### 4.3 ASReview：AI 排序，人做最终筛选

系统综述常需要从几千甚至数万条候选中筛出几十篇真正相关文献。ASReview 使用主动学习，根据研究者持续给出的 Relevant / Not Relevant 标签调整候选优先级。

其官方工作流是：导入数据、建立项目、提供少量先验正负样本、持续筛选、监控进度、导出带标签结果。项目明确将人称为最终 oracle，并保存所有筛选决定。[ASReview](https://github.com/asreview/asreview)

它做得好的机制：

1. **AI 不做最终决定**：模型只决定下一篇最值得人看的文献；
2. **在线学习**：每一次人工接受或拒绝都会改进后续排序；
3. **标签可修改**：错误判断可以回滚；
4. **模拟评估**：可用已有完整标签的数据评估模型和停止策略；
5. **去重与隐私**：本地运行、重复记录隐藏、过程透明。

对 PaperClean 的启示：Candidate Pool 应记录人工决定、原因、时间、当时模型版本和排名。长期可用接受/拒绝记录训练轻量排序器，第一阶段先从可解释规则和 embedding 排序开始。

### 4.4 Elicit：把系统综述拆成可审计步骤和证据表

Elicit 的 Systematic Review 工作流把任务拆成检索、标题/摘要筛选、全文筛选和结构化数据抽取。用户定义纳入/排除条件，系统生成筛选建议和数据提取表，而不是直接输出一篇看似完整的综述。[Elicit Systematic Review](https://elicit.com/blog/systematic-review/)

它做得好的机制：

1. 研究问题和纳入标准先于模型生成；
2. Title/Abstract 和 Full-text 是两个不同门；
3. 证据被抽取为行列明确的表格；
4. 每个字段可以回到来源论文；
5. 表格先于叙述，使漏项和矛盾更容易被发现。

对 PaperClean 的启示：综述生成不应从“很多篇摘要”直接跳到段落，应该依次产生 Screening Table、Evidence Table、Comparison Matrix、Claim Map、Gap Matrix、综述大纲和带引用草稿。结构化中间产物比最终文稿更值得长期保存。

### 4.5 ORKG：从引用图升级为研究贡献比较图

Open Research Knowledge Graph（ORKG）把论文内容表示为研究贡献，常见核心包括研究问题、使用的方法和获得的结果。相近论文沿共同属性对齐后，可以生成可机器读取、可视化、可发布的比较表。

其相关工作将流程概括为：寻找相似研究贡献、对齐贡献描述、可视化比较、发布比较结果。[FAIR Literature Surveys with ORKG](https://arxiv.org/abs/2006.01747) ORKG Academy 也提供论文贡献建模和 Comparison 工作流。[ORKG Academy](https://academy.orkg.org/)

它做得好的机制：

1. 不把 `Paper --cites--> Paper` 当作知识图谱终点；
2. 把论文拆成 Problem、Method、Material/Dataset、Result 等语义对象；
3. 使用共享属性模板，使不同论文可以横向比较；
4. 比较表本身成为可复用研究产物；
5. 可视化建立在结构化贡献之上，而不是词频共现。

对 PaperClean 的启示：当前关键词子核适合导航，但不能支持真正的研究比较。下一代图谱应至少包含 Paper、Claim、Problem、Method、Dataset、Benchmark、Metric、Model、CodeRepo、Limitation、Idea 和 Experiment。第一阶段无需部署 Neo4j；SQLite 保存实体和边，JSONL 保存提取事件与证据，Obsidian/Canvas 和 Web 图谱作为投影即可。

### 4.6 GROBID 与 Docling：解析器按能力分工

GROBID 长期专注学术 PDF，可提取标题、作者、章节、参考文献、citation context、图表标题和坐标，输出 TEI XML，并被多个学术基础设施用于生产环境。[GROBID](https://github.com/grobidOrg/grobid)

Docling 更强调复杂版面、阅读顺序、表格结构、图片和多模态文档解析，适合为 RAG 生成结构化内容。[Docling](https://docling.org/)

推荐采用 parser adapter：

```text
普通学术文本与参考文献 → GROBID
复杂表格、图片、扫描件 → Docling
关键公式和图表证据 → 当前 PyMuPDF 裁剪管线
解析冲突 → evidence 并列保存，禁止静默覆盖
```

### 4.7 PaperQA2 / OpenScholar：先检索证据，再综合回答

PaperQA2 的标准流程是：生成论文搜索查询、收集候选论文、切块与 embedding、根据问题检索相关片段、为片段生成上下文化摘要、LLM 再排序，最后使用最相关证据生成带引用答案。它同时支持本地索引、缓存、多模型适配以及 Semantic Scholar、Crossref、Unpaywall 等元数据源。[PaperQA2](https://github.com/Future-House/paper-qa)

其重要边界是：开源版本仍需要用户提供可访问的 PDF；因此它不能替代 Zotero/PaperClean 的全文资产和权限层。

OpenScholar 将开放检索语料、专门训练的检索/综合模型和多论文问答 benchmark 组合起来，目标是提升科学文献综合的正确性、覆盖度和透明性。[OpenScholar](https://arxiv.org/abs/2411.14199)

建议边界：

```text
PaperClean：论文身份、事实、权限、状态、证据审计
PaperQA2/OpenScholar adapter：切块、检索、重排、带引用综合
Obsidian：研究者长期理解、批注与人工判断
```

向量索引必须可重建，不能成为唯一真相来源。

### 4.8 STORM / Co-STORM：多视角提问、先大纲后报告

STORM 的核心不是普通 RAG，而是先从不同角色和视角产生问题，检索并组织资料，再生成文章大纲和分节报告。Co-STORM 又加入人机协同知识整理。[STORM](https://github.com/stanford-oval/storm)

它做得好的机制：

1. 在写作前扩展问题空间；
2. 不同视角减少单一查询造成的遗漏；
3. 先形成层级大纲，再按章节搜集证据；
4. 最终报告保留引用；
5. Co-STORM 允许人在过程中纠正方向。

对 PaperClean 的启示：综述 Agent 应执行“研究问题 → 多视角问题树 → 分问题检索证据 → Comparison/Claim/Gap Matrix → 大纲 → 分节草稿 → 引用完整性检查 → 反方审稿 → 人工确认”。

### 4.9 ResearchAgent：文献驱动 Idea 的最小可复用闭环

ResearchAgent 从核心论文出发，通过 Semantic Scholar 拉取参考文献与相关知识实体，然后生成研究问题、方法和实验设计。多个 reviewer 从不同维度打分，系统针对低分项迭代改写，并保存简洁历史。官方代码对应 NAACL 2025 工作。[ResearchAgent](https://github.com/JinheonBaek/ResearchAgent)

它做得好的机制：

1. Idea 绑定核心论文和相邻文献；
2. 问题、方法和实验是三个分开的结构化对象；
3. reviewer 使用多维标准；
4. 根据低分维度定向迭代；
5. 保留迭代历史，避免反复生成同一种想法。

局限也很明显：官方仓库规模较小，更接近论文复现代码；新颖性评估仍依赖检索覆盖和模型判断；reviewer 分数不能替代同行评审和实验；数据与模型配置需要重新工程化。

因此，PaperClean 应借鉴流程和 schema，不把该仓库作为内核依赖。每个 Idea 至少保存文献依据、Gap、假设、方法、最小实验、否证条件、相邻工作、撞车查询、计算预算和多维评分。

### 4.10 Agent Laboratory / AI Scientist：端到端状态机有价值，全自动叙事风险高

Agent Laboratory 将研究流程划分为 Literature Review、Experimentation 和 Report Writing，使用多个专门角色、外部论文/API/代码工具以及可选 copilot 模式。[Agent Laboratory](https://github.com/SamuelSchmidgall/AgentLaboratory)

AI Scientist 系列进一步尝试自动生成 Idea、修改代码、运行实验、绘图、写论文和模拟审稿。[AI Scientist](https://github.com/sakanaai/ai-scientist) [AI Scientist v2](https://github.com/sakanaai/ai-scientist-v2)

值得借鉴的是显式阶段、职责分工、代码执行、实验结果连接和 review 循环。不宜直接照搬的原因包括固定模板假设、失败实验被过度积极叙述、环境与模型漂移、自动审稿不等于真实有效性，以及特殊许可证和 AI 使用披露要求。

PaperClean 应只借鉴状态机：

```text
Idea approved
→ Experiment Plan
→ Environment Lock
→ Baseline Reproduction
→ Minimal Experiment
→ Result Import
→ Statistical Check
→ Claim Update
→ Paper Section Update
```

## 5. 跨案例共同成功模式

### 5.1 AI 位于排序和建议层，而不是事实裁决层

ASReview 让 AI 排序、人做筛选；Elicit 提供筛选建议；PaperQA2 用模型重排证据；ResearchAgent 用 reviewer 反馈改写 Idea。这与 PaperClean 的 fact / management / evidence 分层一致。

### 5.2 结构化中间产物比最终长文更重要

优秀系统会留下候选集合、筛选标签、证据片段、比较表、引用、问题树、Idea 评分和实验记录。最终报告可以重新生成，但这些中间产物必须长期保存。

### 5.3 图谱必须同时有广度和深度

- inter-paper graph：论文、作者、引用、venue；
- intra-paper graph：问题、方法、数据集、指标、结果、局限、Claim。

只做引用图看不到论文内部贡献；只做全文实体又缺少领域演化结构。PaperClean 应采用混合图谱。

### 5.4 人机闭环比全自动一次运行可靠

种子选择、纳入排除、证据确认、Idea 批准、实验结论和论文 Claim 都需要人工门。AI 的价值在于缩小待判断集合、补充视角和保持过程一致。

### 5.5 系统能力取决于数据资产，不只取决于模型

Semantic Scholar 的护城河是学术图谱；PaperQA2 的性能依赖可获得 PDF；ResearchAgent 的质量依赖相邻论文和知识实体；综述质量依赖纳入标准和证据表。PaperClean 的 Zotero PDF、人工笔记和历史决策正是不可替代的数据资产。

## 6. 推荐的 PaperClean 总体架构

```text
┌─────────────────────────────────────────────────────────┐
│ Research Cockpit: Inbox / Landscape / Synthesis / Idea  │
│ / Experiments / Writing                                 │
└──────────────────────────┬──────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────┐
│ Research Workflow Engine                                │
│ Discover → Screen → Read → Synthesize → Ideate → Test  │
│ → Write → Review                                        │
└──────────────┬──────────────────────────────┬───────────┘
               │                              │
┌──────────────▼──────────────┐  ┌────────────▼───────────┐
│ Evidence & Retrieval        │  │ Research Object Graph  │
│ GROBID / Docling / PaperQA2 │  │ SQLite + JSONL         │
│ chunks / citations / spans  │  │ entities / relations   │
└──────────────┬──────────────┘  └────────────┬───────────┘
               │                              │
┌──────────────▼──────────────────────────────▼───────────┐
│ PaperClean Core                                         │
│ fact / management / evidence / manifest / approval     │
└──────────────┬──────────────────────────────┬───────────┘
               │                              │
┌──────────────▼──────────────┐  ┌────────────▼───────────┐
│ Zotero                      │  │ Obsidian                │
│ identity / PDF / citation   │  │ human notes / MOC      │
└─────────────────────────────┘  └────────────────────────┘
```

## 7. 建议的数据对象

### 7.1 Candidate Paper

```yaml
canonical_id: paper-...
source_ids:
  arxiv: ...
  doi: ...
  openreview: ...
  semantic_scholar: ...
  openalex: ...
discovered_from:
  - type: cites_seed
    seed_id: ...
relevance:
  score: 0.87
  reasons: []
screening:
  decision: undecided
  reason_codes: []
evidence: []
```

### 7.2 Research Objects

```text
Paper, Claim, Problem, Method, Dataset, Benchmark, Metric,
Model, CodeRepo, Limitation, Idea, Experiment, EvidenceSpan
```

关键关系：

```text
Paper --cites--> Paper
Paper --proposes--> Method
Paper --evaluates_on--> Benchmark
Paper --uses_dataset--> Dataset
Paper --reports--> Claim
Claim --supported_by--> EvidenceSpan
Paper --has_limitation--> Limitation
Idea --addresses--> Limitation
Idea --combines--> Method
Experiment --tests--> Idea
Experiment --supports_or_refutes--> Claim
CodeRepo --implements--> Method
```

### 7.3 Idea

```yaml
title: ...
problem_statement: ...
evidence_papers: []
observed_gap: ...
hypothesis: ...
proposed_method: ...
minimal_experiment: ...
expected_outcome: ...
falsification_condition: ...
nearest_work: []
novelty_queries: []
risks: []
compute_budget: ...
scores:
  novelty: ...
  significance: ...
  feasibility: ...
  evidence_support: ...
  evaluation_clarity: ...
status: draft
```

## 8. 针对研究方向的监控分类

### 8.1 大模型微调

- PEFT：LoRA、QLoRA、adapter、prompt tuning；
- instruction tuning；
- preference optimization：DPO、IPO、KTO、ORPO 等；
- RLHF、RLAIF、online RL；
- 数据选择、数据合成和数据质量；
- 长上下文与推理能力微调；
- 多模态微调；
- 灾难性遗忘、对齐税和训练稳定性；
- 显存、吞吐、计算成本；
- 微调评测、污染与泛化。

### 8.2 Agent 系统和评测

- planning / reasoning；
- tool use；
- memory；
- reflection / self-correction；
- multi-agent collaboration；
- browser、coding、embodied agents；
- 长程任务与错误累积；
- prompt injection 与 Agent safety；
- benchmark validity；
- LLM-as-a-judge 稳定性；
- 成本、延迟、鲁棒性和可复现性。

建议为 Agent 评测提取：

```yaml
task_success: ...
model: ...
tool_budget: ...
token_cost: ...
latency: ...
max_steps: ...
retry_policy: ...
judge_model: ...
environment_version: ...
pass_at_k: ...
failure_taxonomy: ...
```

## 9. 综述与 Motivation 的可靠生成流程

1. **Evidence Table**：每条结论绑定 paper ID、章节/页码、原始证据片段、模型解释、置信度和人工确认状态。
2. **Comparison Matrix**：以统一字段横向比较论文。
3. **Claim Map**：区分多篇一致支持、互相矛盾、单篇支持和尚无直接证据的结论。
4. **Gap Matrix**：`研究问题 × 方法 × 数据集 × 评测指标 × 失败模式`。
5. **写作链路**：`现状 → 已有方法 → 有证据的局限 → 局限为什么重要 → 当前研究缺少什么 → 可验证假设 → 预期贡献`。

禁止从摘要拼接直接跳到 Motivation。每个关键句应能回到 Claim 或实验结果。

## 10. 研究驾驶舱建议

当前 Flask 面板可逐步扩展为本地 Web App，暂不需要先开发桌面客户端。

建议页面：

1. **Inbox**：今日候选、推荐理由、接受/拒绝；
2. **Landscape**：主题、方法、数据集、引用和时间演化；
3. **Paper Reader**：全文、证据片段、分析和相关论文；
4. **Synthesis**：Evidence Table、Comparison、Claim、Gap 和综述草稿；
5. **Idea Funnel**：Idea 状态、评审、撞车论文和最小实验；
6. **Experiment & Writing**：实验状态、结果、Claim、论文大纲和引用审计。

可视化建议：

- Obsidian Canvas：保留，服务人工研究地图；
- Cytoscape.js 或 Sigma.js：研究对象图谱；
- Plotly：时间趋势、主题分布、实验指标；
- 普通可筛选表格：Inbox、证据矩阵和审查工作台。

默认首页不应是巨大力导向图，而应是“今天要判断什么、当前研究问题是什么、有哪些未解决 Gap”。

## 11. 开源采用决策表

| 项目/实践 | 成熟度判断 | PaperClean 建议 |
|---|---|---|
| Semantic Scholar API | 生产基础设施 | 直接接入 discovery/citation adapter |
| OpenAlex | 生产级开放学术图谱 | 直接接入，补充身份、作者、机构、主题 |
| OpenReview API | 会议基础设施 | 直接接入 ICLR 等会议 adapter |
| arXiv / PMLR / ACL Anthology | 官方论文源 | 直接接入发现器 |
| ResearchRabbit / Connected Papers | 成熟产品 | 借鉴种子扩展和交互，不依赖内部实现 |
| ASReview | 成熟开源工具 | 借鉴主动学习筛选，可后续实验性集成 |
| Elicit | 成熟产品 | 借鉴系统综述阶段与证据表 |
| ORKG | 成熟科研基础设施 | 借鉴贡献模型和比较表，可选 API 互操作 |
| GROBID | 成熟开源解析器 | 作为学术结构/citation parser |
| Docling | 活跃开源解析器 | 作为复杂版面/表格/图片 parser |
| PaperQA2 | 活跃开源科研 RAG | 先做可插拔 PoC，不取代核心数据层 |
| OpenScholar | 研究系统/开放模型 | 借鉴评测和综合策略，暂不绑定 |
| STORM / Co-STORM | 开源研究系统 | 借鉴问题树、大纲和人机协同 |
| ResearchAgent | 学术研究原型 | 借鉴 Idea schema 与 reviewer loop |
| Agent Laboratory | 研究原型 | 借鉴阶段状态机与 copilot 模式 |
| AI Scientist | 研究原型、特殊许可 | 研究参考，不作为当前核心依赖 |
| ZotLit / Better Notes | 现有生态 | 继续兼容，遵守许可证边界 |

## 12. 推荐实施路线

### Phase 7：持续发现与 Candidate Pool

- arXiv、OpenReview、OpenAlex/Semantic Scholar adapter；
- watch profile 与 seed expansion；
- canonical identity；
- 推荐理由与人工筛选；
- 人工接受后才进入 Zotero。

验收重点：同一论文跨来源可靠归并；每篇候选能解释为什么出现；重复运行可增量更新。

### Phase 8：全文证据索引

- GROBID + Docling adapter；
- PaperQA2 小规模 PoC；
- 页码级 EvidenceSpan；
- 跨论文问答和引用审计。

验收重点：回答中的关键结论可跳转到 PDF 页码或结构化原文。

### Phase 9：研究对象知识图谱

- Method、Dataset、Benchmark、Claim、Limitation；
- inter-paper 与 intra-paper 双层图；
- SQLite/JSONL 真相源；
- Obsidian 与 Web 双投影。

验收重点：能用结构化查询回答一个真实科研比较问题，而不只显示关键词共现。

### Phase 10：综述与 Motivation

- Evidence Table、Comparison Matrix、Claim Map、Gap Matrix；
- 多视角大纲和带引用草稿。

验收重点：核心学术陈述没有无来源断言，引用与证据一一对应。

### Phase 11：Idea Funnel

- Idea schema；
- 相邻论文与撞车查询；
- 多角色评审；
- 最小实验和否证条件；
- 人工批准门。

验收重点：每个 Idea 都能追溯到具体文献局限、矛盾或未覆盖组合。

### Phase 12：实验与论文

- baseline 复现；
- 环境、配置、成本和结果追踪；
- Experiment → Claim → Section 追溯；
- LaTeX/Markdown 分节写作；
- 模拟审稿和修改历史。

### Phase 13：研究驾驶舱深化

在数据对象和工作流稳定后集中升级前端，而不是先为不稳定 schema 构建大型 UI。

## 13. 优先级结论

下一阶段最值得做的是：

> 持续论文发现 + canonical identity + Candidate Pool + 人工筛选。

不建议先重写整个前端、直接批量生成 Idea、部署复杂图数据库、让端到端 AI Scientist 自动修改真实科研资产，或从 Google Scholar 非官方爬虫建立核心依赖。

第一版建议严格控制为：

```text
arXiv + OpenReview + OpenAlex/Semantic Scholar
→ candidate schema
→ 去重与证据
→ relevance reasons
→ HTML Inbox
→ 人工接受
→ 进入 Zotero/PaperClean
```

## 14. 风险与尚未确认项

1. Semantic Scholar、OpenAlex、OpenReview 和 arXiv 的速率限制、许可与缓存策略需要在实施计划中逐一确认；
2. Google Scholar 不适合作为默认自动化数据源，可保留人工检索和告警补充；
3. GROBID 与 Docling 对公式、双栏和表格的真实表现需要使用当前 Zotero PDF 做基准测试；
4. PaperQA2 版本变更较快，应通过 adapter 和锁版本隔离；
5. 自动抽取 Claim/Method/Result 可能产生实体重复和关系幻觉，必须保存 EvidenceSpan 与人工确认状态；
6. Idea reviewer 分数不能视为新颖性或可行性证明；
7. 端到端科研 Agent 的论文结果不等于适合个人长期科研工作流；
8. 本报告是调研建议，不自动修改当前 Spec、决策日志或实施路线。

## 15. 参考来源

### 学术数据、发现与筛选

1. [Semantic Scholar Academic Graph API](https://www.semanticscholar.org/product/api)
2. [Semantic Scholar API Tutorial](https://www.semanticscholar.org/product/api/tutorial)
3. [ASReview LAB](https://github.com/asreview/asreview)
4. [Elicit Systematic Review](https://elicit.com/blog/systematic-review/)
5. [ResearchRabbit Citation Map](https://www.researchrabbit.ai/articles/build-citation-map-with-researchrabbit)
6. [OpenReview API](https://docs.openreview.net/getting-started/using-the-api)

### 知识图谱与文献解析

7. [Open Research Knowledge Graph Academy](https://academy.orkg.org/)
8. [Generate FAIR Literature Surveys with Scholarly Knowledge Graphs](https://arxiv.org/abs/2006.01747)
9. [GROBID](https://github.com/grobidOrg/grobid)
10. [Docling](https://docling.org/)

### 文献综合、Idea 与科研 Agent

11. [PaperQA2](https://github.com/Future-House/paper-qa)
12. [OpenScholar](https://arxiv.org/abs/2411.14199)
13. [STORM / Co-STORM](https://github.com/stanford-oval/storm)
14. [ResearchAgent](https://github.com/JinheonBaek/ResearchAgent)
15. [ResearchAgent NAACL 2025](https://aclanthology.org/2025.naacl-long.342/)
16. [Agent Laboratory](https://github.com/SamuelSchmidgall/AgentLaboratory)
17. [AI Scientist](https://github.com/sakanaai/ai-scientist)
18. [AI Scientist v2](https://github.com/sakanaai/ai-scientist-v2)

### PaperClean 已有生态调研

19. [Pyzotero](https://github.com/urschrei/pyzotero)
20. [JSON Canvas](https://github.com/obsidianmd/jsoncanvas)
21. [ZotLit](https://github.com/PKM-er/obsidian-zotlit)
22. [Obsidian Zotero Integration](https://github.com/mgmeyers/obsidian-zotero-integration)
23. [Zotero Better Notes](https://github.com/windingwind/zotero-better-notes)
