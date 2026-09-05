# AC-RACO 数学推导记录

日期：2026-09-05  
状态：独立评审重大修改已修复，等待数值 pilot  
主题：Anchor-Certified RACO（AC-RACO）

## 0. 推导迭代日志

### 第 1 轮：数据一致性门控

候选：reward gap 大且标签一致时用 weighted DPO，否则用 RACO。

放弃作为理论主线的原因：reward gap 属于数据/代理 reward 空间，无法在不增加校准假设的情况下推出参数梯度方向一致；它适合作为实验特征，不足以支撑优化安全定理。

### 第 2 轮：最后层或低维代理梯度门控

候选：用 GAPO 式最后层梯度或 PAMA 式 advantage 代理判断冲突。

降级为后续扩展的原因：若没有 $\|\hat g_i-g_i\|$ 的可验证上界，代理余弦为正不能推出完整梯度内积为正。反例是完整梯度在未观察子空间含任意大的反向分量。

### 第 3 轮：固定周期复用

候选：每 $R$ 步刷新一次完整 RACO，其余步复用结果。

放弃作为新贡献的原因：与 PSMGD 的“周期计算并复用动态权重”高度重叠，而且固定周期不能说明何时复用是安全的。

### 第 4 轮：锚点证书触发

保留方案：完整梯度只用于建立锚点 Gram 矩阵；利用梯度 Lipschitz 性和累计路径长度，对当前梯度几何做最坏情况下界。证书通过时使用当前加权梯度，失败时回退完整 RACO。该方案不复用旧方向或旧权重，刷新由数学证书而非固定时钟触发。

## 1. 问题、符号与方向约定

考虑 $m$ 个可微损失

$$
\min_\theta \big(L_1(\theta),\ldots,L_m(\theta)\big),
\qquad w\in\Delta_m,
$$

其中 $w_i\ge 0$、$\sum_iw_i=1$。定义

$$
g_i(\theta)=\nabla L_i(\theta),\quad
L_w(\theta)=\sum_iw_iL_i(\theta),\quad
g_w(\theta)=\sum_iw_i g_i(\theta).
$$

更新写成 $\theta^+=\theta-\eta d$；因此 $g_i^\top d>0$ 表示 $-d$ 是目标 $i$ 的一阶下降方向。

### 假设 A

1. $m\ge2$；每个 $L_i$ 下有界，且 $g_i$ 是 $\ell_i$-Lipschitz，$\ell_i>0$：
   $$\|g_i(x)-g_i(y)\|\le\ell_i\|x-y\|.$$
2. $\ell_w=\sum_iw_i\ell_i$。
3. 主定理讨论固定经验目标、普通欧氏梯度下降和固定步长；AdamW、动量、梯度裁剪及随机小批量另列扩展，不混写。
4. RACO 回退方向满足
   $$d_t=g_w(\theta_t)+c_t\|g_w(\theta_t)\|u_t,$$
   其中 $0\le c_t\le c<1$、$\|u_t\|\le1$。原 RACO/CAGrad-Clip 是这一形式；廉价 weighted-DPO 步对应 $c_t=0$。

## 2. 锚点信息与无需参数快照的漂移半径

在刷新时刻 $r$ 计算

$$
a_i=g_i(\theta_r),\qquad H_{ij}=a_i^\top a_j,
\qquad n_i=\|a_i\|=\sqrt{H_{ii}}.
$$

不必保存一份完整的锚点参数。维护从 $r$ 之后的累计路径长度

$$
D_t=\sum_{k=r}^{t-1}\eta_k\|d_k\|.
$$

由三角不等式，$\|\theta_t-\theta_r\|\le D_t$，故

$$
\|g_i(\theta_t)-a_i\|\le e_i(t):=\ell_iD_t.
$$

刷新后只需长期保存 $m\times m$ 的 $H$、$m$ 个 $n_i,\ell_i$ 和标量 $D_t$；不要求保存 $m$ 份完整旧梯度。

