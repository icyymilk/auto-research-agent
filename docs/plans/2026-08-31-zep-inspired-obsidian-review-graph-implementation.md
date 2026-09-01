# Zep 风格综述图谱实施计划

日期：2026-08-31

## Step 1：图谱配置契约与失败测试 ✅

- 输出：YAML schema、示例配置和 loader 测试。
- 测试：合法配置可加载；重复 ID、未知端点、非法类型和越界 source 文件显式失败。

## Step 2：渲染实体、来源与关系 ✅

- 输出：`40 知识图谱` 下的来源/问题/方法/实验/Idea 笔记，带 typed relation、provenance、时间字段和 human 区。
- 测试：实体间 wikilink、关系标签、来源回链、artifact counts 与路径稳定。

## Step 3：CLI 与 Graph View 配色 ✅

- 输出：`--knowledge-graph-config` 显式参数；新增各实体类型 colorGroups。
- 测试：不传参数时输出保持兼容；传参时 dry-run 只报告不落盘；apply 在隔离 Vault 写入图谱和颜色。

## Step 4：通俗指南与导师沟通稿 ✅

- 输出：独立 Markdown 文档，解释综述术语、主线、Idea、3/10 分钟沟通脚本、导师追问与反问。
- 测试：文档由 graph source node 引用并能进入隔离 Vault，链接无断点。

## Step 5：回归与真实 Vault dry-run ✅

- 输出：测试证据、真实 action counts 与逐文件 Diff 报告。
- 测试：全量 pytest、`git diff --check`、真实 dry-run；delete 不授权、conflict 必须为 0。

## 完成证据

- 全量测试：309 passed，5 个既有 DeprecationWarning。
- 真实 Vault 图谱专用 dry-run：add 19 / update 0 / conflict 0 / stale 0。
- 用户确认后已 apply：add 19 / conflict 0；二次 dry-run 为 skip 19 / conflict 0 / stale 0。
