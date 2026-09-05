# KCD-RACO 独立评审与修订回执

日期：2026-09-05  
评审方式：独立子 Agent 只读评审；主 Agent 修订实验后复审

## 最终结论

第一轮为 **Major Revision**，v2 复审为 **Minor Revision**。完成剩余报告语义和边界修订后，当前只允许保留三个受限结论：

1. $G=JA$、$H=A^\top K A$ 在 affine-margin logistic DPO toy 上通过有限差分检查；
2. identity-kernel coefficient proxy 与 pure-label proxy 会漏报真实梯度冲突；
3. 人工低秩/簇 kernel 可被谱截断恢复，各向同性 kernel 不行。

这不是投稿级新颖性、真实 kernel estimator、LLM 加速或 Pareto 改善的通过证明。

## 第一轮 Major Revision

评审指出：

- 原恒等式实验是同一矩阵乘法的循环验证；
- `A^TA` 被错误称为“纯标签”；
- 不同几何重新生成 $A$，无法隔离 kernel 因果作用；
- 冲突稀少，总 accuracy 掩盖低 recall；
- 固定 1200 步求解器的 KKT residual 最高约 0.66，不能称为精确基准；
- 没有测谱尾证书 coverage；
- 符号证书被混同为权重/方向证书；
- 新颖性高估，忽略 Jacobian Descent/TorchJD 的强重叠。

## v2 核心修复

- 新增独立标量 DPO loss 和中心有限差分梯度。
- 每个 trial 固定 base logits、偏好符号和 $A$，只改变 $J/K$。
- 分开 identity-kernel coefficient proxy 与 pure-label proxy。
- 新增 prevalence、precision、recall、F1、FNR 和 margin buckets。
- 改用回溯投影求解器，以 $\|p-\Pi_\Delta(p-\nabla f(p))\|\le10^{-9}$ 为停止条件；完整 Gram 基准不收敛则实验失败。
- 保存谱尾 $\varepsilon$、certified count、coverage 和有定义时的 certified error。
- 非均匀用户权重；明确 clip 后 $\widetilde p$、stop-gradient 与 $\widehat K\succeq0$。
- 新颖性从 6.5/10 下调到 4/10、overlap medium-high。

## 复审 Minor Revision 与收束

复审确认全部重大问题实质关闭，并要求补齐八项小修：保存谱尾、保存 solver convergence、修正文档残留误称、升级结果 schema v2、无证书覆盖时 error 记 null、空 margin bucket 记 null、零向量 cosine 记 null，以及把符号诊断和方向接受门槛彻底分开。上述修改均已落入脚本、结果和 Idea/实验报告。

## 仍未覆盖

- 真实 Transformer/LoRA 的 autograd 对照；
- 随机或最后层 kernel estimator 的可计算误差上界；
- 与 TorchJD Gramian engine 的实现和 wall-clock 强基线；
- 权重/方向稳定性的理论证书；
- 训练后的 Pareto front、显存和端到端净节省。
