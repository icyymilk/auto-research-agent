# 当前科研工作流全景

> **历史基线：** 本文记录 D053 之前的 ResearchOrchestrator 两仓方案。当前生产路线已改为 Codex 日常对话 + `paperclean-research-workbench` Plugin/Skill + PaperClean CLI；详见 `docs/plans/2026-09-01-research-workbench-plugin-design.md`。

日期：2026-09-01

## 一句话说明

我们的科研系统不是一个“全自动写论文机器人”，而是一条**证据可追溯、关键写入需确认、每一步可恢复**的研究流水线：Codex 负责理解问题和组织工作，ResearchOrchestrator 负责发现、筛选和流程状态，PaperClean 负责文献身份、Zotero/Obsidian 与安全写入，具体 Skill 负责深读、综述、Idea 和实验。

## 端到端流程

```text
研究问题
  ↓
公开检索与候选发现（arXiv + OpenReview）
  ↓
去重、证据合并与 Candidate Pool
  ↓
人工判断：保留 / 稍后看 / 排除
  ↓
PaperClean 身份查重与 Zotero/Obsidian 精确 Diff
  ↓
人工确认具体 Diff
  ↓
入库并 verify
  ↓
单篇深读 + 跨论文综述
  ↓
Obsidian 语义图谱与知识组织
  ↓
Idea 生成、新颖性检查与可证伪实验设计
  ↓
小规模 pilot → 正式实验 → 论文写作
```

这条链路的核心原则是：**发现可以自动，判断要留痕，真实写入要看 Diff，结论必须回到证据。**

## 各阶段怎么工作

### 1. 提出研究问题

先把问题压缩成四个要素：研究对象、核心矛盾、预期贡献、资源约束。以当前 RACO 方向为例：

- 研究对象：多目标 LLM direct alignment；
- 核心矛盾：不同目标的 preference gradients 相互冲突；
- 预期贡献：不用显式 reward model，也能找到尊重用户权重的 Pareto 改进方向；
- 资源约束：优先设计小模型、少目标、可做等成本比较的实验。

产物应是检索式、纳入标准和一页问题定义，而不是立刻开始训练。

### 2. 发现和筛选论文

ResearchOrchestrator 已经能够从 arXiv 与 OpenReview 做真实只读发现，保留 provider 原始证据，用确定性 identity 和 Reciprocal Rank Fusion 合并、排序，并把结果放入 Candidate Pool。用户可以逐篇标记 `keep / later / exclude`，刷新检索不会覆盖已有判断。

当前状态：**真实可用**。它已经通过真实 provider、缓存恢复、候选刷新和人工判断保持的验收。

注意：仓库内的 Codex Plugin 尚未安装到个人环境；现有 Web/服务可以工作，但“在任意新任务中自动触发完整 Plugin 流程”还没有完成前向验收。

### 3. 身份查重、入库和知识库同步

PaperClean 负责判断“一篇论文到底是不是库里已有的那篇”，优先使用 Zotero key、DOI、arXiv ID、规范化标题与首作者等确定性证据。候选进入真实库前必须先生成 Zotero/Vault 联合 Diff，用户确认后才能 apply，写完还要 verify。

安全顺序固定为：

```text
preview → 审核具体 Diff → apply → verify
```

Diff 变化后旧批准自动失效；重复执行会重新解析当前库状态，已存在的条目变为 skip。DOI 冲突或多重匹配不会自动覆盖。

当前状态分两部分：

- PaperClean 的 Zotero promotion preview/apply/verify 能力已经在隔离库真实验收；
- ResearchOrchestrator 当前只接到 `identity resolve + promotion preview`，总调度界面的 apply 仍关闭，因此跨仓的一键真实写入尚未开放。

我们前面导入“强化学习”集合的 21 篇论文，是在明确确认具体集合和数量后由底层安全流程完成的，不代表 ResearchOrchestrator 已经自动开放写入。

### 4. 单篇深读

重点论文走两级笔记：普通论文生成阅读卡片；真正关键的论文再做 PDF 原文核验、公式、关键图表、方法、实验、局限和五维评分。已有真实论文完成过 PDF、公式、图表裁剪与模型分析验收。

当前状态：**PaperClean/Skill 层可用，但尚未作为 ResearchOrchestrator 的正式 MCP adapter 接入**。因此现在可以由 Codex 调用具体技能完成深读，但还不是工作台里的全自动下一步。

### 5. 系统综述

综述不是论文摘要拼接，而是围绕一个研究问题完成：检索边界、结构化抽取、方法谱系、共识、分歧、研究空白、最近邻工作和引用表。当前 RACO 综述纳入 21 篇，已经形成数据层、标量化层、梯度层、参数子空间层和解码层五类冲突处理路线。

当前状态：**可用但由 Codex + Skill 编排**。综述结果已落盘，有方法和引用证据；ResearchOrchestrator 的产品 Spec 仍把综述列为后续模块。

