# BM-RACO 数学推导：归一化后的偏好预算与实际优化器几何

日期：2026-09-05
状态：推导完成；固定预算路线已由实验降级为消融

## 1. 问题不是“有没有裁剪”，而是裁剪约束落在哪里

设 $m$ 个目标梯度按列组成 $G=[g_1,\ldots,g_m]\in\mathbb R^{d\times m}$，用户权重 $w\in\Delta_m$，加权梯度 $g_w=Gw$。RACO 先求 $p\in\Delta_m$，再令

$$
\tilde p_i=\min(p_i,w_i),\qquad
d_{\mathrm R}=g_w+c\|g_w\|\frac{G\tilde p}{\|G\tilde p\|}.
$$

修正方向只依赖 $\tilde p$ 的比例。令

$$
q^{\mathrm R}=\frac{\tilde p}{\mathbf1^T\tilde p},
$$

则 $G\tilde p/\|G\tilde p\|=Gq^{\mathrm R}/\|Gq^{\mathrm R}\|$。因此，真正进入方向的是归一化后的 $q^{\mathrm R}$，而不是裁剪前后的绝对系数。

### 命题 1：归一化后权重泄漏可发散

取一维冲突梯度 $G=[1,-a]$、$a>0$，以及双目标权重

$$
w=(1-\varepsilon,\varepsilon),\qquad 0<\varepsilon<1/(1+a).
$$

此时 $g_w=1-(1+a)\varepsilon>0$。令 $z=Gp$，RACO/CAGrad dual 目标为 $g_wz+c|g_w||z|$；因 $0<c<1$，它在 $z<0$ 和 $z\ge0$ 两段都严格递增。又因 $z=-a+(1+a)p_1$，唯一 dual 最优解为 $p^*=(0,1)$。裁剪后 $\tilde p=(0,\varepsilon)$，从而

$$
q^{\mathrm R}_2=1,\qquad
\frac{q^{\mathrm R}_2}{w_2}=\frac1\varepsilon.
$$

令 $\varepsilon\to0$，相对放大率趋于无穷。数值实验还直接求解并验证了该最优端点族与一个固定 SPD 执行方向翻转反例。

这不否定 RACO 的收敛定理；它只说明“$\tilde p_i\le w_i$”不能推出“归一化后的修正混合仍按 $w$ 限制”。

## 2. 第二层错位：求解器几何与实际更新几何

令当前步的固定预条件执行矩阵为对称正定 $P_t$。这只是冻结 metric 的局部模型，不等价于包含动量、在线二阶矩和 weight decay 的完整 AdamW。若求解器给出梯度方向 $d$，实际参数更新方向是

$$
u=P_td.
$$

目标 $i$ 的一阶改善由 $g_i^Tu$ 决定。欧氏内积 $g_i^Td$ 的冲突结论不必在 $P_t$ 执行后成立。

反例：$g_w=(1,1)$，$d=(1.5,-0.1)$，则 $g_w^Td=1.4>0$，且 $\|d-g_w\|/\|g_w\|\approx0.854<1$。但取 $P=\operatorname{diag}(0.1,10)$，有

$$
g_w^TPd=0.15-1=-0.85<0.
$$

因此欧氏 trust ball 内的方向，经过各向异性预条件后甚至可能上升加权损失。MAdam 已独立指出通用 MOO solver 与 Adam 的 weighting/geometric mismatch；BM-RACO 不把 metric-aware 本身作为首创。

## 3. BM-RACO 定义

假设 $P_t\succ0$，特征值满足 $0<\mu I\preceq P_t\preceq MI$。定义实际执行几何中的目标 Gram

$$
H_t^P=G_t^TP_tG_t.
$$

对 $\kappa\ge1$，定义归一化后的偏好预算集合

$$
\mathcal Q_\kappa(w)=
\left\{q\in\Delta_m:q_i\le\kappa w_i,\ \forall i\right\}.
$$

若 $w_i=0$，该约束强制 $q_i=0$。BM-RACO 求解 metric CAGrad dual 的受限版本：

$$
q_t^*\in\arg\min_{q\in\mathcal Q_\kappa(w)}
q^TH_t^Pw
+c\sqrt{w^TH_t^Pw}\sqrt{q^TH_t^Pq}.
\tag{BM}
$$

实际执行方向定义为

$$
u_t=P_tg_w
+c\sqrt{w^TH_t^Pw}
\frac{P_tG_tq_t^*}{\sqrt{{q_t^*}^TH_t^Pq_t^*}},
\tag{1}
$$

当分母为零时使用 $u_t=P_tg_w$。更新为 $\theta_{t+1}=\theta_t-\eta u_t$。

直觉上，$q$ 已经是归一化修正混合，所以 $q_i\le\kappa w_i$ 不会再被后续系数归一化推翻；$H^P$ 则让冲突求解与优化器真正执行的一阶几何一致。

## 4. 基本性质

### 命题 2：可行性、凸性与存在性

