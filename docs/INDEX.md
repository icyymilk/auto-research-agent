# 文档索引

日期: 2026-09-07

## 推荐阅读顺序

1. [项目进度展示](../docs/项目进度展示.html) — 面向展示的进度总览（HTML，浏览器直接打开）
2. [Agent 项目工作规约](../AGENTS.md)
3. [主会话交接文档](../HANDOFF.md)
4. [目标 Spec](../spec.md)
5. [项目问题定义](../problem.md)
6. [项目记忆与决策索引](../memory.md)
7. [决策 JSONL 日志](decisions.jsonl)
8. [Mac 本地开发环境说明](mac-dev-environment.md)
9. [当前 annotation 索引修复计划](plans/2026-08-02-zotero-annotation-index-fix.md)
10. [较大规模真实 Vault 验收计划](plans/2026-08-02-large-zotero-vault-acceptance.md)
11. [较大规模真实 Vault 验收报告](reports/2026-08-02-large-zotero-vault-acceptance.md)
12. [两级科研文献笔记设计](plans/2026-08-02-two-tier-paper-notes-design.md)
13. [两级科研文献笔记实施计划](plans/2026-08-02-two-tier-paper-notes-implementation.md)
14. [Paper Analyze 模板与格式修正](plans/2026-08-02-paper-analyze-template-fidelity.md)
15. [论文标题文件名与安全迁移设计](plans/2026-08-02-title-based-paper-filenames-design.md)
16. [Pyzotero / ZotLit 阶段 3 实施计划](plans/2026-08-02-pyzotero-zotlit-phase-3.md)
17. [首次真实 Zotero 端到端验收](reports/2026-08-02-zotero-e2e-acceptance.md)
18. [开源生态调研](research/2026-08-01-open-source-literature-landscape.md)
19. [阶段 4 PDF 与 DeepSeek 分析计划](plans/2026-08-02-openai-paper-analysis-phase-4.md)
20. [阶段 4 DeepSeek Flash 验收](reports/2026-08-02-phase-4-deepseek-acceptance.md)
21. [系统交互面板 + 沉淀操作系统 Skill 计划](plans/2026-08-07-control-panel-and-zotero-ops-skill.md)
22. [zotero-ops Skill](../.claude/skills/zotero-ops/SKILL.md) — `/zotero-ops` 操作系统的命令配方、配置 schema 与禁区
23. [AI 字段增强计划](plans/2026-08-14-ai-field-enhancement.md) — DeepSeek 批量推断 + 置信度写回 + 图谱重要性着色
24. [封存 CSV 主工作流切 key 计划](plans/2026-08-14-csv-archive-key-workflow.md) — 我的文库.csv 封存 archives/，build --local 走 Zotero Local API，tags 写回合并
25. [AI 科研操作系统架构与既有实践调研](research/2026-08-14-ai-research-operating-system-landscape.md) — 从论文发现、证据综合、知识图谱、Idea、实验到写作的整体蓝图，以及 Semantic Scholar、ASReview、Elicit、ORKG、PaperQA2、STORM、ResearchAgent、AI Scientist 等实践解剖
26. [LangGraph 科研总编排与 Research Cockpit 设计](plans/2026-08-15-langgraph-research-cockpit-design.md) — 历史架构设计；实现现已抽离为独立 ResearchOrchestrator
27. [Research Cockpit MVP 实施计划](plans/2026-08-15-research-cockpit-mvp-implementation.md) — 历史纵向切片计划；代码已抽离
28. [Research Cockpit MVP 验收报告](reports/2026-08-15-research-cockpit-mvp-acceptance.md) — 抽离前的恢复、审批和零真实写入证据
29. [Agent Facade P0+P1 计划](plans/2026-08-17-agent-facade-p0-p1.md) — PaperClean 定位"文献基础设施 + 安全执行层"；agent_api 包统一 OperationEnvelope 机器接口 + identity/promotion 纵向切片（审批绑定、幂等靠重解析）
30. [总调度系统 Adapter 交接](orchestrator-adapter-handoff.md) — 给 ResearchOrchestrator 的 `paperclean` CLI 接口交接：操作清单、Envelope 契约、promotion 审批/幂等语义、退出码、安全边界、E2E 验收证据与接入步骤（跨仓对齐）
31. [计算高效 Agent 信用分配文献综述](reports/2026-08-31-compute-efficient-agent-credit-assignment-literature-review.md) — 22 篇方法/实证论文 + 1 篇系统综述的原文核验、方法谱系、成本比较、研究空白与小模型实验建议
32. [计算高效 Agent 信用分配综述计划](plans/2026-08-31-compute-efficient-agent-credit-assignment-review.md) — SkillHub skill 选择、检索边界、证据标准与交付验收
33. [Agent 信用分配文献入库与 Idea 计划](plans/2026-08-31-agent-credit-library-curation-and-ideation.md) — Zotero/Obsidian 双门禁、去重与 Idea 验收步骤
34. [Agent 信用分配文献库整理预览](reports/2026-08-31-agent-credit-library-curation-preview.md) — 23 篇语料、21 新增/2 复用的 Zotero 精确 Diff 与 Obsidian 后续 dry-run 路由
35. [Agent 信用分配 Idea 头脑风暴](reports/2026-08-31-agent-credit-assignment-idea-brainstorm.md) — SABCA、Credit-or-Compress 与 Provenance-Matched 三路线比较和单卡最小实验
36. [Zep 风格 Obsidian 综述图谱设计](plans/2026-08-31-zep-inspired-obsidian-review-graph-design.md) — episode/entity/fact 映射、provenance、时间字段与轻量化边界
37. [Zep 风格图谱实施计划](plans/2026-08-31-zep-inspired-obsidian-review-graph-implementation.md) — YAML 契约、图谱专用同步、回归与真实 dry-run
38. [Agent 信用分配通俗讲解与导师沟通指南](guides/2026-08-31-agent-credit-assignment-plain-language-and-advisor-guide.md) — 英文术语、综述主线、SABCA 和 30 秒/3 分钟/10 分钟沟通脚本
39. [SABCA 正式 Idea 卡](ideas/2026-08-31-sabca-stage-adaptive-budgeted-credit-assignment.md) — 阶段自适应预算信用分配的引言、技术路线、实验与可证伪条件
40. [Zep 风格图谱真实 apply 与验收报告](reports/2026-08-31-zep-inspired-obsidian-review-graph-dry-run.md) — 首次 add 19 / conflict 0，二次 skip 19 的幂等性证据
41. [Agent 信用分配 Zotero/Obsidian 真实验收](reports/2026-09-01-agent-credit-zotero-obsidian-acceptance.md) — Zotero 21/21 导入、图谱幂等性与 SABCA 索引验证
42. [RACO 与冲突目标无奖励对齐文献收集计划](plans/2026-09-01-raco-literature-collection.md) — 检索边界、21 篇抽取、证据标准与入库门禁
43. [RACO 与冲突目标下 Reward-free Alignment 系统文献地图](reports/2026-09-01-raco-conflicting-objectives-literature-map.md) — 最近邻对手、五层冲突处理谱系、阅读优先级和三个研究切口
44. [当前科研工作流全景](guides/2026-09-01-current-research-workflow-overview.md) — D053 之前的两仓工作流历史基线
45. [RACO 综述完善与科研工作流梳理计划](plans/2026-09-01-raco-review-and-research-workflow-overview.md) — 本轮综述和工作流说明的范围、步骤与安全边界
46. [科研工作流架构评审](reports/2026-09-01-research-workflow-architecture-review.md) — D053 之前的两仓架构历史评审，问题证据继续保留
47. [RACO 资料入库与科研工作流评审计划](plans/2026-09-01-raco-vault-zotero-write-and-workflow-review.md) — Zotero/Obsidian 精确 Diff、重复项边界、审批和验证步骤
48. [RACO Zotero/Obsidian 真实写入验收](reports/2026-09-01-raco-zotero-obsidian-acceptance.md) — 20 篇入库、RACO 可恢复去重、26 个新增图谱节点和二次幂等复验
49. [RACO 双重分类、PDF 附件与版本管理计划](plans/2026-09-01-raco-dual-classification-pdf-versioning.md) — 两集合并存、PDF 版本幂等键、写入回执与失败边界
50. [RACO 双重分类与本地 PDF 附件验收](reports/2026-09-01-raco-dual-classification-pdf-acceptance.md) — 21/21 双重分类、20 份本地管理附件、PDF 版本哈希和云配额边界
51. [Promotion Authorization / Receipt v1 实施计划](plans/2026-09-01-promotion-authorization-receipt-v1.md) — exact-Diff 限时授权、PaperClean 最终校验和 saga 回执实施步骤
52. [Promotion Authorization / Receipt v1 验收](reports/2026-09-01-promotion-authorization-receipt-v1-acceptance.md) — 两仓离线契约、321 项回归、真实写入 0 与未覆盖边界
53. [自动去重与版本化整理设计](plans/2026-09-01-automatic-curation-design.md) — AI 自动判断、人工内容保护、整理版本链和低打扰交互
54. [Automatic Curation v1 实施计划](plans/2026-09-01-automatic-curation-v1.md) — fill-only 更新、AI 判重契约、不可变归档与 CLI 步骤
55. [Automatic Curation v1 验收](reports/2026-09-01-automatic-curation-v1-acceptance.md) — 331 项回归、v1/v2 版本链和真实写入 0 的边界
56. [PaperClean Research Workbench Plugin 设计](plans/2026-09-01-research-workbench-plugin-design.md) — Codex 日常对话 + Plugin/Skill + PaperClean CLI 的收敛架构
57. [Research Workbench Plugin v1 实施计划](plans/2026-09-01-research-workbench-plugin-v1.md) — 插件骨架、工作流策略契约、测试和文档同步步骤
58. [Research Workbench Plugin v1 验收](reports/2026-09-01-research-workbench-plugin-v1-acceptance.md) — Plugin/Skill 校验、回归证据与未安装/未真实写入边界
59. [多目标优化核心论文深读计划](plans/2026-09-02-multi-objective-core-paper-deep-reading.md) — RACO 与五个最近邻的本地全文证据、Obsidian 写入和图谱验收步骤
60. [多目标优化六篇核心论文深读](reports/2026-09-04-multi-objective-core-paper-deep-reading.md) — 方法层比较、理论/实验边界、更新后的研究假设和最小实验
61. [多目标优化六篇核心论文深读验收](reports/2026-09-04-multi-objective-core-paper-deep-reading-acceptance.md) — 6/6 本地全文、真实 Vault 写入、图谱幂等性和 334 项回归证据
62. [多目标优化 Vault 专题目录实施计划](plans/2026-09-04-multi-objective-vault-topic-layout.md) — 人可读专题层、机器图谱层、受管迁移和回退步骤
63. [多目标优化 Vault 专题目录迁移验收](reports/2026-09-04-multi-objective-vault-topic-layout-acceptance.md) — 2 篇综述、6 篇精读、3 个导航文档的真实迁移、哈希和幂等证据
64. [AC-RACO 可证明研究 Idea 与数学推导计划](plans/2026-09-05-raco-certified-idea-derivation.md) — 候选路线、证明边界、独立评审和完成标准
65. [AC-RACO 正式 Idea 卡](ideas/2026-09-05-anchor-certified-raco.md) — 锚点证书触发的低成本多目标无奖励对齐、最近邻和可证伪实验
66. [AC-RACO 数学推导记录](derivations/2026-09-05-ac-raco-mathematical-derivation.md) — 稳健 Gram、逐目标下降、RACO 型收敛、成本、随机误差接口与反例
67. [数学优化 Skill 安全审查](reports/2026-09-05-math-optimization-skill-vetting.md) — `math-optimization-game` 的固定版本、权限与质量边界
68. [AC-RACO 独立评审与修订回执](reports/2026-09-05-ac-raco-independent-review.md) — Major→Minor→确定性版本 Pass 的问题与修复证据
69. [RACO 更新颖 Idea 与微型实验计划](plans/2026-09-05-novel-raco-ideas-and-micro-experiments.md) — Trial-step、KCD 与主动目标获取三路线比较及验收门槛
70. [KCD-RACO 正式 Idea 卡](ideas/2026-09-05-kcd-raco-kernel-conflict-decomposition.md) — DPO 梯度核分解、谱误差证书、最近邻边界与小模型验证路线
71. [KCD-RACO CPU 微型实验](reports/2026-09-05-kcd-raco-micro-experiment.md) — 有限差分 DPO 梯度、系数代理反例、冲突 F1、KKT 残差、符号证书与真实 LLM 未覆盖边界
72. [KCD-RACO 独立评审与修订回执](reports/2026-09-05-kcd-raco-independent-review.md) — Major→Minor 的实验重构、新颖性降级与剩余真实模型边界
73. [KCD-RACO 冻结非线性特征头 Pilot](reports/2026-09-05-kcd-raco-frozen-head-pilot.md) — 多 seed 算子基准否定显式 full-kernel 加速，并将路线收缩到诊断与真实 TorchJD/LoRA 对比
74. [多目标四 Idea 候选赛计划](plans/2026-09-05-multi-objective-four-idea-tournament.md) — CAM、BS-RACO、CABS、SACR 的统一实验与淘汰标准
75. [多目标四 Idea 探索与微型实验](reports/2026-09-05-multi-objective-four-idea-tournament.md) — 强基线、敏感性网格、否定结果与去混杂下一步
76. [多目标四 Idea 独立评审与修订回执](reports/2026-09-05-multi-objective-four-idea-independent-review.md) — Major→Minor→Pass，明确当前不可宣称算法有效
77. [多目标四 Idea 验收](reports/2026-09-05-multi-objective-four-idea-acceptance.md) — 实验复现、全量回归、Obsidian apply/幂等及最终边界
78. [RACO/MGDA 故事优先优化计划](plans/2026-09-05-raco-mgda-story-first-optimization.md) — 从承诺、矛盾、优化对象、反例到证伪实验的两轮构思流程
79. [RACO/MGDA Idea 尝试台账](ideas/2026-09-05-raco-mgda-idea-attempt-ledger.md) — AC、KCD、CAM、SACR、BS、CABS、BM、PC 等路线的状态、失败原因与重启门槛
80. [BM-RACO Idea 卡](ideas/2026-09-05-bm-raco-budgeted-metric-alignment.md) — 固定系数预算与执行几何；因 dual gap 代价降级为消融
81. [BM-RACO 数学推导](derivations/2026-09-05-bm-raco-budgeted-metric-derivation.md) — RACO-optimal 泄漏族、固定 SPD trust region 与下降界
82. [PC-RACO 审计 Idea 卡](ideas/2026-09-05-pc-raco-preference-contract.md) — RACO correction-coefficient 审计和最小松弛证书
83. [PC-RACO 数学推导](derivations/2026-09-05-pc-raco-preference-contract-derivation.md) — 价值函数广义逆、凸性、最小性、硬契约与理论边界
84. [PC/BM CPU 微型实验](reports/2026-09-05-pc-raco-micro-experiment.md) — 9350 次求解、无界族、固定 SPD 反例、权重分层和否定性 BM 结果
85. [PC-RACO 独立评审](reports/2026-09-07-pc-raco-independent-review.md) — Major→Minor→Pass 与可接受主张边界
86. [PC-RACO 探索与 Obsidian 验收](reports/2026-09-07-pc-raco-acceptance.md) — 实验复现、全量测试、图谱 apply、导航哈希及后续门槛

