# PC-RACO：把冲突规避的“偏好价格”变成显式契约

日期：2026-09-05
状态：`auditing-hypothesis / not training-approved`
前身：BM-RACO（固定预算版本，已降级为消融）

## 一句话 Idea

RACO 想在目标冲突时帮助弱势目标，但它的“先裁剪、后归一化”可能让一个用户几乎不在意的目标接管修正方向。PC-RACO 是一个审计与证书层：它计算“消除指定比例的 CAGrad dual optimality gap，最少要把哪个修正系数相对用户权重放大多少倍”，若超过用户上限就明确拒绝。

## 为什么这个故事成立

用户给出的权重应当是可审计契约，不只是优化器初始化值。这里可以构造一族真正由 RACO dual 解产生的无界例子。取一维冲突梯度 $G=[1,-a]$，其中 $a>0$，并令

\[
w=(1-\epsilon,\epsilon),\qquad 0<\epsilon<\frac{1}{1+a}.
\]

此时 $g_w=1-(1+a)\epsilon>0$。RACO/CAGrad dual 目标在 $Gp\ge0$ 和 $Gp<0$ 两段都随 $Gp$ 严格增加，而 $Gp$ 随 $p_1$ 增加，所以唯一最优解是 $p^\star=(0,1)$。RACO 裁剪后为 $(0,\epsilon)$，归一化后 $q=(0,1)$，于是

\[
\frac{q_2}{w_2}=\frac{1}{\epsilon}\to\infty.
\]

因此这不是对任意 $p$ 的条件陈述，而是一族 RACO-optimal dual 解。它只证明修正系数语义无界，不代表最终行为偏好同倍数变化。

第二个缺口是执行几何：CAGrad/RACO 在欧氏空间构造方向，而固定 SPD 预条件器执行的是另一方向。MAdam 已覆盖通用 metric mismatch；这里的 $P$ 只是冻结的预条件执行代理，不等价于完整 AdamW，也没有与完整 MAdam 做实验比较。

## 方法：最小偏好松弛

令 $H^P=G^TPG$，$P\succ0$ 表示执行 metric，$F(q)$ 为 metric-CAGrad 的凸 dual 目标，$q^\star$ 为无偏好约束的最优混合。定义

\[
\Lambda(q;w)=\max_i\frac{q_i}{w_i}
\]

作为“最大相对修正系数放大”。对要求的 CAGrad dual-gap 消除比例 $\rho\in[0,1]$，PC-RACO 解

\[
\min_{q,t}\ t
\]

满足 $q\in\Delta_m$、$q_i\le tw_i$，以及

\[
F(q)\le F(w)-\rho\bigl(F(w)-F(q^\star)\bigr).
\]

$t_\rho$ 是达到该 dual 阈值所需的最小系数松弛。用户还可给硬上限 $\bar\kappa$：若 $t_\rho>\bar\kappa$，审计器返回 `contract infeasible`，并报告上限内最多能消除多少 dual gap。它不把 dual gap 冒充为实际最差目标改善或最终效用。

## 非平凡性质

1. 上述问题是凸优化：目标线性，simplex、相对预算和 $F$ 的 sublevel set 都是凸集。
2. $t_\rho$ 是精确的最小乘法泄漏证书，不是启发式超参数。
3. $\rho=0$ 时 $t_0=1$；$\rho=1$ 时得到某个 metric-CAGrad dual 最优解所需的最小系数松弛。
4. 预算价值函数 $V(\kappa)$ 单调不增且凸；PC-RACO 是该经典价值函数的广义逆，而非新的梯度聚合原理。
5. 在 $P^{-1}$ metric 中构造半径为 $c$ 的修正，仍有 $g_w^Tu\ge(1-c)g_w^TPg_w$，从而继承确定性非凸一阶收敛界。

## 微型实验给出的真实结论

- 固定 $\kappa$ 的 BM-RACO 能严格控制泄漏，但明显牺牲最差目标改善，因此不应作为主方法。
- 第二版实验显示：温和权重下消除 50%/90% dual gap 的平均最小松弛约为 `1.68/4.48`，偏斜权重下约为 `14.42/607.67`；全部样本中位数为 `1.88/4.89`。差异说明证书对权重分布高度敏感，不能只报总体均值。
- 9345 次包含 PC 内部二分的求解均通过；最大 Frank–Wolfe 相对目标 gap 上界 `1.62e-5`，预算区间相对宽度 P95 不超过 `2.12e-4`。
- 一个针对性两维反例中，次要目标权重约 `2.65e-5`，归一化裁剪后却占全部修正；条件数 $10^6$ 的执行 metric 使加权方向内积降到 `-6674.37`。
- 随机平均实验里未观察到欧氏 RACO 的加权下降失败，因此不能宣称该失败在真实训练中频繁发生；当前只证明它可能发生。

## 新颖性与最近邻边界

- RACO：最近的直接对象，提供 clipped CAGrad 与 weighted Pareto-critical 收敛。
- CAGrad/MGDA：提供 conflict-averse 或 Pareto 共同方向基础。
- MAdam：已经提出 optimizer metric 下的通用 MOO 适配，是未来真实实验必须实现的强基线；当前 toy 只有固定 $P$ 代理。
- Pareto MTL、preference-conditioned MORL：已有偏好控制和 Pareto 前沿思想。

候选增量不是 capped simplex、metric-aware 或价值函数求逆，而是：**对 RACO correction-coefficient semantics 做审计，给出由真实 dual 最优解产生的无界构造，并用最小松弛证书量化达到指定 dual optimality 阈值所需的系数偏离。** 当前更合理的定位是审计/诊断工具，新颖性暂评 `5/10, high overlap`。

## 下一步与淘汰线

下一步只做真实 LoRA/AdamW instrumentation，不宣称新优化器胜出。至少记录每步 $w,p,q,t_\rho$、实际 $g_i^TPd$、primal worst-objective improvement、Adam 二阶矩近似和最终目标效用。

若真实训练中的 $t_\rho$ 大多接近 1、它与最终效用/偏好偏移没有稳定关系、metric Gram 成本过高，或检索到同构证书，PC-RACO 应降级为 RACO 审计工具。

## 证据入口

- 推导：`docs/derivations/2026-09-05-pc-raco-preference-contract-derivation.md`
- 实验：`docs/reports/2026-09-05-pc-raco-micro-experiment.md`
- 完整尝试台账：`docs/ideas/2026-09-05-raco-mgda-idea-attempt-ledger.md`
- RACO：https://arxiv.org/abs/2602.02495
- MAdam：https://arxiv.org/abs/2606.03904
