# Changelog

本项目遵循语义化版本。未发布改动记录在 `Unreleased`，稳定版本通过 `vX.Y.Z` Git 标签标记。

## Unreleased

### Added

- Research Cockpit MVP 已抽离到独立 `ResearchOrchestrator` 工程；PaperClean 仅保留未来 CLI/JSON adapter 职责，不再携带 LangGraph、对话 UI 或编排器测试。

- Pyzotero 1.x 只读接入 Zotero 7 Local API。
- `zotero-lit-local-sync` / `python -m zotero_lit.zotero_obsidian_sync` 默认 dry-run CLI。
- Zotero collections、manual/automatic tags、attachments、child notes 和 PDF annotations 映射。
- ZotLit 常用 frontmatter 兼容别名、annotation 聚合概览和 Zotero 证据入口。
- 根目录 `AGENTS.md` 外部项目文档工作规约，要求开工读取、完工回写。
- 参考 `paper-analyze` 的两级科研笔记：默认研究阅读卡片与可选结构化深度分析。
- paper-analyze 主章节和创新性、技术质量、实验充分性、写作质量、实用性五维评分表。
- 与论文标题对齐的 Obsidian 文件名；同名论文使用 Zotero Key 或 record id 稳定消歧。
- 单篇重点论文 PDF source-check、全文/图片证据提取和 DeepSeek
  OpenAI-compatible JSON 分析入口。
- `.env.example`、付费 API 显式门禁与 Pydantic `paper_analysis` 校验。
- 关键图表页本地渲染及 Obsidian `90 资源/<zotero-key>/` embed。
- 关键公式结构化提取与原生 Obsidian block LaTeX 渲染。
- 基于 Figure 图注的矢量 PDF 图表裁剪，同页多图分别生成 800px embed。
- DeepSeek API usage 审计：输入、输出、总 token 与缓存命中/未命中 token
  写入 `source_evidence` 和 Vault 私有缓存。

### Fixed

- Zotero Local API annotation 不再依赖 `children(PDF)`；改为单次查询并按 attachment `parentItem` 建索引，修复真实 PDF 标注漏抓。
- Obsidian 不再逐条复制 highlight/ink/text annotation；只展示聚合概览和 Zotero PDF 入口。
- 人工 annotation comment 完全不进入 Obsidian，也不参与 managed 内容变更。
- 空格 tags 转换为合法的短横线格式，修复 Obsidian Properties 红色删除线。
- Zotero HTML notes 转换为 Markdown；`\\(...\\)` / `\\[...\\]` 规范为 Obsidian inline/block LaTeX。
- 标题变化不再产生“新文件 + stale 旧文件”；同步器通过稳定身份安全 move，并保留 human 区。
- frontmatter 不再同时输出 snake_case 与 ZotLit 两套 Zotero Key/URI；
  统一为 `zotero-key` 和 `zoteroSelectURI`。
- 单篇分析同步现在沿用 Vault manifest 范围，不再意外把完整 Zotero 文库
  扩容进已有 Vault。
- 双栏 PDF 图表定位不再把正文中的 Figure/Table 引用误当图注；图表按原始
  Figure/Table 标签和栏位裁剪，避免退化为整页截图。

### Safety

- 本地 API adapter 只执行读取；阶段 3 不写 Zotero。
- automatic tags 不进入主题 MOC/Canvas。
- annotations 属于 generated 区，更新和标题重命名继续经过 manifest 冲突检测；human 区原样保留。

### Validation

- 抽离后的独立 ResearchOrchestrator 通过 13 个契约、工作流、API 与对话审批测试；PaperClean 回归不再加载编排器依赖。

- Zotero 9.0.6 真实库完成 47 篇文献、58 个附件、8 条 child notes 和 667 条 PDF annotation 的隔离 Vault 扩容测试。
- 第二次 dry-run 49 个 managed artifact 全部 skip；Canvas、manifest、frontmatter、ownership marker 与 human 区保护校验通过。
- 47 篇测试笔记迁移为阅读卡片：667 条源 annotation 保真统计，逐条 block 与人工 comment 展示均为 0，迁移后二次 dry-run 49 skip。
- 47 篇测试笔记从 `zotero-KEY.md` 安全迁移为标题文件名：47 move、2 update、0 conflict；旧命名为 0，Canvas 断链为 0，二次 dry-run 49 skip。
- 自动化测试 75 passed，覆盖同名标题、重复 record id、长中文标题、非法字符、human 区迁移、标题互换、篡改拒绝、分析缓存、单篇范围和双栏图表裁剪。
- 真实 Flash 分析生成 6 个 LaTeX 公式、6 个关键图表，最终评分 8.4/10；
  二次完整同步为 186 skip、0 conflict。
- 自动化测试扩展到 PDF 路径解析、全文/图片证据、兼容 API JSON
  schema、评分范围和显式调用门禁。
- 第二篇 TRPO Flash 真实验收使用 22,597 tokens，核算费用约 0.0321 元；
  生成 6 个公式和 4 个精准裁剪图表，二次同步 186 skip、0 conflict。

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
