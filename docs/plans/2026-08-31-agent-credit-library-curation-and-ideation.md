# Agent 信用分配文献入库与 Idea 生成计划

日期：2026-08-31

## 目标

在既有计算高效 Agent 信用分配综述上补充最新与基础文献，完成 Zotero/Obsidian 的可审查整理，并据此形成满足小算力约束的研究 Idea。

## 范围与安全边界

- 语料从 16 篇方法论文 + 1 篇系统综述扩展到 22 篇方法/实证论文 + 1 篇系统综述。
- Zotero 目标为“我的文库 / 强化学习”（真实 collection key 仅留在本地回执，不进 Git）。
- Obsidian 目标经真实核验为本地 `<OBSIDIAN_VAULT>`；图谱使用独立 `--knowledge-graph-only` 覆盖层，不与文献全库重建混合。
- 真实 Zotero 与 Vault 写入严格执行 `preview → 针对具体 Diff 的确认 → apply → verify`。
- 已存在的 GiGPO 和 VinePPO 只补关系与索引，不创建重复条目；真实 key 不进 Git。
- 不下载或提交真实 PDF，不把本地 Vault、密钥或未脱敏数据纳入 Git。

## 执行步骤

1. [x] 核对项目权威文档、分支、工作区和现有综述。
2. [x] 定位两个候选 Obsidian Vault，并确认 PaperClean 管理的知识库结构。
3. [x] 以精确标题在 Zotero 去重，记录已存在条目。
4. [x] 补充 TRCA、ABSeeker、Memory-R2、HiPER、VinePPO 与 horizon-length 实证研究，更新综述谱系、比较表和研究空白。
5. [x] 生成 21 个 Zotero 新条目的 BibTeX 预览与目标集合说明。
6. [x] 生成 Obsidian 图谱专用 dry-run；add 19 / update 0 / conflict 0 / stale 0。
7. [x] 基于缺口提出 3 条 Idea 路线，做新颖性检索并给出首选方案。
8. [x] 用户确认具体 Zotero 与 Obsidian Diff 后执行写入并验证条目数、collection、笔记和索引。

## 验收标准

- 综述中的语料计数、逐篇注释、参考文献和方法表一致。
- Zotero 导入预览列出每条记录的标题、年份、标识符、去重结论和目标集合。
- Obsidian dry-run 明确显示 create/update/move/delete/conflict 数量；存在冲突或意外删除时零写入。
- Idea 明确研究假设、与最邻近工作的差异、最小实验、失败判据和单卡 24GB 可行性。
- 写入后通过 Zotero 精确标题查询和 Obsidian 文件/manifest 检查验证，不以“命令返回成功”代替结果核验。
