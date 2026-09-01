# Zep/Graphiti 启发的 Obsidian 综述关系图谱设计

日期：2026-08-31

## 目标与边界

为“长时程 LLM Agent 计算高效信用分配”综述增加可解释的语义关系图，而不是只依靠论文共享主题形成无类型连线。继续使用 Obsidian Markdown、wikilink、现有 manifest 与 dry-run；不引入 Neo4j、FalkorDB、embedding 服务或运行时 LLM。

## 对 Zep/Graphiti 的最小映射

Zep/Graphiti 使用 episode 保存原始来源，entity 保存去重后的概念，fact edge 保存实体间关系、来源与时间。PaperClean 映射为：

- episode：综述、通俗指南、后续实验报告；
- entity：研究问题、信用分配方法族、实验/评价概念、研究 Idea；
- relation：`解决`、`依赖`、`对比`、`扩展`、`暴露局限`、`建议验证`；
- provenance：每个实体和关系必须回链一个或多个 episode/论文 URL；
- temporal metadata：记录 `observed_at`、可选 `valid_from/invalid_at` 和 `status`，保留未来修正空间。

Obsidian Graph View 不显示边标签，因此关系类型同时写入实体笔记正文和 frontmatter；wikilink负责可视连边，正文负责让人读懂关系。

## 组件与数据流

1. `config/knowledge_graphs/agent_credit_assignment.yaml`：人工审查的 ontology、entities、relations 与 source documents。
2. exporter 的可选 graph overlay loader/renderer：只有 CLI 显式传 `--knowledge-graph-config` 才启用，避免影响普通全库同步。
3. 输出目录 `40 知识图谱/`：
   - `00 来源`：综述和通俗指南；
   - `10 问题`：稀疏终局奖励、成功 anchor 稀缺、恢复不忠实、预算不可比等；
   - `20 方法`：terminal、critic/PRM、anchor、hindsight/branching、potential/TD、hierarchical 等；
   - `30 实验`：credit correctness、统一成本、controlled bifurcation；
   - `40 Idea`：SABCA 等。
4. `zotero-lit-local-sync --knowledge-graph-config ...` 读取完整 Zotero 文库并生成联合 dry-run；配置缺失、关系端点不存在、ID 重复、路径碰撞或 source 文件越界时失败，不产生真实写入。

## 安全与测试

- overlay 文件进入同一 manifest，沿用 generated/human 区、冲突零写入与原子写入。
- source Markdown 只读，写入 Vault 时保留来源路径和生成时间；不把 AI 推断当论文事实。
- 为 loader validation、关系渲染、来源回链、颜色组、CLI 显式开关、dry-run 零写入和冲突门禁补测试。
- 真实 Vault 只执行 dry-run；用户确认逐文件 Diff 后才 apply。
