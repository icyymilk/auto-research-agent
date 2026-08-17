# Research Cockpit MVP Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use executing-plans to implement this plan task-by-task.

**Goal:** Build a local, restart-resumable LangGraph research workflow with human approvals and a polished Research Cockpit frontend that demonstrates the Candidate Pool → screening → PaperClean preview path without writing real Zotero/Vault data.

**Architecture:** A new `zotero_lit.research` package owns Pydantic contracts, deterministic demo adapters, SQLite-backed LangGraph checkpoints, and a thin Flask API. The existing Flask process serves a separate cockpit page; the graph never writes real research assets in this MVP and all approval decisions bind to an artifact hash.

**Tech Stack:** Python 3.12, Pydantic v2, LangGraph 1.2, `langgraph-checkpoint-sqlite` 3.1, Flask 3, SQLite, vanilla HTML/CSS/JavaScript, pytest.

---

### Task 1: Add research workflow contracts

**Files:**
- Create: `src/zotero_lit/research/__init__.py`
- Create: `src/zotero_lit/research/contracts.py`
- Test: `tests/test_research_contracts.py`

**Steps:**

1. Write failing tests for `ResearchRequest`, `CanonicalPaper`, `CandidateSet`, `ApprovalRequest`, `ApprovalDecision`, `ResearchArtifact` and `ResearchRunView` validation.
2. Run `conda run -n zotero-lit python -m pytest tests/test_research_contracts.py -q`; expect import failure.
3. Implement strict Pydantic models with serializable enums, stable IDs, schema versions and artifact hashes.
4. Run the contract tests; expect pass.

### Task 2: Implement the LangGraph vertical slice

**Files:**
- Create: `src/zotero_lit/research/demo_adapters.py`
- Create: `src/zotero_lit/research/workflow.py`
- Test: `tests/test_research_workflow.py`
- Modify: `pyproject.toml`

**Steps:**

1. Add failing tests for start, query approval, deterministic discovery, screening approval, promotion preview, final approval, completion and rejection.
2. Add `langgraph>=1.2,<1.3` and `langgraph-checkpoint-sqlite>=3.1,<4` dependencies and install the editable project.
3. Implement deterministic demo candidates for an Agent Evaluation query; derive artifact hashes from canonical JSON.
4. Implement a `StateGraph` whose approval nodes use `interrupt()` and whose SQLite checkpointer persists by `thread_id`.
5. Ensure the final node only emits a simulated receipt; it must never call Zotero or Vault write APIs.
6. Run workflow tests; expect pass.

### Task 3: Add a thin application service and Flask API

**Files:**
- Create: `src/zotero_lit/research/service.py`
- Create: `src/zotero_lit/research/web.py`
- Test: `tests/test_research_web.py`

**Steps:**

1. Write failing API tests for creating a run, listing runs, reading a run, approving/rejecting an interrupt and detecting a stale artifact hash.
2. Implement `ResearchService` around the compiled graph and SQLite connection.
3. Implement JSON endpoints under `/api/research/runs` plus `/research` HTML route.
4. Normalize LangGraph snapshots into a stable `ResearchRunView`; do not leak internal checkpoint objects.
5. Run API tests; expect pass.

### Task 4: Build the Research Cockpit frontend

**Files:**
- Create: `src/zotero_lit/research/cockpit_html.py`
- Modify: `src/zotero_lit/research/web.py`
- Test: `tests/test_research_web.py`

**Steps:**

1. Add HTML smoke assertions for task composer, run rail, workflow timeline, Candidate Pool, artifact panel and approval controls.
2. Implement a warm editorial/industrial three-column interface with responsive layout, purposeful motion and accessible controls.
3. Implement frontend actions for create run, poll/list, select run and approve/edit/reject.
4. Render candidates and preview Diff from real API state rather than hard-coded DOM data.
5. Run web tests; expect pass.

### Task 5: Wire a runnable entry point and document it

**Files:**
- Modify: `pyproject.toml`
- Create: `src/zotero_lit/research_app.py`
- Modify: `README.md`
- Modify: `HANDOFF.md`
- Modify: `docs/INDEX.md`
- Modify: `memory.md`
- Modify: `docs/decisions.jsonl`
- Modify: `CHANGELOG.md`

**Steps:**

1. Add `zotero-lit-research` console script with configurable host, port and state directory.
2. Add startup instructions and explicitly label all adapters/write receipts as MVP simulation.
3. Record implementation evidence and remaining Agent Chat UI/real SLR-Engine/ASReview work.
4. Run focused and full tests.

### Task 6: Visual and restart verification

**Files:**
- Create: `docs/reports/2026-08-15-research-cockpit-mvp-acceptance.md`

**Steps:**

1. Start the local service and complete the workflow through all three approval points.
2. Stop the service at an interrupt, restart it with the same state directory and resume the same thread.
3. Capture and visually inspect the frontend at desktop width; fix overflow, contrast or interaction defects before delivery.
4. Record actual commands, test counts, screenshot path and explicit unverified items.
5. Run `git diff --check`, inspect `git status`, and confirm no real Zotero/Vault data or secrets were added.
