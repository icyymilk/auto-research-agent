# RACO 双重分类、PDF 附件与版本管理计划

日期：2026-09-01

## 已批准范围

- Zotero 新建顶层集合“多目标优化问题”。
- 20 篇 RACO 相关工作与 RACO 锚点共 21 篇同时保留在“强化学习”和“多目标优化问题”，不复制条目。
- RACO 复用已有 PDF；其余 20 篇下载 arXiv PDF，并作为 Zotero 管理附件关联到原条目。
- 图谱只使用综述中已审查的方法谱系与因果/对照关系，不新增纯关键词相似边。

## 执行步骤

- [x] 只读确认目标集合、21 个条目键和现有 PDF 状态。
- [x] 获得用户对精确 Diff 的写入确认。
- [x] 固定 20 篇论文的 arXiv 具体版本，下载后校验 PDF 文件头、大小和 SHA-256。
- [x] 新建“多目标优化问题”，为 21 个现有条目追加集合键。
- [x] 将 20 份 PDF 复制为 Zotero Desktop 本机管理附件，绑定父条目；云端文件同步受 300 MB 配额阻塞。
- [x] 输出版本 manifest 与 PromotionBundleReceipt，然后重读 Zotero 验证集合、附件和校验值。
- [x] 对 Obsidian 图谱执行 dry-run；45 个节点全部幂等 skip，无新 Diff，因此不重复 apply。
- [x] 运行回归并回写 INDEX/HANDOFF/memory/decisions/CHANGELOG；全量 310 passed。
- [x] 提交可审查版本。

## 幂等与失败边界

- 集合幂等键：顶层集合名称“多目标优化问题”；存在则复用。
- 分类幂等键：`item_key + collection_key`；只追加，不删除旧集合。
- PDF 幂等键：`parent_item_key + arxiv_id + arxiv_version + sha256`；已有同版本不重复上传。
- 下载结果必须是非空 `%PDF-` 文件；失败论文不创建空附件。
- 上传结果不明时先 verify，不盲目重试；允许 receipt 记录 `partially_applied`。
- 本地 PDF、API 密钥和真实 Zotero 数据不进入 Git；Git 只保存无密的 manifest、schema、代码、测试和验收摘要。

## 版本边界

- Git 分支：`codex/raco-dual-classification-pdf-v1`。
- 写入授权契约：`paperclean.write-authorization.v1`。
- 联合回执契约：`paperclean.promotion-bundle-receipt.v1`。
- 论文版本：保存 arXiv 基础 ID、具体 `vN`、resolved URL、下载时间、字节数和 SHA-256。
