# RACO / CAGrad / MGDA Idea 尝试台账

日期：2026-09-05
用途：保留每次尝试、失败原因、证据和下一状态，避免下一轮重复包装旧想法。

## 状态定义

- `active-test`：故事与推导通过初筛，正在做证伪实验。
- `conditional`：只保留某个科学问题，必须满足额外门槛。
- `baseline-only`：有工程价值但不构成研究主线。
- `rejected`：已有负证据或最近邻重叠使其不值得继续。

## 台账

| Idea | 起点 | 最强直觉 | 当前状态 | 失败/限制证据 | 若重启必须满足 |
|---|---|---|---|---|---|
| AC-RACO | RACO 每步多梯度太贵 | 有证书时跳过完整刷新 | conditional | 与 PSMGD/事件触发重叠；现实证书覆盖率未知 | 小模型覆盖率、错误放行率与真实 wall-clock |
| KCD-RACO | DPO 梯度有 $A^TKA$ 结构 | 用 pair kernel 重建冲突 | rejected-as-speedup | full kernel 在 B=512 慢 84.91×；随机 sketch 无净收益 | 只有训练中间量可零成本复用时重启 |
| CAM-DPO | 冲突需要来源解释 | 拆行内/跨行贡献 | conditional | 不满足样本拆分不变性；coefficient-only 基线 100% | 去混杂生成器、分组不变性、held-out 强基线 |
| SACR-DPO | 不同冲突应不同处理 | 数据侧/梯度侧路由 | conditional | 生成器与最优处理器循环论证；零成本惩罚不胜 RACO | 真实干预收益预测、abstain 和实际成本 |
| BS-RACO | mini-batch 负号可能是假冲突 | bootstrap 后再触发 | rejected | 90%–92% case 不确定，召回仅 8.67%–11.33% | 近乎免费解析方差或主动采样净收益 |
| CABS-DPO | batch 不代表总体冲突 | 分层组批降低波动 | baseline-only | 使用 oracle strata；仅 10%–20% 改善；PiKE 重叠 | 真实 embedding、同 wall-clock 且稳定超过 PiKE |
| Monotone Preference-Response RACO | 权重变化未必带来单调进展 | 投影整条权重—方向路径 | conditional | 局部方向单调不推出分离训练轨迹的最终单调；需条件模型 | 先明确共享参数/模型束训练契约 |
| Statistical-Confidence RACO | stochastic MGDA 解可能有偏 | 置信椭球内 robust descent | rejected-for-now | stochastic multi-gradient 已研究偏差；BS-RACO 已暴露低覆盖与额外成本 | 有结构化低成本协方差和主动样本收益 |
| Minimum-Intervention CAGrad | 只在必要时改用户方向 | 投影到共同下降集合 | rejected-for-novelty | 与 CAGrad primal trust-region、PCGrad/约束 MOO 高度重叠 | 出现 DPO 特有且非同构约束 |
| BM-RACO | 裁剪约束被后续归一化与 Adam 执行错位 | 在归一化后、实际 metric 中限制固定修正预算 | downgraded-ablation | 固定预算虽守约但明显损失冲突规避；MAdam 已覆盖 metric-aware | 保留为 PC-RACO 前沿上的固定预算消融 |
| PC-RACO | RACO 隐藏了 correction coefficient 相对用户权重的放大 | 对指定 CAGrad dual-gap 消除率求最小 multiplicative relaxation；超契约则拒绝 | auditing-hypothesis | 是经典 value-function inversion；dual gap 不等于 primal/最终效用 | LoRA/AdamW instrumentation，验证证书与 primal/行为偏移关联 |

## 当前选择逻辑

当前不再把 BM/PC 包装为新的梯度聚合器。最稳固的链条是：RACO 的 clipping 不约束归一化后的 correction coefficient ratio；固定 SPD 执行还可能破坏欧氏下降；BM 证明固定 cap 有明显代价；PC 用经典价值函数求逆把该代价做成最小松弛证书。真实训练前，PC 只是一项审计假设。
