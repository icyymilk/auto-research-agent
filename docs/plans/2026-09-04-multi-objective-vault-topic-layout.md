# Multi-Objective Vault Topic Layout Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将多目标优化的综述、论文精读、Idea 与实验入口集中到一个可直接浏览的 Obsidian 专题目录，并保证后续同步不会在旧位置重新生成综述。

**Architecture:** 新增 `10_专题/多目标优化/`作为人的日常阅读层，内部按综述、论文精读、研究想法和实验设计分区。`40 知识图谱`继续作为机器关系层；图谱 document 支持可选 `vault_path`，让用户要读的综述直接落在专题目录。迁移依靠 frontmatter `episode_id` 识别同一受管文档，保留 human 区并更新 manifest。

**Tech Stack:** Python 3.11、PyYAML、pytest、PaperClean Obsidian manifest/sync、Markdown/Wikilink。

---

### Task 1: 为图谱源文档增加安全的自定义 Vault 路径

**Files:**
- Modify: `src/zotero_lit/obsidian/knowledge_graph.py`
- Modify: `src/zotero_lit/obsidian/exporter.py`
- Test: `tests/test_obsidian_knowledge_graph.py`

1. 先增加失败测试：合法 `vault_path` 落到 `10_专题/...`，绝对路径、`..`、非 Markdown 路径被拒绝。
2. 运行 `conda run -n zotero-lit pytest tests/test_obsidian_knowledge_graph.py -q`，确认新测试先失败。
3. 在 `KnowledgeDocument` 增加可选 `vault_path`，loader 执行相对 POSIX Markdown 路径校验，exporter 优先使用该路径。
4. 重跑定向测试确认通过。

### Task 2: 支持受管图谱源文档安全移动

**Files:**
- Modify: `src/zotero_lit/obsidian/sync.py`
- Test: `tests/test_obsidian_knowledge_graph.py`

1. 新增失败测试：已在 `40 知识图谱/00 来源` 的 episode 改为专题路径后，preview 必须是 `move 1`，不能是 `add + stale`；apply 后旧路径消失、human 区保留、再次 preview 全 skip。
2. 让 `_frontmatter_identity` 识别 `episode_id`，并让 move-source 检索覆盖所有带稳定身份的 manifest 文件。
3. 保留现有管理哈希、symlink、目标冲突和 human 区门禁。
4. 运行定向测试。

### Task 3: 定义专题目录和导航文档

**Files:**
- Create: `docs/vault-topics/multi-objective/00-topic-home.md`
- Create: `docs/vault-topics/multi-objective/30-ideas-index.md`
- Create: `docs/vault-topics/multi-objective/40-experiments-index.md`
- Modify: `config/knowledge_graphs/agent_credit_assignment.yaml`
- Modify: `plugins/paperclean-research-workbench/skills/research-workbench/SKILL.md`

1. 专题首页只保留最常用入口和推荐阅读顺序，不复制图谱全部节点。
2. 将 `raco-review` 与 `moo-deep-reading` 的 `vault_path` 设为专题综述目录。
3. 在 Workbench Skill 中固化“专题优先、图谱为机器层”的目录路由，防止未来再散落。

### Task 4: 预演并迁移真实 Vault

**Files:**
- Move: `20_Research/Papers/多目标优化问题/*.md` → `10_专题/多目标优化/20 论文精读/`
- Add: `10_专题/多目标优化/00 专题首页.md`
- Add: `10_专题/多目标优化/30 研究想法/00 研究想法索引.md`
- Add: `10_专题/多目标优化/40 实验设计/00 实验设计索引.md`

1. 记录迁移前路径、SHA-256 和反向操作。
2. 对图谱同步执行 dry-run，要求 2 个综述为 move、无 conflict。
3. apply 图谱 move，再搬移 6 篇非 manifest 管理的精读笔记，写入三个版本化导航文档。
4. 扫描断链、重名、旧路径残留和图片 embed；再次 graph-only dry-run 必须全 skip。

### Task 5: 回归、验收与项目记忆

**Files:**
- Modify: `spec.md`
- Modify: `docs/decisions.jsonl`
- Modify: `HANDOFF.md`
- Modify: `memory.md`
- Modify: `docs/INDEX.md`
- Modify: `CHANGELOG.md`
- Create: `docs/reports/2026-09-04-multi-objective-vault-topic-layout-acceptance.md`

1. 运行定向测试与全量 `pytest -q`。
2. 验收报告分开记录自动测试、真实 Vault 迁移和未处理的旧嵌套目录。
3. 检查 Git Diff 不包含真实 Vault、PDF、未脱敏私人笔记或密钥。
4. 将本阶段作为单一提交留档。