## 3. 稳健 Gram 下界

### 引理 1（目标对内积下界）

记 $g_i(\theta_t)=a_i+\delta_i$，$\|\delta_i\|\le e_i$。则对 $i\ne j$，

$$
g_i(\theta_t)^\top g_j(\theta_t)
\ge
\underline H_{ij}(D_t)
:=H_{ij}-n_i e_j-n_j e_i-e_ie_j.
$$

对角项满足

$$
\|g_i(\theta_t)\|^2
\ge
\underline H_{ii}(D_t)
:=\big[\max(n_i-e_i,0)\big]^2.
$$

**证明。** 展开

$$
(a_i+\delta_i)^\top(a_j+\delta_j)
=H_{ij}+a_i^\top\delta_j+a_j^\top\delta_i+\delta_i^\top\delta_j,
$$

三项分别由 Cauchy–Schwarz 下界为 $-n_ie_j,-n_je_i,-e_ie_j$。对角项由反三角不等式 $\|a_i+\delta_i\|\ge\max(n_i-e_i,0)$ 得到。证毕。

### 紧性说明

单独看每一项时界可取到；多个目标共享同一个参数扰动时，所有 pair 的最坏方向未必能同时取到。因此它是保守但合法的联合充分证书，不能称为精确界。

## 4. 聚合共同下降证书

定义第 $i$ 个目标相对当前加权方向的可计算下界

$$
M_i(D_t):=\sum_{j=1}^m w_j\underline H_{ij}(D_t).
$$

### 定理 1（聚合共同下降证书）

若对所有 $i$ 都有 $M_i(D_t)>0$，则当前真实加权梯度 $g_w(\theta_t)$ 是所有目标的严格共同下降方向，即

$$
g_i(\theta_t)^\top g_w(\theta_t)>0,
\qquad \forall i.
$$

**证明。** 由线性性和引理 1，

$$
g_i^\top g_w=\sum_jw_jg_i^\top g_j
\ge\sum_jw_j\underline H_{ij}=M_i(D_t)>0.
$$

证毕。

### 为什么这比“两两无冲突”更宽松

要求所有 $\underline H_{ij}\ge0$ 当然足以推出 $M_i\ge0$，但不是必要条件。某个负的交叉项可以被自身项 $w_i\|g_i\|^2$ 和其他正项抵消。因此真正的 gate 应检查 $M_i$，而非机械地要求所有 pair 都不冲突。

## 5. 有限步长下的逐目标下降

再定义完全由锚点计算的当前加权梯度范数上界

$$
U_w(D_t):=\sum_{j=1}^m w_j(n_j+e_j).
$$

由三角不等式，$\|g_w(\theta_t)\|\le U_w(D_t)$。

### 定理 2（backward 前认证的逐目标单调下降）

在定理 1 条件下令 $d_t=g_w(\theta_t)$。若固定步长在计算当前梯度前已经满足

$$
0<\eta<
\underline\eta_{\mathrm{safe}}(t)
:=\min_i
\frac{2M_i(D_t)}{\ell_iU_w(D_t)^2},
$$

则每个目标严格下降：

$$
L_i(\theta_t-\eta d_t)
\le L_i(\theta_t)-\eta M_i(D_t)
+\frac{\ell_i\eta^2}{2}U_w(D_t)^2
<L_i(\theta_t).
$$

**证明。** 定理 1 已推出 $g_i^\top d_t>0$，因而 $d_t\ne0$。对 $L_i$ 应用 descent lemma，并代入 $g_i^\top d_t\ge M_i$ 以及 $\|d_t\|\le U_w$，即得结论。证毕。

### 实现含义

gate 在 backward 前同时检查 $M_i(D_t)>0$ 和固定 $\eta<\underline\eta_{\mathrm{safe}}(t)$。两者都通过才做一次 weighted-loss backward；否则直接计算全部目标梯度并回退 RACO。这个前置次序避免“先付一次 weighted backward、随后又付 $m$ 次 objective backward”的晚拒绝成本。$U_w$ 比真实 $\|g_w\|$ 更保守，但让固定步长收敛定理和成本定理保持一致。

