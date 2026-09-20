# Fast Literature Ingest Skill v0.3.0 实施计划

**Goal:** 将批量论文收录收敛为一次 preview、一次 apply、一次定向 verify，并默认获取和关联可验证的开放 PDF。

**Architecture:** 保留 PaperClean 的 preview → policy → apply → verify 安全边界，但把“收录论文”定义为 Research Workbench 的 fast path。完整 JSON 落盘供审计，对话只读取固定计数摘要；PDF 采用现有附件能力做 best-effort 开放获取，失败按条目报告且不回滚已验证的元数据。

**Tech Stack:** Markdown Skill、JSON 工作流契约、pytest、Codex skill validator。

---

### Task 1: 固化可测工作流约束

**Files:**
- Modify: `tests/test_research_workbench_plugin.py`
- Modify: `plugins/paperclean-research-workbench/skills/research-workbench/references/workflow-contract.json`

1. 增加 fast path、单次 preview、定向 verify、默认开放 PDF 和 compact output 的断言。
2. 运行定向测试，确认旧契约不满足新断言。
3. 更新 JSON 契约并重跑测试。

### Task 2: 精简 Skill 并增加按需参考

**Files:**
- Modify: `plugins/paperclean-research-workbench/skills/research-workbench/SKILL.md`
- Create: `plugins/paperclean-research-workbench/skills/research-workbench/references/fast-ingest.md`
- Modify: `.claude/skills/zotero-ops/SKILL.md`

1. 在主 Skill 中增加批量收录路由，避免普通任务加载无关说明。
2. 在 fast-ingest 参考中规定 PDF 解析、下载、校验、关联、精确范围同步和定向核验。
3. 规定机器输出完整落盘、对话仅显示摘要；禁止用第二次完整 dry-run 充当验证。

### Task 3: 对齐项目规约与用户文档

**Files:**
- Modify: `README.md`
- Modify: `HANDOFF.md`
- Modify: `CHANGELOG.md`
- Modify: `docs/INDEX.md`
- Modify: `plugins/paperclean-research-workbench/.codex-plugin/plugin.json`
- Modify: `/Users/cyx/Downloads/GIT仓库/ResearchTopics/AGENTS.md`

1. 将插件版本升为 0.2.0，并说明 PDF 默认 best-effort、一次预览和定向核验。
2. 把跨仓完成定义从“二次完整 dry-run”改为“定向 post-apply verify”；幂等性测试场景才允许第二次 dry-run。
3. 更新交接、索引和变更记录。

### Task 4: 验证

1. 运行 `tests/test_research_workbench_plugin.py`。
2. 用 `quick_validate.py` 校验 Skill。
3. 运行 `git diff --check` 并检查工作区不含真实文献、PDF、密钥或 Vault 数据。

### Task 5: 独立对抗审计与最小化整改

1. 由一个独立子 agent 只读审计主 Skill、fast-ingest、旧 zotero-ops、workflow contract 和执行脚本，优先寻找数据损坏、隐性重试与 token 浪费路径。
2. 仅保留七条不可删除的安全规则；其余说明改为路由或按需参考，不重复表达。
3. 修复三项高影响执行语义：逐项 checkpoint/继续、exact-key 仅同步目标卡片、storage quota 首次失败后自动转持久 linked attachment。
4. 只运行受影响测试、Skill validator 和 `git diff --check`；不重复真实 dry-run，不触碰 Zotero/Vault。
