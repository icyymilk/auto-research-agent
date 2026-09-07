# RACO / CAGrad / MGDA 故事优先的优化 Idea 计划

日期：2026-09-05
状态：完成（PC-RACO 审计假设；不含真实模型训练）

## 目标

不再从模块拼装出发，而按“承诺—矛盾—优化对象—非平凡性质—反例—实验”的顺序重新构思。要求最终 Idea 能用一句直觉讲清楚，并明确哪些主张来自数学、哪些只由微型实验支持。

## 从文献承诺出发

- MGDA：寻找 Pareto 共同方向，但可能落到任意 Pareto-critical 点，缺少用户偏好锚点。
- CAGrad：在用户/平均梯度附近最大化最差局部改善，使用欧氏 trust ball。
- RACO：用用户权重替代平均权重，并将 CAGrad dual 系数裁为 $\tilde p_i=\min(p_i,w_i)$，随后归一化 $G\tilde p$ 形成修正方向。
- 实际 LLM 训练通常由 Adam/AdamW 执行，而 RACO 的理论更新按 SGD/欧氏几何书写。MAdam 已指出通用 MOO solver 与 Adam 之间存在权重和几何错配，因此任何 metric-aware 主张必须以它为强最近邻。

## 三个故事候选

### A. Monotone Preference-Response RACO

矛盾：提高某目标权重，不保证 RACO 对该目标的一阶改善单调增加。候选方法联合投影一条权重网格上的 RACO 方向，使局部响应单调。

优点：用户控制故事直观；可连接 2026 年 preference-conditioned MORL controllability 指标。缺点：跨权重方向的局部单调不自动推出不同训练轨迹的最终行为单调；需要条件模型或模型束才能形成完整算法。暂不作为主线。

### B. Statistical-Confidence RACO

矛盾：RACO 可能在解决 mini-batch 抽样噪声，而不是真实总体冲突。候选方法以梯度置信椭球构造 robust common-descent SOCP，并对不确定目标自适应扩 batch。

优点：随机语义严谨；缺点：随机多梯度偏差、robust MOO 与上一轮 bootstrap gate 最近邻很强，且低覆盖/额外样本成本已出现负证据。暂不作为主线。

### C. Budgeted Metric RACO（BM-RACO，第一轮主线，已降级）

矛盾一：RACO 在归一化前裁系数，但归一化会重新放大低权重目标。例：$w=(0.9,0.1)$、裁后系数 $(0.01,0.1)$，归一后第二目标占修正混合的 90.9%，并非 10%。

矛盾二：RACO 在欧氏梯度几何中求方向，AdamW 实际执行预条件更新；真正的一阶改善由 $g_i^TPd$ 决定，而不是 $g_i^Td$。

统一原则：**约束必须施加在归一化后、实际执行的几何中。** BM-RACO 在 capped simplex $q_i\le\kappa w_i$ 上直接求归一化修正混合，并以固定 SPD 矩阵 $P$ 构造 Gram $G^TPG$。第一轮实验确认约束有效，但固定预算显著增加 CAGrad dual gap，故不能作为“免费改进”。

### D. Preference-Contract RACO（PC-RACO，第二轮主线）

新的问题不是“选哪个 $\kappa$”，而是“为消除指定比例 $\rho$ 的 CAGrad dual gap，最少必须把某个修正系数相对用户权重放大多少”。PC-RACO 联合最小化乘法预算，并在硬上限内不可行时报告最大可达率。它是 RACO correction-coefficient 审计与最小松弛证书，不是新的梯度聚合原理。

## 主线验收门槛与结果

1. 给出 RACO 裁剪后相对权重泄漏可随 $w_{\min}\to0$ 发散的构造。
2. 证明 capped simplex 非空、子问题凸且最优解存在。
3. 证明实际更新在 $P^{-1}$ metric 的 trust region 内，并推出加权损失下降与非凸一阶收敛界。
4. 明确 $q_i\le\kappa w_i$ 只约束修正混合质量，不等于最终输出效用或逐目标改善排序。
5. 微型实验必须包含 RACO、metric CAGrad（MAdam 风格强基线）、BM-RACO 和 weighted update，并报告偏好泄漏、实际加权下降失败率、最差目标改善与代价。
6. 若 BM-RACO 只满足人为定义的 leakage，而相对 metric CAGrad 没有可量化的偏好—Pareto折中，降级为理论注释，不进入模型训练。**已触发：BM-RACO 降级为消融。**
7. 完成后派独立子 Agent 检查公式、求解器、最近邻重叠和故事是否过度包装。

第二轮 PC-RACO 新增门槛：最小预算问题必须是凸的；给出端点、单调性、硬契约不可行证书；实验必须直接报告消除 50%/90% dual gap 的系数松弛，不能只报自选 $\kappa$ 的好看指标。首轮独立评审为 Major Revision；无界族、术语、内部求解证书和分层统计已修正，正在复审。

## 整理与图谱

- [x] 建立长期 Idea 尝试台账，保留 AC-RACO、KCD、CAM、SACR、BS、CABS 及本轮候选的状态与失败原因。
- [x] 写 BM-RACO/PC-RACO Idea 卡、推导记录和微型实验。
- [x] 写独立评审回执并按意见修订；独立评审为 Major → Minor → Pass。
- [x] 更新多目标专题 Idea/实验索引；关系按“RACO 承诺 → 归一化后系数泄漏 / 固定 SPD metric mismatch → BM 负结果 → PC 最小松弛证书 → 实验/评审”组织。
- [x] 执行 Obsidian preview → apply → verify，不修改 Zotero；最终 dry-run 为 skip 100。
