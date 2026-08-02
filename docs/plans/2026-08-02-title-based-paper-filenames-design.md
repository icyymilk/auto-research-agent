# 论文标题文件名与安全迁移设计

日期：2026-08-02

## 背景

当前文献笔记使用 `zotero-<item key>.md`，虽然身份稳定，但在 Obsidian 文件浏览器、链接补全和人工整理时无法直接辨认论文。用户确认文件名应与论文标题对齐。

## 已确认方案

### 命名

- 默认文件名为清理后的论文完整标题，例如 `A Reliable Research Workflow.md`。
- 文件系统和 Obsidian 链接中的非法字符转换为 `-`，连续空白折叠为一个空格。
- stem 最长 120 个字符且不超过 200 个 UTF-8 字节，兼容长中文标题和原子写入临时文件。
- 清理后的标题发生大小写不敏感冲突时，所有冲突项追加稳定身份：
  - 优先 Zotero Key；
  - 无 Zotero Key 时使用 record id。
- 无标题记录继续使用稳定 record id，避免生成没有识别力的 `Untitled.md`。

### 安全迁移

同步器不得把标题变化简单处理成“新增文件 + stale 旧文件”，否则会产生重复笔记并把人工区留在旧路径。

受控重命名必须满足：

1. 旧路径由 manifest 管理；
2. 旧文件是普通文件；
3. 旧文件 managed hash 与 manifest 一致；
4. 旧文件与新文件的稳定身份一致：优先比较 frontmatter Zotero Key，无 Key 时才比较 `id`；
5. 新路径不存在；
6. ownership marker 完整。

满足条件时：

- 将旧 human 区合并到新内容；
- 先原子写入新路径；
- 新路径写入成功后移除旧路径；
- manifest 只保留新路径；
- MOC 与 Canvas 在同轮渲染中更新为新路径。

任何条件不满足均产生 conflict，整轮不写入。

若新路径已经存在，文件身份也必须与期望记录一致。两篇论文标题互换等路径占用场景会产生 conflict，禁止把一个文件的 human 区合并给另一篇论文。

### 标题再次变化

manifest 中的论文笔记通过 frontmatter 稳定身份与期望内容关联。Zotero Key 优先可避免重复 DOI 导致的 record id 冲突；无 Zotero Key 的导入记录才回退到 `id`。未来 Zotero 标题修正也使用同一套安全重命名流程，不依赖旧文件名格式。

## 不采用的方案

- **始终追加 Zotero Key**：身份清晰，但文件名仍不够接近论文标题。
- **只对新文献使用标题**：会长期保留两套命名规则。
- **把旧文件仅标记 stale**：会产生重复文件，并让人工笔记留在旧路径。
- **直接删除旧文件再写新文件**：写入失败时存在数据丢失风险。

## 验收

- 普通论文生成 `论文标题.md`。
- 文件名非法字符被安全替换。
- 长中文标题不会超过文件系统单文件名限制。
- 同名论文稳定追加 Zotero Key 或 record id。
- 初次同步、重复同步和标题变化均可预测。
- 受控重命名保留 human 区，旧路径移除，MOC、Canvas、manifest 均指向新路径。
- managed 区被人工修改时拒绝重命名且整轮零写入。
- 真实测试 Vault 迁移后不存在受管理的 `zotero-*.md`，二次 dry-run 全部 skip。

## 实施结果

- [x] 普通论文使用标题文件名；非法字符、字符长度和 UTF-8 字节长度均有测试。
- [x] 同名论文使用稳定后缀，重复 stable identity 仍被拒绝。
- [x] 同步器新增 `move` action，标题变化与旧 `zotero-KEY.md` 均可迁移。
- [x] human 区在 move 中原样保留；managed 区篡改会产生 conflict 并整轮零写入。
- [x] 已存在目标路径必须身份一致；标题互换不会交换 human 区。
- [x] 真实 dry-run 首次发现两个重复 record id 冲突，改用 Zotero Key 优先身份后消除。
- [x] 47 篇测试 Vault 完成 `47 move / 2 update / 0 conflict / 0 stale`。
- [x] 迁移后旧命名 0、manifest entries 49、Canvas file nodes 48、断链 0。
- [x] 二次 dry-run 为 49 skip；完整自动化测试为 63 passed。
