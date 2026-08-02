# 较大规模 Zotero → Obsidian Vault 验收计划

日期：2026-08-02

## 目标

将现有忽略的隔离测试 Vault 从 9 篇真实文献扩大到最多 50 篇，验证当前系统在更接近实际使用规模时的读取、规范化、annotation 索引、Markdown/MOC/Canvas 生成、manifest 增量更新、人工区保护和幂等性。

## 安全边界

- Zotero Local API 只读，不写 Zotero。
- 目标仅为 `.gitignore` 覆盖的 `dist_e2e_zotero/vault`。
- 先 dry-run；存在任意 conflict 时不 apply。
- 不在 Git 文档中记录标题、作者、摘要、标注正文或 item key。
- 不删除 stale 文件，不修改真实 Obsidian Vault。

## 执行步骤

1. 检查 Zotero Local API 状态和现有测试 Vault manifest。
2. 对最多 50 个 top-level item 执行 dry-run，记录耗时、记录数、附件、笔记、annotation、warning 和同步动作。
3. 若 conflict 为 0，对隔离 Vault执行 apply。
4. 再次 dry-run，要求全部 managed 文件为 skip。
5. 校验 Markdown ownership marker、annotation 深链/block id、Canvas 文件引用、manifest 与实际文件一致。
6. 生成不含私密文献内容的规模验收报告，并更新 HANDOFF、INDEX、memory 和 CHANGELOG。
7. 执行完整自动化测试、JSONL/Diff/Git 隐私检查。

## 验收标准

- Zotero 写入为 0，隔离 Vault 外写入为 0。
- dry-run 无 conflict 后才 apply。
- 二次 dry-run 无 add/update/conflict。
- 所有 Canvas file node 均指向实际存在的 Vault 文件。
- 所有文献笔记 ownership marker 数量正确。
- manifest 管理条目与同步计划一致。
- 真实 annotation 若命中样本，深链与稳定 block id 数量和 annotation 数量一致。

## 实施结果

- [x] Zotero 9.0.6 Local API 与 connector 正常。
- [x] 50 个候选 top-level item 中同步 47 篇文献、58 个附件、8 条 child notes。
- [x] 读取并渲染 667 条 annotation，其中 372 highlight、160 ink、135 text。
- [x] 首次 dry-run：38 add、3 update、8 skip、0 conflict。
- [x] apply 成功；第二次 dry-run：49 skip，其余动作均为 0。
- [x] 47/47 文献笔记通过 frontmatter 和 ownership marker 校验。
- [x] 667 个 PDF 深链与 667 个稳定 block ID 一一对应。
- [x] Canvas 48 个 file node 全部有效；manifest 49 个条目无缺失。
- [x] 原有 human 区人工验收文字在扩容同步后仍保留。
- [x] 详细证据写入 `docs/reports/2026-08-02-large-zotero-vault-acceptance.md`。
