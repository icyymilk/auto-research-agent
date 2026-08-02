# Zotero → Obsidian 首次真实端到端验收

日期：2026-08-02

## 结论

阶段 3 的真实 Zotero Local API → 隔离测试 Vault 主链路验收通过；随后发现并修复 annotation 索引缺陷，带 24 条真实 PDF 标注的文献已完成定向复验。

本报告不记录论文标题、作者、摘要、笔记正文或 Zotero item key。测试 Vault 位于 `.gitignore` 已覆盖的 `dist_e2e_zotero/vault`，不会进入 Git。

## 环境与范围

- 分支：`feat/phase-3-pyzotero`
- 实现基线：`06f9e24`
- Pyzotero：`1.13.3`
- 数据源：Zotero 7 Local API，read-only
- 真实顶层文献：9
- attachments：13
- child notes：4
- 首次抽样报告的 PDF annotations：0（后确认是旧实现漏抓）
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
- 旧实现生成的 9 篇笔记均为空 annotation 区；该结果不能作为真实库没有标注的证据。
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

## Annotation 漏抓诊断与修复复验

用户指出抽样文献实际存在 PDF 标注后，定向检查发现：

- Zotero Local API 的 annotation 是独立 item，使用 attachment key 作为 `parentItem`；
- 当前本地 API 并不通过 `children(PDF)` 返回这些 annotation；
- 同名文献存在两个条目，首次排序抽样命中了没有标注的副本；
- 旧 adapter 因错误依赖 `children(PDF)`，即使命中带标注副本也会漏抓。

修复后，adapter 先收集本轮文献的 attachment key，再执行一次分页 `items(itemType="annotation")`，按 `parentItem` 过滤和分组。无关文献的 annotation 不会关联进本轮记录。

为保护隐私，定向复验仍不在报告中记录标题、作者、标注正文或 item key。复验 Vault 位于 `.gitignore` 覆盖的 `dist_e2e_zotero_annotation_fix/vault`。

真实复验结果：

```text
items=1
annotations=24
highlight=19
text=5
page_labels=24
PDF deep links=24
stable block ids=24
first apply: add=3 conflict=0
second dry-run: skip=3 conflict=0
```

这证明 annotation 已从真实 Zotero item 经 adapter、normalizer、Obsidian renderer 和安全同步层完整进入隔离 Vault，且重复同步保持幂等。

## 未覆盖项

首次抽取的 9 篇文献没有 manual tags，因此本轮仍没有触发：

- topic MOC 与 topic Canvas。

非空 annotation、页码、PDF 深链和稳定 block id 已由后续 24 条真实标注定向复验覆盖。颜色和评论字段随真实数据保真读取，但本报告不披露其正文。

## 验收判定

**通过；annotation 漏抓缺陷已修复并完成真实数据复验。**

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
- 24 条真实 PDF annotation；
- annotation 类型、页码、PDF 深链与稳定 block id；
- annotation 修复后的重复同步幂等性。

待补充真实样本：

- manual tag → topic MOC/Canvas。
