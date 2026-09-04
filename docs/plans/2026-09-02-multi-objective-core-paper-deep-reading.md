# 多目标优化核心论文深读与图谱维护计划

日期：2026-09-02

## 目标

基于 Zotero 已关联的本地 PDF，完成 6 篇与 RACO 新颖性直接相关的全文深读，将结构化 Level 2 笔记安全写入真实 Obsidian Vault，并按现有系统综述的逻辑更新可追溯语义图谱。

## 论文范围

1. RACO：Reward-free Alignment for Conflicting Objectives（Zotero `EJVIKZAJ`）
2. GAPO / P-GAPO：Gradient-Adaptive Policy Optimization（`2GTBX57T`）
3. SIPO：Self-Improvement Towards Pareto Optimality（`I5QB2EQS`）
4. Reward Consistency（`MNRBJ5RK`）
5. PAMA：Pareto Multi-Objective Alignment for Language Models（`T7XV7JYT`）
6. OrthAlign（`6LAXVVRL`）

## 执行步骤

- [x] 复核综述阅读优先级，确认 6 篇条目与 PDF 附件均已存在且唯一。
- [x] 对每篇 PDF 执行 source-check，记录页数、文本证据和附件版本。
- [x] 按 `paper-analyze` 契约生成中文结构化深度分析，核对公式、实验设置、关键数字、局限和五维评分。
- [x] 先生成 Obsidian dry-run Diff；若无 conflict，再 apply，并执行第二次 dry-run 验证幂等性。
- [x] 将深读形成的“问题—方法—比较—实验—局限—研究空白”写入审查后图谱 YAML。
- [x] 对图谱执行 knowledge-graph-only dry-run → apply → verify，确保不扰动 Zotero 和普通文献笔记。
- [x] 写验收报告并同步 `HANDOFF.md`、`memory.md`、`docs/INDEX.md`、`CHANGELOG.md`。

## 安全边界

- Zotero 本轮只读，不新增、删除、合并或覆盖条目与附件。
- Obsidian 写入只更新 PaperClean managed 区和 `40 知识图谱`；human 区、未跟踪个人笔记与个人 Canvas 保持不变。
- 深度分析必须来自本地 PDF 全文证据；摘要信息不能冒充全文结论。
- 外部副作用遵循 preview → policy check → apply → verify，并使用 Zotero key 和图谱 entity id 保证幂等。

## 验收标准

- 6/6 PDF source-check 成功；每篇分析可追溯到 Zotero key、附件版本和全文证据。
- 6/6 文献笔记包含完整 Level 2 章节、正确 LaTeX、实验数字、局限、相关论文对比与五维评分。
- Obsidian apply 无 conflict；复验不再产生重复新增。
- 图谱边的逻辑类型与综述一致，并为论文级论断保存来源和 arXiv evidence URL。
- 仓库测试、Diff、状态和文档索引完成复核。
