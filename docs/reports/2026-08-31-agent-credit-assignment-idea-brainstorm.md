# 长时程小模型 Agent 信用分配：Idea 头脑风暴

日期：2026-08-31
默认资源约束：单张 24GB 消费级 GPU 可完成主实验；先 0.5B/1.5B，3B 作为资源允许时的扩展。

## 判断摘要

优先推荐 **Stage-Adaptive Budgeted Credit Assignment（SABCA，阶段自适应预算信用分配）**。它把现有方法各自最擅长的训练区间组合成一个受预算约束的 credit acquisition policy：训练早期成功 anchor 稀缺时使用稀疏 rubric；中期优先复用 anchor/state-equivalence；只有估计器分歧高或检测到疑似不可恢复错误时才做 suffix branching。研究贡献应落在“何时购买哪一种信用信号”及统一成本—准确率前沿，而不是简单堆叠 TRCA、GiGPO 和 ELPO。

## 路线 A（推荐）：SABCA

### 核心假设

固定预算下，不同训练阶段的最优信用来源不同：

- 早期：成功率低，GiGPO/SHADOW 缺少可靠 anchor；rubric 能从失败 transition 启动。
- 中期：可比较成功状态增多，anchor credit 近乎无额外环境成本。
- 困难样本：cheap estimators 分歧高时，少量真实 suffix rollout 的边际价值最高。

因此用 gate $g(s_t, a_t, \phi)$ 在 `{terminal-only, anchor, rubric, branch}` 中选择 estimator，并满足批次成本约束：

\[
\max_g\; \mathbb{E}[\text{credit quality or downstream return}]
\quad \text{s.t.}\quad
\mathbb{E}[C_g] \le B.
\]

### 最小实现

Gate 不先训练大模型，可用可解释规则或极小 MLP：

- 当前 batch 成功率/anchor coverage；
- policy entropy 与动作格式错误；
- rubric credit 与 anchor credit 的符号/排序分歧；
- transition novelty、状态匹配置信度；
- terminal failure 后的风险分数。

先做规则版证明机制，再用 contextual bandit 学 gate。这样能把“credit estimator 改进”和“gate 学习”分开验收。

### 最近邻与差异

- TRCA：对 transition 使用 rubric，解决成功 anchor 稀缺；SABCA 只在预算允许且 anchor 不可靠时调用。
- GiGPO/SHADOW：利用重复/动态一致状态；SABCA 把 anchor availability 作为路由条件。
- ELPO/VinePPO：用 continuation/branching 得到更接近反事实的信用；SABCA 只对 estimator disagreement 高的 turn 购买该信号。
- TCPO：有选择地做 counterfactual，但主要按 turn score/surprisal 触发，且未统一训练阶段、anchor coverage 与多 estimator 成本路由。

增量标题/摘要检索未发现同时包含“训练阶段切换 + estimator disagreement gate + 显式统一预算”的直接同构方法。新颖性结论为**初步通过**，投稿前仍需做全文引用网络和公开代码核查。

### 单卡最小实验

- Policy：Qwen2.5-0.5B 做管线验证，Qwen2.5-1.5B 做主实验；LoRA/QLoRA policy update。
- 环境：先用可精确 reset 的 10/20/40-step controlled bifurcation task，再上 ALFWorld 子集。
- 基线：Outcome GRPO、TRCA-lite、GiGPO、ELPO-lite、固定比例 mixture。
- 预算：统一为 policy-forward-equivalent tokens，并同时独立报告 env steps、generation tokens、scoring tokens、state restore 次数与 wall-clock。
- 直接信用指标：first-irrecoverable-error F1、credit 与 exhaustive counterfactual effect 的 Spearman、正确 prefix 误罚率。
- 下游指标：success、有效动作率、平均轨迹长度、训练稳定性、每成功样本成本。
- 关键消融：无阶段特征、无 disagreement、固定 gate、无 branch、不同预算 `0/5/10/20%`。

### 可证伪条件

- 在相同成本下，SABCA 不优于最佳固定 estimator；
- gate 只学到“对所有失败轨迹都 branch”，无法形成阶段变化；
- credit correctness 提升但 policy return 不提升；
- 成本换算方式改变后 Pareto 优势消失。

## 路线 B：Credit-or-Compress

### 想法

在每个困难区域二选一：购买更精细的局部 credit，或把多个原子动作重写为 subgoal/macro-action 以缩短有效 horizon。学习一个 controller，根据 policy competence、局部错误率与可压缩性选择干预。

### 优点与风险

- 优点：直接连接 horizon-length 控制实验与 credit 成本，有清晰的成本—有效 horizon 曲线。
- 风险：HiPER 已完成固定 planner/executor 两层与 hierarchical advantage；若只是加 subgoal 就缺乏新颖性。必须把贡献限定为动态选择“compress 还是 credit”，并做相同任务语义与总预算对照。
- 资源：可单卡做，但需要可靠 macro-action/subgoal 构造，工程量中等偏高。

## 路线 C：Provenance-Matched Group Credit

### 想法

为 memory、浏览器或文件系统 Agent 的每个中间状态记录 provenance：可见 observation、memory/file hash、环境版本、不可见状态代理量与 reset seed。仅在匹配置信度足够时形成 group advantage；低置信度 pair 降权或触发局部 rerollout。

### 优点与风险

- 优点：把 Memory-R2 的“比较公平性”扩展到浏览器/软件环境，也放宽 SHADOW 的精确哈希假设；研究问题清晰且可能更有新颖性。
- 风险：真正隐藏状态不可观测，容易把工程 fingerprint 误写成因果充分状态；需要专门的 state-confounding benchmark。
- 资源：模型算力低，但环境与数据工程成本最高，适合作为第二项目。

## 三路线比较

| 维度 | SABCA | Credit-or-Compress | Provenance-Matched |
|---|---:|---:|---:|
| 初步新颖性 | 高 | 中 | 高 |
| 单卡可行性 | 高 | 中 | 中 |
| 直接可证伪性 | 高 | 中高 | 高 |
| 环境工程 | 中 | 中高 | 高 |
| 与 2026 最新工作重叠风险 | 中 | 高（HiPER） | 中（Memory-R2） |
| 推荐顺序 | 1 | 3 | 2 |

## 下一步决策

建议先把 SABCA 缩成一个两周内能证伪的 pilot：不用完整 RL，固定采集一批 controlled trajectories，离线比较四类 estimator 的 credit correctness 与成本，再训练简单 gate 看能否逼近 oracle estimator selection。只有离线 Pareto 前沿成立，再进入在线 GRPO，可显著降低单卡试错成本。

Idea 尚未写入科研 Vault 的 `30_Ideas`，因为 brainstorming skill 要求先确认方向。确认 SABCA（或另一路线）后，再生成正式 Idea 卡片、创意索引链接与实验路线。
