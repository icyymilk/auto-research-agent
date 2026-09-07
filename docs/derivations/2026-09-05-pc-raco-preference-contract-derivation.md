# PC-RACO 数学推导：最小偏好松弛与可拒绝契约

日期：2026-09-05
证明范围：确定性、全批梯度、固定 SPD 执行 metric；随机 AdamW 与最终效用不在本证明内。

## 1. 设定

有 $m$ 个可微损失 $L_i(\theta)$，梯度矩阵 $G=[g_1,\ldots,g_m]$，用户权重 $w\in\Delta_m$ 且暂设 $w_i>0$。令 $g_w=Gw$。优化器执行 metric 为 $P\succ0$，Gram 矩阵 $H=G^TPG\succeq0$。

metric-CAGrad dual 目标写为

\[
F(q)=q^THw+c\sqrt{w^THw}\sqrt{q^THq},\qquad q\in\Delta_m,\quad 0<c<1.
\]

记 $q^\star\in\arg\min_{q\in\Delta_m}F(q)$。

## 2. RACO 裁剪并不约束归一化后的混合

RACO 对 simplex 解 $p$ 做 $\tilde p_i=\min(p_i,w_i)$，再令 $q=\tilde p/(\mathbf 1^T\tilde p)$。取一维冲突梯度 $G=[1,-a]$，$a>0$，以及 $w=(1-\epsilon,\epsilon)$，其中 $0<\epsilon<1/(1+a)$。此时 $g_w=1-(1+a)\epsilon>0$。令 $z=Gp\in[-a,1]$，dual 目标可写为

\[
F(p)=g_wz+c|g_w||z|=
\begin{cases}
(1+c)g_wz,&z\ge0,\\
(1-c)g_wz,&z<0.
\end{cases}
\]

因为 $0<c<1$，两段都随 $z$ 严格增加；而 $z=-a+(1+a)p_1$，故唯一最优解是 $p^\star=(0,1)$。裁剪后 $\tilde p=(0,\epsilon)$、归一化后 $q=(0,1)$，因此 $q_2/w_2=1/\epsilon\to\infty$。这只说明 correction mixture 的系数语义，不等价于最终行为效用同倍数放大。

## 3. 固定预算为何不足

定义 $\mathcal Q_\kappa(w)=\{q\in\Delta_m:q_i\le\kappa w_i\}$ 和 $V(\kappa)=\min_{q\in\mathcal Q_\kappa(w)}F(q)$。由于 $w\in\mathcal Q_\kappa(w)$，集合对 $\kappa\ge1$ 非空。固定 $\kappa$ 能控制系数泄漏，却没有回答“为消除指定比例的 dual gap 究竟需要多少预算”。

## 4. Preference Contract 原问题

令 $\Delta_F=F(w)-F(q^\star)\ge0$。给定 dual-gap 消除比例 $\rho\in[0,1]$，设 $C_\rho=F(w)-\rho\Delta_F$，求

\[
\begin{aligned}
\min_{q,t}\quad &t\\
\text{s.t.}\quad&q\ge0,\quad \mathbf1^Tq=1,\\
&q_i\le tw_i,\quad i=1,\ldots,m,\\
&F(q)\le C_\rho,\quad t\ge1.
\end{aligned}
\tag{PC}
\]

### 命题 1：凸性与可达性

$q\mapsto q^THw$ 仿射，$q\mapsto\sqrt{q^THq}=\|P^{1/2}Gq\|_2$ 是半范数，故 $F$ 凸。(PC) 的其余约束均为仿射或凸函数的 sublevel set，所以是凸问题。

令 $t^\star=\max_i q_i^\star/w_i$，则 $(q^\star,t^\star)$ 对任意 $\rho\le1$ 可行，最优解存在。且 $q_i^\star\le1$，故 $t^\star\le1/w_{\min}$。

### 命题 2：最小泄漏证书

