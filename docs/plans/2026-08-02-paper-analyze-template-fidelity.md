# Paper Analyze 模板一致性与 Obsidian 格式修正计划

日期：2026-08-02

## 用户反馈

- Zotero tag 含空格时在 Obsidian Properties 中显示为红色删除线，不美观。
- 人工 annotation/comment 不需要进入 Obsidian。
- 摘要、Zotero notes 和深度分析内容中的 LaTeX 公式没有转换成 Obsidian 可渲染格式。
- 当前深度分析章节和 `paper-analyze` 模板差异过大，尤其缺少统一评分体系。

## 当前修正

### 1. Obsidian tag

- 所有 whitespace 折叠为 `-`。
- 移除开头的 `#`，清理重复分隔符并去重。
- 保留 Unicode、大小写和已有层级 `/`。

示例：

```text
Monte Carlo → Monte-Carlo
Sequential Monte Carlo → Sequential-Monte-Carlo
```

### 2. Annotation 展示

- 原始 highlight、ink、text 和人工 comment 全部不进入笔记正文。
- 只保留总数、类型、页码覆盖和一个 Zotero PDF 入口。
- comment 数量不再作为 frontmatter property，避免把人工批注暴露到 Obsidian。

### 3. LaTeX 与 HTML

- `\(...\)` 转换为 `$...$`。
- `\[...\]` 转换为独立行的 `$$...$$`。
- 已有 `$$...$$` 规范为独立块。
- Zotero note HTML 转换为简洁 Markdown，再做 LaTeX 规范化。
- 公式内容保持原符号，不自行改写语义。

### 4. Paper Analyze 模板

深度分析使用以下主结构：

- 摘要翻译与核心要点；
- 研究背景与动机；
- 研究问题；
- 方法概述；
- 实验结果；
- 深度分析；
- 与相关论文对比；
- 技术路线定位；
- 未来工作建议；
- 我的综合评价；
- 相关论文；
- 外部资源。

评分严格采用五个 0–10 分维度：

- 创新性；
- 技术质量；
- 实验充分性；
- 写作质量；
- 实用性。

只有存在实际 `paper_analysis` 结果时才展示分析章节与评分表。未分析论文显示紧凑的“待深度分析”状态，不使用 `--/10` 制造伪评分。

## 验收

- screenshot 中的空格 tag 转换后均为合法属性。
- 笔记中不存在人工 comment 正文。
- inline/block LaTeX 在 Obsidian Markdown 中分别使用 `$...$` 和 `$$...$$`。
- 分析完成的测试记录包含五维评分表和 paper-analyze 主章节。
- 47 篇真实隔离 Vault 安全迁移，human 区保留，二次 dry-run 全部 skip。

## 实施结果

- [x] 45 个真实 frontmatter tag 全部无 whitespace。
- [x] 人工 comment property、章节和证据链接均为 0。
- [x] 原始 annotation block 保持为 0，只保留 47 个聚合概览和 19 个 PDF 入口。
- [x] Zotero HTML notes 不再保留 `<p>` 等展示标签。
- [x] 自动化测试覆盖 inline/block LaTeX 转换；真实抽样中未出现公式。
- [x] 分析记录使用 paper-analyze 主章节和五维 0–10 分评分表。
- [x] 47 篇测试 Vault 的 human 区保留，迁移后二次 dry-run 为 49 skip。
