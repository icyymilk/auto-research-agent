# Changelog

本项目遵循语义化版本。未发布改动记录在 `Unreleased`，稳定版本通过 `vX.Y.Z` Git 标签标记。

## Unreleased

暂无。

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
