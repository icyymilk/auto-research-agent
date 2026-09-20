# Research Workbench fast ingest v0.3.0 验收

日期：2026-09-08

## 结果

Research Workbench 的批量文献收录流程已收敛为：一次 preview、一个逻辑 apply 阶段、一次按受影响 Zotero keys 和 Obsidian paths 的定向 verify。第二次完整 dry-run 不再是例行完成条件，只在计划变化、冲突修复、写结果不明确或专门幂等性测试时使用。

“收录论文”现在默认包含开放获取 PDF：先复用已有附件，再按 arXiv、用户提供链接和 DOI 对应的出版社/Crossref/OpenAlex/Semantic Scholar 开放来源解析；文件必须通过 PDF magic bytes、大小、最终 URL 和 SHA-256 校验后才能关联 canonical 父条目。不得绕过付费墙，下载或关联失败必须按条目报告。

## 效率约束

- 健康检查、身份解析、下载和核验优先批处理或并行，不逐篇调用。
- full plan、逐条 API 响应和 stale 清单落盘；正常对话只读取目标、动作计数、PDF 状态、冲突与失败。
- Obsidian 使用本批精确 key 范围，不再用 collection `--limit` 推测最新条目。
- 最终汇报强制区分 PDF 已存在、已下载并关联、仅下载未关联、不可获取，且说明本机可用与 Zotero 云同步的差别。

## 对抗审计与整改

独立子 agent 找到四个高风险路径：单项异常令整批无回执中止、过滤后的记录可能重写全库聚合页、旧 Skill 与新 fast path 的授权规则冲突、已有 PDF 文件名不同会误判整批失败。另发现 quota fallback 仍需人工切模式、exact-key 逐条读取和 stdout 过大等效率问题。

整改后只保留七条安全内核：稳定身份、事实只补空、human 区不覆盖、禁止永久删除、PDF 可追溯、模糊写入先精确重读、一次 preview/一个逻辑 apply/一次定向 verify。执行器现在逐项写 checkpoint 并继续安全条目；exact-key 只同步 reading cards；任意现有 PDF 均可复用；`auto` 模式首次 quota 错误后自动切换到持久 linked 目录；默认 stdout 只输出摘要。

## 验证证据

- 受影响测试集：`39 passed, 5 warnings`；覆盖批次失败继续、checkpoint、quota 自动切换、持久 linked 路径、任意现有 PDF 复用、exact-key 批量读取、exact-card 不改聚合页以及 stdout 紧凑回执。
- Codex `quick_validate.py` 对仓库 Skill 与全局安装链接均返回 `Skill is valid!`。
- workflow contract、plugin manifest 和 `docs/decisions.jsonl` 均通过 JSON/JSONL 解析；`git diff --check` 通过。
- 全局发现入口：`~/.codex/skills/research-workbench`，符号链接指向仓库内版本化 Skill，避免双份内容漂移。

## 真实批次验收

- 首批 10 篇多目标优化综述/教程只运行一次 promotion preview；10/10 复用 canonical 父条目，集合为 `BGF4D8T9`。
- 8/10 获得开放 PDF 并通过 magic bytes、大小和 SHA-256 校验；HDSR 与 Elsevier 各 1 篇因 403/406 保留为 `pdf_unavailable`。
- Zotero Storage 在首份上传时返回 413（`301.1 > 300 MB`）。停止云上传后，8 份 PDF 均以 `linked_file` 挂到准确父条目；附件元数据可同步，文件本体只保证当前 Mac 可用。
- Obsidian 仅刷新目标 reading cards：`update 8 / skip 2 / conflict 0`。身份、集合、附件父子关系、本地 PDF 有效性和 frontmatter 定向核验全部通过。
- 完整回执：`dist_moo_survey_import_20260908/targeted-verify-receipt.json`（运行证据，gitignored）。

## 未覆盖边界

`linked_file` 不解决跨设备文件同步；配额释放、升级 Zotero Storage 或配置 WebDAV 后，仍需另行迁移为 stored attachment。开放 PDF 成功率仍取决于来源可访问性，不得绕过访问控制。先前真实批次的 8 个链接仍指向当时的 `dist_moo_survey_import_20260908/pdfs`；本轮只改 Skill/执行器，没有在未授权情况下迁移真实附件。
