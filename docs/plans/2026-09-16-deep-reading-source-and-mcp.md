# 深读来源与 MCP 薄适配计划

日期：2026-09-16

## 目标

将论文深读正文固定保存在 ResearchTopics 的课题目录，由 PaperClean 以受管 generated/human 区投影到 Obsidian；为这一稳定操作提供薄 MCP 工具，同时保持 CLI/JSON 与既有安全边界。

## 范围

1. 新增 deep-reading batch preview/apply/verify Python API，输入为版本化来源目录、Vault 和两个明确相对路径。
2. apply 必须绑定 preview 的 artifact hash；来源变化、目标冲突或图片哈希冲突均停止写入。
3. 保留 Obsidian human 区，只定向处理本批 Markdown 和图片，不重建全库聚合页，不删除 stale 文件。
4. MCP 仅包装 capabilities、health 与上述三项深读同步操作，不引入后台数据库或新编排状态。
5. Skill 明确 Zotero 发表状态/venue/year、ResearchTopics 权威来源和本地 PDF 偏好。

## 验收

- 单元测试覆盖初次写入、human 区保留、幂等 verify。
- Plugin/Skill 校验通过，MCP 枚举五个工具。
- 真实 2026-09-16 批次完成 17 份 Markdown 与 15 个图像的定向核验。
