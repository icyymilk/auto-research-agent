# 多目标优化核心论文深读：RACO 的六个最近邻

日期：2026-09-04  
范围：RACO、GAPO/P-GAPO、SIPO、Reward Consistency、PAMA、OrthAlign  
证据：Zotero 已关联的 6 份本地 PDF，全程本地解析；未调用 DeepSeek 或其他外部全文分析服务。

## 结论先行

六篇工作其实在回答三个不同问题：

1. **冲突已经进入训练步后，更新方向怎么算？** RACO 与 GAPO/P-GAPO 属于这一层。
2. **能否先改造数据，少让冲突进入训练？** SIPO 与 Reward Consistency 属于这一层。
3. **能否绕开完整多梯度计算或把不同目标隔离？** PAMA 与 OrthAlign 分别使用 advantage 代理和正交低秩子空间。

因此，RACO 的贡献不能表述为“首个解决多目标梯度冲突”。更准确的边界是：**在离线、无显式 reward model 的多目标 DPO 中，用按用户权重裁剪的 CAGrad 修正，同时追求加权损失临界与 Pareto-critical。** 目前最强的可证伪研究方向仍是 Data-consistent RACO：先用数据一致性判断减少昂贵冲突更新，再对剩余冲突启用 RACO。

## 全文证据账本

| 论文 | Zotero key | 版本 | 页数 | 全文文本 SHA-256 |
|---|---|---|---:|---|
| RACO | `EJVIKZAJ` | 2602.02495v2 | 27 | `6a1470b6436dda124deaf96fe1a9b07b6df2b97133c0ba2cf96258c9be9d4cf1` |
| GAPO/P-GAPO | `2GTBX57T` | 2507.01915v1 | 19 | `f7d1b41fea37020d7435302361cf6e680ec0677d9512103b3dd8ddf6bf46be41` |
| SIPO | `I5QB2EQS` | 2502.14354v3 | 22 | `71f3fd62b813974d73616a4cbbe786c53ac72f59583ec3582c4ea630691f3908` |
| Reward Consistency | `MNRBJ5RK` | 2504.11337v1 | 18 | `678d45dcf189a2200ddd4bdd9023fbc5b11e5fd275518ec58412cb8846f2c1fe` |
| PAMA | `T7XV7JYT` | 2508.07768v1 | 37 | `82e6a9aa5cd43debfbb243ac6cc545bbb2070fe39415c831ff6ab538976fb8e6` |
| OrthAlign | `6LAXVVRL` | 2509.24610v2 | 23 | `5bf809399ec8bb244609928e86a1e76103207c7f5898ca76c8dc7dd49af59618` |

## 方法级比较

| 方法 | 实际优化对象 | 冲突处理位置 | 主要理论语义 | 被隐藏的成本或假设 |
|---|---|---|---|---|
| RACO | 每目标 DPO loss gradient | 联合训练的梯度合成 | 加权损失临界 + Pareto-critical；双目标裁剪一步加速 | 每目标梯度、凸子问题、3+目标理论缺失 |
| GAPO | 归一化 reward/policy gradients | 联合训练的梯度合成 | MGDA common direction；改进率随原梯度范数变化 | 实验只用最后层梯度代理、显式 RM/PPO |
| P-GAPO | 用户加权归一化梯度 | 联合训练的梯度合成 | 用户可控 Pareto front | 不继承 GAPO 的全部共同方向保证 |
| SIPO | 自生成 Pareto-dominating preference pairs | 数据生成与再训练 | 经验性提升 Pareto front | 多 policy、多权重生成、复审、重写、筛选 |
| RCS | 全目标 reward-consistent pairs | 数据采样 | 双目标特定损失下非对向梯度条件 | reward 校准、采样数随目标数增长 |
| PAMA | PPO advantage 的标量凸组合 | 代理标量化 | 声称收敛到 Pareto stationary | 最小化 Cauchy–Schwarz 上界，不等价于原梯度最小范数 |
| OrthAlign | 投影后的顺序 LoRA update | 参数子空间 | 一阶正交、二阶尾曲率和谱范数界 | 顺序依赖、子空间容量、旧 reward 与 SVD 成本 |

## 六篇论文的关键判断

