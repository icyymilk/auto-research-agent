# 两级科研文献笔记实施计划

日期：2026-08-02

## Task 1：用测试定义阅读卡片契约

- 修改 exporter 测试，禁止逐条渲染 highlight 原文。
- 断言 annotation 聚合、最多 5 条 comment、页码与 Zotero 入口。
- 断言 human 区包含理解、启发、课题关系和待验证问题。
- 新增结构化 `paper_analysis` 渲染测试。

## Task 2：重构 Obsidian 文献笔记 renderer

- 将 `Zotero Annotations` 替换为“阅读批注概览”。
- 聚合 annotation 类型和页码覆盖。
- 只呈现最多 5 条非空 comment。
- 新增研究阅读卡片和深度分析状态。
- 支持可信 `management.paper_analysis` 字段。

## Task 3：保持同步安全和兼容性

- 更新 annotation 变化时保留 human 区的测试。
- 验证旧 Vault dry-run 只产生预期 update、无 conflict。
- apply 到隔离测试 Vault，再次 dry-run 必须全部 skip。

## Task 4：真实笔记验收与文档回写

- 在 47 篇真实测试 Vault 上验证不再出现逐条 annotation 原文/block。
- 验证批注总数仍可审计，comment 被限量展示，Zotero 深链可用。
- 更新 Spec、HANDOFF、decision、memory、INDEX、CHANGELOG 和验收报告。
- 完整运行 pytest、compileall、Diff 和隐私检查。

## 实施结果

- [x] 默认笔记使用 `note_type: paper-reading-card` 和 `analysis_status`。
- [x] 原始 highlight/ink/text 不再逐条进入 Obsidian 正文。
- [x] annotation 类型、数量、页码和 comment 数量保留为聚合 evidence。
- [x] 每篇最多展示 5 条 comment，并提供 Zotero 证据链接。
- [x] `management.paper_analysis` 可按实际字段渲染研究问题、方法、实验、贡献、局限、相关工作、未来工作和评价。
- [x] 47 篇真实测试笔记完成迁移：667 个逐条 block 降为 0，展示 51 条精选 comment。
- [x] 原有 human 区验收文字保留；迁移后二次 dry-run 为 49 skip。
- [x] 自动化测试增加到 56 passed。

> 后续修正：D027 取消了“最多 5 条 comment”展示，当前人工 comment 完全不进入 Obsidian；模板、评分、tags 与 LaTeX 规则见 `2026-08-02-paper-analyze-template-fidelity.md`。
