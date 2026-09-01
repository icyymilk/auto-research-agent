# 文献综述：面向长时程 LLM Agent 的计算高效信用分配

**日期**：2026-08-31
**主题**：Compute-Efficient Credit Assignment for Long-Horizon LLM Agents
**核心语料**：22 篇方法/实证论文 + 1 篇系统综述
**引用格式**：APA 7（arXiv/会议原始页面）

## Executive Summary

长时程 LLM Agent 的信用分配已经从“把终局 reward 广播给整条轨迹”快速发展为以环境 turn、工具调用或状态转移为最小单位的局部信用估计。2025 年的主线是显式 PRM/critic、密集逐 turn reward 和基于重复状态的组内相对优势；2026 年进一步出现第一不可恢复错误定位、hindsight、自监督 belief/outcome potential、冻结参考模型的 TD 信号、solver teacher 和 transition rubric。补充检索还揭示两个不能忽略的边界：成功轨迹稀缺会让 anchor-based credit 在训练早期失效，跨 session memory mutation 会破坏 GRPO 的“同一有效环境”比较前提。小模型研究是可行的：核心文献覆盖 0.5B、0.6B、1.5B、3B、4B 与 7B，且 1.5B–4B 上已有清晰增益。真正仍未解决的问题不是“能否给每一步一个分数”，而是：在相同环境调用、生成 token、GPU-hour 和恢复能力假设下，哪种局部信号以最低成本最准确地识别关键动作；现有论文在这方面的统一比较仍很不足。最值得开展的课题是 **预算匹配的自适应信用分配**：只在信息增益或失败风险高的 turn 使用额外 scoring/branching，并联合报告成功率、信用定位准确率与计算成本。

## 1. 方法与证据边界

### 1.1 检索过程

按 SkillHub 的 ByteDance DeerFlow `systematic-literature-review` 工作流，主查询于 2026-08-31 使用：

- 查询词：`agent credit assignment`
- arXiv 类别：`cs.AI`
- 时间窗：2023-08-31 至 2026-08-31
- 排序：relevance
- 上限：20

