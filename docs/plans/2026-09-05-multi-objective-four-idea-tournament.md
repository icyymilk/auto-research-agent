# 多目标无奖励对齐四 Idea 候选赛计划

日期：2026-09-05  
状态：执行中

## 目标

沿用 RACO 文献地图与六篇核心论文深读中的四个空白——冲突来源、噪声/循环偏好、batch 波动和按需冲突处理——提出 4 个彼此可区分的研究 Idea，并在同一套 CPU 合成实验中做可证伪比较。微型实验只验证机制，不宣称真实 LLM 训练、Pareto front 或 GPU 加速成立。

## 文献边界与最近邻

- RACO、PCGrad、CAGrad、MGDA：梯度冲突与 Pareto 更新的直接基线。
- Jacobian Descent / TorchJD：Gramian 与 Jacobian 工程实现，限制 KCD 类方法的新颖性。
- Reward Consistency、DPOC：数据冲突筛选或软降权，限制“发现冲突样本”本身的新颖性。
- PiKE：按梯度结构自适应混合数据，限制 batch 调度的新颖性。
- RMO-DPO 等稳健多目标方法：限制简单鲁棒统计或噪声加权的新颖性。

## 四个候选 Idea

### I1：CAM-DPO（Conflict Attribution Map）

v1 将 $H=A^TKA$ 拆为行内项 $A^T\operatorname{diag}(K)A$ 与跨行项 $A^T(K-\operatorname{diag}(K))A$。独立评审指出该分解依赖样本拆分方式，不能解释为因果“数据/模型来源”；修订后仅把它当作待检验交互统计量，并加入 label/coefficient-only 强基线。

### I2：BS-RACO（Bootstrap-Stable RACO）

只有当冲突在重采样后稳定存在时才启动冲突规避；置信区间跨过零则视为不确定，而不是把一次 batch 的负内积当真。实验在高斯噪声、重尾噪声和循环式符号翻转下比较单次符号、固定 margin 与 bootstrap 稳定门。

### I3：CABS-DPO（Conflict-Aware Balanced Scheduling）

按偏好模式与代理表示簇分层组 batch，使每个 batch 更接近全局目标梯度结构。实验比较随机 batching、仅标签分层、标签+几何分层，报告 Gram 偏差、冲突符号误判和 batch 梯度方差；同时核对整轮样本均被使用时的无偏边界。

### I4：SACR-DPO（Source-Adaptive Conflict Routing）

v1 根据 CAM 标签选择软降权或 CAGrad。独立评审发现生成器同时规定标签与哪个处理器天然占优，构成循环论证；修订后该 Idea 只保留为“满足不变性的交互分数能否预测真实干预相对收益”的待去混杂假设。

## 统一实验与淘汰标准

1. 固定随机种子，所有 Idea 共用合成任务生成器与结果 JSON。
2. I1：代理相关度达到 0.8 时，来源分类准确率须明显超过多数类/标签基线；否则不支持。
3. I2：在相近召回率下，bootstrap 门的误触发率须稳定低于单次符号门，并披露重采样计算代价；否则不支持。
4. I3：标签+几何分层须同时降低 Gram 误差和符号误判，且整轮平均梯度偏差近零；若只是在 oracle 特征下成立，降级为工程技巧。
5. I4：估计路由的风险调整效用须优于至少两个固定策略并接近 oracle；若不优于 always-CAGrad 或依赖真来源，淘汰。
6. 对每个 Idea 给出：支持程度、最强反例、最近邻重叠、新颖性评分、下一步最小真实实验。

## 实施与验收

- [x] 新增纯 NumPy、无需网络/GPU 的可复现实验套件。
- [x] 运行静态检查、确定性复跑与关键数值断言。
- [x] 将原始结果、中文报告和四张 Idea 卡写入仓库。
- [x] 更新 Obsidian 多目标专题和关系图谱，执行 preview → apply → verify。
- [x] 实验全部完成后，派独立子 Agent 盲审、排序并检查过度外推；首轮 Major、二轮 Minor、七项修正后最终 Pass。
- [x] 更新 INDEX、HANDOFF、memory、CHANGELOG 与 Git 状态证据。