### 6. Obsidian 知识图谱

知识图谱采用轻量的 episode–entity–fact 思路：综述、指南或 Idea 是来源 episode；problem、method、experiment、idea 是实体；关系携带来源和时间。它用于解释“哪个问题由什么方法处理、证据来自哪里”，不是把所有相似词强行连线。

当前状态：**真实可用**。Agent 信用分配方向已经完成 19 个图谱节点的首次写入和二次幂等验证。RACO 方向的图谱尚未生成和写入，需要先确定精选文献集合，再走 preview → 确认 → apply → verify。

### 7. Idea 生成

Idea 从“最近邻工作 + 明确缺口 + 可证伪实验”产生，不能只做模块拼接。标准卡片至少包含：一句话贡献、与最近邻差异、机制假设、最小实验、基线、评价指标、失败条件和资源预算。

当前状态：**可用但由 Codex + Skill 编排**。长时程信用分配方向已经选定 SABCA 并写入 Idea 库；RACO 当前有三个候选切口：Noisy-RACO、Prompt-Adaptive RACO、Data-consistent RACO，尚未选定正式主线。

### 8. 实验

实验应分两阶段：先做便宜的离线或小模型 pilot，验证机制是否存在；只有通过可证伪条件，才进入在线训练或大模型扩展。每次实验都应固定数据、baseline、随机种子、预算和失败判据，并保留运行记录。

当前状态：**实验规划与追踪可做，自动 GPU 执行尚未形成稳定端到端验收**。不能把“已有 experiment-runner Skill”描述成已跑通当前研究方向。

### 9. 写作和汇报

写作以已核验的文献笔记、综述、Idea 卡和实验结果为输入。先写研究问题与差异，再写方法；不允许把 AI 建议、未核验摘要或预期结果当成事实。导师沟通应围绕“问题—最近邻—缺口—最小实验—需要导师判断”展开。

当前状态：有写作 Skill 和已有素材，但 RACO 尚未进入正式实验，因此现在最合适的产物是选题说明、related work 草稿和实验设计，而不是完整论文。

## 系统分工

| 组件 | 负责什么 | 不负责什么 |
|---|---|---|
| Codex | 理解意图、选工具、综合论文、提出研究判断 | 不绕过写入门禁，不把猜测变成事实 |
| ResearchOrchestrator | 发现、Candidate Pool、人工判断、状态恢复、调用 adapter | 当前不执行真实 Zotero/Obsidian apply，不承担深读/综述/Idea 的完整实现 |
| PaperClean | 文献身份、可信元数据、Zotero/Obsidian、Diff、apply/verify、回滚证据 | 不做高层科研规划，不保存总编排状态 |
| Zotero | 文献条目、集合、PDF、标注的事实库 | 不承担研究论证和 Idea 管理 |
| Obsidian | 阅读笔记、综述、知识图谱、Idea 和人工思考空间 | 不作为未经核验元数据的事实源 |
| 专项 Skills | 论文发现、深读、综述、Idea、实验、写作的方法流程 | Skill 本身不是审批，也不自动获得真实写权限 |

## 当前真实进度

| 研究线 | 文献 | 知识组织 | Idea | 实验 |
|---|---|---|---|---|
| 长时程 Agent 信用分配 | 23 篇核心语料；其中 21 篇已导入“强化学习”集合，2 篇复用 | 19 个语义图谱节点已写入并幂等验证 | SABCA 已正式入 Idea 库 | 尚未启动；建议先做离线 credit correctness–cost pilot |
| RACO / 冲突目标无奖励对齐 | 1 篇锚点 + 20 篇 arXiv 相关工作，系统综述已完成 | 尚未写 RACO 图谱 | 3 个候选切口，未正式选定 | 尚未启动；应先深读 7 篇 A 级最近邻 |

## 现在最合理的下一步

1. 先深读 RACO、GAPO、OrthAlign、PAMA、CTWA、SIPO、Reward Consistency 七篇，补齐算法公式、每步梯度/显存成本和实验设置。
2. 向作者或通过论文页面补齐 RACO 的 arXiv ID、版本和发布日期，避免引用与入库身份不完整。
3. 在三个切口中优先做 **Data-consistent RACO** 的最小实验：先统计真实冲突样本比例，再只对冲突样本启用裁剪，验证性能—成本前沿。
4. 精选确认后，再把 RACO 核心文献写入 Zotero 并生成 Obsidian 图谱；不要默认导入全部 20 篇。
5. 只有小模型 pilot 证明机制成立，再决定是否投入完整在线训练。

## 一条必须记住的边界

“系统里有这个模块”不等于“这条链路已经自动打通”。目前发现、筛选、身份查重、预览和底层安全写入都已分别验收；但从 ResearchOrchestrator 一键贯通深读、综述、Idea、实验和真实入库仍是后续工作。现在的正确用法，是由 Codex 调度已成熟模块，并在每个高影响节点保留人工判断。