## 6. 非零安全半径

聚合证书的最大半径可数值求解。为了给出闭式充分条件，考虑更保守的两两正相关情形。

### 推论 1（显式信赖半径）

若锚点处 $n_i>0$ 且所有 $i\ne j$ 都满足 $H_{ij}>0$，令

$$
A_{ij}=n_i\ell_j+n_j\ell_i,\qquad B_{ij}=\ell_i\ell_j,
$$

$$
R_{ij}=
\begin{cases}
\dfrac{-A_{ij}+\sqrt{A_{ij}^2+4B_{ij}H_{ij}}}{2B_{ij}},&B_{ij}>0,\\
\dfrac{H_{ij}}{A_{ij}},&B_{ij}=0,\ A_{ij}>0,\\
+\infty,&A_{ij}=B_{ij}=0.
\end{cases}
$$

再令

$$
R_{\mathrm{pair}}=\min\left\{
\min_i\frac{n_i}{\ell_i},
\min_{i<j}R_{ij}
\right\}.
$$

则任意 $0\le D<R_{\mathrm{pair}}$ 下，所有对角下界为正且所有交叉下界严格为正，所以 $M_i(D)>0$。因此锚点附近存在非零的几何共同下降区间；固定步长还必须满足定理 2 的前置步长证书。

**边界修正。** 本推论使用严格正的交叉下界，因此即使某个 $w_i=0$，其余至少一个正权重也能令 $M_i>0$。如果只知道两两**非负**，则零权重会构成退化情形：例如 $w=(1,0)$、$g_1=(1,0)$、$g_2=(0,1)$ 时 $M_2=0$，不能保证第二目标严格下降。

## 7. 与 RACO 相同的全局加权收敛界

门控只在两种方向间选择：廉价步 $c_t=0$，刷新步为原 RACO 的 $c_t\le c$。因此可以直接推广 RACO 的下降证明，而无需假设 gate 以固定频率触发。

### 定理 3（任意门控序列下的加权驻点复杂度）

在假设 A 下，取固定 $0<\eta\le1/\ell_w$。若 $g_w(\theta_t)=0$，算法在 Pareto-critical 点终止。否则，对任意由证书产生的刷新/廉价序列，若每步方向均满足

$$
d_t=g_w(\theta_t)+c_t\|g_w(\theta_t)\|u_t,
\quad 0\le c_t\le c<1,\quad\|u_t\|\le1,
$$

则

$$
L_w(\theta_{t+1})
\le L_w(\theta_t)
-\frac{\eta}{2}(1-c^2)\|g_w(\theta_t)\|^2.
$$

若 $L_w^{\inf}>-\infty$，则

$$
\min_{0\le t<T}\|g_w(\theta_t)\|^2
\le
\frac{2\big(L_w(\theta_0)-L_w^{\inf}\big)}
{\eta(1-c^2)T}.
$$

并且 $\|g_w(\theta_t)\|\to0$。若子序列 $\theta_{t_k}\to\theta^\star$，则由全序列梯度趋零和梯度连续性有 $g_w(\theta^\star)=0$；故任何存在的聚点都是 $L_w$ 临界点和 Pareto-critical 点。同时

$$
M_{\mathrm{Pareto}}(\theta_t)
:=\min_{\lambda\in\Delta_m}\left\|\sum_i\lambda_i g_i(\theta_t)\right\|
\le\|g_w(\theta_t)\|\to0.
$$

**证明。** 对未终止步，令 $\rho_t=g_w^\top u_t/\|g_w\|\in[-1,1]$。光滑性给出

$$
L_w(\theta_{t+1})\le L_w(\theta_t)
-\eta\|g_w\|^2\left[(1+c_t\rho_t)
-\frac{\ell_w\eta}{2}(1+c_t^2+2c_t\rho_t)\right].
$$

