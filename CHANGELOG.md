# Changelog

本项目遵循语义化版本。未发布改动记录在 `Unreleased`，稳定版本通过 `vX.Y.Z` Git 标签标记。

## Unreleased

### Added

- Pyzotero 1.x 只读接入 Zotero 7 Local API。
- `zotero-lit-local-sync` / `python -m zotero_lit.zotero_obsidian_sync` 默认 dry-run CLI。
- Zotero collections、manual/automatic tags、attachments、child notes 和 PDF annotations 映射。
- ZotLit 常用 frontmatter 兼容别名、annotation 聚合概览和 Zotero 证据入口。
- 根目录 `AGENTS.md` 外部项目文档工作规约，要求开工读取、完工回写。
- 参考 `paper-analyze` 的两级科研笔记：默认研究阅读卡片与可选结构化深度分析。
- paper-analyze 主章节和创新性、技术质量、实验充分性、写作质量、实用性五维评分表。

### Fixed

- Zotero Local API annotation 不再依赖 `children(PDF)`；改为单次查询并按 attachment `parentItem` 建索引，修复真实 PDF 标注漏抓。
- Obsidian 不再逐条复制 highlight/ink/text annotation；只展示聚合概览和 Zotero PDF 入口。
- 人工 annotation comment 完全不进入 Obsidian，也不参与 managed 内容变更。
- 空格 tags 转换为合法的短横线格式，修复 Obsidian Properties 红色删除线。
- Zotero HTML notes 转换为 Markdown；`\\(...\\)` / `\\[...\\]` 规范为 Obsidian inline/block LaTeX。

### Safety

- 本地 API adapter 只执行读取；阶段 3 不写 Zotero。
- automatic tags 不进入主题 MOC/Canvas。
- annotations 属于 generated 区，更新继续经过 manifest 冲突检测；human 区原样保留。

### Validation

- Zotero 9.0.6 真实库完成 47 篇文献、58 个附件、8 条 child notes 和 667 条 PDF annotation 的隔离 Vault 扩容测试。
- 第二次 dry-run 49 个 managed artifact 全部 skip；Canvas、manifest、frontmatter、ownership marker 与 human 区保护校验通过。
- 47 篇测试笔记迁移为阅读卡片：667 条源 annotation 保真统计，逐条 block 与人工 comment 展示均为 0，迁移后二次 dry-run 49 skip。

## 1.0.0 - 2026-08-02

首个稳定产品版本，项目从教学示例升级为本地优先的 Zotero → Obsidian 科研知识系统。

### Added

- YAML 和 Zotero CSV 文献输入、字段映射与规范化。
- Zotero-ready CSL JSON、evidence、summary 和 HTML 审查页。
- deterministic enhancement、外部 resolver evidence 和 Zotero dry-run/write plan。
- Obsidian 文献笔记、主题 MOC 和 JSON Canvas。
- `.zotero-lit/manifest.json` 增量同步状态。
- 默认 dry-run 的 Obsidian 同步 CLI。
- generated/human 内容所有权与人工笔记保护。
- add/update/skip/conflict/stale 同步计划。
- managed hash 冲突检测、stale 不删除和逐文件原子替换。

### Safety

- AI suggestion 和 external candidate 不覆盖事实字段。
- 真实 Zotero 写入必须显式确认。
- Obsidian 同步遇到任意 conflict 时整轮零写入。
- 未跟踪文件、Canvas、目录和符号链接不会被静默覆盖。
