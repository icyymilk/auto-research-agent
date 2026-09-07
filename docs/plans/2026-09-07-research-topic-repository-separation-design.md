# 科研课题与 PaperClean 拆仓设计

日期：2026-09-07
状态：已确认，待实施

## 1. 问题

PaperClean 的产品责任是可信文献事实、Zotero/Obsidian 编排、evidence、安全写入与人工内容保护。当前 `docs/ideas`、`docs/derivations`、`experiments` 和综合研究图谱已把 Agent 信用分配、RACO 与多目标对齐的课题内容带入产品仓库。两者没有运行时 import 依赖，但共享文档索引、Git 历史、图谱配置和环境生命周期。

## 2. 决策

采用两个普通 Git 仓库，不引入微服务、新编排器或第二套科研数据库：

- `PaperClean`：只保留通用产品代码、测试、Plugin、通用配置和系统验收文档。
- `ResearchTopics`：保存具体课题的综述、Idea、推导、实验代码、实验结果、独立评审和研究图谱。
- Zotero 仍是引文与 PDF 的权威存储；Obsidian 仍是人可读研究内容的日常入口。
- PaperClean 通过现有 `--knowledge-graph-config` 读取外部研究仓库的配置，不 import 课题代码。

## 3. 仓库边界

```text
ResearchTopics
  │  综述 / Idea / 推导 / 实验 / 研究图谱
  │
  ├── PaperClean CLI ──▶ Obsidian Vault
  └── 论文身份引用 ──▶ Zotero
```

PaperClean 不掌握 Idea 状态、实验结论或课题路线；ResearchTopics 不直接写 Zotero/Obsidian，需要真实副作用时继续经过 PaperClean preview → policy → apply → verify。

## 4. 迁移策略

1. 在临时目录构建 `ResearchTopics` 完整副本，排除 `__pycache__`、密钥和未跟踪临时产物。
2. 重写研究图谱的 `source_root/source_path`，使其只依赖新仓库内文件。
3. 运行实验校验、图谱 loader 和源文档完整性检查。
4. 将临时副本发布到相邻 `ResearchTopics` 仓库并创建初始提交。
5. 只在新仓库验收成功后，从 PaperClean 删除已迁移课题文件，并更新 Spec、ADR、INDEX 和 HANDOFF。
6. PaperClean 全量回归；Obsidian 只做 dry-run，必须保持零冲突且不产生内容变更。

## 5. 失败与回退

- 新仓库创建失败：PaperClean 不删任何源文件。
- 哈希或实验验证失败：保留临时副本，不进入删除阶段。
- PaperClean 回归失败：不提交删除，可用当前 Git 分支恢复。
- Obsidian 出现 update/conflict/stale：不 apply，先修正外部图谱路径或合并逻辑。

## 6. 不在本阶段做

- 不移动 Zotero 条目或 PDF。
- 不搬动 Obsidian 真实笔记。
- 不重写实验算法。
- 不引入 ResearchOrchestrator、新数据库或跨仓状态服务。
