# Agent 信用分配文献库整理预览

日期：2026-08-31

## 结论

本轮核心语料共 23 篇：22 篇方法/实证论文与 1 篇系统综述。Zotero 精确标题去重后，2 篇已存在，21 篇拟新增。当前只生成了可解析的 BibTeX 和写入计划，尚未修改真实 Zotero 或 Obsidian Vault。

## Zotero 目标与精确 Diff

- Library：`我的文库`（真实 library id 不进 Git；Local API 读取使用 `users/0`）
- 新条目目标集合：`强化学习`（真实 collection key 仅留在本地回执）
- 拟创建：21 个 bibliographic items
- 拟复用：2 个 existing items
- PDF/附件：0 个；本轮不自动下载 PDF
- 公共标签：`credit-assignment`、`llm-agent`、`reinforcement-learning`、`literature-review-2026-08-31`，并按论文加入方法标签

### 已存在，不重复导入

| 论文 | 当前集合 | 处理 |
|---|---|---|
| Group-in-Group Policy Optimization for LLM Agent Training | `POST-TRAINING` | 复用；Obsidian 补链 |
| VinePPO: Refining Credit Assignment in RL Training of LLMs | `RL-TREE` | 复用；Obsidian 补链 |

注：Local API 可核验集合归属但当前没有安全的 collection-membership 写接口；因此预览不把这两个既有条目重复导入到“强化学习”。若需要多集合归属，应另做一个针对两个 key 的显式 Zotero 写入计划。

### 拟新增 21 篇

| 年份 | 论文 | 标识符 |
|---:|---|---|
| 2025 | Process Reward Models for LLM Agents: Practical Framework and Directions | arXiv:2502.10325 |
| 2025 | SWEET-RL: Training Multi-Turn LLM Agents on Collaborative Reasoning Tasks | arXiv:2503.15478 |
| 2025 | RAGEN: Understanding Self-Evolution in LLM Agents via Multi-Turn Reinforcement Learning | arXiv:2504.20073 |
| 2025 | Reinforcing Multi-Turn Reasoning in LLM Agents via Fine-Grained Reward Structure and Credit Assignment | arXiv:2505.11821 |
| 2025 | Agent Lightning: Train ANY AI Agents with Reinforcement Learning | arXiv:2508.03680 |
| 2025 | AgentPRM: Process Reward Models for LLM Agents via Step-Wise Promise and Progress | arXiv:2511.08325 |
| 2026 | Learning from the Irrecoverable: Error-Localized Policy Optimization for Tool-Integrated LLM Reasoning | arXiv:2602.09598 |
| 2026 | HiPER: Hierarchical Reinforcement Learning with Explicit Credit Assignment for Large Language Model Agents | arXiv:2602.16165 |
| 2026 | Hindsight Credit Assignment for Long-Horizon LLM Agents | arXiv:2603.08754 |
| 2026 | From Reasoning to Agentic: Credit Assignment in Reinforcement Learning for Large Language Models | arXiv:2604.09459 |
| 2026 | COSAC: Counterfactual Credit Assignment in Sequential Cooperative Teams | arXiv:2604.17693 |
| 2026 | On Training Large Language Models for Long-Horizon Tasks: An Empirical Study of Horizon Length | arXiv:2605.02572 |
| 2026 | Self-Induced Outcome Potential: Turn-Level Credit Assignment for Agents without Verifiers | arXiv:2605.04984 |
| 2026 | Rewarding Beliefs, Not Actions: Consistency-Guided Credit Assignment for Long-Horizon Agents | arXiv:2605.20061 |
| 2026 | Memory-R2: Fair Credit Assignment for Long-Horizon Memory-Augmented LLM Agents | arXiv:2605.21768 |
| 2026 | TRACE: Turn-Level Reward Assignment via Credit Estimation for Long-Horizon Agents | arXiv:2607.13988 |
| 2026 | CAST: Game Solvers as Turn-Level Teachers for LLM Agents | arXiv:2607.25308 |
| 2026 | TCPO: Turn-Level Credit Policy Optimization | arXiv:2608.01667 |
| 2026 | ABSeeker: Training Long-Horizon Search Agents via Answer-Backtracked Credit Assignment | arXiv:2608.05102 |
| 2026 | TRCA: Transition-Wise Rubric Credit Assignment for Long-Horizon LLM Agents | arXiv:2608.16156 |
| 2026 | SHADOW: Dynamic-Aware Credit Assignment Against Long-Horizon Tasks | DOI:10.1609/aaai.v40i28.39570 |

BibTeX 预览：`dist_agent_credit_preview/agent-credit-assignment-import.bib`。已用 `bibtexparser` 验证：21 entries、21 unique keys、0 duplicate key。

## Obsidian 写入路径与两阶段门禁

实际核验后，目标 Vault 为本地 `<OBSIDIAN_VAULT>`，其中已有
`.zotero-lit/manifest.json` 和科研工作流程目录。不应使用早期预览中假设的
其他 Vault 路径。

Zotero 导入完成后，若要生成 21 篇文献笔记，必须重新对完整文库做独立 dry-run；
不得将本次已验收的 `--knowledge-graph-only` 覆盖层误当为文献笔记同步。文献同步的预期 Diff：

- create：21 篇新文献笔记；
- reuse/update：GiGPO、VinePPO 及相关主题/关键词索引；
- 重点主题：Credit Assignment、LLM Agent Training、Reinforcement Learning、Long Horizon、Process Reward Models；
- delete：不授权；若 dry-run 出现 delete/move/conflict，停止写入并单独报告；
- conflict：必须为 0 才能申请 apply。

由于 Obsidian 的精确文件 Diff 只有在 Zotero 条目真实存在后才能由同步器生成，本轮只请求第一道门禁：导入上述 21 个 Zotero 条目。导入并验证后，再展示 Obsidian 的逐文件 dry-run，取得第二次确认后才 apply。

## 验证方案

1. Zotero 导入后按 21 个标题逐条搜索，检查 item key、年份、作者、URL/DOI 和 collection。
2. 再次搜索 GiGPO/VinePPO，确认没有重复条目。
3. 运行完整文库到目标 Vault 的 dry-run，保存 action counts 和逐文件路径。
4. Obsidian apply 后检查 manifest、首页/MOC、23 篇链接可达性和冲突数。
