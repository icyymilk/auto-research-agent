# Research Workbench Plugin v1 Implementation Plan

状态：Implemented

> **For Claude:** REQUIRED SUB-SKILL: Use executing-plans to implement this plan task-by-task.

**Goal:** Package PaperClean as a Codex-discoverable research-workbench plugin whose skill orchestrates the existing JSON CLI without a separate ResearchOrchestrator runtime.

**Architecture:** Codex remains the conversational supervisor. A repository-owned plugin skill describes routing, AI duplicate judgment, safe automatic curation and version reuse; PaperClean remains the only Zotero/Obsidian executor. Version 1 reuses the CLI and deliberately omits MCP, a background service and a new UI.

**Tech Stack:** Codex Plugin manifest, Markdown Skill, Python 3.12 CLI, pytest, plugin/skill validators.

---

### Task 1: Replace the orchestration decision

**Files:**
- Modify: `AGENTS.md`
- Modify: `spec.md`
- Modify: `docs/decisions.jsonl`
- Modify: `memory.md`

1. Record a new decision that supersedes D039 and D041 as the active production architecture.
2. Keep ResearchOrchestrator documentation as historical evidence rather than deleting it.
3. Define Codex + Plugin/Skill + PaperClean responsibilities and the no-new-state-store rule.
4. Check all current architecture statements with `rg` and remove active contradictions.

### Task 2: Scaffold the repository plugin

**Files:**
- Create: `plugins/paperclean-research-workbench/.codex-plugin/plugin.json`
- Create: `plugins/paperclean-research-workbench/skills/research-workbench/SKILL.md`

1. Scaffold a repo-owned plugin with the official plugin helper.
2. Write a minimal valid manifest that exposes only the skill directory.
3. Validate the plugin with `validate_plugin.py`.

### Task 3: Define the daily research workflow Skill

**Files:**
- Modify: `plugins/paperclean-research-workbench/skills/research-workbench/SKILL.md`
- Create: `plugins/paperclean-research-workbench/skills/research-workbench/references/paperclean-cli.md`
- Create: `plugins/paperclean-research-workbench/skills/research-workbench/agents/openai.yaml`

1. Define precise activation language for literature discovery, library organization, review/graph updates and Idea handoff.
2. Encode routing to specialized Skills while keeping PaperClean as the write executor.
3. Encode autonomous ambiguous-duplicate decisions, latest-version reuse, fill-only and human-content protection.
4. Document exact JSON CLI operations and stopping conditions in a conditional reference.
5. Validate the Skill with `quick_validate.py`.

### Task 4: Add repository contract tests

**Files:**
- Create: `tests/test_research_workbench_plugin.py`

1. Write a failing test that requires a valid manifest, existing skill path and no MCP declaration in v1.
2. Add assertions for the durable architectural invariants: CLI execution layer, latest curation context, no ResearchOrchestrator dependency, no overwrite/delete boundary.
3. Run the focused test and then the full test suite.

### Task 5: Synchronize handoff and acceptance evidence

**Files:**
- Modify: `HANDOFF.md`
- Modify: `README.md`
- Modify: `CHANGELOG.md`
- Modify: `docs/INDEX.md`
- Create: `docs/reports/2026-09-01-research-workbench-plugin-v1-acceptance.md`

1. Describe the new daily workflow and historical status of ResearchOrchestrator.
2. Record validator, focused test, full test, compile and privacy-scan evidence separately from real-data acceptance.
3. Review the Diff and Git status; confirm no real Zotero/Vault data or credentials were added.
4. Commit an auditable plugin-v1 slice.
