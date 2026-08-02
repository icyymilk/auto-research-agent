# Zotero → Obsidian 较大规模真实 Vault 验收

日期：2026-08-02

## 结论

当前系统已在 Zotero 9.0.6 Local API 上完成 47 篇真实文献、58 个附件、8 条 child notes 和 667 条 PDF annotation 的隔离 Vault 同步。首次扩容无冲突，第二次 dry-run 全部 skip，Markdown、Canvas、manifest 和人工区保护均通过结构校验。

本报告只记录聚合结果，不记录论文标题、作者、摘要、标注正文或 Zotero item key。测试产物位于 `.gitignore` 覆盖的 `dist_e2e_zotero/vault`。

## 测试范围

请求最多 50 个 Zotero top-level item，过滤非文献条目后得到：

| 指标 | 结果 |
|---|---:|
| 文献 | 47 |
| attachments | 58 |
| child notes | 8 |
| PDF annotations | 667 |
| 有 annotation 的文献 | 19 |
| 单篇最大 annotation | 219 |
| 有 Zotero collection 的文献 | 43 |
| 规范化 error records | 0 |
| warnings | 95 |

文献类型：

| 类型 | 数量 |
|---|---:|
| journalArticle | 21 |
| preprint | 16 |
| conferencePaper | 5 |
| book | 2 |
| webpage | 2 |
| bookSection | 1 |

字段覆盖：

| 字段 | 覆盖 |
|---|---:|
| creators | 45 / 47 |
| abstract | 28 / 47 |
| DOI | 23 / 47 |
| attachment/PDF | 46 / 47 |
| child notes | 8 / 47 |
| annotation | 19 / 47 |
| manual topics | 0 / 47 |

Warning 分布：

```json
{
  "duplicate_doi": 2,
  "missing_abstract": 19,
  "missing_authors": 2,
  "missing_doi": 24,
  "missing_pdf": 1,
  "missing_topics": 47
}
```

## Annotation 读取能力

667 条真实 annotation 的类型和字段覆盖：

| 类型/字段 | 数量 |
|---|---:|
| highlight | 372 |
| ink | 160 |
| text | 135 |
| 有原文 | 372 |
| 有评论 | 142 |
| 有页码 | 667 |
| 有颜色 | 667 |
| 可构造 PDF 深链 | 667 |

这批数据同时覆盖了高亮、手写/墨迹和文本批注。Local API adapter 可以保真读取每条 annotation 的页码和 Zotero URI。

## 阅读卡片展示修正

较大规模验收后，用户确认逐条复制 667 条原始标注没有阅读价值。renderer 随后参考 `paper-analyze` 改为两级科研笔记，并重新迁移同一测试 Vault：

| 当前展示指标 | 结果 |
|---|---:|
| 研究阅读卡片 | 47 |
| 源 annotation 统计 | 667 |
| 源 comment 统计（仅保留在 Zotero/数据层） | 142 |
| 阅读批注概览 | 47 |
| Obsidian 人工 comment | 0 |
| PDF 概览入口 | 19 |
| 逐条原文 annotation block | 0 |
| 待深度分析 | 47 |

原始 highlight、ink、text annotation 和人工 comment 仍保留在 Zotero 和数据层，但不写入 Obsidian。方法、实验、贡献和局限只有在显式提供可信 `paper_analysis` 时才会出现。

最新格式修正还完成了空格 tag → 短横线、Zotero HTML → Markdown 和 LaTeX 规范化。真实 Vault 中 45 个 tags 的 whitespace 数量为 0，comment property/章节/链接均为 0；迁移后的第二次 dry-run 为 49 skip。Vault 磁盘占用约 248 KB，human 区人工验收文字仍保留。

## 论文标题文件名迁移

用户确认 Vault 中的文件名应与论文标题对齐。同步器新增 manifest 管理的安全 move 后，先对同一真实 Vault 执行 dry-run：

```text
add=0 move=45 update=2 skip=0 conflict=2 stale=0
```

两个 conflict 暴露了真实库中的重复 record id。由于 Zotero Key 才是本地库条目的唯一身份，迁移匹配随后改为优先 Zotero Key、无 Key 时回退 record id，并增加重复 id 回归测试。修复后的 dry-run：

```text
add=0 move=47 update=2 skip=0 conflict=0 stale=0
```

确认无 conflict 后 apply：

```text
applied=true
add=0 move=47 update=2 skip=0 conflict=0 stale=0
```

迁移后的第二次 dry-run：

```text
add=0 move=0 update=0 skip=49 conflict=0 stale=0
```

结构校验：

| 校验项 | 结果 |
|---|---:|
| 标题对齐文献文件 | 47 / 47 |
| 旧 `zotero-*.md` | 0 |
| manifest entries | 49 |
| Canvas file nodes | 48 |
| Canvas 断链 | 0 |
| human 区人工验收文字 | 保留 |

文件名会清理文件系统和 Obsidian 链接非法字符，同时限制为 120 字符、200 UTF-8 字节；清理后同名才追加 Zotero Key 或 record id。move 执行前验证旧 managed hash、稳定身份和 ownership marker，先原子写入新路径再移除旧路径。

## 同步过程与性能

扩容前 Vault 有 9 篇文献笔记、1 个首页、1 个 Canvas 和 11 个 manifest 条目。

首次 dry-run：

```text
add=38 update=3 skip=8 conflict=0 stale=0
wall time=2.12s
```

确认无 conflict 后 apply：

```text
applied=true
add=38 update=3 skip=8 conflict=0 stale=0
wall time=2.33s
```

第二次 dry-run：

```text
add=0 update=0 skip=49 conflict=0 stale=0
wall time=2.34s
```

## Vault 结构校验

| 校验项 | 结果 |
|---|---:|
| 文献 Markdown | 47 |
| 首页 Markdown | 1 |
| Canvas | 1 |
| manifest entries | 49 |
| frontmatter 必需字段完整 | 47 / 47 |
| generated/human marker 正确 | 47 / 47 |
| Canvas file nodes | 48 |
| Canvas 断链 | 0 |
| manifest 缺失文件 | 0 |
| 未纳管生成文件 | 0 |

先前写入测试笔记 human 区的人工验收文字在本次扩容同步后仍然存在，证明已有人工笔记没有被覆盖。

## 当前系统已经能做到

- 从 Zotero Local API 只读获取多种文献类型及其元数据。
- 保留 creators、摘要、DOI、出版信息、collections、attachments 和 child notes。
- 将 highlight、ink、text annotation 聚合为数量、类型和页码概览，不展示人工 comment，并链接回 Zotero。
- 支持研究阅读卡片和结构化 `paper_analysis` 深度分析渲染。
- 生成 ZotLit 常用 frontmatter、文献首页和 JSON Canvas 总览。
- 使用 manifest 做增量同步，区分 add/update/skip/conflict/stale。
- 保留 human 区；generated 区被人工修改时通过冲突闸门拒绝整轮写入。
- 在当前 47 篇、667 条 annotation 的测试规模上约 2.1–2.4 秒完成一次规划或同步。

## 仍未覆盖或尚未实现

- 本批文献没有 manual tag，因此没有生成 topic MOC 和 topic Canvas。
- 当前不会把 automatic tag 或 AI suggestion 当成已确认主题，避免自动污染知识图谱。
- 尚未解析 PDF 正文，也没有自动生成论文摘要、研究问题或语义关系。
- Canvas 当前是文件级总览；真正的主题关系图仍依赖已确认 topic。
- 当前 annotation 查询会扫描本地 annotation 集合；更大文库下一步应评估 `since` 增量索引和性能。
