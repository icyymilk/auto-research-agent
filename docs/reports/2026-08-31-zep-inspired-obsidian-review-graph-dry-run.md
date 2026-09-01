# Zep 风格 Obsidian 综述图谱真实 Apply 与验收报告

日期：2026-09-01

## 验收范围

以 `config/knowledge_graphs/agent_credit_assignment.yaml` 为唯一图谱输入，对真实 Vault
本地 `<OBSIDIAN_VAULT>` 执行 `--knowledge-graph-only` 只读预演。本轮不读
Zotero，不生成文献、主题或关键词笔记，不删除任何文件。

## 预演结果

| 动作 | 数量 |
|---|---:|
| add | 19 |
| move | 0 |
| update | 0 |
| skip | 0 |
| conflict | 0 |
| stale | 0 |

产物构成：3 个来源 episode、16 个类型化实体（5 问题、7 方法、3 实验、1 Idea）、21 条关系，以及 11 个 Graph View 配色分组。

19 个计划路径全部位于：

- `40 知识图谱/00 来源/`：3
- `40 知识图谱/10 问题/`：5
- `40 知识图谱/20 方法/`：7
- `40 知识图谱/30 实验/`：3
- `40 知识图谱/40 Idea/`：1

## 安全性证据

- 图谱专用模式不读 Zotero，避免本地库当前数据与历史 AI topics 不一致导致大范围误更新。
- 既有 manifest 中图谱范围外的文件被保留，不进入 stale 计算。
- 测试证明基础文献笔记内容与 manifest 条目在图谱 apply 后保持不变，二次 dry-run 全部 skip。
- 全量回归：`309 passed, 5 warnings`；warning 均为已有 SWIG DeprecationWarning。

## Apply 与幂等验证

用户已对“新增上述 19 个文件，其他动作均为 0”的精确 Diff 确认。真实 apply 返回：

- applied: true
- add 19 / move 0 / update 0 / conflict 0 / stale 0

紧接着的第二次 dry-run 返回：

- skip 19
- add/update/move/conflict/stale 均为 0

因此图谱同步已通过真实写入和幂等性验收。
