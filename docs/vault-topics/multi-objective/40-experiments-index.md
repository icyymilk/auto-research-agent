---
type: topic-index
topic: 多目标优化
section: experiments
updated: 2026-09-05
---

# 多目标优化·实验设计

## 最小主实验

[[10_专题/多目标优化/40 实验设计/多目标无奖励对齐四Idea探索与微型实验|四 Idea 候选赛]]：统一比较 CAM、BS-RACO、CABS 与 SACR；独立评审否定“CAM/SACR 已胜出”，两者降级为待去混杂假设，BS-RACO 淘汰独立路线，CABS 仅作工程基线。

[[10_专题/多目标优化/40 实验设计/多目标四Idea独立评审与修订回执|独立评审与修订回执]]：记录 CAM 强基线与不变性失败、SACR 循环论证、原始梯度修正和进入真实小模型前的门槛。

[[10_专题/多目标优化/40 实验设计/KCD-RACO CPU微型实验|KCD-RACO CPU 微型实验]]：用有限差分验证 affine-margin DPO 梯度，并量化系数/标签代理失效与低秩 kernel 的条件性保真；下一步进入小 Transformer/LoRA 真实 autograd 核审计。

[[10_专题/多目标优化/40 实验设计/KCD-RACO 独立评审与修订回执|KCD-RACO 独立评审]]：记录首轮 Major Revision、v2 重构、复审 Minor Revision 和仍未覆盖的真实模型边界。

[[10_专题/多目标优化/40 实验设计/KCD-RACO 冻结非线性特征头微型实验|冻结特征头 Pilot]]：多 seed 随机交错计时下，显式 pair kernel 随 batch 增大 median 慢至 84.91×，朴素随机 sketch 也无净收益；KCD 已收缩为诊断假设与 TorchJD/LoRA 待验证路线。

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
