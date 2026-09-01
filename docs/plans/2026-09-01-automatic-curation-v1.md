# Automatic Curation v1 Implementation Plan

状态：Implemented（AI 决策消歧 + 版本归档 + fill-only 更新；真实自动 apply 后续接入）

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build AI-decision-assisted duplicate resolution and immutable curation-version archives while enforcing fill-only Zotero updates and protected Obsidian human content.

**Architecture:** ResearchOrchestrator/Codex supplies structured decisions only for ambiguous identity cases. PaperClean deterministically validates those decisions, resolves the PromotionPlan, recalculates its artifact hash, and atomically archives each curation version with a pointer to the previous version. Existing promotion and Obsidian safety layers remain the only write executors.

**Tech Stack:** Python 3.12, Pydantic v2, argparse CLI, pytest, JSON files with atomic replace.

---

### Task 1: Enforce fill-only metadata updates

**Files:**
- Modify: `src/zotero_lit/agent_api/promotion.py`
- Test: `tests/test_promotion.py`

1. Add failing tests proving a non-empty DOI or venue is never overwritten and an empty field may be filled.
2. Run the focused tests and confirm failure.
3. Change preview delta and apply payload construction to include only blank existing fields.
4. Run focused tests and confirm pass.

### Task 2: Add AI duplicate-decision contracts and resolver

**Files:**
- Create: `src/zotero_lit/agent_api/curation.py`
- Modify: `src/zotero_lit/agent_api/contracts.py`
- Test: `tests/test_curation.py`

1. Add failing tests for complete decisions, missing/extra decisions, invalid reuse key and deterministic plan hash.
2. Add `AIDuplicateDecision`, `CurationPolicy` and `CurationVersion` Pydantic contracts.
3. Implement conflict-only `resolve_promotion_plan`; allow only `reuse_existing` or `create_new`.
4. Recalculate stats/hash and preserve AI rationale/evidence in the resolved plan.

### Task 3: Add immutable curation archive

**Files:**
- Modify: `src/zotero_lit/agent_api/curation.py`
- Test: `tests/test_curation.py`

1. Add failing tests for v1/v2 linkage, latest loading and refusal to overwrite an existing immutable version.
2. Implement atomic `versions/vNNNN.json` writes plus `latest.json` pointer.
3. Preserve previous version as explicit context for later AI adjustment.

### Task 4: Expose the workflow through the CLI

**Files:**
- Modify: `src/zotero_lit/agent_api/cli.py`
- Modify: `src/zotero_lit/agent_api/capabilities.py`
- Test: `tests/test_curation.py`

1. Add `curation resolve --plan --decisions --archive [--out]` tests.
2. Return a normal `OperationEnvelope` with resolved plan, version path and summary.
3. Expose operation/schema through capabilities and schema export.

### Task 5: Document and verify

**Files:**
- Modify: `spec.md`, `HANDOFF.md`, `memory.md`, `CHANGELOG.md`, `docs/INDEX.md`, `docs/decisions.jsonl`
- Create: `docs/reports/2026-09-01-automatic-curation-v1-acceptance.md`

1. Record the reduced user flow and the no-overwrite/no-delete boundary.
2. Run focused tests, full pytest, compileall, JSONL validation, privacy scan and Diff review.
3. Commit a single auditable feature slice; do not touch the real Zotero library or Vault during automated acceptance.
