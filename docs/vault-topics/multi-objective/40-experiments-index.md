---
type: topic-index
topic: 多目标优化
section: experiments
updated: 2026-09-04
---

# 多目标优化·实验设计

## 最小主实验

[[不确定性感知的冲突触发实验]]：用 0.5B–3B 模型和两个目标比较 weighted DPO、全程 RACO、RCS-only 和 uncertainty-gated RACO。

统一记录：

- 每步 objective backward 数量。
- 峰值显存和 wall-clock。
- 生成与 judge token 数。
- 样本冲突率、误判率和 Pareto hypervolume。

## 机制审计

[[代理方向忠实度审计]]：比较 PAMA advantage、GAPO 最后一层梯度、低维 sketch 和完整梯度的余弦相似度、共同下降率和最终 Pareto 指标。

## 后续扩展

- [[Data-consistent RACO Pilot]]
- [[三目标以上裁剪实验]]
- [[等成本 Pareto 评估]]

