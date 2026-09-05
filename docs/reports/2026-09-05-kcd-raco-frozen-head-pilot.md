# KCD-RACO 冻结非线性特征头微型实验

日期：2026-09-05  
状态：显式 pair-kernel 效率路线被否定；诊断价值保留

## 目的

第一轮实验说明 $H=A^\top K A$ 在 toy DPO 上成立，但没有回答“算 $K$ 是否比算目标梯度便宜”。本轮使用冻结的非线性 `tanh` 特征提取器与可训练线性偏好头，比较四种算子：

1. 直接形成 $G=X^\top A$，再算 $H=G^\top G$；
2. 显式形成 $K=XX^\top$，再算 $A^\top K A$；
3. 随机参数投影 $R$，用 $XRR^\top X^\top$ 近似 kernel；
4. oracle SVD 截断，仅作为给定秩的准确率上限，不计分解时间。

## 设置

- CPU + NumPy；不下载模型，不使用 GPU。
- 输入维 32；冻结特征维 64/256；batch pair 数 32/128/512；目标数 2/4/8/16。
- sketch rank 4/8/16/32；每个配置 3 个数据 seed × 3 个嵌套 sketch seed，每项 5 次预热、20 次随机交错顺序计时。
- 有限差分在 6 个小 case 上做独立正确性检查。
- 环境：macOS arm64、10 CPU、NumPy 2.3.5、Apple Accelerate BLAS；投影生成时间不计入，特征投影时间计入。
- 结果位于 `experiments/kcd_raco_frozen_head/results.json`。

## 结果一：非线性特征 + 线性头的 DPO 梯度正确

中心有限差分与解析目标梯度的平均相对误差为 $6.84\times10^{-9}$，六个检查 case 的范围为 $5.81\times10^{-9}$ 至 $7.59\times10^{-9}$。

## 结果二：显式 pair kernel 明显更慢

跨特征维和目标数取 median：

| Pair batch $B$ | 显式 $A^\top(XX^\top)A$ / 直接 $G^\top G$ 时间比 |
|---:|---:|
| 32 | 1.42× |
| 128 | 4.44× |
| 512 | 84.91× |

不同数据 seed、特征维和目标数下方向一致：$B=32$ 的单 case 比值范围 1.09×–1.61×，$B=128$ 为 4.05×–9.00×，$B=512$ 为 48.65×–131.13×。

这符合复杂度直觉：当目标数 $m$ 很小而 pair 数 $B$ 较大，显式 $B\times B$ kernel 把问题放大了。**因此“直接构造完整 response-pair kernel 来加速 RACO”被本实验否定。**

## 结果三：朴素随机 sketch 也没有净收益

| $B$ | rank-8 sketch / direct 时间比 | rank-8 Gram 误差 | rank-32 sketch / direct 时间比 | rank-32 Gram 误差 |
|---:|---:|---:|---:|---:|
| 32 | 1.17× | 0.610 | 1.47× | 0.335 |
| 128 | 1.61× | 0.581 | 2.02× | 0.319 |
| 512 | 2.36× | 0.536 | 3.47× | 0.236 |

随机 sketch 包含投影和 Gram 形成时间。在当前可显式访问冻结特征的场景里，它既比直接方法慢，误差又较大。Oracle SVD 在 rank-32 时误差可明显降低，但 SVD 成本未计入，只说明“若存在便宜的结构化低秩基”，准确率有上限空间。

冲突指标改为跨 trial 累计 TP/FP/FN/TN。$B=32/128$ 的真实冲突 prevalence 仅 11.29%/5.48%，rank-32 sketch 的 F1 为 0.626/0.560；$B=512$ 本构造没有真实负内积，因此不报告有意义的 F1。主要证据仍是连续 Gram 误差和时间比，而非稀疏二分类分数。

## 对研究 Idea 的影响

- **删除效率主张 A**：在已物化冻结特征的 CPU 算子层，显式构造完整 pair kernel 不值得继续。
- **暂不接受效率主张 B**：朴素随机参数 sketch 在冻结头上没有净收益。
- **保留诊断主张**：$A^\top K A$ 仍可将冲突归因到偏好系数与模型几何，并能分解 diagonal/cross-pair 贡献。
- **唯一剩余效率路线**：利用训练本来就产生的 LoRA/最后层中间量，或直接采用 TorchJD 一类不物化完整 Jacobian 的 Gramian engine；必须与其做真实 PyTorch wall-clock 强基线。

TorchJD 官方 engine 已能对任意 tensor 输出计算参数 Jacobian Gramian，并支持 batch 结构和“先算 Gramian 权重、再加权 backward”的流程。因此 KCD-RACO 不能把该工程模式当作新贡献；下一步若没有 DPO 专用、低额外成本的 conflict attribution 或 estimator，就应停止方法论文路线。

## 不能外推

- NumPy 矩阵乘法不是 Transformer autograd，也不代表 GPU kernel、activation memory 或 optimizer 成本；三种方法都从已有 $F,A$ 开始，没有测多个 backward 的核心收益。
- 直接基线是理想的冻结头向量化公式，不等同于通用模型的 $m$ 次 backward。
- 使用 3×3 seeds 仍只是小型 CPU 证据；投影生成未计时，微秒级调用仍可能受 cache/BLAS 调度影响。本实验只足以否定“已物化特征时，显式 full kernel 天然更省”。
- 没有训练模型，也没有测 Pareto front。

## 独立评审

v1 评审为 Minor Revision：公式与有限差分通过，但单 seed、非嵌套 sketch、固定计时顺序、单例 F1 和谱尾命名不足以支撑稳定结论。v2 已加入 3 个数据 seed × 3 个嵌套 sketch seed、随机交错计时、累计冲突计数、环境元数据，并将 kernel 谱尾保存为 $\sigma_{r+1}^2$。最终复审为 **Pass**：没有阻止“已物化冻结特征的本机 CPU 算子层中，full kernel 与朴素 sketch 不省”的受限负结论的问题。
