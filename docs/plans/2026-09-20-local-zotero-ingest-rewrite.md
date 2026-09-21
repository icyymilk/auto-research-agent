# Zotero 本地导入重写计划

日期：2026-09-20

## 目标

用一条可验证的本地链路替代旧 Zotero Web API 写入和未实现的 Zotero 10 Local API 假设：

1. 从 Zotero Desktop Local API 读取用户库并按 DOI → arXiv ID → 去前缀标题+首作者去重。
2. 生成带 `artifact_hash` 的精确 preview，明示 create/reuse、集合、标题和 PDF 动作。
3. 通过 Zotero 内运行的窄权限 PaperClean Bridge 写本地数据库，不调用 `api.zotero.org`，不需 API key，不直接写 SQLite。
4. PDF 只用 `Zotero.Attachments.linkFromFile`，文件位于受控本地目录，不复制到 Zotero Storage。
5. 用 apply 返回的 parent/attachment keys 定向回读，核对标题、集合和 `linked_file` 路径。

## 非目标

- 不自动下载绕过访问控制的 PDF。
- 不支持远程 group library 写入。
- 不保证 Zotero Desktop 自身的 metadata sync 处于关闭状态；本工具只保证不调用远程 API，且 PDF 是 linked file。
- 不在本次重写中重构 Obsidian 同步和论文分析。

## 实现切片

1. 先为标题格式、PDF 门禁、本地 HTTP 传输、preview hash、应用和定向核验写测试。
2. 新增 `zotero_lit.local_ingest` 单一 CLI，只保留 `preview / apply / verify / status`。
3. 新增可审计、可打包、无通用 JS eval 的 PaperClean Zotero Bridge。
4. 把 `research-workbench` skill 改为该单一入口，删除对 Zotero 10 key 和旧 Web apply 的依赖。
5. 新路径测试和本机冒烟通过后，删除旧 Web writer、promotion write/finalize 以及专属测试；历史计划/报告保留为证据。

## 验收标准

- 新入口不读取 `ZOTERO_API_KEY` 或 `ZOTERO_LOCAL_API_KEY`，环境代理不能拦截 loopback 请求。
- 无 bridge、集合不唯一、重复项歧义、PDF 越界/非 PDF、hash 过期时均零写入。
- 新建和复用条目都能归入精确集合，标题为 `【YEAR VENUE】Original Title`。
- 带 PDF 的条目回读为 `linked_file`，路径与预期绝对路径一致。
- 定向测试、全量测试、plugin 打包检查和本机 Zotero 冒烟检查通过。
- Git 提交只包含本次重写，不纳入工作树中用户已有的无关删除。
