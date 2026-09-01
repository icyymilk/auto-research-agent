# RACO 资料入库与科研工作流评审计划

日期：2026-09-01

## 范围

- 将 RACO 系统综述、当前科研工作流全景和工作流架构评审写入真实 Obsidian Vault。
- 将综述中的 RACO 锚点与 20 篇相关工作写入当前 Zotero 目标集合；去重预览发现 RACO 已有两条，因此实际候选收缩为 20 篇相关工作，重复锚点不再导入。
- 对 PaperClean、ResearchOrchestrator、Zotero、Obsidian 与专项 Skills 组成的科研流程做证据驱动评审。

## 步骤

- [x] 核对 Zotero Desktop 和当前选中集合。
- [x] 生成 21 条 BibTeX 候选和全库去重预览。
- [x] 检查 Obsidian 目标路径和拟新增文件。
- [x] 完成架构评审，列出优先级、证据和整改顺序。
- [x] 用户确认精确 Zotero/Obsidian Diff，并补充要求 RACO 去重。
- [x] 执行真实写入。
- [x] 重读 Zotero 与 Vault，验证数量、集合、去重状态和幂等性。

## 安全边界

- Zotero 目标以写入前 `selected-target` 为准；若目标改变，旧批准失效。
- RACO 锚点在本地 Zotero 已有两条同元数据记录，均为 arXiv:2602.02495（2026-02-09）；本轮不创建第三条，也不擅自合并/删除现有重复项。
- Obsidian 只新增三份文档，不覆盖同名文件；发现同名或内容差异则停止。
- 本计划中的勾选不代替真实 Diff 审批。
