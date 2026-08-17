# 科研文献与 Obsidian 开源生态调研

日期：2026-08-01

## 2026-08-14 方向修正

本报告保留为当时的开源生态调研证据，但其中“不得整体 fork”“不复制 GPL/AGPL 代码进入核心”“优先 MIT”的采用限制已被 D038 替代。当前项目仅服务个人、本地科研，长期架构改为“独立科研模块 + Agent 编排”：能通过现成项目、CLI/API、adapter 或 fork 复用的能力优先复用，许可证类型不作为本地集成的前置淘汰条件。仍需记录来源、版本、许可证和明确义务；未来如对外分发或商业化，再重新进行完整合规审查。

## 结论

不整体 fork 单一项目。保留本项目的可信知识编排核心，组合使用成熟开源基础：

- Pyzotero：未来的 Zotero 本地/Web API adapter。
- JSON Canvas：Canvas 文件开放规范。
- ZotLit：未来 Obsidian 插件兼容和潜在上游贡献目标。
- Obsidian Zotero Integration：借鉴 persist 人工区协议，不复制 GPL 源码。
- Better Notes：作为可选 Zotero 笔记来源，不复制 AGPL 实现。

## 候选项目

| 项目 | 价值 | 采用结论 |
|---|---|---|
| [Pyzotero](https://github.com/urschrei/pyzotero) | Python Zotero API、本地 API、notes、attachments、fulltext；Blue Oak Model License 1.0.0 | 阶段 3 已作为依赖引入，未复制源码 |
| [JSON Canvas](https://github.com/obsidianmd/jsoncanvas) | MIT 开放 Canvas 格式 | 阶段 1 直接遵循 |
| [ZotLit](https://github.com/PKM-er/obsidian-zotlit) | Zotero + Obsidian 双端集成，MIT | 保持 frontmatter 兼容，后续优先扩展 |
| [Obsidian Zotero Integration](https://github.com/mgmeyers/obsidian-zotero-integration) | annotations、模板、persist 区域 | 借鉴协议，不复制 GPL 代码 |
| [Zotero Better Notes](https://github.com/windingwind/zotero-better-notes) | 双向 Markdown、关系图、模板、FreeMind | 可选上游，避免 AGPL 代码耦合 |
| [Zotero2MD](https://github.com/e-alizadeh/Zotero2MD) | Python annotations → Markdown | 参考映射，不作为核心依赖 |

## 产品差异

社区已有项目擅长单篇模板、annotations 和双端操作，但本项目重点是：

- 事实、建议、证据三者分离；
- 跨文献主题 MOC 和 JSON Canvas；
- 构建级 summary、dry-run 和冲突审查；
- 自动区域与人工区域的所有权；
- CSV、Zotero API、外部 resolver 和未来 PDF/LLM 的统一数据边界。

## 许可证策略

- 依赖允许兼容使用的开源库，保留许可证和通知。
- 不复制 GPL/AGPL 项目的实现代码进入核心。
- 在正式发布前为本仓库选择 MIT 或 Apache-2.0，并记录 ADR。
