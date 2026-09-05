# KCD-RACO 微型实验记录

- 状态：completed
- 日期：2026-09-05
- 运行环境：CPU / NumPy
- 随机种子：20260905
- 结论：有限差分 DPO 梯度与 $JA$ 平均相对误差 `6.19e-9`；identity-kernel 系数代理的冲突 F1 为 0.303–0.515；低秩近似仅在 kernel 具有低秩或簇结构时可靠。
- 独立评审：v1 Major Revision；v2 复审 Minor Revision；已补谱尾留档、solver convergence、空证书/空桶/零方向语义和接受边界。
- 边界：没有验证真实 LLM 训练速度、显存或最终 Pareto front。
- 下一步：小 Transformer/LoRA 真实 autograd 核审计。
