# 科研工作流架构评审

> **历史评审：** 本报告评审的是 D053 之前的 ResearchOrchestrator 两仓架构。其问题证据仍保留，但“继续扩建独立编排器”的建议已由 Codex 日常对话 + Plugin/Skill 路线替代。

日期：2026-09-01

## 结论

当前架构的方向是正确的：Codex 做高层判断、ResearchOrchestrator 保存流程状态、PaperClean 管理可信文献事实和安全副作用，模块之间通过 CLI/JSON 契约隔离。这种分工能防止“一个 Agent 同时做检索、判断和写库”造成不可审计的错误。

但当前系统仍是**多个已验收模块的人工编排组合**，还不是一条状态一致的端到端科研流水线。最大问题不是缺少更多 AI 功能，而是缺少一个贯穿 Candidate、Zotero item、Obsidian note、Review evidence、Idea 和 Experiment 的统一研究对象与可追溯状态。若现在直接扩展自动实验或自动写作，会放大状态漂移和证据断链。

## 评审范围与依据

本评审核对：

- PaperClean `AGENTS.md`、`spec.md`、`HANDOFF.md`、D038/D039/D041/D046–D049；
- PaperClean Agent Facade 与 ResearchOrchestrator adapter 交接；
- ResearchOrchestrator 当前 `spec.md`、`HANDOFF.md`、系统架构和验收报告；
- 当前 Zotero/Obsidian 的真实能力记录；
- RACO 与 Agent 信用分配两条实际研究任务的执行过程。

评审关注正确性、状态一致性、证据可追溯性、人工门禁、失败恢复和操作成本，不评估多用户或商业化扩展。

## 做得好的地方

1. **职责边界清楚**：PaperClean 不承担高层规划，ResearchOrchestrator 不 import PaperClean 内部实现，减少了隐式耦合。
2. **高影响操作有硬门禁**：preview、artifact hash、apply、verify 和回滚证据比“Agent 说已经写入”可靠得多。
3. **Candidate 判断可撤销且保留历史**：`keep / later / exclude` 与真正写入审批分开，是合理的人机交互设计。
4. **身份解析偏保守**：DOI 冲突、多重命中和弱模糊匹配不自动合并，符合科研资料库的容错要求。
5. **真实能力与模拟能力基本区分**：报告会记录 `real_writes=0`、隔离库验收和未覆盖项，没有把测试通过包装成真实全链路通过。
6. **Obsidian 人工内容保护较完善**：generated/human 边界、manifest、冲突零写入和图谱专用同步能降低误覆盖风险。

## 主要问题

### P0：跨仓真实写入门禁语义尚未统一

**现象**：PaperClean 文档将 `promotion.apply/verify` 标记为可用并完成隔离库 E2E；ResearchOrchestrator 当前 Spec 仍规定 `apply_enabled=false`、批准后只记录 preview receipt。ResearchOrchestrator 的风险清单也明确指出，在开放 apply 前需要统一 artifact-hash approval 与 `--confirm-write/--confirm-tags` 的语义。

**风险**：同一个“确认”在两个系统里可能分别表示“确认预览”和“授权真实写入”。如果直接接通，可能出现双重确认重复、审批对象不一致，或 UI 显示已批准但底层仍拒绝写入。

**建议**：定义唯一的 `WriteAuthorization` 契约，至少包含 target、artifact_hash、允许的 action、是否允许 tags、过期条件和操作者；ResearchOrchestrator 只传授权对象，PaperClean 继续做最终强制校验。完成一组跨仓真实 E2E 后再开启 UI apply。

### P1：没有贯穿全流程的 Research Object

**现象**：候选状态在 Candidate Pool，流程恢复在 LangGraph checkpoint，文献事实在 Zotero，笔记和图谱在 Obsidian，综述/Idea 以 Markdown 保存，实验状态又准备放到另一套追踪中。各系统都有合理局部状态，但没有稳定对象把它们连接起来。

**风险**：同一论文被不同阶段用标题、arXiv ID、Zotero key 或文件路径引用；论文重命名、去重或版本更新后，下游 Review/Idea 很难判断自己依赖的是哪个版本。当前 RACO 任务已经展示了这种问题：锚点只有题名/作者/摘要，没有可验证 arXiv ID，却已经进入综述推理。

**建议**：新增版本化 `ResearchObject` 或 `EvidenceItem` 契约，以 canonical paper identity 为根，显式保存 candidate_id、Zotero key、Obsidian path、source snapshot hash、分析状态和下游引用。不要建立第二套文献事实库，只保存跨系统引用和版本哈希。

### P1：Evidence Set 与 Idea Context Snapshot 尚未实现

**现象**：ResearchOrchestrator 已将 Evidence Set 和不可变 Idea Context Snapshot 列为下一步，但当前 Idea 主要从可变 Markdown/聊天综合产生。

**风险**：论文笔记或综述更新后，无法准确复现“当时为什么提出这个 Idea”；新颖性判断、实验假设和失败条件可能在后续编辑中漂移。

**建议**：每次生成或接受 Idea 时冻结一个 manifest：论文 canonical IDs、版本、证据片段、综述 hash、生成时间和未验证声明。Idea 卡引用 snapshot ID；更新证据时产生新 snapshot，不覆盖旧版本。

### P1：真实任务可以绕过 Candidate Pool，进度状态会分叉

