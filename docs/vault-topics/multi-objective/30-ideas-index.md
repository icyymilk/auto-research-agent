---
type: topic-index
topic: 多目标优化
section: ideas
updated: 2026-09-04
---

# 多目标优化·研究想法

## 当前优先

- [[Data-consistent RACO]]：只在确实冲突时支付多梯度与冲突修正的成本。
- [[不确定性感知的冲突触发实验]]：将 Data-consistent RACO 具体化为“一致、可靠冲突、不确定”三路 gate。

## 备选分支

- [[Noisy-RACO]]：考察偏好噪声、循环偏好与错误冲突信号。
- [[Prompt-Adaptive RACO]]：让用户权重随 prompt 或任务上下文变化。

## 继续推进的门槛

Idea 必须在同等总成本下改善 Pareto front，并且能证明 gate 或代理梯度没有系统性漏掉真冲突。

