# Zotero Literature System Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

## Plan Status

**Status:** `superseded-history`

**Current role:** This is the original MVP implementation plan. It is retained as historical planning context, not as the active execution plan.

**Why superseded:** The project has moved beyond YAML MVP into real Zotero CSV baseline ingestion, deterministic field enhancement, and local LLM advisor stub. Current execution state is tracked in [../../HANDOFF.md](../../HANDOFF.md), while decision history is tracked in [../decisions.jsonl](../decisions.jsonl).

**Related decision ids:** `D001`, `D003`, `D007`, `D008`, `D010`

| Phase | Status | Notes |
|---|---|---|
| Phase 0: Project Skeleton | completed | Package, examples, and tests exist |
| Phase 1: Input Model and Validation | completed-active | YAML and CSV loader now exist |
| Phase 2: Normalization | completed-active | DOI/author/Zotero field normalization exists |
| Phase 3: Classification | completed-active | Rule classifier exists |
| Phase 4: Zotero Export | partially completed | CSL JSON exists; real Zotero API adapter is intentionally deferred |
| Phase 5: HTML Renderer | completed-basic | Basic dashboard exists; advanced filter views are deferred |
| Phase 6: CLI and Integration | completed-active | Build command generates five artifacts |
| Phase 7: CI and Lecture Artifacts | partially completed | `scripts/verify.sh` and bad-diff exercise exist; GitHub Actions not added |

**Active next planning direction:** creator column mapping, CSV perturbation bad cases, and later HTML dashboard filtering. Do not treat the task list below as current work without checking `HANDOFF.md` first.

**Goal:** Build a local-first Zotero literature organization system that turns paper metadata and PDFs into Zotero-ready exports, an HTML review page, and teaching evidence for Debug/Test/Diff.

**Architecture:** Use a small Python pipeline with explicit stages: load input, validate, normalize, classify, export, render HTML, and record evidence. External services such as Zotero Web API and DOI lookup are isolated behind adapters so tests can run without network access.

**Tech Stack:** Python, pytest, dataclasses or pydantic, PyYAML, Jinja2, optional Zotero Web API adapter, static HTML output.

---

## Phase 0: Project Skeleton

### Task 0.1: Create package and examples

**Files:**
- Create: `src/zotero_lit/__init__.py`
- Create: `examples/good/minimal.yaml`
- Create: `examples/bad/invalid-doi.yaml`
- Create: `tests/test_validator.py`

**Steps:**

1. Create the package directory.
2. Add one good input and one bad input.
3. Add a placeholder failing test for DOI validation.
4. Run `pytest` and confirm the missing implementation failure.

**Teaching evidence:** This is the first red test.

## Phase 1: Input Model and Validation

### Task 1.1: Implement metadata model

**Files:**
- Create: `src/zotero_lit/model.py`
- Create: `src/zotero_lit/validator.py`
- Modify: `tests/test_validator.py`

**Steps:**

1. Write tests for required title, DOI format, authors list, and PDF path warning.
2. Implement the minimal model.
3. Implement validator with structured warnings.
4. Run validator tests.

**Teaching evidence:** Bad inputs become stable, reproducible errors.

### Task 1.2: Add loader

**Files:**
- Create: `src/zotero_lit/loader.py`
- Create: `tests/test_loader.py`

**Steps:**

1. Test loading YAML into raw records.
2. Test missing file error.
3. Implement loader.
4. Run loader tests.

## Phase 2: Normalization

### Task 2.1: Normalize DOI and authors

**Files:**
- Create: `src/zotero_lit/normalizer.py`
- Create: `tests/test_normalizer.py`

**Steps:**

1. Write failing test for case-insensitive DOI duplicate normalization.
2. Write tests for simple author splitting.
3. Implement DOI normalization and conservative author parsing.
4. Run tests.

**Teaching evidence:** Use DOI duplicate bug as red-green regression demo.

## Phase 3: Classification

### Task 3.1: Map topics to collections

**Files:**
- Create: `src/zotero_lit/classifier.py`
- Create: `config/topic_map.yaml`
- Create: `tests/test_classifier.py`

**Steps:**

1. Write tests for known topic mapping.
2. Write negative test for unknown topic producing warning.
3. Implement rule-based classifier.
4. Run tests.

**Teaching evidence:** Classification rules become executable specs instead of AI vibes.

## Phase 4: Zotero Export

### Task 4.1: Generate importable export

**Files:**
- Create: `src/zotero_lit/exporters/csl_json.py`
- Create: `tests/test_csl_exporter.py`

**Steps:**

1. Test one normalized record exports required fields.
2. Test missing DOI remains missing rather than invented.
3. Implement exporter.
4. Run tests.

**Teaching evidence:** Missing facts stay visible.

### Task 4.2: Stub Zotero API adapter

**Files:**
- Create: `src/zotero_lit/zotero_api.py`
- Create: `tests/test_zotero_api.py`

**Steps:**

1. Define adapter interface.
2. Write tests using fake client.
3. Require explicit `confirm_write=True` for real writes.
4. Run tests.

**Teaching evidence:** High-risk side effects need guardrails.

## Phase 5: HTML Renderer

### Task 5.1: Render review page

**Files:**
- Create: `src/zotero_lit/render_html.py`
- Create: `templates/index.html.j2`
- Create: `tests/test_render_html.py`

**Steps:**

1. Test rendered HTML contains title, DOI, warning count, and topic.
2. Implement renderer.
3. Run tests.

**Teaching evidence:** HTML is an evidence dashboard, not just a pretty page.

## Phase 6: CLI and Integration

### Task 6.1: Build CLI

**Files:**
- Create: `src/zotero_lit/build.py`
- Create: `tests/test_build_pipeline.py`

**Steps:**

1. Write integration test using `examples/good`.
2. Implement `python -m zotero_lit.build examples/good --out dist`.
3. Assert normalized data, export, and HTML are created.
4. Run full tests.

**Teaching evidence:** One command produces all verifiable artifacts.

## Phase 7: CI and Lecture Artifacts

### Task 7.1: Add CI workflow or local verify script

**Files:**
- Create: `.github/workflows/verify.yml`
- Or create: `scripts/verify.sh`

**Steps:**

1. Add install, lint, tests, build.
2. Run equivalent local command.
3. Document expected outputs.

**Teaching evidence:** CI becomes the automatic merge gate.

### Task 7.2: Create intentional bad Diff exercise

**Files:**
- Create: `exercises/bad-diff/README.md`
- Create: `exercises/bad-diff/patch.diff`

**Steps:**

1. Create a patch that hardcodes a DOI.
2. Create a patch that swallows validation errors.
3. Create a patch that weakens a test.
4. Write answer key separately.

**Teaching evidence:** Students practice finding AI-style fake fixes.

## Final Verification

Run:

```bash
pytest
python -m zotero_lit.build examples/good --out dist
```

Expected:

- All tests pass.
- `dist/index.html` exists.
- Export file exists.
- Warnings are visible and not silently removed.