**现象**：RACO 和 Agent 信用分配两条任务由 Codex + Skills 直接检索、整理并写入；ResearchOrchestrator 的 Candidate Pool 并不知道这些人工编排结果。

**风险**：工作台会显示未筛选或未入库，而 Zotero/Obsidian 已经存在真实成果；反过来，Candidate Pool 的 `keep` 也不代表已进入综述。用户查询“当前进度”时会得到不完整答案。

**建议**：增加低风险的 `ingest external research event` 接口，把外部完成的 discover/screen/analyze/review/idea/write receipt 作为追加事件写入 ResearchOrchestrator。只同步状态引用和 receipt，不复制全文。

### P1：Zotero 标签与主题词缺少规范化治理

**现象**：真实库同时存在 `Reinforcement learning`、`Reinforcement Learning`、`reinforcement learning`、`reinforcement-learning` 等标签变体；类似问题也出现在 LLM/MCTS 主题，虽然 Obsidian exporter 已有局部别名归一。

**风险**：检索、统计和图谱聚类被同义词拆分；如果 AI 写回 tags，会继续累积变体。

**建议**：把规范词表提升为共享、版本化的 `TopicVocabulary`，写回前生成 rename/merge preview。不要自动删除历史标签；先提供只读影响分析，再对具体集合逐批确认。

### P2：Zotero 与 Obsidian 不是一个原子事务

**现象**：PaperClean promotion 的 VaultDiff 目前只规划路径，真实 Vault 写入仍走另一条同步流程。

**风险**：Zotero 写入成功而 Vault 失败，或 Vault 已更新而 Zotero 未写，导致短期分裂。重试时如果只看编排 checkpoint，可能重复执行其中一边。

**建议**：不要追求分布式强事务；采用 saga/receipt 模式。先写 Zotero并 verify，再写 Vault 并 verify，最终生成包含两侧 receipt 的 `PromotionBundleReceipt`。中途失败时状态明确为 `partially_applied`，恢复动作由当前事实决定。

### P2：深读、综述、Idea 和实验没有正式状态契约

**现象**：这些能力已有 Skill 或人工成功案例，但 ResearchOrchestrator Spec 明确尚未接入。现在主要用 Markdown 约定 `discovered/analyzed/validated/in-experiment`。

**风险**：不同 Skill 对“已分析”“已验证”的定义不一致；一篇只有摘要综述的论文可能被当成全文深读，Idea 的“validated”也可能只是新颖性初查。

**建议**：先定义最小状态机和完成证据：

```text
discovered → screened → promoted → abstract_reviewed
→ fulltext_verified → included_in_review
→ idea_draft → idea_accepted → pilot_planned
→ pilot_running → pilot_evaluated
```

每次跃迁要求对应 receipt 或 artifact hash；状态名称不应由 LLM 自由生成。

### P2：实验闭环缺少可复现性门禁

**现象**：实验规划和 Skill 已存在，但当前研究方向尚无稳定的自动 GPU E2E。

**风险**：如果先追求自动训练，数据版本、代码 commit、模型、配置、随机种子、成本和判废规则可能分散在日志中，实验结果无法可靠回写 Idea。

**建议**：实验执行前先定义 `ExperimentSpec` 和 `ExperimentReceipt`；第一阶段只支持离线、小模型 pilot。结果只有在数据/代码/config hash、关键指标和失败条件齐全时才能从 `pilot_running` 变为 `pilot_evaluated`。

### P3：Plugin 尚未完成个人环境前向验收

**现象**：ResearchOrchestrator 仓库内 Plugin/Skill 已验证，但尚未安装到个人 Codex 环境。

**风险**：当前任务可以由熟悉仓库的 Agent 手动完成，但新任务不一定自动选择正确工具或读取正确状态。

**建议**：在不开放写入的前提下先安装并验收只读 Plugin：新建任务、触发论文筛选、读取 Candidate Pool、生成 promotion preview。把真实触发证据作为下一阶段门槛。

## 推荐整改顺序

```text
1. 统一 WriteAuthorization（P0）
2. 定义 ResearchObject + 状态机（P1/P2）
3. 实现 Evidence Set / Idea Snapshot（P1）
4. 接收外部 research events，消除状态分叉（P1）
5. 用 PromotionBundleReceipt 串联 Zotero/Vault（P2）
6. 接入单篇深读与综述 adapter（P2）
7. 建立离线 pilot 的 ExperimentSpec/Receipt（P2）
8. 最后再开放自动 GPU 与论文写作链路
```

## 建议的下一个纵向切片

不要直接做“从检索到实验全自动”。最合适的下一条纵向切片是：

```text
已保留 Candidate
→ PaperClean promotion preview
→ 唯一 WriteAuthorization
→ Zotero apply + verify
→ Vault note apply + verify
→ PromotionBundleReceipt
→ ResearchOrchestrator 状态变为 promoted
```

它能一次解决最危险的审批语义、跨库状态和 receipt 问题；完成后，深读/综述/Idea 才有稳定输入。

## 最终评价

当前系统适合“人主导、Agent 加速”的研究方式，安全性和局部可验证性明显强于一般自动科研 Demo。短板是全局状态与证据链，而不是模型能力。近期应优先把已经真实跑过的人工编排过程固化成少量稳定契约，暂缓增加新的自动化阶段。
