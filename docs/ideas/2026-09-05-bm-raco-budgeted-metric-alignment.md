# BM-RACO：在实际优化器几何中兑现用户偏好预算

日期：2026-09-05
状态：`downgraded-ablation`
问题类型：理论分析 + 多目标直接对齐
新颖性初评：6/10
最近邻重叠：medium-high

## 一句话核心想法

把 RACO 的“归一化前裁剪”改成归一化修正混合上的显式比例预算，并在固定 SPD 执行几何中求解方向。实验确认它能守住系数预算，但也确认固定预算明显牺牲 CAGrad dual optimality，因此只保留为消融。

## 引言草稿

多目标直接偏好对齐同时面对两个要求：更新不能被目标冲突拖垮，又必须反映用户给出的目标权重。MGDA 能寻找 Pareto 共同方向，却可能选择不符合用户意图的 Pareto-critical 点；CAGrad 用加权梯度作为锚点改善了这一点。RACO 进一步把 CAGrad 的修正系数按用户权重逐项裁剪，在无显式 reward model 的 DPO 训练中取得更好的 Pareto trade-off。

但“裁剪系数”与“实际修正占比受限”不是同一件事。RACO 在裁剪后会归一化混合梯度，低权重目标可能被重新大幅放大；例如用户权重为 0.1 的目标，在裁后系数 $(0.01,0.1)$ 中会占归一化修正的 90.9%。与此同时，RACO/CAGrad 在欧氏梯度空间判断冲突，而固定 SPD 预条件执行会改变一阶几何。MAdam 已指出通用 solver–optimizer 几何错配；本文 toy 的固定 $P$ 不等价于完整 AdamW 或 MAdam。

BM-RACO 遵循一个统一原则：约束要落在最终被执行的对象上。它先把修正系数规范为 simplex 变量 $q$，直接施加 $q_i\le\kappa w_i$ 的 multiplicative preference budget；再用当前预条件矩阵形成 $H^P=G^TPG$，在该 metric 中求解 CAGrad 子问题并构造实际参数更新。$\kappa$ 明确表示冲突修正最多能把目标 $i$ 相对用户权重放大多少倍。

候选贡献包括：证明 RACO 的先裁后归一化存在无界相对泄漏；给出非空凸 capped-simplex 子问题；证明实际更新始终位于 $P^{-1}$ trust region 并在统一谱界下保持 $O(1/T)$ 加权一阶收敛。该方法不声称系数预算等于最终行为可控性，也不把 metric-aware Adam 作为首创。

## 技术路线

核心子问题为

$$
\min_{q\in\Delta_m,\ q_i\le\kappa w_i}
q^TH^Pw+c\sqrt{w^TH^Pw}\sqrt{q^TH^Pq}.
$$

实际更新方向为

$$
u=PGw+c\sqrt{w^TH^Pw}\frac{PGq}{\sqrt{q^TH^Pq}}.
$$

实验依次验证：

1. RACO 先裁后归一化的权重泄漏分布和解析反例。
2. 欧氏求解方向经各向异性 $P$ 执行后的加权下降失败率。
3. BM-RACO 相对 weighted、RACO 和无约束 metric CAGrad 的 leakage—worst-improvement—weighted-descent 折中。
4. $m\in\{2,4,8\}$、$\operatorname{cond}(P)\in\{1,10,100,1000\}$、$\kappa\in\{1,1.5,2,4,\infty\}$ 敏感性。

## 可行性与停止线

- 第一阶段只需 CPU/NumPy，预计分钟级；不训练 LLM。
- 若相对泄漏不存在、metric mismatch 不导致实际下降失败，或 $\kappa=2$ 的最差改善相对 metric CAGrad损失过大，则 Idea 降级。
- toy 已触发降级线；如与 PC-RACO 一起进入 LoRA instrumentation，必须以完整 MAdam 为强基线。
- 真实模型阶段同时记录 objective backward、solver、optimizer-state 读取、峰值显存和 wall-clock。

## 新颖性边界

MAdam 已提出在优化器 metric 中执行通用 MOO 方向；Pareto MTL、CAGrad、MGDA 也已覆盖偏好约束或 Pareto 梯度。BM-RACO 可能的新意只在：证明 RACO clipping 的归一化漏洞，并以 capped simplex 对修正混合实施可审计的 multiplicative preference budget。正式投稿前仍需更宽数据库查重。