对任意 $q$，满足 $q_i\le tw_i$ 的最小 $t$ 正是 $\Lambda(q;w)=\max_i q_i/w_i$。因此 (PC) 的最优值 $t_\rho$ 是消除 $\rho$ 比例 CAGrad dual optimality gap 所需的全局最小 multiplicative coefficient relaxation；任何达到相同 dual 阈值的混合均有 $\Lambda(q;w)\ge t_\rho$。对一般中间点，$F(q)$ 不等于实际最差目标改善，因此这里没有 primal 收益比例保证。

### 命题 3：端点与单调性

- $\rho=0$ 时 $q=w,t=1$ 可行，且 simplex 上 $t\ge1$，所以 $t_0=1$。
- $\rho=1$ 时可行点必须达到全局最优值，故 $t_1$ 是 dual 最优解集合中的最小泄漏。
- 若 $\rho_1\le\rho_2$，后者可行域包含于前者，故 $t_{\rho_1}\le t_{\rho_2}$。

$V(\kappa)$ 随 $\kappa$ 单调不增。凸性可直接证明：取 $\kappa_1,\kappa_2$ 的最优解 $q_1,q_2$，则 $\lambda q_1+(1-\lambda)q_2$ 对 $\lambda\kappa_1+(1-\lambda)\kappa_2$ 可行；结合 $F$ 的凸性即得 $V$ 凸。

### 命题 4：硬契约下的最大可恢复率

给定用户上限 $\bar\kappa$ 且 $\Delta_F>0$，定义

\[
\rho_{\max}(\bar\kappa)=\frac{F(w)-V(\bar\kappa)}{F(w)-F(q^\star)}\in[0,1].
\]

当请求 $\rho>\rho_{\max}$ 时，在该契约内不可行。算法应返回不可行证书与 $\rho_{\max}$，不能静默扩大预算。

## 5. 实际执行方向与下降保证

给任意 (PC) 解 $q$，定义

\[
u=Pg_w+c\sqrt{g_w^TPg_w}\frac{PGq}{\sqrt{q^THq}},
\]

当 $Gq\ne0$ 时，在 $P^{-1}$ metric 中修正项范数恰为基线范数的 $c$ 倍；若 $Gq=0$，取 $u=Pg_w$，该比例为 0。由 Cauchy–Schwarz，

\[
g_w^Tu\ge(1-c)g_w^TPg_w>0
\]

只要 $g_w\ne0$。

若 $L_w=\sum_iw_iL_i$ 为 $L_w$-smooth，且 $\mu I\preceq P\preceq MI$，则 $\|u\|\le M(1+c)\|g_w\|$。当

\[
\eta\le\frac{(1-c)\mu}{L_wM^2(1+c)^2}
\]

时，descent lemma 给出

\[
L_w(\theta-\eta u)\le L_w(\theta)-\frac{\eta(1-c)\mu}{2}\|g_w\|^2.
\]

累加 $T$ 步得到

\[
\min_{0\le t<T}\|\nabla L_w(\theta_t)\|^2
\le\frac{2(L_w(\theta_0)-L_w^\inf)}{\eta(1-c)\mu T}.
\]

这是 weighted stationarity 的确定性界；不能推出每个目标单调下降或最终生成质量受控。

## 6. 边界与可证伪点

- 若 $w_i=0$，有限 multiplicative contract 强制 $q_i=0$。引入 floor 或 additive budget 会改变用户契约，必须显式声明。
- AdamW 的 $P_t$、动量和权重衰减随时间变化；证明只覆盖每步冻结 SPD metric 和纯预条件梯度部分。
- 本文控制的是 CAGrad dual optimality gap；对非最优中间 $q$，它不是 primal worst-objective improvement，更不是最终输出 utility。
- 系数证书依赖目标梯度的尺度与 dual 表示；梯度线性相关时，不同 $q$ 甚至可产生相同方向。因此它审计的是 RACO/CAGrad 选定的 correction representation，不是与目标参数化无关的行为量。
- 若真实 $t_\rho\approx1$、与行为偏移无关、metric 近似成本过高，或已有同构最小松弛证书，则路线降级。