### RACO

RACO 的裁剪对象是 CAGrad 的混合系数 $p_i$，即 $\tilde p_i=\min(p_i,w_i)$，而不是普通 gradient norm clipping。论文在 TL;DR 的 92,858 条样本中报告 60% 完全冲突，并在 Qwen3-4B、Llama3-8B、Gemma3-4B 上展示较外侧 Pareto front。理论的严格加速只在双目标且裁剪实际触发等条件下成立；训练使用 8×H200，尚无统一成本报告。

### GAPO/P-GAPO

GAPO 用 $\nabla J_i/\|\nabla J_i\|^p$ 消除尺度差异，再解 MGDA；P-GAPO 则用用户权重直接组合单位梯度。它与 RACO 的最大差异不是公式形状，而是训练契约：论文实验依赖 PPO 与 reward/cost models，并用最后一层梯度代替完整参数梯度。这个代理是否仍保留共同下降几何，是现有证明未覆盖的地方。

### SIPO

SIPO 的关键不是普通数据增强，而是用多个目标 policy 生成、复审、重写并筛选出同时支配原响应的 (y^c)，再构造无冲突 DPO pair。无冲突数据上不再增益的消融支持其机制解释；但“Pareto-optimal response”只是对有限候选与代理 reward 的相对支配，不能等同于全响应空间 Pareto 最优。

### Reward Consistency

RCS 要求 chosen 在所有受保护目标上均比 rejected 高分。它在两目标与三目标实验中有效，但一致性依赖 reward model；严格筛选也会丢掉推进当前目标的有效样本，因此论文需要采样新响应补足。摘要的 13.37% 与正文汇总的 13.27% 存在轻微口径差异，后续引用应注明所用口径。

### PAMA

PAMA 把高维梯度范数用 Cauchy–Schwarz 上界分离，最后只求 advantage 标量凸组合离 0 最近的位置，系数求解为 $O(n)$。这是值得研究的低成本代理，但论文将系数求解复杂度与端到端 RLHF 成本混在一起：rollout、reward inference、forward/backward 并未消失。最关键的复现实验应测代理方向和真实 MGDA 方向的夹角与共同下降率。

### OrthAlign

OrthAlign 将新 LoRA 更新投影到旧偏好主子空间的正交补，并用谱范数限制幅度。它适合“harmless→helpful→truthful”的顺序对齐与旧能力保持，而不是任意用户权重下的同步 Pareto 优化。理论依赖主子空间和尾部曲率假设；目标继续增加时正交容量耗尽、顺序敏感性和 SVD 成本仍待验证。

## 更新后的研究假设

### H1：冲突触发比全程冲突修正更划算

如果真实 batch 中只有一部分 pair 发生可靠的目标符号冲突，那么只对这些 pair 计算/保留多目标梯度，应能接近 RACO 的 front，同时显著降低 backward 与显存成本。

### H2：数据一致性必须带不确定性区间

Reward gap 接近 0 时，硬判 consistent/conflicting 会放大 reward 噪声。应设置 margin 或置信区间，将不确定样本分到“需梯度检查”而非直接丢弃。

### H3：便宜代理必须接受方向忠实度审计

PAMA advantage、GAPO 最后一层梯度和低维 sketch 都应与全梯度方向比较：余弦相似度、同时下降目标数、错过冲突率和最终 Pareto hypervolume。

## 建议的最小实验

用 0.5B–3B 模型和两个目标先做四组：weighted DPO、全程 RACO、RCS-only、uncertainty-gated RACO。统一记录每步 objective backward 数、峰值显存、训练时长、样本生成/judge token、冲突率和 hypervolume。随后加入 GAPO 的最后层/全梯度两个版本与 PAMA 代理，做方向忠实度审计。只有 gated RACO 在同等总成本下仍占优，才值得推进三目标理论。

## 已生成的 Obsidian 深读笔记

- `RACO.md`
- `GAPO.md`
- `SIPO.md`
- `Reward Consistency.md`
- `PAMA.md`
- `OrthAlign.md`

每篇均含：研究问题、公式、实验设置与数字、作者结论、批判性分析、相关工作比较、对当前选题的启发、五维评分和独立人工笔记区。
