# PC-RACO 故事优先探索与 Obsidian 验收

日期：2026-09-07
结论：通过；通过的是审计假设的内部一致性，不是真实 LLM 性能或投稿级新颖性

## 研究闭环

- 从 RACO/MGDA/CAGrad 的承诺出发，比较单调偏好响应、统计置信冲突、固定预算 BM-RACO 和 PC-RACO 四条路线。
- BM-RACO 因固定预算明显增加 CAGrad dual gap 而降级为消融。
- PC-RACO 收缩为 RACO correction-coefficient auditing：证明归一化后相对系数在一族真实 RACO dual 最优解上可无界，并通过经典 value-function inversion 计算指定 dual 阈值下的最小系数松弛。
- 所有已尝试 Idea、失败原因和重启门槛已写入统一台账。

## 数学与实验

- 推导覆盖 RACO-optimal 无界族、PC 凸性、最小松弛、价值函数单调/凸、硬预算最大 dual-gap 消除率，以及固定 SPD metric 下的加权下降与 $O(1/T)$ 驻点界。
- CPU/NumPy 主实验含 180 个随机问题、两种权重分布、2/4/8 目标和三档预条件数。
- 含 PC 内部二分与构造性反例共 `9350` 次求解，失败 0；最大 Frank–Wolfe 相对目标 gap 上界 `1.62e-5`。
- 固定 seed 两次复跑与提交 `results.json` 一致；预算区间 P95 和最大值已由验证器直接断言。
- 实验代码静态审阅为 10/10、导入失败 0；GPU/CuDNN 提示不适用于纯 NumPy CPU 实验。
- 项目全量测试 `341 passed, 5 known warnings`。

## 独立评审

独立子 Agent 评审路径为 Major Revision → Minor Revision → Pass。最终 Pass 只认可理论、数值与审计定位内部一致；不认可 dual gap 等于 primal 收益、系数放大等于行为偏好、固定 $P$ 等于 AdamW/MAdam，或 PC-RACO 已形成投稿级独立优化算法。

## Obsidian

- graph-only preview：add 16 / update 1 / skip 83 / conflict 0 / stale 0。
- apply 与 preview 一致；新增 BM/PC Idea、两份推导、尝试台账、微型实验、评审来源，以及问题/方法/实验/Idea 图谱节点。
- 最终 dry-run：skip 100，其余动作均为 0。
- 当前图谱：26 documents / 74 entities / 98 relations / 100 notes。
- 专题首页、Idea 索引和实验索引与仓库源文件 SHA-256 分别一致。
- 本轮未修改 Zotero。

## 下一步门槛

只允许进入小规模 LoRA/AdamW instrumentation pilot：实现完整 MAdam 强基线，记录 correction coefficient、primal worst-objective improvement、实际 optimizer state 与最终目标效用。若最小松弛证书不能预测真实偏移，PC-RACO 仅保留为理论审计注释。