对 $\ell_w\eta\le1$，方括号至少为 $(1-c_t^2)/2\ge(1-c^2)/2$。求和并用 $L_w$ 下界得到复杂度和平方可和性。若有收敛子序列，再用上段所述连续性得到聚点结论；取 $\lambda=w$ 得 Pareto 度量界。证毕。

### 重要解释

此定理保证的是固定用户权重的加权目标驻点和 Pareto-critical，而不是全局 Pareto 最优。廉价步额外有逐目标下降保证；刷新 RACO 步通常只有上述加权下降保证。

## 8. Objective-backward 复杂度

### 定理 4（计算成本）

令 $T$ 为终止前实际执行的更新步数，$K$ 为其中需要完整多梯度的刷新更新步数；只检测到 $g_w=0$ 而未更新参数的最后一次终止检查不计入 $T$。假设：

- 廉价步把 $\sum_iw_iL_i$ 合成一次 backward；
- 刷新步计算 $m$ 个 objective gradient，$g_w$ 由它们线性组合，无额外 backward；
- gate 的 Gram 与标量运算不计作 backward。

则 objective-backward 总数为

$$
B_{\mathrm{AC}}=(T-K)+mK=T+(m-1)K.
$$

因为 gate 的方向与步长检查都在当前 backward 前完成，不存在晚拒绝项。逐步 RACO 为 $B_{\mathrm{RACO}}=mT$，故比例为

$$
\frac{B_{\mathrm{AC}}}{B_{\mathrm{RACO}}}
=\frac1m+\frac{m-1}{m}\rho,
\qquad \rho=K/T.
$$

最坏 $K=T$ 时等于 RACO；若条件性地有 $K=o(T)$，比例趋于 $1/m$。这里没有证明 $K=o(T)$：即使两个目标完全相同，累计路径长度的保守性也可能造成稳定的常数刷新率，因此刷新率是必须实测的核心量。

### 现实成本边界

一次“加权 loss backward”仍可能需要对所有目标样本做 forward；因此该定理只计算 backward 等价次数，不等同于 wall-clock 加速。最终论文必须同时报告 forward、backward、显存、通信和真实时间。

## 9. 误差球条件下的单步鲁棒扩展

RACO 算法写成 minibatch，但其公开收敛证明把 $g_i$ 当作 $\nabla L_i$ 使用。AC-RACO 不沿用这一隐含跳步。

设锚点观测梯度 $\hat a_i$ 满足事件

$$
\|\hat a_i-g_i(\theta_r)\|\le\beta_i^r,
$$

当前一次加权 backward 得到 $\hat g_w$，满足

$$
\|\hat g_w-g_w(\theta_t)\|\le\beta_w^t.
$$

若这些事件以联合概率至少 $1-\delta$ 成立，把确定性误差半径替换为

$$
E_i(t)=\beta_i^r+\ell_iD_t
$$

即可用引理 1 的同一公式构造 $\underline H_{ij}^{\mathrm{noise}}$ 和 $M_i^{\mathrm{noise}}$。又因

$$
\|g_i(\theta_t)\|\le\|\hat a_i\|+E_i,
$$

有

$$
g_i(\theta_t)^\top\hat g_w
\ge
C_i(t):=M_i^{\mathrm{noise}}(t)
-(\|\hat a_i\|+E_i)\beta_w^t.
$$

### 推论 2（给定联合误差事件时的廉价步安全）

在上述联合事件上，若全部 $C_i(t)>0$ 且

$$
0<\eta_t<\min_i
\frac{2C_i(t)}{\ell_i\|\hat g_w\|^2},
$$

则该小批量方向对所有真实目标产生有限下降；若误差事件本身具有至少 $1-\delta$ 的概率，结论才继承这一概率。当前尚未给出 DPO 梯度所需的浓缩条件和可计算 $\beta$，所以这不是可部署的随机证书。

### 尚未声称的性质