## 项目定义类文档

| 文档 | 作用 | 状态 |
|---|---|---|
| [README.md](../README.md) | 项目入口：简介、核心原则、阶段进展、快速开始、命令、配置与路线图 | 已扩充 |
| [AGENTS.md](../AGENTS.md) | 规定基于外部项目文档开工、实施、验收和完工回写的强制流程 | 最新 |
| [problem.md](../problem.md) | 定义为什么做这个项目、解决什么用户问题和教学问题 | 已确认 |
| [spec.md](../spec.md) | 定义输入、输出、字段映射、模块和验收标准 | 已确认 |
| [HANDOFF.md](../HANDOFF.md) | 给主会话接手的当前状态、约束和下一步 | 最新 |
| [memory.md](../memory.md) | 历史记忆和决策索引, 不重复完整交接状态 | 已重构 |
| [docs/decisions.jsonl](decisions.jsonl) | 逐条记录决策状态、历史、是否被推翻 | 最新 |
| [项目进度展示.html](项目进度展示.html) | 面向展示的项目目标、系统流程、分阶段进展、关键证据、运行方式与路线图（浏览器直接打开） | 已新增 |
| [CHANGELOG.md](../CHANGELOG.md) | 稳定版本和未发布变更记录 | 已新增 |
| [CONTRIBUTING.md](../CONTRIBUTING.md) | main、feat/*、验证和发布规范 | 已新增 |

## Vault 专题模板

| 路径 | 作用 | 状态 |
|---|---|---|
| [docs/vault-topics/multi-objective/00-topic-home.md](vault-topics/multi-objective/00-topic-home.md) | 多目标优化专题首页的版本化源文档 | 已写入真实 Vault |
| [docs/vault-topics/multi-objective/30-ideas-index.md](vault-topics/multi-objective/30-ideas-index.md) | 多目标优化 Idea 索引 | 已写入真实 Vault |
| [docs/vault-topics/multi-objective/40-experiments-index.md](vault-topics/multi-objective/40-experiments-index.md) | 多目标优化实验索引 | 已写入真实 Vault |

## 技术路线与实施文档

| 文档 | 作用 | 状态 |
|---|---|---|
| [docs/mac-dev-environment.md](mac-dev-environment.md) | Mac / Conda / Python / 依赖 / LLM 与 Zotero 配置说明 | 已新增 |
| [docs/plans/2026-07-23-zotero-literature-system.md](plans/2026-07-23-zotero-literature-system.md) | 历史 MVP 实现计划, 已被真实 CSV / enhancement 主线替代 | 历史归档 |
| [docs/plans/2026-08-01-obsidian-vault-phase-1.md](plans/2026-08-01-obsidian-vault-phase-1.md) | Obsidian Markdown、MOC、JSON Canvas 阶段 1 | 已实施 |
| [docs/plans/2026-08-02-obsidian-incremental-sync-phase-2.md](plans/2026-08-02-obsidian-incremental-sync-phase-2.md) | Obsidian manifest、dry-run、合并与冲突阶段 2 | 已实施 |
| [docs/plans/2026-08-02-pyzotero-zotlit-phase-3.md](plans/2026-08-02-pyzotero-zotlit-phase-3.md) | Pyzotero 本地 API、ZotLit frontmatter 与 annotations 阶段 3 | 已实施 |
| [docs/plans/2026-08-02-zotero-annotation-index-fix.md](plans/2026-08-02-zotero-annotation-index-fix.md) | 修复 Local API annotation 索引并定向回归真实标注 | 已实施 |
| [docs/reports/2026-08-02-zotero-e2e-acceptance.md](reports/2026-08-02-zotero-e2e-acceptance.md) | 9 篇真实 Zotero 文献及 annotation 修复后的定向端到端验收证据 | 已通过，manual tag 待补测 |
| [docs/plans/2026-08-02-large-zotero-vault-acceptance.md](plans/2026-08-02-large-zotero-vault-acceptance.md) | 47 篇真实文献和 667 条 annotation 的隔离 Vault 扩容验收步骤 | 已实施 |
| [docs/reports/2026-08-02-large-zotero-vault-acceptance.md](reports/2026-08-02-large-zotero-vault-acceptance.md) | 较大规模真实同步、性能、幂等性、Canvas 与 manifest 证据 | 已通过，manual tag 待补测 |
| [docs/plans/2026-08-02-two-tier-paper-notes-design.md](plans/2026-08-02-two-tier-paper-notes-design.md) | 参考 paper-analyze 的阅读卡片与重点论文深度分析设计 | 已确认 |
| [docs/plans/2026-08-02-two-tier-paper-notes-implementation.md](plans/2026-08-02-two-tier-paper-notes-implementation.md) | annotation 聚合、paper_analysis 契约和真实 Vault 迁移 | 已实施 |
| [docs/plans/2026-08-02-paper-analyze-template-fidelity.md](plans/2026-08-02-paper-analyze-template-fidelity.md) | 合法 tags、HTML/LaTeX、无人工 comment 和五维评分一致性 | 已实施 |
| [docs/plans/2026-08-02-title-based-paper-filenames-design.md](plans/2026-08-02-title-based-paper-filenames-design.md) | 标题文件名、同名消歧与 human 区安全迁移 | 已实施 |
| [docs/plans/2026-08-02-openai-paper-analysis-phase-4.md](plans/2026-08-02-openai-paper-analysis-phase-4.md) | 单篇 PDF 证据、DeepSeek compatible JSON 分析与双门禁 | 已实施 |
| [docs/reports/2026-08-02-phase-4-deepseek-acceptance.md](reports/2026-08-02-phase-4-deepseek-acceptance.md) | frontmatter 迁移、两篇真实 PDF、Flash 用量成本与 Level 2 验收 | 已通过，2026-08-03 补充 |
| [docs/plans/2026-08-07-control-panel-and-zotero-ops-skill.md](plans/2026-08-07-control-panel-and-zotero-ops-skill.md) | Flask 交互面板、关键词词表/增强策略配置数据化、沉淀 zotero-ops skill | 已实施 |
| [docs/plans/2026-08-14-ai-field-enhancement.md](plans/2026-08-14-ai-field-enhancement.md) | AI 字段增强轨道：DeepSeek 批量推断、置信度门禁、图谱重要性着色、Zotero 写回 ai-generated 标注 | 已实施 |
| [docs/plans/2026-08-14-csv-archive-key-workflow.md](plans/2026-08-14-csv-archive-key-workflow.md) | 封存 CSV、build --local 走 Zotero Local API key 读入、tags 写回合并、面板默认源切 Local API | 已实施 |
| [docs/plans/2026-08-15-langgraph-research-cockpit-design.md](plans/2026-08-15-langgraph-research-cockpit-design.md) | LangGraph 总编排、Pydantic 契约、人工审批与长任务恢复设计 | 历史；实现已抽离 |
| [docs/plans/2026-08-15-research-cockpit-mvp-implementation.md](plans/2026-08-15-research-cockpit-mvp-implementation.md) | Research Cockpit MVP 纵向切片实施计划 | 历史；代码已抽离 |
| [docs/reports/2026-08-15-research-cockpit-mvp-acceptance.md](reports/2026-08-15-research-cockpit-mvp-acceptance.md) | 抽离前 LangGraph/SQLite 重启恢复、审批、API、前端和零真实写入验收 | 历史证据 |
| [docs/plans/2026-08-17-agent-facade-p0-p1.md](plans/2026-08-17-agent-facade-p0-p1.md) | Agent Facade P0+P1：统一 OperationEnvelope 机器接口、identity/promotion 纵向切片、审批绑定与幂等设计 | 已实施 |
| [docs/orchestrator-adapter-handoff.md](orchestrator-adapter-handoff.md) | 给总调度系统 ResearchOrchestrator 的 adapter 交接：操作清单、Envelope 契约、promotion 审批/幂等、退出码、安全边界、E2E 验收证据与接入步骤 | 已就绪 |
| [docs/research/2026-08-01-open-source-literature-landscape.md](research/2026-08-01-open-source-literature-landscape.md) | GitHub 开源生态、复用和许可证策略 | 已完成 |
| [docs/research/2026-08-14-ai-research-operating-system-landscape.md](research/2026-08-14-ai-research-operating-system-landscape.md) | AI 科研操作系统全链路蓝图、既有优秀实践、开源采用判断与分阶段路线 | 已完成调研，尚未转为实施 Spec |

## 讲义与教学材料

| 文档 | 作用 | 状态 |
|---|---|---|
| [第3周_讲义_Debug_Test_Diff与人工判断.v4-detailed.md](../第3周_讲义_Debug_Test_Diff与人工判断.v4-detailed.md) | 按参考 PPT 详细程度重写的第 3 周教案母稿, 每条规则含机制、失败原因、错误/正确写法、落地动作和 Zotero 项目承载 | 已新增 |
| [第3周_讲义_Debug_Test_Diff与人工判断.v3-before-test-harness.md](../第3周_讲义_Debug_Test_Diff与人工判断.v3-before-test-harness.md) | 当前第 3 周讲义 v3 主体 | 待继续改造 |
| [第3周_讲义问题诊断与改造范式.md](../第3周_讲义问题诊断与改造范式.md) | 指出现有讲义“带过点、不实际”的问题, 提出 Evidence Ladder | 已确认 |
| [debug-test-diff.md](../debug-test-diff.md) | Debug / Test / Diff 教学设计和练习素材清单 | 教学设计 |

## 代码与示例入口

| 路径 | 作用 | 状态 |
|---|---|---|
| [environment.yml](../environment.yml) | Conda 环境定义, 对齐 Mac 本地开发环境 | 已创建 |
| [pyproject.toml](../pyproject.toml) | Python 包配置, 支持 `src/` 布局和 editable install | 已创建 |
| [src/zotero_lit/__init__.py](../src/zotero_lit/__init__.py) | Python package 初始化 | 已创建 |
| [src/zotero_lit/model.py](../src/zotero_lit/model.py) | Warning / Decision / RawRecord / NormalizedRecord 数据模型 | 已创建 |
| [src/zotero_lit/loader.py](../src/zotero_lit/loader.py) | YAML 输入 loader | 已创建 |
| [src/zotero_lit/validator.py](../src/zotero_lit/validator.py) | DOI / 缺字段 / PDF 校验 | 已创建 |
| [src/zotero_lit/normalizer.py](../src/zotero_lit/normalizer.py) | DOI、作者、Zotero 字段规范化 | 已创建 |
| [src/zotero_lit/enhancer.py](../src/zotero_lit/enhancer.py) | 本地 deterministic enhancement: DOI/URL/ISSN/年份/重复 DOI 检查 | 已创建 |
| [src/zotero_lit/llm_advisor.py](../src/zotero_lit/llm_advisor.py) | 本地 LLM advisor stub, 只写入 `ai_suggestions` | 已创建 |
| [src/zotero_lit/ai_enhance.py](../src/zotero_lit/ai_enhance.py) | AI 字段增强轨道:DeepSeek 批量推断、置信度门禁、聚类描述、缓存 | 已新增 |
| [src/zotero_lit/classifier.py](../src/zotero_lit/classifier.py) | 规则主题分类 | 已创建 |
| [src/zotero_lit/build.py](../src/zotero_lit/build.py) | 本地 CLI pipeline 入口 | 已创建 |
| [src/zotero_lit/render_html.py](../src/zotero_lit/render_html.py) | HTML evidence dashboard, 支持 warning 筛选、creator 类型、CSV mapping 展示 | 已增强 |
| [src/zotero_lit/resolver.py](../src/zotero_lit/resolver.py) | External resolver, 支持显式 Crossref DOI 查询和 request/response 日志 | 已新增 |
| [src/zotero_lit/exporters/zotero_api.py](../src/zotero_lit/exporters/zotero_api.py) | Zotero Web API item payload 映射 | 已新增 |
| [src/zotero_lit/zotero_sync.py](../src/zotero_lit/zotero_sync.py) | Zotero sync dry-run/write + 按 Key 更新写回 + 回滚 CLI | 已新增 |
| [src/zotero_lit/obsidian/exporter.py](../src/zotero_lit/obsidian/exporter.py) | Obsidian Markdown、主题 MOC、关键词子核、去重与关系图谱分层导出；build_graph_color_groups() 图谱配色（canvas 已废弃） | 已新增 |
| [src/zotero_lit/obsidian/sync.py](../src/zotero_lit/obsidian/sync.py) | manifest、同步规划、人工区合并、冲突与原子写入 | 已新增 |
| [src/zotero_lit/obsidian/knowledge_graph.py](../src/zotero_lit/obsidian/knowledge_graph.py) | 审查后语义图谱 YAML loader、路径边界与实体/关系契约 | 已新增 |
| [src/zotero_lit/obsidian_sync.py](../src/zotero_lit/obsidian_sync.py) | 默认 dry-run 的 Obsidian 同步 CLI | 已新增 |
| [src/zotero_lit/zotero_local.py](../src/zotero_lit/zotero_local.py) | Pyzotero 只读本地 API adapter、附件/笔记/annotations 映射 | 已新增 |
| [src/zotero_lit/zotero_obsidian_sync.py](../src/zotero_lit/zotero_obsidian_sync.py) | Zotero 7 Local API → Obsidian 默认 dry-run CLI | 已新增 |
| [src/zotero_lit/panel.py](../src/zotero_lit/panel.py) | Flask 交互面板（配置四 tab 含 AI 增强/预览/build/sync/ai-enhance/summary API），console script `zotero-lit-panel` | 已新增 |
| [src/zotero_lit/panel_html.py](../src/zotero_lit/panel_html.py) | 面板单页前端（HTML+CSS+JS 字符串） | 已新增 |
| [src/zotero_lit/agent_api/](../src/zotero_lit/agent_api/) | Agent Facade：Pydantic v2 契约 + OperationEnvelope + capabilities/health/schema/library/identity/promotion/receipts/cli，console script `paperclean`（D046） | 已新增 |
| [.claude/skills/zotero-ops/SKILL.md](../.claude/skills/zotero-ops/SKILL.md) | Claude Code 操作系统 skill（`/zotero-ops`）：命令配方、配置 schema、标准工作流、禁区 | 已新增 |
| [examples/good/minimal.yaml](../examples/good/minimal.yaml) | 成功样例输入 | 已创建 |
| [examples/bad/invalid-doi.yaml](../examples/bad/invalid-doi.yaml) | 失败样例输入, 用于复现 invalid DOI / missing PDF | 已创建 |
| [examples/good/crossref-known.yaml](../examples/good/crossref-known.yaml) | 已知 Crossref DOI 样例, 用于小规模 external resolver 测试 | 已创建 |
| [examples/bad/missing-title.csv](../examples/bad/missing-title.csv) | CSV 失败样例:标题缺失 | 已创建 |
| [examples/bad/invalid-doi.csv](../examples/bad/invalid-doi.csv) | CSV 失败样例:非法 DOI | 已创建 |
| [examples/bad/duplicate-doi.csv](../examples/bad/duplicate-doi.csv) | CSV 失败样例:重复 DOI | 已创建 |
| [examples/bad/misaligned-row.csv](../examples/bad/misaligned-row.csv) | CSV 失败样例:行值多于表头 | 已创建 |
| [examples/bad/missing-core-columns.csv](../examples/bad/missing-core-columns.csv) | CSV 失败样例:缺核心列 | 已创建 |
| [config/topic_map.yaml](../config/topic_map.yaml) | 规则分类 topic → collection 映射 | 已创建 |
| [scripts/verify.sh](../scripts/verify.sh) | 本地一键验证:测试 + 构建样例 | 已创建 |
| [examples/good/zotero-export-sample.csv](../examples/good/zotero-export-sample.csv) | Zotero CSV 脱敏样例, 用于 CSV loader 测试 | 已创建 |
| [exercises/bad-diff/README.md](../exercises/bad-diff/README.md) | 第三讲 Diff Review 练习说明 | 已创建 |
| [exercises/bad-diff/patch.diff](../exercises/bad-diff/patch.diff) | 含硬编码、吞 warning、削弱测试的坏 Diff | 已创建 |

## 文档维护规则

- 所有 Agent 必须先遵守 [AGENTS.md](../AGENTS.md)；开工基于文档，完工回写文档。
- 新增需求、范围或验收标准: 优先更新 [spec.md](../spec.md)。
- 新增背景、用户痛点或教学目标: 优先更新 [problem.md](../problem.md)。
- 新增开发环境、依赖或密钥配置: 更新 [docs/mac-dev-environment.md](mac-dev-environment.md)。
- 新增执行任务列表: 放入 `docs/plans/`。
- 新增、完成、推翻或替代关键决策: 更新 [docs/decisions.jsonl](decisions.jsonl), 必要时同步 [memory.md](../memory.md) 的索引。
- 新增主会话交接信息: 更新 [HANDOFF.md](../HANDOFF.md)。
- 新增文档后, 必须同步更新本索引。

## 当前最小验收目标

```bash
conda run -n zotero-lit python -m pytest
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real  # key 读入全流水线（需 Zotero 运行）
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real_ai --ai-enhance-reuse  # AI 增强（读缓存零 API）
conda run -n zotero-lit python -m zotero_lit.build archives/我的文库.csv --out dist_archived_regression  # 归档回归
conda run -n zotero-lit python -m zotero_lit.panel  # 交互面板 http://127.0.0.1:8787
```

生成:

```text
dist_real/
  records.normalized.json
  zotero.csl.json
  evidence.json
  index.html
  summary.json
  obsidian/
    00 首页/
    10 文献/
    20 主题/
    30 关键词/
```

并且满足:

- 缺失字段不会被 AI 或程序补假。
- 分类决策有来源。
- warning 可在 evidence 和 HTML 中看到。
- summary 中能看到真实 Zotero CSV 的 warning 分布。
- evidence 中能看到 CSV column mapping / unmapped columns / missing core columns。
- summary 中能看到 deterministic enhancement 和 LLM stub suggestion 计数。
- 本地测试能覆盖 YAML loader、CSV loader、validator、normalizer、classifier、enhancer、LLM advisor stub、build pipeline。
- Zotero creator 列能保留类型: Author / Editor / Series Editor / Translator / Contributor / Book Author。
- CSV bad cases 能稳定产出 error / warning / input report。
- HTML evidence dashboard 能展示 warning filters、creator types、CSV column mapping、row format warnings。
- External resolver 默认关闭;显式开启时 request/response 日志进入 evidence,候选结果进入 `external_candidates`。
- 小规模联网测试已验证 Crossref 成功候选和 Crossref 404 响应日志;arXiv DOI 需要后续 fallback resolver。
- Zotero sync 默认 dry-run 生成写入计划;真实写入必须 `--sync-zotero --confirm-write`。
- Zotero 写回（`--update`）按 zotero_key 批量 PATCH 更新同一条目（不新建重复项），只写回增强字段 + 整理 tags；写回前落盘 `zotero.rollback.json`，`--rollback` 恢复。
- AI 字段增强（D036）默认关闭；`--ai-enhance` 付费调用 DeepSeek、`--ai-enhance-reuse` 读缓存零 API；AI 推断只补缺不覆盖事实，AI 摘要/元数据候选不写 fact，importance 驱动 Obsidian 图谱节点着色；写回 Zotero 带 `ai-generated` / `ai:<field>` 标注并走现有双重确认，AI 年份不写 date。
- 主工作流切 key（D037）：`build --local` 走 Zotero 7 Local API 读入跑全流水线产出 `records.normalized.json`，Web API `zotero_sync --update` 按 `zotero_key` 写回；tags 写回与库内现有 tags 合并（`merge_zotero_tags`）绝不整体替换；`我的文库.csv` 封存 `archives/` 仅回归。
- Obsidian exporter 只使用可信事实和已确认主题，生成内容具有确定性。
- Obsidian 关系图谱配色（D042）：build_graph_color_groups() 生成分层 + importance 的 colorGroups，apply 时合并写 `.obsidian/graph.json`（query 顺序即匹配优先级，用户分组保留在后），并删除 manifest 追踪过的废弃 `90 地图/*.canvas`。
- 真实 Vault 默认 dry-run；manifest 管理增量更新，conflict 零写入，stale 不删除。
- Zotero 7 Local API 只读接入；manual tags 可进入主题图，automatic tags 不进入。
- ZotLit 常用 frontmatter 与 PDF annotations 可确定性生成，human 区更新时保留。

## 后续重点

已完成第一版:

- DOI / URL / ISSN / date-year / duplicate DOI / 卷期页码字符串保留等事实字段增强。
- deterministic enhancement layer。
- 本地 LLM advisor stub, 只写入 `ai_suggestions` 或 evidence, 不覆盖事实字段。
- 对上述增强和 suggestion 写测试。

后续建议:

- 增加更多 Zotero 条目类型专用字段映射, 如会议、专利、法律、媒体类字段。
- 继续改进 HTML evidence dashboard 的组合筛选、record detail、field_sources / ai_suggestions 展示。
- 扩展 external resolver:优先 arXiv fallback,再做 Semantic Scholar、OpenAlex;设计 candidate promote / manual confirmation。
- 后续再评估 Zotero PDF attachment 上传、collection key 映射、PDF 解析和真实 LLM。
