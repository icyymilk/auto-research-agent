# PC-RACO 独立评审与修订回执

日期：2026-09-07
最终结论：`Pass with scoped claims`

## 评审范围

独立子 Agent 检查 PC/BM Idea 卡、数学推导、实验代码、配置、原始结果与验证器，重点审查 RACO 算法对应性、凸性和收敛、数值证书、最近邻重叠及故事是否过度包装。

## 第一轮：Major Revision

第一轮认可了有限的执行几何反例，但指出四个核心问题：

1. 原无界证明只假设任意 $p$，没有证明它能由 RACO dual 最优解产生。
2. 把 $F(w)-F(q^\star)$ 称作实际“冲突规避收益”，混淆 dual optimality gap 与 primal worst-objective improvement。
3. PC 二分内部约 3600 次求解没有进入收敛统计，预算精度不足，且总体均值被近零权重主导。
4. PC 本质是 capped value function 的广义逆，更适合作为 RACO 审计/最小松弛证书，不是新的梯度聚合原理。

## Major 修订

- 补出 $G=[1,-a]$、$w=(1-\epsilon,\epsilon)$ 的 RACO-optimal 无界族，证明唯一 dual 解 $p^\star=(0,1)$，从而 $q_2/w_2=1/\epsilon\to\infty$。
- 程序对四个 $\epsilon$ 重新求解 dual；针对性执行几何反例也由程序重新求 $p$，不再硬编码。
- 全文改用 “CAGrad dual-gap reduction”，明确它不等于 primal 指标或最终行为效用。
- PC 内部求解加入 Frank–Wolfe 相对目标 gap 上界和预算上下界；几何二分从 10 步增至 24 步。
- 增加偏斜/温和两种权重分布、中位数、IQR、P90/P95 和最大值。
- 定位收缩为 `RACO correction-coefficient auditing + minimum relaxation certificate`，新颖性由 6/10 下调为 5/10、high overlap。

## 第二轮：Minor Revision

复审确认理论主线和数值方法基本可信，只要求：

- 修正实验报告中残留的旧版表格数据；
- 将四次无界族和一次针对性反例求解计入总 solver 数；
- 将 `floor 0.02` 准确写为“归一化前 floor 0.02”。

同时建议验证预算区间 P95/最大值，并补充 dual 表示依赖梯度尺度的局限。

## Minor 修订与最终验收

- 表格与当前 `results.json` 对齐。
- 总求解数为 `9350`，失败 `0`。
- floor 语义已修正。
- 验证器直接断言预算区间 P95 小于 `3e-4`、最大值小于 `5e-3`；实测最大值 `0.004338`。
- 推导补充：线性相关梯度下不同 dual 系数可产生相同方向，证书审计 correction representation，不是参数化无关的行为量。
- 固定 seed 两次复跑与提交结果逐字段一致；项目全量测试 `341 passed, 5 known warnings`。

## 最终可接受主张

可以主张：

> RACO 的逐项 clipping 无法限制归一化后 correction coefficients 相对用户权重的放大，而且这种放大在一族真实 RACO dual 最优解上可以无界。PC-RACO 不提出新的聚合器，而是通过经典 value-function inversion，计算达到指定 CAGrad dual optimality 阈值所需的最小 coefficient relaxation，并在固定 SPD 执行几何下保留加权下降保证。

不能主张：控制最终用户偏好、按比例恢复实际最差目标收益、真实 AdamW 经常发生方向翻转、已经实现完整 MAdam 比较，或已经具备投稿级独立新颖性。
