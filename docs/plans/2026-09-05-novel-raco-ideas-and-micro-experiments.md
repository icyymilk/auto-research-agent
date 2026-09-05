# RACO 更新颖 Idea 与微型实验计划

日期：2026-09-05

## 研究问题

AC-RACO 的状态触发证书具有完整确定性性质，但与 PSMGD、事件触发优化和经典信赖域存在较高概念重叠。下一步寻找不是“换刷新频率”的新切口，并用 CPU 微型实验先验证核心机制，而不是直接投入小模型训练。

## 三条候选路线

### A. Trial-step RACO

先计算 weighted-DPO 方向，用一次额外 forward 检查候选更新后的各目标损失；全部下降则接受，否则补算剩余目标梯度并回退 RACO。优点是不需要光滑常数且最坏 backward 可控制为 RACO 等价；缺点是与多目标 Armijo/line-search 思想相近，新颖性预计中等。

### B. Kernel Conflict Decomposition RACO（推荐）

利用同一批 response pair 上 DPO 梯度的结构，写成 $G=JA$、$H=G^\top G=A^\top K A$。其中 $A$ 描述标签/置信系数，$K=J^\top J$ 描述模型切空间几何。它把“数据是否冲突”与“梯度是否冲突”统一到一个精确分解，并允许研究低秩 kernel 近似、符号证书和两次 backward 的近似 RACO。优点是直接回答 RACO 尚未解释的冲突来源；风险是通用 Jacobian/NTK 计算可能抵消节省。

### C. Active Objective Acquisition RACO

先计算加权梯度，再按不确定性逐个查询最关键目标梯度，直到足以判断 weighted step 或恢复完整 RACO。优点是对目标数很多时可能节省；缺点是二目标无收益，且需要新的部分可观测优化理论。

## 本轮选择

优先验证 B，并将 A 作为后续安全执行器备选。选择标准：是否产生新的可解释对象、是否能导出精确恒等式、是否可在 CPU 上证伪、是否与 RACO 的 reward-free DPO 数据契约直接相连。

## 微型实验

1. **恒等式实验**：在线性 pairwise-DPO toy 中比较逐目标直接梯度 Gram 与 $A^\top K A$，要求相对误差小于 $10^{-10}$。
2. **代理失效实验**：固定同一 $A$ 只改变 Jacobian 几何，分别测 identity-kernel 系数代理 $A^\top A$ 和纯符号标签代理；报告冲突 prevalence、precision、recall、F1、漏报率和 margin 分桶。
3. **低秩保真实验**：截断 $K$ 的特征谱，比较 Gram 误差、冲突符号准确率、近似 CAGrad 权重以及相对精确 RACO 的最坏目标一阶改进。

## 完成标准

- 实验代码无外部网络/GPU依赖，固定随机种子并输出 JSON。
- 恒等式必须数值精确；否则 Idea 立即废弃。
- 至少找到标签一致性与真实梯度冲突不等价的构造。
- 低秩近似只有在明显少于真秩时仍保持方向/冲突质量，才保留为效率路线。
- 结果区分“结构恒等式得到验证”和“LLM 加速尚未验证”。
- 结果写入版本化报告和 Obsidian 多目标优化专题，图谱按文献综述逻辑更新。

## 执行结果

- [x] 三路线比较完成，选择 KCD-RACO；Trial-step RACO 与 Active Objective Acquisition 保留为备选。
- [x] 初步联网新颖性检索完成；Jacobian Descent Gramian 是最强通用近邻，未发现完全相同的 DPO pair-level 分解。
- [x] CPU 微型实验完成并保存配置、脚本、原始 JSON 和实验记录。
- [x] 有限差分 DPO 梯度、系数/标签代理误判和低秩条件性保真均完成量化。
- [x] 独立评审首轮 Major Revision、v2 复审 Minor Revision；重大问题关闭，八项小修已收束。
- [x] Idea、实验报告、评审回执、专题导航与关系图谱写入真实 Obsidian，并通过最终幂等复验。
- [ ] 真实小 Transformer/LoRA 的 kernel 构造成本与 wall-clock 尚未验证，是下一阶段唯一优先实验。

## 第二阶段：冻结非线性特征头 pilot

- [x] 用冻结非线性特征提取器 + 可训练线性偏好头独立验证 DPO 梯度。
- [x] 比较直接目标梯度 Gram、显式 pair kernel、随机 sketch 和 oracle SVD 上界。
- [x] $B\gg m$ 时显式 kernel 明显更贵，已删除 full-kernel 加速主张；下一关收窄为 TorchJD/LoRA 真实 autograd 对比。