这只是单步安全扩展。若要得到随机算法的全局收敛率，还需规定 $\beta_t$ 如何随 batch size 衰减、事件如何跨 $T$ 步联合、以及刷新步的随机 RACO 误差。本 Idea 当前不把这些未完成条件包装成定理。

## 10. 反例与失效边界

### 反例 1：只看锚点符号而不扣漂移项会误判

一维二目标令锚点梯度 $a_1=a_2=1$。移动后可有 $g_1=1$、$g_2=-1$；锚点内积为正，当前内积为负。若没有 $\ell_iD$ 误差项，旧 Gram 会错误放行。

### 反例 2：低估光滑常数破坏证书

令 $L_2(\theta)=\tfrac{K}{2}\theta^2-b\theta$，真实梯度 Lipschitz 常数为 $K$。若使用 $\hat\ell_2<K$，计算出的误差半径过小，可能在 $g_2$ 已换向后仍宣称安全。因此实际系统必须把 $\ell_i$ 估计当作安全关键量，并允许回溯否决。

### 反例 3：代理子空间对齐不推出全梯度对齐

令代理只观察第一维，$\hat g_1=\hat g_2=(1,0)$；完整梯度取 $g_1=(1,A)$、$g_2=(1,-A)$。当 $A>1$ 时 $g_1^\top g_2=1-A^2<0$。所以“最后层余弦为正”没有误差界时不能充当证明证书。

### 反例 4：加权驻点不等于 Pareto 最优

非凸目标可能存在 $g_w=0$ 的鞍点或局部极值。定理 3 只给出一阶 Pareto-critical 必要条件，不能推出全局 Pareto front。

### 反例 5：共同下降方向不保证任意步长下降

即使 $g_i^\top g_w>0$，过大的 $\eta$ 仍会因曲率项使 $L_i$ 上升。因此定理 1 不能脱离定理 2 的步长条件被描述为“每步所有目标都下降”。

### 反例 6：任意缩短步长会破坏固定步长收敛结论

令 $L(\theta)=\tfrac12\theta^2$、$d_t=\theta_t$、$\eta_t=2^{-t-2}$。虽然每步都下降且 $\eta_t<1$，但 $\sum_t\eta_t<\infty$，迭代可停在非零梯度处。因此主算法采用固定步长和前置证书，不再用临时缩步长规避 gate。

### 反例 7：累计路径长度可能导致常数刷新率

令 $L_1=L_2=\tfrac12\theta^2$。路径上目标完全一致，但 $D_t$ 不利用轨迹回转，证书仍会在若干步后失效并刷新。因此“趋近每步一次 backward”只是 $K=o(T)$ 条件下的复杂度极限，不是已证明的运行行为。

## 11. 与最近邻的可检验区别

| 方法 | 何时算完整多梯度 | 非完整步用什么 | 触发机制 | 主要保证 |
|---|---|---|---|---|
| RACO | 每一步 | 无 | 无 | 加权临界 + Pareto-critical |
| PSMGD | 固定每 $R$ 步 | 复用旧动态权重 | 时钟 | 多类凸性下随机收敛率 |
| FAMO | 不做完整梯度操作 | 损失历史更新权重 | 学习动态 | $O(1)$ 时空的平衡优化 |
| GAPO/P-GAPO | 理论每步；实验可用最后层代理 | 代理梯度 | 固定代理 | 共同方向/偏好权衡，代理忠实度未闭合 |
| AC-RACO | 前置证书失败时 | 当前用户加权梯度 | 状态相关安全证书 | 固定步长下原 RACO 全局界 + 证书步逐目标下降 + 成本公式 |

最接近的是 PSMGD。AC-RACO 可主张的潜在新意不是“少算多梯度”或新的 Pareto 收敛机制，而是 **固定用户权重、状态证书触发、不复用旧方向/旧动态权重、与 RACO 安全回退结合**。鲁棒 Gram 界、Lipschitz 信赖半径和事件触发各自都是标准技术，当前新颖性仅评 5/10、重叠风险 medium-high；投稿前必须做事件触发与 lazy/stale-gradient MOO 的系统检索。

