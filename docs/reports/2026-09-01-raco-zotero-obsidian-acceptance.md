# RACO 文献与工作流图谱真实写入验收

日期：2026-09-01

## 授权范围

用户确认执行：Zotero 新增 20 篇 RACO 相关工作、Obsidian 新增 26 个图谱节点，并对重复的 RACO 锚点去重。

## Zotero 写入

- 目标：我的文库 → `强化学习`；真实 collection key 仅留在本地回执。
- 来源：`dist_raco_preview/raco-multi-objective-alignment-import.bib`，20 条 BibTeX。
- 导入结果：20 篇候选全部创建。
- 写后全库复验：20/20 标题唯一存在；missing 0；duplicate 0；wrong collection 0。
- 新增条目带 `multi-objective alignment` 和 `RACO literature review` 标签。

## RACO 去重

写入前发现同一锚点已有两条：

- 较早条目：2026-04-28 02:34Z 加入；Snapshot、PDF、`Comment: 27 pages`；PDF 本地 API 未提供 md5。
- 较新条目：2026-04-28 12:31Z 加入；Snapshot、PDF、同样笔记；PDF 有可核验 md5。

两条父记录的题名、作者、日期、URL、DOI、arXiv ID 和标签一致，均指向 arXiv:2602.02495。保留附件证据更完整的较新条目并加入目标集合；把较早重复项移入 Zotero 回收站，没有永久删除。

去重前备份：

- 一份重复条目 BibTeX 备份
- 一份保留条目 BibTeX 备份

Web API 写后验证：保留项集合归属正确；重复项 `deleted=1`。具体键和备份目录被 Git 忽略，不进入仓库。

## Obsidian 图谱写入

- Vault：本地 `<OBSIDIAN_VAULT>`；真实路径不进 Git
- 模式：`--knowledge-graph-only`
- 首次 apply：add 26 / skip 19 / update 0 / move 0 / conflict 0 / stale 0。
- 图谱总量：6 个 source episode、39 个 typed entity、38 条 relation、45 个 Markdown 节点。
- 二次 dry-run：skip 45 / add 0 / update 0 / conflict 0 / stale 0，幂等性成立。

新增内容覆盖 RACO 综述、科研工作流全景、工作流架构评审、冲突处理方法谱系、三个 RACO Idea 和工作流整改对象。

## 自动化验证

- `tests/test_obsidian_knowledge_graph.py` + `tests/test_zotero_obsidian_sync.py`：10 passed，5 个既有 SWIG DeprecationWarning。
- RACO 综述：21 篇逐篇注释、21 条参考文献。
- Git diff whitespace 检查通过。

## 未做事项

- 未永久清空 Zotero 回收站；重复项可恢复。
- 未自动合并两套 Snapshot/PDF/笔记；保留项自身已有一套完整子项，重复项随父项进入回收站。
- 尚未依据架构评审修改跨仓工作流代码；需先确认实施范围。
