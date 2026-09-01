# Agent 信用分配 Zotero / Obsidian 真实验收

日期：2026-09-01

## Zotero 写入

- 目标：我的文库 / 强化学习（真实 collection key 仅留在本地回执）。
- 写入前门禁：稳定 collection deep link 导航后，`selected-target` 精确返回“强化学习”。
- 来源：`dist_agent_credit_preview/agent-credit-assignment-import.bib`（21 entries / 21 unique keys）。
- Connector import 响应：HTTP 201，返回 21 个新 item key，每条集合归属正确；具体 key 不进 Git。

Local API 全库复验：

| 检查 | 结果 |
|---|---:|
| 预期标题 | 21 |
| 恰好出现一次 | 21 |
| 缺失 | 0 |
| 重复 | 0 |
| 不在“强化学习” | 0 |
| GiGPO 全库数量 | 1 |
| VinePPO 全库数量 | 1 |

## Obsidian 图谱

- 目标 Vault：本地 `<OBSIDIAN_VAULT>`；真实路径不进 Git。
- 第一次 apply：add 19 / update 0 / conflict 0 / stale 0。
- 产物：3 source episodes、16 entities、21 relations、11 Graph View color groups。
- 第二次 dry-run：skip 19 / conflict 0 / stale 0，幂等性通过。

## SABCA Idea 归档

- 正式卡：`论文阅读/30_Ideas/SABCA：阶段自适应预算信用分配.md`。
- 与仓库审核版 SHA-256 同为 `b2ad81a13e0809bf4dc92db2bdfd6bacda6bfd5d36d193f046e41dfc956d5f96`。
- `30_Ideas/创意索引.md` 的 updated/最近更新为 2026-09-01，SABCA 条目出现一次。

## 自动化回归

- `309 passed, 5 warnings`。
- warning 为既有 SWIG DeprecationWarning，与本轮写入无关。

## 未覆盖

- 本轮没有自动下载 PDF。
- 本轮没有将 21 篇新 Zotero 条目生成为单篇 Obsidian 文献笔记；只完成已批准的综述语义图谱覆盖层。
- SABCA 外部 arXiv 新颖性查重因会外发未公开组合关键词而未执行。
