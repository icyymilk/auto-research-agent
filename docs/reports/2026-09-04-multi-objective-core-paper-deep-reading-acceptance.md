# 多目标优化六篇核心论文深读验收

日期：2026-09-04

## 验收结论

本轮已完成 RACO、GAPO/P-GAPO、SIPO、Reward Consistency、PAMA 和 OrthAlign 的本地全文深读，6 篇结构化笔记已写入真实 Obsidian Vault，方法层节点与关系已按综述逻辑同步。Zotero 本轮仅读，未修改条目、集合或附件。

## 证据

- 6/6 PDF source-check 成功，共 146 页；Zotero key、arXiv 版本、页数和全文文本 SHA-256 已记入深读报告。
- 6/6 笔记按 `paper-analyze` 的 Level 2 结构生成，包含研究问题、公式、实验数字、批判性分析、相关工作对比、五维评分和独立 human 区。
- 真实 Vault 路径为 `/Users/cyx/Documents/论文阅读/20_Research/Papers/多目标优化问题/`；6/6 写入后文件与审查稿逐字节一致。
- 5 篇笔记嵌入了经目检的精确图表裁剪。PAMA 的自动裁剪退化为整页，按 D031 质量门禁不嵌入，没有把整页图冒充精确图表。
- 图谱执行首次 apply 为 `add 11 / update 11 / skip 34 / conflict 0 / stale 0`；报告公式修正后再 update 1；最终 dry-run 为 `skip 56`，其余动作全 0。
- 图谱当前包含 7 个 document、49 个 entity 和 56 条带 provenance 的 relation；本轮新增 6 个具体方法、2 个问题、2 个实验节点及 18 条关系。
- 定向图谱/同步回归 `25 passed`；全量回归 `334 passed, 5 warnings in 1.75s`，warning 均为已知 SWIG `DeprecationWarning`。

## 外部服务与数据边界

- 用户明确要求由 Codex 本身深度分析，因此未调用 DeepSeek。
- 曾尝试启动旧 `--run-api` 路径，在任何 PDF 内容外发前被安全审批拒绝；无论文全文或未公开思路离开本机。
- 本轮没有独立复现六篇论文的训练结果；对作者理论和实验的判断是基于全文证据的批判性阅读，不等于已复现。

## 主要科研产出

- RACO 的可辩护新颖性是“无显式 reward model 的多目标 DPO + 用户权重裁剪 CAGrad”，不是首个多目标梯度冲突方法。
- Data-consistent RACO 被细化为 uncertainty-gated RACO：一致样本普通更新，可靠冲突样本运行 RACO，近零 reward gap 样本先做梯度检查。
- 新增 proxy-direction audit，直接比较 PAMA advantage、GAPO 最后层梯度、低维 sketch 与全梯度的方向忠实度和端到端成本。

## 尚未覆盖

- PAMA 关键图表的精确裁剪与嵌入。
- 六篇方法的代码级复现和统一预算实验。
- Research Workbench Plugin 的下一阶段改造；本轮先完成用户指定的深读前置任务。
