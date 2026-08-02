# Zotero → Obsidian 首次真实端到端验收

日期：2026-08-02

## 结论

阶段 3 的真实 Zotero Local API → 隔离测试 Vault 主链路验收通过。

本报告不记录论文标题、作者、摘要、笔记正文或 Zotero item key。测试 Vault 位于 `.gitignore` 已覆盖的 `dist_e2e_zotero/vault`，不会进入 Git。

## 环境与范围

- 分支：`feat/phase-3-pyzotero`
- 实现基线：`06f9e24`
- Pyzotero：`1.13.3`
- 数据源：Zotero 7 Local API，read-only
- 真实顶层文献：9
- attachments：13
- child notes：4
- PDF annotations：0
- manual-tag topics：0
- 规范化 error records：0
- warnings：18

Warning 分布：

```json
{
  "duplicate_doi": 2,
  "missing_abstract": 1,
  "missing_authors": 1,
  "missing_doi": 5,
  "missing_topics": 9
}
```

## 验收步骤与证据

### 1. 首次 dry-run

```text
add=11 update=0 skip=0 conflict=0 stale=0
applied=false
```

dry-run 后测试 Vault 不存在，证明默认模式没有写盘。

### 2. 首次 apply

```text
add=11 update=0 skip=0 conflict=0 stale=0
applied=true
```

生成：

- 9 篇文献笔记；
- 1 个首页；
- 1 个总览 Canvas；
- 1 个 manifest，共 11 个文件条目。

### 3. 产物结构校验

- 9 篇笔记均包含 ZotLit 兼容 frontmatter。
- 9 篇笔记均只有一组 generated/human ownership marker。
- 4 篇笔记成功包含 Zotero child note 内容。
- 9 篇笔记均显式生成空 annotation 区，而不是编造 annotation。
- 总览 Canvas 有 10 个 file node，全部引用真实存在的 Vault 文件。
- manifest 有 11 个 managed file entry。

### 4. 幂等同步与人工区保护

在一篇测试笔记 human 区加入验收文字后再次 apply：

```text
add=0 update=0 skip=11 conflict=0 stale=0
applied=true
```

人工文字仍存在，证明 human 区没有被覆盖。

### 5. generated 区冲突闸门

短暂修改同一篇测试笔记的 generated 区后执行 apply：

```text
add=0 update=0 skip=10 conflict=1 stale=0
applied=false
reason=managed_content_changed
```

首页在失败 apply 前后的 SHA-256 均为：

```text
9267b3b1250fb378fa2916840e3a7d910737188d11d93b933beb92ca1ad8e602
```

证明任意 conflict 会阻止整轮写入。恢复测试修改后，最终 dry-run 为：

```text
add=0 update=0 skip=11 conflict=0 stale=0
```

## 未覆盖项

这 9 篇真实文献没有 manual tags，也没有 Zotero PDF annotations，因此本次真实数据没有触发：

- topic MOC 与 topic Canvas；
- 非空 annotation 文本、评论、颜色、页码和 PDF 深链渲染。

这些路径已有 fake-client 自动化测试，但仍需要未来选择或创建至少一篇带 manual tag 和 PDF annotation 的 Zotero 测试条目，再补一次真实数据验收。

## 验收判定

**通过，附带数据覆盖限制。**

已通过：

- Local API 只读接入；
- 9 篇真实文献同步；
- 默认 dry-run；
- 首次 apply；
- Markdown/frontmatter/child note；
- Canvas 引用；
- manifest；
- 幂等性；
- human 区保护；
- generated 区冲突整轮零写入。

待补充真实样本：

- manual tag → topic MOC/Canvas；
- PDF annotation → Markdown/PDF 深链。