当 $\kappa\ge1$ 时，$w\in\mathcal Q_\kappa(w)$，故集合非空。$\mathcal Q_\kappa(w)$ 是闭、有界凸多面体。因为 $H^P\succeq0$，$\sqrt{q^TH^Pq}=\|P^{1/2}Gq\|$ 是凸函数；(BM) 为凸优化问题，最优解存在。若目标在可行集相关仿射包上严格凸，则解唯一；一般情形不承诺唯一。

### 命题 3：归一化偏好预算

对任意 BM-RACO 解，

$$
\max_{i:w_i>0}\frac{q_i^*}{w_i}\le\kappa.
$$

这是一个系数层的可审计契约。它不保证最终生成质量按同一比例变化，也不保证高权重目标的一步改善必然大于低权重目标。

### 命题 4：实际执行 trust region

定义 $\|x\|_{P^{-1}}=\sqrt{x^TP^{-1}x}$，$b=P g_w$。式 (1) 的修正项 $r=u-b$ 满足

$$
\|r\|_{P^{-1}}=c\|b\|_{P^{-1}}.
$$

因此

$$
g_w^Tu=\langle b,u\rangle_{P^{-1}}
\ge(1-c)\|b\|_{P^{-1}}^2
=(1-c)g_w^TPg_w.
\tag{2}
$$

只要 $c<1$ 且 $g_w\ne0$，BM-RACO 的实际执行方向就是加权损失的严格下降方向。

### 定理 1：加权损失下降与非凸一阶收敛

设 $L_w=\sum_iw_iL_i$ 下界为 $L_w^*$，且梯度为 $\ell_w$-Lipschitz；每步 $P_t$ 满足 $\mu I\preceq P_t\preceq MI$，取固定 $c<1$。由 (2)、光滑性以及

$$
\|u_t\|^2\le M\|u_t\|_{P_t^{-1}}^2
\le M(1+c)^2g_w^TP_tg_w,
$$

若

$$
0<\eta\le\frac{1-c}{\ell_wM(1+c)^2},
$$

则

$$
L_w(\theta_{t+1})
\le L_w(\theta_t)
-\frac{\eta(1-c)}2g_w^TP_tg_w
\le L_w(\theta_t)
-\frac{\eta(1-c)\mu}{2}\|\nabla L_w(\theta_t)\|^2.
$$

求和得到

$$
\min_{0\le t<T}\|\nabla L_w(\theta_t)\|^2
\le
\frac{2(L_w(\theta_0)-L_w^*)}
{\eta(1-c)\mu T}.
$$

若存在聚点且梯度连续，则聚点为 $L_w$ 临界点；当 $w\in\Delta_m$ 时，$g_w=0$ 同时给出 Pareto-critical 的凸组合证书。

## 5. 极限关系

- $P=I$：退化为在 SGD 欧氏几何中求解的 budgeted CAGrad。
- $\kappa=1$：因 $q\in\Delta_m$ 且 $q_i\le w_i$，只能有 $q=w$；修正不允许改变用户混合比例。
- $\kappa\to\infty$ 或约束不活跃：退化为 metric CAGrad，是 MAdam/CAGrad 类强基线。
- 去掉 $P$ 修正并采用先裁再归一化：回到 RACO 的启发式 coefficient clipping 路径，但失去有限 $\kappa$ 的显式相对预算。

## 6. 尚未证明与必须攻击的地方

1. Adam 的 $P_t$ 由历史梯度估计，且带动量、偏差校正与数值截断；本推导把单步预条件矩阵视为已知 SPD，未覆盖完整 AdamW 动力学。
2. $q_i/w_i$ 是修正混合系数预算，不是 objective outcome fidelity；若梯度范数和相关性差异大，实际一阶贡献仍可能偏离用户直觉。
3. BM 子问题的 Pareto 最差改善可能低于无约束 metric CAGrad；$\kappa$ 是明确的偏好—冲突处理旋钮，不是免费改进。
4. 当前收敛到固定 $L_w$ 临界点，不覆盖动态用户权重、随机梯度偏差或最终 Pareto front controllability。
5. MAdam 已覆盖 metric-aware optimizer execution；BM-RACO 的候选增量仅是“归一化后的 multiplicative preference budget + RACO/DPO 场景 + 二者联合分析”。

## 7. 可证伪条件

- 若 RACO 在现实权重/梯度中归一化泄漏很少，偏好预算没有实际问题。
- 若固定 $\kappa$ 使最差目标改善显著劣于 metric CAGrad，预算约束不值得。
- 若把完整 AdamW/LoRA wall-clock 计入后，metric Gram 与 capped solver 带来不可接受开销，则只能保留理论诊断。
- 若已有工作已完整提出相同 capped-simplex metric CAGrad，则新颖性降为应用性复现。

## 8. 最近邻

- RACO: https://arxiv.org/abs/2602.02495
- CAGrad: https://arxiv.org/abs/2110.14048
- MAdam: https://arxiv.org/abs/2606.03904
- Pareto MTL: https://arxiv.org/abs/1912.12854
- Controllability in preference-conditioned MORL: https://arxiv.org/abs/2605.10585
