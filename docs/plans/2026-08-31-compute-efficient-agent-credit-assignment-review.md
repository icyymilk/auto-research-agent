# Compute-Efficient Agent Credit Assignment 文献综述计划

日期：2026-08-31

## 目标

围绕“Compute-Efficient Credit Assignment for Long-Horizon LLM Agents”形成一份可追溯的中文文献综述，重点回答：信用分配粒度、失败定位机制、rollout 成本、长时程退化、小模型可行性、评测环境与仍未解决的研究空白。

## 范围与方法

- 使用经安全审查并安装的 ByteDance DeerFlow `systematic-literature-review` skill。
- 主检索源：arXiv；查询词 `agent credit assignment`；类别 `cs.AI`；时间窗 2023-08-31 至 2026-08-31；相关性排序；最多 20 篇。
- 按约 5 篇一批并行提取研究问题、方法、主要发现与局限。
- 对附件中点名的代表工作及关键事实补做原始论文页面核验，明确区分论文事实与综述推断。
- 引用格式：APA 7；正文为中文。

## 交付物

- `docs/reports/2026-08-31-compute-efficient-agent-credit-assignment-literature-review.md`
- 综述包括检索方法、主题综合、方法比较、共识与分歧、研究空白、可执行选题建议、逐篇注释与参考文献。

## 验收标准

- 所有纳入论文均能追溯到 arXiv 原始页面。
- 不把摘要未提供的算力、效果或实现细节写成已核验事实。
- 至少给出 3 个跨论文主题，并明确指出证据强弱与检索局限。
- 报告中的论文数、逐篇注释和参考文献一一对应。

## 安全边界

- 不写入真实 Zotero 或 Obsidian Vault。
- 不提交附件原文、密钥、缓存或下载的临时仓库。
- 本次只新增计划、报告及必要索引/交接说明，不修改产品代码或 Spec。