该精确短语查询只命中 [COSAC](https://arxiv.org/abs/2604.17693)。这不是领域只有一篇论文，而是术语尚未统一：相关论文使用 process reward、turn-level advantage、step-wise progress、hindsight、error localization、belief consistency 等不同表述。遵循 skill 的“一次主查询、不改词反复抓取、不拿弱相关论文填数”规则，本报告将 COSAC 标为“主查询命中”；其余论文来自附件点名工作、原始标题检索、相邻方法追溯与 2026 年系统综述的交叉核验。2026-08-31 的增量检索新增六篇边界文献：最新的 TRCA、ABSeeker，跨 session 的 Memory-R2，层次化 HiPER，正式发表于 ICML 2025 的 VinePPO，以及 ICML 2026 的 horizon-length 控制实验。

### 1.2 纳入标准

纳入同时满足以下条件的工作：

1. 对多 turn LLM Agent、工具交互 Agent 或顺序多 Agent 明确讨论 credit assignment；
2. 提供可核验的局部奖励、优势估计、失败定位或轨迹分解机制；
3. 在论文原始页面或正式会议 PDF 中能核验方法和实验边界；
4. 与“减少 rollout / scorer / critic 成本”或“小模型研究可行性”直接相关。

### 1.3 局限

这是一份**可追溯的范围综述**，不是声称全召回的 PRISMA 系统综述：主检索仅覆盖 arXiv `cs.AI` 的一个精确短语，后续补充使用标题与术语族检索。大部分 2026 工作仍是预印本；不同论文的任务、成功指标、rollout 数和训练预算差异很大，因此本文不构造跨论文 SOTA 排行榜。数值只用于说明同一论文内部的对照，不应直接横向排名。

## 2. 问题为什么在 Agent 中更难

推理 RL 的轨迹通常在一个静态上下文内展开，而 Agent RL 还包含环境转移。终局回报 $R(\tau)$ 被直接广播时，同一失败轨迹中“早期正确搜索—中期有效工具调用—最后错误决策”会共享负优势；反之，成功轨迹中的偶然或冗余动作也被正向强化。

2026 年系统综述将该问题扩展为 69 篇语料，并指出 Agent 场景至少新增六类识别障碍：随机环境转移、部分可观测、有限或不忠实的状态恢复、异质动作、不可验证的中间状态，以及多智能体耦合（Zhang, 2026）。这意味着所谓“step credit”并非天然的因果贡献：它通常只是特定恢复协议、参考模型、critic、solver 或状态分组假设下的估计量。

## 3. 方法谱系

### 3.1 轨迹级基线与训练稳定化

RAGEN/StarPO 仍把完整 return 广播到轨迹 token，但系统展示了长时程训练的 Echo Trap：reward variance cliff、gradient spike、策略坍缩，以及 outcome reward 提高任务分数却不产生可靠 reasoning。它的重要性在于给出负面基准：没有细粒度信号时，更多 rollout 不一定解决 credit 问题；数据多样性、on-policy 新鲜度和适中的交互粒度同样关键。

### 3.2 显式 PRM / critic

- **AgentPRM 2025**：用每个 state-action 后的 Monte Carlo 未来回报拟合 $Q^\pi(s,a)$。优点是信号语义直接；缺点是 rollout 多、会 reward hacking，且需独立 PRM。
- **SWEET-RL**：critic 访问 reference code/webpage 等训练时特权信息，再给 actor 逐 turn advantage。效果强，但成本与适用前提都高。
- **AgentPRM 2025/26 新版**：将“promise”（未来成功概率）与“progress”（相邻 Q 差）联合训练，用 TD+GAE 替代每个状态的 Monte Carlo continuation；这是把昂贵环境采样摊销到一个可复用模型的路线。

该族的本质取舍是：用独立模型的训练、部署和分布外误差，换取推理时可复用的 dense score。

### 3.3 无 critic 的组内相对信用

- **GiGPO** 同时计算 trajectory-level macro advantage 与重复 anchor state 上的 micro advantage，无额外 rollout、显存与 GRPO 相同。
- **SHADOW** 进一步区分动态一致/不一致状态，以 TD residual + GAE 构造局部信用；1.5B 和 7B 上都显著优于 GiGPO。

这一路线最接近“免费午餐”，但免费来自环境结构：必须能跨轨迹找到同一或可靠相似状态。SHADOW 还要求无噪声可哈希观测与确定性动力学；开放网页、GUI 或连续环境中这一假设很可能失效。

### 3.4 Hindsight 与失败定位

- **HCAPO** 用同一 LLM 看到最终状态后，对已发生动作做 teacher-forced hindsight audit，无额外环境 rollout但增加约 8.3% scoring 时间。
- **ELPO** 用二分 suffix rollout 定位第一不可恢复错误，再做层次优势与更强纠错 clipping。它的失败定义最清楚，但“不可恢复”只是当前策略、解码和有限分支预算下的经验判断。

二者代表两端：HCAPO 用便宜但可能有自评偏差的模型内信号；ELPO 用更接近行为反事实的真实环境分支，但占用 rollout budget。

### 3.5 潜势差、belief 与外部结构

2026 年的共同趋势不是预测绝对分数，而是估计“动作前后潜势变化”：

- **SIOP**：最终答案聚类形成潜在 outcome states，相邻 prefix 对可靠 outcome 的支持变化形成 reward；无 gold verifier，但仍使用 NLI 模型并产生约 23% 额外 wall-clock。
- **ReBel**：结构化 belief 与后续 observation 的一致性形成 dense reward，并可延迟回填；1.5B 结果强，但需要人工谓词 schema 与 observability mask。
- **TRACE**：冻结参考模型对 gold answer 的 log-probability gap 作为状态值，TD 差作为工具 turn reward；不做 continuation，却需每个 prefix scoring。
- **CAST**：领域 solver 的 cost-to-go 差是 turn advantage，查询成本极低且信号准确，但依赖可用 solver。
- **TCPO**：从逐 turn verifier score 中分离 retrospective、delayed hindsight 与选择性 fixed-history counterfactual credit；计算增量小，但适用于每轮可验证的 refinement，而不等同于百步开放 Agent。

### 3.6 多智能体邻近路线

COSAC 针对固定顺序协作团队，以岭回归拟合加性逐 Agent reward，再用 policy-side fictitious continuation 估计 SeqAU 反事实优势。它在 4 个 Qwen3-0.6B Agent 的 ARC 上验证了低环境成本信用分配，但研究对象是“哪个 Agent 应负责”，不是“单 Agent 的哪一步首先使轨迹不可恢复”。它适合作为便宜反事实估计的结构启发，不应被当作单 Agent long-horizon SOTA。

### 3.7 最新边界：rubric、memory 与 horizon reduction

- **TRCA** 不等待成功轨迹形成 anchor，而是按 Evidence、Execution、Invalidity 三类 rubric 评价动作导致的 transition，并区分局部基础质量与首次覆盖条件的 breakthrough reward。它直接针对训练早期成功样本稀缺，但把成本转移到 transition judge/rubric 设计；“无 learned evaluator”不代表无评估推理成本。
- **Memory-R2** 指出 memory write/update/delete 会让不同 rollout 进入不同的后续有效环境，因此直接做 trajectory-level group comparison 并不公平。LoGo-GRPO 从同一中间 memory state 做局部 rerollout，再与全局目标结合。它把 restore fidelity 从实现细节提升为 credit estimator 的识别条件。
- **VinePPO** 在 MATH/GSM8K 上证明常规 value network 对替代步骤的排序可能接近随机，转而用语言环境中可分支的 Monte Carlo continuation 获得更准确的 Q 估计。它不是工具 Agent 方法，但构成 ELPO/选择性 branching 的直接方法学前身，并提醒“省 critic”不等于“省 rollout”。
- **Horizon-length study** 在保持决策规则和推理结构不变时，只增加所需动作数，仍观察到探索和 credit 引起的训练不稳定；高层动作与 subgoal 等 horizon reduction 能改善稳定性，并出现从短 horizon 向长 horizon 泛化。因而信用分配算法应与“缩短有效 horizon”的表示/动作设计联合比较。
- **ABSeeker/ABC** 从 gold answer 反向恢复中间 clues，再按 clue 对每个搜索 step 打分，可同时给失败轨迹中的有用动作正信用；4B 结果强化了小模型可行性，但局限于答案已知且 clue 可回溯的搜索任务。
- **HiPER** 显式分离 planner 与 executor，并在 subgoal 与 action 两层做 hierarchical advantage estimation。它说明 horizon reduction 与 credit 可以统一建模，也意味着“只加一个 subgoal 层”本身已不再是新颖 Idea。

## 4. 核心方法横向比较

| 方法 | 最小粒度 | 局部信号来源 | Learned critic | 额外真实环境分支 | 主要前提/隐性成本 |
|---|---|---|---:|---:|---|
| StarPO | trajectory | 终局 return | 可选 | 同题 16 完整 rollout | 信号粗；主要处理稳定性 |
| AgentPRM 2025 | step | MC $Q(s,a)$ | 是 | 大量 | PRM 分布覆盖、reward hacking |
| SWEET-RL | turn | 特权信息 critic | 是 | 离线数据 | reference solution、同量级 critic |
| GiGPO | episode+step | 重复 anchor state 组内比较 | 否 | 否 | 状态可重复/可匹配 |
| Dense MT-PPO | turn | 环境/judge dense reward | 是 | 否 | 120B judge + gold；局部目标偏移 |
| SHADOW | step | 动力学一致分组 + TD/GAE | 否 | 否 | 确定性、可哈希无噪声观测 |
| AgentPRM TD | step | promise + progress | 是 | 标注用完整 rollout | bootstrap bias、PRM 部署 |
| HCAPO | step | actor hindsight audit | 否 | 否 | 最终状态特权、自评偏差、+8.3% |
| ELPO | first failure/step | suffix 恢复测试 | 否 | 是，固定总预算内 | 恢复协议、低成功率误判 |
| SIOP | turn | outcome cluster potential | 否 | 无分支；需 group rollout | NLI 与逐 prefix scoring，+23% |
| ReBel | turn | belief-observation consistency | 否 | 否 | 人工 predicate/schema |
| TRACE | tool turn | gold-answer log-ratio TD | 否 | 否 | gold answer + reference scorer |
| CAST | turn | solver cost-to-go 差 | 否 | 否 | 必须有可靠 solver/value |
| TCPO | refinement turn | verifier score-to-credit | 否 | 选择性单步 alternatives | 每 turn verifier；短 refinement horizon |
| COSAC | per agent | 加性回归 + fictitious continuation | 否 | 否 | 固定顺序团队、加性 surrogate |
| TRCA | transition | Evidence/Execution/Invalidity rubric | 否 | 否 | rubric judge 成本与任务适配 |
| Memory-R2 | memory operation | 同 state 局部 rerollout + 全局 return | 否 | 是 | memory state 可恢复；局部分支成本 |
| VinePPO | reasoning step | MC continuation $Q$ | 否 | 是 | continuation 昂贵；非工具环境 |
| Horizon reduction | effective horizon | 高层动作/subgoal 后的 terminal return | 否 | 否 | 改变任务接口，非纯 credit estimator |
| ABSeeker/ABC | search step | gold answer 反推 clue 后逐步匹配 | 否 | 否 | gold answer、clue recovery/judge 成本 |
| HiPER | subgoal+action | hierarchical advantage estimation | 是 | 否 | planner/executor 两层策略与任务分解 |

## 5. 跨论文共识与分歧

### 5.1 共识

1. **turn/tool boundary 是当前最实用的粒度。** 逐 token 归因过细且缺乏环境语义，整轨迹广播又过粗；多数方法先估计 turn credit，再广播到 turn 内 token。
2. **局部变化比绝对状态分数更接近 credit。** TRACE、SIOP、CAST、AgentPRM progress 和 TCPO 都把 score/value/potential 的相邻差分视为动作贡献。
3. **小模型足以研究机制。** 文献覆盖 Qwen2.5-0.5B、Qwen3-0.6B、Qwen2.5-1.5B、Llama/Qwen 3B、Qwen3-4B 和 7B；尤其 GiGPO、SHADOW、ReBel、HCAPO 已在 1.5B 给出明显信号。
4. **rollout 质量与分布比单次模型规模更关键。** RAGEN 强调 fresh on-policy data、初始状态多样性与 reward variance；ELPO、TCPO则把额外计算只投给 informative failures/high-surprisal turns。
5. **更细粒度不等于更好。** 如果局部 reward 与最终 return 不一致，会出现 shortcut 或局部过优化；MT-PPO 的 naïve turn decomposition 已显示明显退化。
6. **有效 horizon 本身是可干预变量。** 控制实验显示，即便推理规则不变，仅增加动作链长度也会使训练不稳；先压缩动作或分解子目标，可能比为每个原子动作设计更复杂的 credit 更划算。

### 5.2 分歧

1. **critic 是否值得。** AgentPRM/SWEET-RL 认为可摊销的 critic 能提供强信号；GiGPO/SHADOW/TRACE 则避免 critic 的训练和漂移。RAGEN 进一步显示 critic 在不同随机性环境中可能稳定训练，也可能因 value estimation 更差而拖累性能。
2. **反事实是否必须真实执行。** ELPO 依靠环境 suffix rollout，COSAC 只做 policy-side fictitious continuation，HCAPO 用模型 hindsight scoring；三者估计的并非同一因果量。
3. **“无 verifier”定义含混。** SIOP 无任务 gold verifier但用 NLI，ReBel 无 learned judge但用领域 predicate，TRACE 用 gold target，CAST 用 solver。真正该比较的是监督结构的构建与运行总成本。
4. **任务成功是否代表 reasoning 改善。** 大部分工作只测 success/EM；RAGEN 的证据说明 outcome RL 可能同时提高分数并让 reasoning 变浅或幻觉化。
5. **训练早期如何启动。** GiGPO/SHADOW 需要可比较 anchor，TRCA 则能从失败 transition 启动但依赖 rubric judgment；现有工作缺少按成功率阶段切换 estimator 的统一研究。

## 6. 对附件结论的核验

### 6.1 成立的部分

- **1.5B–4B 是合理主实验档。** GiGPO/SHADOW/ReBel/HCAPO覆盖 1.5B，AgentPRM 覆盖 3B，ELPO/TRACE/CAST覆盖 4B。
- **Agent RL 的主要成本常是 rollout/环境交互，不只是模型能否装入显存。** AgentPRM 的 MC 标注、MT-GRPO 的分支树、ELPO 的 suffix branching 都直接支持这一判断。
- **“更少 rollout 获得更好 credit”是有价值的问题。** 现有方法分别通过重用轨迹、TD bootstrap、二分定位、选择性反事实和 reference scoring 降低环境调用。
- **小模型可能更适合观察方法差异。** SHADOW 在 1.5B/7B 相对 GiGPO 的 ALFWorld 提升为 +9.4/+7.6 个百分点；但这只是一个数据点，不能泛化成普遍 scaling law。

### 6.2 需要修正的部分

- 不能把“无额外环境 rollout”写成“无额外计算”。TRACE/SIOP/HCAPO 都增加 prefix 或 hindsight forward pass；AgentPRM 增加独立模型；ReBel 增加领域 schema。
- ELPO 的分支不是免费，而是在固定 `N_total=16` 中重分配预算；它会挤占完整 rollout。
- SHADOW 的强结果依赖确定性且可哈希的状态，不足以直接说明开放网页和真实软件环境同样有效。
- COSAC 的 0.6B 结果属于顺序多 Agent credit，不是单 Agent 100-step failure localization。
- “长时程”口径差异很大：WebShop 常为 6–15 step，ALFWorld 约 8–30，TRACE 可到 60 tool turns；TCPO 数学/代码只有 3–5 refinement turns。不能把它们放在同一 horizon 轴上直接比较。

## 7. 研究空白

### 7.1 缺少预算匹配的统一比较

论文常分别报告 rollout 数、GPU 型号、critic、solver 或 scorer，但少有工作把以下总成本统一：

\[
C = C_{env} + C_{generation} + C_{scoring} + C_{critic\ train} + C_{state\ restore}
\]

因此“compute-efficient”经常只意味着少一种成本，而不是端到端更便宜。

### 7.2 缺少 credit correctness 的直接指标

多数论文只看最终 success rate。真正的 credit 方法还应在可控 bifurcation 环境中测：

- 首个不可恢复错误定位准确率；
- 每步 credit 与真实 counterfactual effect 的相关性/排序准确率；
- 正确 prefix 被错误惩罚率；
- 随 horizon 增长的定位退化曲线。

### 7.3 恢复与反事实的可识别性不足

从文本 history 继续生成不一定恢复到相同隐藏环境状态；即使 prefix 相同，随机工具、网页变化和不可见状态也可能改变结果。ELPO 类方法需要把 restore fidelity 作为实验变量，而不是默认成立。

### 7.4 小模型的“最低 Agent 能力门槛”尚未系统量化

0.5B/0.6B 在 toy 或多 Agent选择题中可做，但开放工具任务可能先败在格式、规划和观察理解。需要区分：

- policy competence failure；
- exploration failure；
- credit estimator failure。

否则会把“模型不会用工具”误判为“信用分配不好”。

### 7.5 结构信号迁移性不足

ReBel 的 predicate、CAST 的 solver、TRACE 的 gold answer、SHADOW 的状态哈希都能提供强监督，但跨环境迁移性未解决。一个重要方向是研究弱结构信号的最小充分形式及其成本。

### 7.6 缺少阶段自适应与有效 horizon 联合控制

训练早期成功轨迹稀缺，anchor/group 方法缺少可靠局部对照；训练中后期成功率上升后，持续为每个 transition 调用 rubric judge 或 suffix rollout又可能浪费预算。与此同时，horizon reduction 可能直接降低信用难度。尚缺少一个在“压缩动作、rubric、anchor、选择性 branching”之间按训练阶段和不确定性动态分配预算的统一框架。

### 7.7 Memory mutation 下的比较公平性

Memory-R2 表明，长期记忆不仅是 policy 输入，也是由历史动作改变的环境状态。若不同 rollout 的 memory state 不一致，GRPO 式组内优势会混合策略贡献与环境差异。这个问题也存在于浏览器 cookie、文件系统和软件仓库状态中，但当前 Agent RL 基准很少显式报告 state provenance、reset fidelity 和局部重放的一致性。

## 8. 推荐研究问题与实验设计

### 8.1 最推荐题目

**Adaptive Budgeted Credit Assignment for Long-Horizon Small LLM Agents**
中文：**面向长时程小模型 Agent 的自适应预算信用分配**。

核心问题：在固定总生成 token、环境调用和 GPU-hour 下，能否只对高不确定性/高失败风险 turn 分配额外 scoring 或 suffix rollout，使信用质量优于统一密集计算？

### 8.2 最小可行实验

- 模型：Qwen2.5-1.5B 或 Qwen3-1.7B；有资源再加 Qwen3-4B。
- 环境：先用可精确 restore、自动验证的 10–30 turn 环境；ALFWorld/ScienceWorld/简化 search 均可。
- horizon：5、10、20、40。
- 统一总预算：每题 8 或 16 条完整 rollout 等价成本。
- 方法：
  1. outcome GRPO；
  2. GiGPO/SHADOW 式零分支 credit；
  3. TRACE-lite 的稀疏 prefix scoring；
  4. ELPO-lite 的选择性 suffix branching；
  5. 自适应 gate：仅对 entropy jump、belief inconsistency 或 advantage disagreement 高的 turn 加计算。
- 指标：success、first-failure F1、credit/counterfactual rank correlation、有效动作率、平均轨迹长度、环境调用、生成 token、scoring FLOPs/GPU-hour。

### 8.3 三个可发表的具体切口

1. **Stage-Adaptive Budgeted Credit Assignment**：训练早期成功 anchor 稀缺时只对高风险 transition 使用 TRCA-lite rubric；中期优先采用 GiGPO/SHADOW 式低成本 anchor；只有两类 estimator 分歧高时才触发 ELPO-lite suffix branching。核心不是堆叠模块，而是在固定成本下学习 credit acquisition policy。
2. **Credit-or-Compress**：把“给当前原子 action 更精确的 credit”和“把多个 action 压缩为 subgoal/macro-action”视为同一预算决策，在不同 horizon 与 policy competence 下选择更便宜的干预。必须明确区别于固定两层结构的 HiPER。
3. **Provenance-Matched Group Credit**：面向 memory、浏览器、文件系统等可变环境，为每个 state 记录 provenance/fingerprint，只在可比状态间形成 group advantage；对匹配置信度不足的 turn 退回局部 replay 或保守权重。它扩展 Memory-R2 与 SHADOW，但工程和因果识别更难。

若以“创新性 × 小算力 × 可证伪性”排序，本报告建议先做 1。增量标题/摘要检索未发现同时进行阶段切换、estimator disagreement gating 与统一成本约束的直接同构方法，但这只是初步新颖性核查，不替代投稿前的引用网络与代码审计。第 2 条与 HiPER/horizon reduction 邻近，第 3 条新颖性可能更高但环境工程与识别难度也最高。

## 9. 逐篇注释

### AgentPRM 2025 — Choudhury (2025)

以 Monte Carlo rollout 训练逐 state-action PRM，并提出从专家示范学习的 InversePRM。3B policy 在 ALFWorld 上从 64.9% 迭代提升至 88.1%，但每轮约 10k rollout，低数据 PRM 会 reward hacking。说明小模型可做，也说明 MC process reward 并不便宜。

### SWEET-RL — Zhou et al. (2025)

用可访问 reference solution 的独立 critic 为协作式编程/前端任务生成逐 turn advantage。Llama-3.1-8B 后端 success 40.4%，高于 Multi-Turn DPO 的 34.4%；去掉特权信息降到 31.2%。强结果主要证明“训练时特权 critic 有效”，不是低成本通用方案。

### RAGEN / StarPO — Wang et al. (2025)

系统研究多 turn RL 的稳定性与 rollout 形状，发现 Echo Trap、梯度尖峰、浅层 reasoning 和旧 rollout 复用问题。它不是细粒度 credit 解法，但提供了重要基线和失败模式。

### GiGPO — Feng et al. (2025)

从现有完整轨迹中寻找重复 anchor state，构造 episode macro + step micro advantage，无 critic 和额外 rollout。1.5B 在 ALFWorld/WebShop 相对 GRPO 分别约 +13.3/+10.6 个百分点。正文声称新增耗时比例 `<0.002%`，但所给 0.54s/362.83s 约为 0.149%；本文只采信绝对时长与“量级很小”的结论。

### Dense MT-GRPO / MT-PPO — Wei et al. (2025/2026 v3)

将 terminal、delayed、per-turn reward 显式建模为不同 MDP。dense MT-PPO 在搜索与 Sokoban 上优于 outcome/delayed reward；但 MT-GRPO 分支规模随 turns 指数增长，MT-PPO 搜索实验依赖带 gold answer 的 GPT-OSS-120B judge。还发现 naïve turn-decomposed PPO 会显著损害最终任务目标。

### Agent Lightning — Luo et al. (2025)

贡献主要是把任意 Agent 执行轨迹统一成 MDP transitions，并解耦 Agent runtime 与 RL training。当前 credit 模块仍常把相同 final return 分给所有 invocation，实验缺少强数值对照，因此更应视为基础设施而非已验证的高级 credit estimator。

### SHADOW — Liu et al. (2026)

以动态一致性分组和 GAE 提供局部优势。ALFWorld 上 Qwen2.5-1.5B/7B 分别达到 96.1%/97.7%，比 GiGPO 高 9.4/7.6 个百分点；WebShop 约高 5 个百分点。主要限制是确定性动力学、无噪声可哈希观测和可行动作信息。

### AgentPRM Promise & Progress — Xi et al. (2025)

独立 PRM 同时拟合未来成功与相邻进展，用 TD+GAE 标签避免每个 state 的 MC continuation。覆盖 0.5B/3B/7B/8B；论文称相对基线平均超过 8× compute-efficient。大部分证据来自 test-time selection，真正 RL 实验范围较窄，仍需额外 PRM。

### ELPO — Liang et al. (2026)

对失败轨迹用二分 suffix branching 找 first irrecoverable step，再组合局部 branch 与全局 trajectory advantage。4B/7B 上在固定总 rollout 预算内优于强基线，但增益约 1–2%，且恢复判定依赖有限样本和环境可恢复性。

### HCAPO — Tan et al. (2026)

用 actor 自身看到最终状态后的 hindsight log-probability 对已发生动作重新打分，并与 macro trajectory advantage 合成。1.5B/3B/7B 均有效，额外训练时间约 8.3%，无环境 branching；代价是未来信息注入、self-evaluation bias 和小模型审计能力不足。

### COSAC — Deshmukh et al. (2026)

主查询唯一命中。用加性 ridge regression 与 fictitious policy continuation 估计顺序团队的逐 Agent 反事实优势，真实环境调用与 MA-GRPO 匹配。4 个 Qwen3-0.6B Agent 的 ARC 结果支持小模型 credit 研究，但不直接解决单 Agent step localization。

### SIOP — Hu et al. (2026)

将最终答案聚为潜在 outcome modes，以 prefix 对可靠簇的支持变化形成 potential reward。避免 gold verifier与 counterfactual continuation，但每个 prefix 要 frozen-model 多参考 scoring，4B 配置比 GRPO 多约 23% wall-clock；只验证最多 5 turn search QA。

### ReBel — Tang et al. (2026)

生成结构化 belief，并用后续观察的一致性奖励与延迟回填形成 dense credit。Qwen2.5-1.5B 在 ALFWorld/WebShop 比 GRPO 分别高 20.4/18.3 个百分点，约 2.1× sample efficiency。强结果依赖人工定义 predicates、observability mask 和 SFT cold start。

### TRACE — Tao et al. (2026)

用冻结 reference 对 gold answer 的 log-probability gap 形成状态值，TD 差形成 tool-turn reward，无 critic、无 continuation。Qwen3-4B 在 BrowseComp-Plus 从 7.2 提至 35.6，并迁移到开放网页；限制是要求已知短 gold answer，且每个 prefix scoring 随 horizon 线性增长。

### CAST — Wang et al. (2026)

把 solver cost-to-go 的变化作为 turn advantage。Sokoban/Minesweeper/Rush Hour 上明显优于 DAPO/GiGPO，达到 DAPO 峰值所需步骤少约 1.7–2.0×，solver 查询本身仅约 73 ppm wall-clock。最强结果依赖可从任意状态可靠求解的领域 solver。

### TCPO — Liao et al. (2026)

把逐 turn verifier score 转为 retrospective、delayed hindsight 和选择性 fixed-history counterfactual credit。选择性反事实只增加约 1.03–1.05× wall-clock，但数学/代码多为 3–5 turn refinement，AppWorld 使用 32B；它尚不能代表真正百步、小模型、开放 Agent。

### TRCA — Zhang et al. (2026)

把每个 transition 按 Evidence、Execution、Invalidity rubric 评分，再用首次覆盖条件形成 breakthrough reward。Qwen2.5-3B 的 SearchQA 与 7B 的 WebShop 均优于论文基线，优势是训练早期无需成功 anchor；限制是 rubric 的生成、判定与跨任务迁移成本没有被统一折算进环境调用预算。

### Memory-R2 — Yan et al. (2026)

指出不同 rollout 修改长期记忆后已不再处于同一有效环境，直接组内比较会产生偏差。LoGo-GRPO 从相同中间 memory state 做局部 rerollout，同时保留全局 return，并用 8→16→32 session curriculum 稳定训练。它把长期 memory operation 纳入 credit，但恢复与局部分支的真实成本仍需单独衡量。

### VinePPO — Kazemnejad et al. (2025)

正式发表于 ICML 2025。论文发现常规 value network 在 reasoning-heavy 任务中对替代 step 的排序几乎不优于随机，随后用 Monte Carlo continuation 构造无偏 Q 估计，在 MATH/GSM8K 上优于 PPO 并最多快 3×。它验证了“credit correctness 值得直接测”，但其短推理链和可自由 continuation 的语言环境不能直接代表有隐藏状态的工具 Agent。

### Horizon Length Study — Kim et al. (2026)

在决策规则与推理结构固定时，仅增加完成任务所需动作数仍导致训练不稳定；高层动作和 subgoal 能通过降低有效 horizon 改善训练，并产生从短到长的 horizon generalization。它不是新的 estimator，却提供了关键对照：任何 credit 方法都应与等预算的 horizon reduction 比较。

### ABSeeker / ABC — Lu et al. (2026)

从 ground-truth answer 反向恢复必需 clues，再以 clue 为 anchor 区分有用、错误与冗余 search step，并用于加权 SFT 或 GRPO。Qwen3.5-4B 仅用 8.5k 样本在 BrowseComp/BrowseComp-ZH 达到 37.3%/39.1%。其有效性强，但 supervision 依赖已知答案和可恢复 clue，不适用于无明确终局文本目标的通用环境。

### HiPER — Peng et al. (2026)

把 policy 分为高层 subgoal planner 与低层 executor，以 hierarchical advantage estimation 分别聚合 subgoal return 和 action credit；论文还给出相对 flat GAE 的无偏与降方差论证。它直接占据“层次化分解 + 双层信用”路线，后续工作需要在动态粒度、预算调度或跨层 estimator 校准上形成差异。

## 10. 参考文献

Choudhury, S. (2025). Process reward models for LLM agents: Practical framework and directions. *arXiv*. https://arxiv.org/abs/2502.10325

Deshmukh, S., Subramanian, J., Addanki, R., & Vlassis, N. (2026). COSAC: Counterfactual credit assignment in sequential cooperative teams. *arXiv*. https://arxiv.org/abs/2604.17693

Feng, L., Xue, Z., Liu, T., & An, B. (2025). Group-in-group policy optimization for LLM agent training. *arXiv*. https://arxiv.org/abs/2505.10978

Hu, S., Dai, Y., Han, X., Fang, Z., Zhao, Y., Kwong, S. T. W., & Fang, Y. (2026). Self-induced outcome potential: Turn-level credit assignment for agents without verifiers. *arXiv*. https://arxiv.org/abs/2605.04984

Kazemnejad, A., Aghajohari, M., Portelance, E., Sordoni, A., Reddy, S., Courville, A., & Le Roux, N. (2025). VinePPO: Refining credit assignment in RL training of LLMs. *Proceedings of the 42nd International Conference on Machine Learning, 267*, 29557–29590. https://proceedings.mlr.press/v267/kazemnejad25a.html

Kim, S., Cho, J., Kwak, B.-W., Kwon, T., Wang, L., Yang, N., Zhang, X., Wei, F., & Yeo, J. (2026). On training large language models for long-horizon tasks: An empirical study of horizon length. *Proceedings of the 43rd International Conference on Machine Learning*. https://arxiv.org/abs/2605.02572

Liang, Q., Zhu, Y., Ge, C., Yang, L., Shen, Y., Zheng, B., & Guo, S. (2026). Learning from the irrecoverable: Error-localized policy optimization for tool-integrated LLM reasoning. *arXiv*. https://arxiv.org/abs/2602.09598

Liao, S., Chen, Z., & Tang, Y. (2026). TCPO: Turn-level credit policy optimization. *arXiv*. https://arxiv.org/abs/2608.01667

Liu, Y., Lu, C., & Yang, C. (2026). SHADOW: Dynamic-aware credit assignment against long-horizon tasks. *Proceedings of the AAAI Conference on Artificial Intelligence, 40*(28). https://doi.org/10.1609/aaai.v40i28.39570

Lu, Y., Ye, R., Wang, J., Du, Y., Jin, T., Liu, S., & Chen, S. (2026). ABSeeker: Training long-horizon search agents via answer-backtracked credit assignment. *arXiv*. https://arxiv.org/abs/2608.05102

Luo, X., Zhang, Y., He, Z., Wang, Z., Zhao, S., Li, D., Qiu, L. K., & Yang, Y. (2025). Agent Lightning: Train ANY AI agents with reinforcement learning. *arXiv*. https://arxiv.org/abs/2508.03680

Peng, J., Liu, Y., Zhou, R., Fleming, C., Wang, Z., Garcia, A., & Hong, M. (2026). HiPER: Hierarchical reinforcement learning with explicit credit assignment for large language model agents. *arXiv*. https://arxiv.org/abs/2602.16165

Tan, H.-Z., Yang, X.-W., Chen, H., Shao, J.-J., Wen, Y., Shen, Y., Luo, W., Du, X., Guo, L.-Z., & Li, Y.-F. (2026). Hindsight credit assignment for long-horizon LLM agents. *arXiv*. https://arxiv.org/abs/2603.08754

Tang, W., Li, M., Huang, S., Xiao, L., & Zhou, Y. (2026). Rewarding beliefs, not actions: Consistency-guided credit assignment for long-horizon agents. *arXiv*. https://arxiv.org/abs/2605.20061

Tao, L., Peng, B., Yao, W., Ge, T., Cheng, H., Wang, M. H., Gao, J., & Li, S. (2026). TRACE: Turn-level reward assignment via credit estimation for long-horizon agents. *arXiv*. https://arxiv.org/abs/2607.13988

Wang, Y., Zhang, Y.-K., Shi, W., Ye, Z., Miao, Y., Sun, Y., Gu, Q., Cai, X., Guo, L.-Z., Ye, H.-J., & Feng, F. (2026). CAST: Game solvers as turn-level teachers for LLM agents. *arXiv*. https://arxiv.org/abs/2607.25308

Wang, Z., Wang, K., Wang, Q., Zhang, P., Li, L., Yang, Z., Jin, X., Yu, K., Nguyen, M. N., Liu, L., Gottlieb, E., Lu, Y., Cho, K., Wu, J., Fei-Fei, L., Wang, L., Choi, Y., & Li, M. (2025). RAGEN: Understanding self-evolution in LLM agents via multi-turn reinforcement learning. *arXiv*. https://arxiv.org/abs/2504.20073

Wei, Q., Zeng, S., Li, C., Wang, Z., Brown, W., Frunza, O., Deng, W., Schneider, A., Nevmyvaka, Y., Zhao, Y. K., Garcia, A., & Hong, M. (2025). Reinforcing multi-turn reasoning in LLM agents via fine-grained reward structure and credit assignment (v3 revised 2026). *arXiv*. https://arxiv.org/abs/2505.11821

Xi, Z., Liao, C., Li, G., Yang, Y., Chen, W., Zhang, Z., Wang, B., Jin, S., Zhou, Y., Guan, J., Wu, W., Ji, T., Gui, T., Zhang, Q., & Huang, X. (2025). AgentPRM: Process reward models for LLM agents via step-wise promise and progress. *arXiv*. https://arxiv.org/abs/2511.08325

Yan, S., Bahloul, A., Nie, E., Schwarzmann, S., Trivisonno, R., Tresp, V., & Ma, Y. (2026). Memory-R2: Fair credit assignment for long-horizon memory-augmented LLM agents. *arXiv*. https://arxiv.org/abs/2605.21768

Zhang, C. (2026). From reasoning to agentic: Credit assignment in reinforcement learning for large language models. *arXiv*. https://arxiv.org/abs/2604.09459

Zhang, H., Chen, M., Zhou, D., Lv, C., Chang, H., Cui, S., Wu, F., & Zhou, S. (2026). TRCA: Transition-wise rubric credit assignment for long-horizon LLM agents. *arXiv*. https://arxiv.org/abs/2608.16156

Zhou, Y., Jiang, S., Tian, Y., Weston, J., Levine, S., Sukhbaatar, S., & Li, X. (2025). SWEET-RL: Training multi-turn LLM agents on collaborative reasoning tasks. *arXiv*. https://arxiv.org/abs/2503.15478

## 11. 质量检查

- 22 篇方法/实证论文均有逐篇注释与参考文献；另含 1 篇系统综述。
- 所有关键结论来自论文原始页面或会议 PDF；二手 SkillHub 页面只用于选 skill，不作为学术证据。
- 跨论文数值未用于 SOTA 排名；只在同一论文内解释相对结果。
- 明确区分环境 rollout、模型 generation、prefix scoring、critic 训练、solver/schema 构建等成本。
- 未覆盖：引用网络完整性、正式发表版本与预印本差异、代码复现、统一硬件实测。
