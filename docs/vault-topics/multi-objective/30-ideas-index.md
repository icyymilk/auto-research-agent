---
type: topic-index
topic: 多目标优化
section: ideas
updated: 2026-09-05
---

# 多目标优化·研究想法

## 当前优先

- [[10_专题/多目标优化/30 研究想法/KCD-RACO：DPO冲突的核分解|KCD-RACO]]：把多目标 DPO 梯度 Gram 精确拆成偏好系数 $A$ 与 response-pair kernel $K$，先解释冲突来源，再测试低秩近似能否减少逐目标 backward。
- [[10_专题/多目标优化/30 研究想法/AC-RACO：锚点证书触发的低成本多目标无奖励对齐|AC-RACO]]：用可证明的锚点安全证书决定何时只做一次加权 backward，证书失败才回退完整 RACO。
- [[10_专题/多目标优化/30 研究想法/AC-RACO 数学推导记录|AC-RACO 数学推导记录]]：包含稳健 Gram 下界、共同下降、全局收敛界、成本公式、随机扩展和反例。
- [[Data-consistent RACO]]：只在确实冲突时支付多梯度与冲突修正的成本。
- [[不确定性感知的冲突触发实验]]：将 Data-consistent RACO 具体化为“一致、可靠冲突、不确定”三路 gate。

## 备选分支

- [[Noisy-RACO]]：考察偏好噪声、循环偏好与错误冲突信号。
- [[Prompt-Adaptive RACO]]：让用户权重随 prompt 或任务上下文变化。

## 继续推进的门槛

Idea 必须在同等总成本下改善 Pareto front，并且能证明 gate 或代理梯度没有系统性漏掉真冲突。KCD-RACO 必须证明真实 DPO pair kernel 可便宜获得且具有可压缩结构；AC-RACO 还必须证明现实 batch 下的证书覆盖率不是接近零。
