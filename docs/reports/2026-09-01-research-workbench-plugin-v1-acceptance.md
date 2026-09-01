# Research Workbench Plugin v1 验收

日期：2026-09-01
级别：仓库内 Plugin/Skill contract
真实 Zotero/Vault 写入：0
个人 marketplace 修改：0

## 已完成

- 新增 `paperclean-research-workbench` Plugin v0.1.0，并暴露自动发现的 `research-workbench` Skill。
- Skill 将当前 Codex 对话定义为高层 supervisor，将 PaperClean CLI 定义为唯一 Zotero/Obsidian 执行器。
- 工作流会读取上一版 CurationVersion，自主判断 ambiguous 文献，并以结构化证据保存 reuse/create 决定。
- `workflow-contract.json` 明确 8 类安全自动动作、5 类保护动作，以及 preview → policy_validate → apply → verify → archive_version 顺序。
- v1 刻意不声明 MCP/app，不运行后台服务，不新增科研状态数据库；ResearchOrchestrator 只保留为历史原型。

## 自动化证据

- 官方 Plugin validator：通过。
- 官方 Skill quick validator：通过。
- 插件契约测试：`3 passed`。
- 全量测试：`334 passed, 5 warnings`；warning 均为既有 SWIG DeprecationWarning。
- `compileall`：通过。
- `docs/decisions.jsonl` 逐行 JSON 解析：通过。
- 新增 Plugin、计划和验收文档的密钥/私密内容扫描：无命中。

## 尚未覆盖

- Plugin 尚未写入个人 marketplace，也未在新 Codex 任务中做真实自动触发验收。
- `paperclean` 的真实安全 auto-apply 尚未完成；Skill 明确继续使用现有 authorization 参数，不绕过底层门禁。
- v1 复用 CLI；只有出现 CLI 无法满足的稳定工具调用需求时，才增加薄 MCP adapter。