## 12. 算法伪代码

```text
input: weights w, RACO radius c<1, valid bounds ℓ_i>0,
       fixed step 0<η≤1/ℓ_w
refresh at θ_0:
    compute all g_i and g_w
    if ||g_w|| = 0: terminate
    build H, n; compute RACO direction d
    update θ; D ← η||d||

for t = 1,...,T-1:
    build lower Gram matrix from H, n, ℓ_i and D
    compute M_i(D) and U_w(D) from anchor data
    if all M_i(D)>0 and fixed η satisfies the anchor-only step certificate:
        compute current weighted gradient d = g_w with one backward
        θ ← θ - ηd
        D ← D + ||θ_new - θ_old||  # SGD 下等于 η||d||
        continue
    compute all current g_i
    form g_w; if ||g_w|| = 0: terminate
    rebuild H, n at current θ
    compute clipped RACO direction d
    θ ← θ - ηd
    D ← η||d||
```

理论版本使用普通 SGD 和固定 $\eta$。实际 AdamW 版本必须累计真实参数位移 $\|\theta_{t+1}-\theta_t\|$，但这只修复漂移上界，不会自动继承欧氏方向的下降与收敛证明；因此 AdamW 只能先标为经验扩展。刷新最长期限可作为防止局部常数失真的工程保护。

## 13. 实验与可证伪路线

### 阶段 A：二维二次函数单元实验

- 穷举不同 Gram、曲率和权重；验证所有证书通过步的真实损失下降。
- 人为低估 $\ell_i$，确认反例能被监测指标捕获；加入晚拒绝反例、零权重、$g_w=0$ 终止和相同目标常数刷新率测试。
- 比较固定周期与证书触发的刷新数。

### 阶段 B：小模型离线多目标 DPO

- 模型：0.5B 跑通，1.5B 主结果；LoRA。
- 目标：先 helpfulness/harmlessness，再扩展第三目标。
- 基线：weighted DPO、RACO、PSMGD 风格固定周期、FAMO、最后层 proxy gate。
- 公平预算：相同训练样本、token、optimizer step；同时报告 objective-backward 与 wall-clock。
- 主指标：Pareto hypervolume、各目标 win rate、用户权重响应、刷新率、证书覆盖率、假阳性率。

### 阶段 C：随机证书校准

- 用周期性大 batch 作为近似真梯度，测量 $\beta_i$ 覆盖率。
- 画出证书覆盖率—错误放行率—成本的 Pareto 曲线。
- 若现实 $\beta_i$ 使证书几乎永不触发，则停止扩展，不进入大模型实验。

## 14. 当前成熟度判断

独立复审确认重大一致性缺口已关闭：固定步长算法、确定性稳健 Gram 界、聚合共同下降、backward 前有限步下降证书、显式局部半径、任意 gate 的 RACO 型全局界、无晚拒绝的 objective-backward 复杂度、误差球单步扩展和七类反例，在所列确定性假设下相互一致。

尚未完成且不应伪装完成：随机 AC-RACO 的端到端收敛率、可用的深网光滑常数估计器、AdamW 理论、真实训练加速、新颖性的同行级确认。这些属于后续论文工作，而不是当前固定步长确定性算法的数学定义漏洞。

## 15. 原始证据

- Chen et al., *Reward-free Alignment for Conflicting Objectives*，RACO Algorithm 1、Theorem 3.1、Theorem 3.2 与 Appendix B。
- Xu et al., *PSMGD: Periodic Stochastic Multi-Gradient Descent for Fast Multi-Objective Optimization*，Algorithm 1 与 BP complexity。
- Liu et al., *FAMO: Fast Adaptive Multitask Optimization*。
- Liu et al., *Conflict-Averse Gradient Descent for Multi-task Learning*。
- 本地深读：GAPO/P-GAPO、PAMA、Reward Consistency、SIPO、OrthAlign。
