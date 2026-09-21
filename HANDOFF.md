# PaperClean 交接

日期：2026-09-21

## 当前状态

- Zotero 唯一写入路径已改为 `paperclean-local-ingest` + `paperclean-bridge`。读取使用 Zotero Local API；写入仅使用 Zotero 扩展内部对象 API。
- 远程 Web API writer、promotion/authorization/curation 写入实现和对应测试已删除。`paperclean` 只保留 capabilities/health/schema/library/identity 诊断入口。
- 新导入器实现 DOI → arXiv → 去前缀标题+首作者去重，标题格式为 `【YEAR VENUE】Title`，默认集合为 `多目标优化问题`。
- PDF 只允许位于 `/Users/cyx/Documents/ZoteroLinkedPapers` 的绝对路径，校验 `%PDF-`、大小和 SHA-256，在 Zotero 中以 `linked_file` 关联，不调用文件上传端点。
- Zotero 流程无 API key，也不读取环境变量。`ZOTERO_API_KEY` 与 `ZOTERO_LOCAL_API_KEY` 都是被忽略的历史变量；`.env` 只保留可选 DeepSeek 设置。
- Research Workbench Plugin/Skill 已升级为 v0.5.2；日常入口是一条 `paperclean-local-ingest ingest --input <batch.json>`，内部仍执行 plan → policy → 写前重读 → apply → exact-key verify。
- PaperClean Local Bridge 1.0.1 已安装在 Zotero 10.0.3，manifest 支持 Zotero 7–10；必须在 Zotero 重启后再跑 status，不得只以热安装成功作为验收。

## 验证状态

- 全量测试、Python 编译、JavaScript 语法、Skill 校验和 diff 检查已通过；最近一次全量结果为 285 passed。
- 真实用户库已完成 MOA 写入验收：集合 `BGF4D8T9`，父条目 `NU3987TP`，linked attachment `TF6WQD54`，路径 `/Users/cyx/Documents/ZoteroLinkedPapers/paperclean-e2e-20260921/2512.09756v2.pdf`，SHA-256 `c5993d1b6ca828c08a0625d6bf4a8e828002b3300ccb2c30e50cedf461cf5a0a`。
- apply 回执为 reused=1 / failed=0，exact-key verify 为 1/1；Zotero 10.0.3 重启后 bridge status 仍为 ok，幂等 preview 返回 skip=1。
- 一键入口已覆盖自动证据目录、紧凑摘要和冲突非零退出；显式 preview/apply/verify 只保留为诊断与审计接口。
- 真实 MOA 一键 skip 批次内部耗时 8.569 秒，linked PDF=1，verify=1/1，无新建副作用。

## 接手步骤

1. 修改导入器后运行全量 pytest、`node --check`、`git diff --check` 和确定性 XPI 构建。
2. Zotero 大版本变更时，按官方规则更新 `strict_max_version` 并重做热安装、冷重启、status 和真实 linked-PDF 验收。
3. 只 stage 本次改造。不得加入用户先前的删除：`exercises/bad-diff/*`、`memory.md`、`problem.md`、`spec.md`。

## 停止条件

- bridge 不可达、Zotero 版本不兼容、目标集合不唯一、plan hash 变化、身份冲突、PDF 不在持久根目录或非 PDF：零写入停止。
- 未经确认不安装 XPI；不改走 Web API、Connector import、SQLite 直写或 GUI 导入。
- 核验无法确认 linked path 时，不宣称 PDF 已正确关联。

完整旧交接可从 Git 提交 `ceaa9db` 查阅；当前流程以 [README.md](README.md)、[research-workbench Skill](plugins/paperclean-research-workbench/skills/research-workbench/SKILL.md) 和 [D060](docs/decisions.jsonl) 为准。
