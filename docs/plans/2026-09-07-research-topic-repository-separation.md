# Research Topic Repository Separation Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将具体科研课题文档、图谱和实验从 PaperClean 迁移到可独立版本管理的相邻 `ResearchTopics` 仓库。

**Architecture:** PaperClean 保留 Zotero/Obsidian 通用基础设施与 Research Workbench Plugin；ResearchTopics 成为课题综述、Idea、推导、实验和图谱源文件的 Git 权威来源。两者只通过现有 CLI 和显式文件路径连接。

**Tech Stack:** Git, Markdown, YAML, Python 3.12, NumPy 2.3.5, PaperClean CLI.

**状态：** 已完成。迁移验收见 `docs/reports/2026-09-07-research-topic-repository-separation-acceptance.md`。

---

### Task 1: 创建可验证的 ResearchTopics 候选树

**Files:**
- Create: `/private/tmp/researchtopics-staging/ResearchTopics/**`
- Source: `docs/ideas/**`, `docs/derivations/**`, `experiments/**`
- Source: 相关 `docs/plans/**`, `docs/reports/**`, `docs/guides/**`
- Source: `config/knowledge_graphs/agent_credit_assignment.yaml`

**Steps:**

1. 创建临时目录和主题分层。
2. 复制受 Git 跟踪的课题文件，不复制 cache 或未跟踪产物。
3. 生成 README、AGENTS、HANDOFF、pyproject 和 `.gitignore`。
4. 重写图谱源路径。
5. 对迁移前后文件计算 SHA-256，除预期路径改写外必须一致。

### Task 2: 验收新研究仓库

**Files:**
- Test: `topics/multi-objective-alignment/experiments/**/verify.py`
- Test: `graphs/research_topics.yaml`

**Steps:**

1. 用固定 NumPy 版本运行已有 verifier。
2. 加载图谱 YAML，检查所有 source、entity 和 relation 端点。
3. 用 PaperClean `--knowledge-graph-only` 对真实 Vault 做 dry-run，期望 100 skip、0 conflict、0 stale。
4. 在 `/Users/cyx/Downloads/GIT仓库/ResearchTopics` 创建 Git 仓库并提交。

### Task 3: 从 PaperClean 移除课题资产

**Files:**
- Delete: `experiments/**`
- Delete: `docs/ideas/**`
- Delete: `docs/derivations/**`
- Delete: 已迁移的课题 plans/reports/guides/vault navigation
- Delete: `config/knowledge_graphs/agent_credit_assignment.yaml`

**Steps:**

1. 只删除已经在新仓库中通过哈希/语义验证的文件。
2. 扫描 PaperClean 代码、测试和 Plugin，确认没有断开 import 或固定路径。
3. 保留所有系统实现与系统验收证据。

### Task 4: 更新 PaperClean 权威文档

**Files:**
- Modify: `spec.md`
- Modify: `docs/decisions.jsonl`
- Modify: `docs/INDEX.md`
- Modify: `HANDOFF.md`
- Modify: `memory.md`
- Modify: `CHANGELOG.md`
- Modify: `README.md`

**Steps:**

1. 记录 D055：课题资产外置，PaperClean 仅作为安全执行层。
2. 从 INDEX/HANDOFF 的当前入口移除课题细节，改为新仓库单一链接。
3. 保留 Git 历史中的旧记录，不改写已发生的验收事实。

### Task 5: 回归、检查与双仓提交

**Files:**
- Test: `tests/**`
- Verify: PaperClean 与 ResearchTopics 全部变更

**Steps:**

1. 运行 PaperClean 全量 pytest。
2. 运行新仓库实验 verifier 与图谱 dry-run。
3. 检查两个仓库的 Git diff，确认无密钥、cache、Vault 副本或临时文件。
4. 先提交 ResearchTopics，再提交 PaperClean 边界收缩。
