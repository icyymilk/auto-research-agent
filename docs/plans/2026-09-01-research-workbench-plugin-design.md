# PaperClean Research Workbench Plugin 设计

状态：Accepted
日期：2026-09-01

## 目标

将个人科研工作流从独立 `ResearchOrchestrator` 运行时迁移为日常 Codex 对话中的 Plugin + Skill。Codex 负责理解意图、选择科研 Skill、判断疑似重复和组织步骤；PaperClean 继续作为 Zotero/Obsidian 的确定性执行层和版本档案。

## 方案比较

### A. 只保留用户级 Skill

实现最少，但 Skill 与 PaperClean 版本难以一起审查、测试和分发，也无法稳定声明未来 MCP 接口。

### B. Plugin + 工作流 Skill + PaperClean CLI（采用）

Plugin 提供自动发现的工作流 Skill，Skill 调用现有 `paperclean` JSON CLI。科研方法由对话中的 Codex 决策，身份、写入边界和版本归档由 PaperClean 校验。第一阶段没有常驻服务、独立状态库或额外 UI。

### C. Plugin + MCP + LangGraph 服务

工具发现更结构化，但当前 CLI 已能覆盖 capabilities、health、identity、promotion 和 curation。立即增加 MCP 与持久化编排会重复旧系统，暂不采用。

## 架构

```text
用户日常对话
    ↓
Codex（理解、规划、证据判断、调用合适 Skill）
    ↓
paperclean-research-workbench Plugin
    ├── research-workbench Skill：科研整理方法与安全边界
    └── paperclean CLI：结构化 JSON 接口
            ↓
       Zotero + Obsidian + CurationVersion
```

ResearchOrchestrator 冻结为历史原型，不再是生产依赖。其已验证的检索 adapter、Candidate 数据契约等只有在出现真实复用需求时，才以薄 adapter 迁移；LangGraph checkpoint、独立聊天 UI 和审批状态机不迁移。

## 对话数据流

1. Codex 从用户自然语言判断是发现、整理、综述、图谱、Idea 还是实验任务，并调用已有专门 Skill。
2. 涉及文献库时先读取 PaperClean capabilities/health，再取得当前 Zotero/Obsidian 状态和上一版 `CurationVersion`。
3. DOI、arXiv ID、Zotero key 等确定性命中直接复用；只有 ambiguous 项由 Codex 根据标题、作者、版本、摘要和来源证据作结构化决定。
4. PaperClean 校验决定、生成无冲突计划，并在任何安全整理后保存不可变版本。下一轮以最新版本为参考，只描述增量调整。
5. 日常不逐项询问用户。允许自动创建、复用、加集合/PDF、填空字段和更新 generated 区；禁止覆盖非空事实、覆盖 human 区、永久删除或在身份无法安全判断时强行合并。

## 失败与恢复

- 工具不可用、输入不完整或身份冲突无法安全判断时保持原状，并在摘要中列出未处理项。
- 写入结果不明确时先 verify，不盲目重试。
- 整理版本是跨对话记忆；聊天记录和插件内部不另建事实数据库。
- 回退只恢复 PaperClean 管理的 generated 内容和组织关系，不以永久删除实现。

## 第一阶段验收

- 仓库内存在可验证的 `paperclean-research-workbench` Plugin 和自动发现 Skill。
- Skill 明确 Codex、科研专门 Skill、PaperClean、Zotero/Obsidian 的职责，且不依赖 ResearchOrchestrator。
- Skill 给出结构化 CLI 使用方式、AI 疑似重复判断规范、低打扰和安全边界。
- Plugin 校验、Skill 校验、仓库测试和文档一致性检查通过。
- 不触碰真实 Zotero、真实 Vault，不建立个人 marketplace 条目；安装作为独立后续步骤。
