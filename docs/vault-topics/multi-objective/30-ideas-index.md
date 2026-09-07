---
type: topic-index
topic: 多目标优化
section: ideas
updated: 2026-09-05
---

# 多目标优化·研究想法

## 当前优先候选

- [[10_专题/多目标优化/30 研究想法/PC-RACO：偏好契约下的冲突规避|PC-RACO]]：审计 RACO 归一化后的修正系数，并计算消除指定比例 CAGrad dual gap 所需的最小松弛；超出用户上限时返回不可行证书。当前为 `auditing-hypothesis`。
- [[10_专题/多目标优化/30 研究想法/PC-RACO 数学推导记录|PC-RACO 数学推导]]：最小松弛凸问题、端点/单调性、硬契约最大 dual-gap 消除率及固定 SPD 执行 metric 下的下降界。
- [[10_专题/多目标优化/40 实验设计/PC-RACO独立评审与修订回执|PC-RACO 独立评审]]：记录 Major→Minor→Pass；Pass 仅认可审计与证书的内部一致性。
- [[10_专题/多目标优化/30 研究想法/RACO-MGDA Idea尝试台账|RACO/MGDA Idea 尝试台账]]：集中记录 AC、KCD、CAM、SACR、BS、CABS、BM、PC 等所有尝试及淘汰原因，避免失败路线从历史中消失。

## 已降级但保留的推导

- [[10_专题/多目标优化/30 研究想法/BM-RACO：预算化执行几何|BM-RACO]]：固定预算严格守住修正混合，但会明显增加 CAGrad dual gap 并削弱最差目标方向指标，现只作 PC-RACO 消融。
- [[10_专题/多目标优化/30 研究想法/BM-RACO 数学推导记录|BM-RACO 数学推导]]：保留归一化泄漏反例、metric trust-region 和收敛推导。

## 待去混杂的研究假设

- [[10_专题/多目标优化/30 研究想法/SACR-DPO：按冲突来源自适应路由|SACR-DPO]]：当前受控实验存在生成器—策略循环论证；只保留“交互分数能否预测干预收益”的待验证问题。
- [[10_专题/多目标优化/30 研究想法/CAM-DPO：偏好冲突来源图|CAM-DPO]]：行内—跨行分解依赖样本表示，且当前被系数-only 基线击败，须先解决不变性与去混杂。
- [[10_专题/多目标优化/30 研究想法/KCD-RACO：DPO冲突的核分解|KCD-RACO]]：核分解的诊断价值保留；冻结头 pilot 已否定显式 full-kernel 加速，下一步只检验训练中间量可复用的 LoRA/TorchJD 路线。
- [[10_专题/多目标优化/30 研究想法/AC-RACO：锚点证书触发的低成本多目标无奖励对齐|AC-RACO]]：用可证明的锚点安全证书决定何时只做一次加权 backward，证书失败才回退完整 RACO。
- [[10_专题/多目标优化/30 研究想法/AC-RACO 数学推导记录|AC-RACO 数学推导记录]]：包含稳健 Gram 下界、共同下降、全局收敛界、成本公式、随机扩展和反例。
- [[Data-consistent RACO]]：只在确实冲突时支付多梯度与冲突修正的成本。
- [[不确定性感知的冲突触发实验]]：将 Data-consistent RACO 具体化为“一致、可靠冲突、不确定”三路 gate。

## 备选分支

- [[10_专题/多目标优化/30 研究想法/CABS-DPO：冲突感知的平衡组批|CABS-DPO]]：有 10%–20% 的稳定性改善，但与分层抽样/PiKE 重叠，只作为工程基线。
- [[10_专题/多目标优化/30 研究想法/BS-RACO：Bootstrap稳定冲突触发|BS-RACO]]：误触发接近零但约 90% case 不确定，已淘汰为独立主线，仅保留作校准工具。
- [[Noisy-RACO]]：考察偏好噪声、循环偏好与错误冲突信号。
- [[Prompt-Adaptive RACO]]：让用户权重随 prompt 或任务上下文变化。

## 继续推进的门槛

性能型 Idea 必须在同等总成本下改善 Pareto front，并证明 gate 或代理梯度没有系统性漏掉真冲突。证书型 PC-RACO 的门槛不同：必须证明最小偏好价格在真实 AdamW 训练中并非恒等于 1，且能预测实际行为偏移；否则只保留为审计工具。CAM/SACR 的下一门槛是小模型来源 AUROC > 0.75 且成本—性能曲线优于 always-RACO；KCD-RACO 必须证明真实 DPO pair kernel 可便宜获得；AC-RACO 必须证明现实 batch 下的证书覆盖率不是接近零。
