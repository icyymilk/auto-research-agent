# 两级科研文献笔记设计

日期：2026-08-02

## 背景

现有 Obsidian 笔记逐条渲染 Zotero annotation。真实测试中一篇文献最多出现 219 条 annotation，虽然数据保真，但阅读价值低，Obsidian 退化为 Zotero 批注镜像。

参考 `paper-analyze` skill，Obsidian 应承载“理解、评价、关联和后续行动”，Zotero 继续承载原始 PDF 与逐条标注证据。

> 后续修正：最初设计的“最多 5 条用户 comment”已被 D027 替代。当前人工 comment 完全不进入 Obsidian。

## 方案选择

采用两级模式：

### Level 1：研究阅读卡片

所有同步文献默认生成，完全使用已有可信数据：

- 核心信息；
- 摘要与快速理解入口；
- Zotero child notes；
- annotation 类型、数量、页码覆盖的聚合统计；
- annotation 聚合统计和一个 Zotero PDF 入口；
- 深度分析状态与缺失说明；
- 用户维护的理解、启发、课题关系和待验证问题。

不再逐条复制 highlight text、ink 或 text annotation，也不再为每条 annotation 生成 Obsidian block。

### Level 2：深度分析笔记

只对用户选中的重点论文执行。结构参考 `paper-analyze`：

- 研究背景与动机；
- 核心研究问题；
- 方法概述与架构；
- 实验设置与结果；
- 贡献、优势和局限；
- 相关论文、技术路线和未来工作；
- 综合评价与评分；
- 论文图片或方法 Canvas。

本次先定义可渲染的 `management.paper_analysis` 契约；PDF 全文解析、图片提取和模型调用放在后续独立阶段，未分析字段不得凭摘要或 annotation 编造。

## 数据所有权

- Zotero：原始 PDF、逐条 highlight/ink/text annotation、原始 child notes。
- generated 区：可信事实、摘要、批注聚合、结构化深度分析结果及 evidence 状态。
- human 区：用户自己的理解、研究启发、课题关系和待验证问题。

## 安全与回退

- 没有深度分析结果时显示“待深度分析”，不生成空洞的伪分析。
- 人工 comment 不写入 Obsidian，完整内容仅保留在 Zotero。
- 原始 annotation 继续保存在内存数据模型中，便于未来分析，但不写入 Obsidian 正文。
- 继续使用 manifest、默认 dry-run、冲突零写入和 human 区保护。
