# Obsidian Incremental Sync Phase 2 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add safe, incremental synchronization from normalized literature records into an existing Obsidian Vault without overwriting human-owned content.

**Architecture:** Split deterministic rendering from filesystem synchronization. A sync planner compares desired files, the current Vault, and `.zotero-lit/manifest.json`, then produces add/update/skip/conflict/stale actions; apply mode writes accepted changes atomically and updates the manifest, while dry-run performs no writes.

**Tech Stack:** Python 3.12 standard library, PyYAML, JSON Canvas, pytest.

---

### Task 1: Define sync actions and manifest contract

**Files:**
- Create: `tests/test_obsidian_sync.py`
- Create: `src/zotero_lit/obsidian/sync.py`
- Modify: `src/zotero_lit/obsidian/exporter.py`
- Modify: `src/zotero_lit/obsidian/__init__.py`

**Step 1: Write failing tests**

Test that a missing Vault produces `add` actions in dry-run without creating directories or files. Test that apply creates files and `.zotero-lit/manifest.json`.

**Step 2: Run focused tests**

```bash
conda run -n zotero-lit python -m pytest tests/test_obsidian_sync.py -v
```

Expected: FAIL because the sync API does not exist.

**Step 3: Implement pure rendering**

Refactor the exporter to expose:

```python
def render_obsidian_vault(
    records: list[NormalizedRecord],
) -> tuple[dict[Path, str], dict[str, int | str]]:
    ...
```

The function must not touch the filesystem.

**Step 4: Implement manifest and planning models**

Add `SyncAction` and `SyncPlan` dataclasses. Manifest version 1 stores one entry per managed relative path with a SHA-256 hash of program-owned content.

**Step 5: Run focused tests**

Expected: PASS for add/apply/manifest behavior.

### Task 2: Preserve human regions and detect conflicts

**Files:**
- Modify: `tests/test_obsidian_sync.py`
- Modify: `src/zotero_lit/obsidian/sync.py`

**Step 1: Add failing merge tests**

After first apply, edit content between:

```text
<!-- zotero-lit:human:start -->
<!-- zotero-lit:human:end -->
```

Change a record title and sync again. Assert that generated content updates and human content remains byte-for-byte present.

**Step 2: Add failing conflict tests**

Assert conflict and no overwrite when:

- a managed generated region differs from its manifest hash;
- a target file exists but is unknown to the manifest and cannot be safely adopted;
- ownership markers are malformed.

**Step 3: Implement ownership parsing**

Extract and replace only the human region in a newly rendered Markdown document. Compute the managed hash from frontmatter/title/generated content while excluding the human region.

**Step 4: Run focused tests**

Expected: PASS for merge and conflict behavior.

### Task 3: Detect stale files without deletion

**Files:**
- Modify: `tests/test_obsidian_sync.py`
- Modify: `src/zotero_lit/obsidian/sync.py`

**Step 1: Add stale test**

Apply two records, then plan with one record. Assert that removed managed paths are reported as `stale`, remain on disk, and remain tracked in the manifest.

**Step 2: Implement stale planning**

Compare manifest paths with desired paths. Never unlink stale paths in phase 2.

**Step 3: Run focused tests**

Expected: PASS.

### Task 4: Add atomic apply and dry-run CLI

**Files:**
- Create: `src/zotero_lit/obsidian_sync.py`
- Modify: `tests/test_obsidian_sync.py`
- Modify: `pyproject.toml`

**Step 1: Test normalized JSON loading and CLI modes**

Default invocation must return a plan without changing the Vault. `--apply` must write accepted actions and the manifest. Conflicts must produce a non-zero exit code.

**Step 2: Implement normalized-record loading**

Reconstruct `NormalizedRecord`, `WarningItem`, and `Decision` from `records.normalized.json`.

**Step 3: Implement CLI**

```bash
python -m zotero_lit.obsidian_sync records.normalized.json --vault /path/to/Vault
python -m zotero_lit.obsidian_sync records.normalized.json --vault /path/to/Vault --apply
```

Print stable JSON containing action counts and per-file actions.

**Step 4: Run focused tests**

Expected: PASS.

### Task 5: Integrate build and update project memory

**Files:**
- Modify: `src/zotero_lit/build.py`
- Modify: `tests/test_build.py`
- Modify: `spec.md`
- Modify: `README.md`
- Modify: `memory.md`
- Modify: `HANDOFF.md`
- Modify: `docs/INDEX.md`
- Modify: `docs/decisions.jsonl`

**Step 1: Preserve build behavior**

`build()` continues to apply into its isolated `<out>/obsidian` directory and adds sync counts to the Obsidian summary.

**Step 2: Record phase 2 decisions**

Document manifest version 1, default dry-run for real Vaults, managed-hash conflicts, atomic writes, and stale-without-delete behavior.

**Step 3: Run build tests**

Expected: PASS.

### Task 6: Full verification

**Step 1: Run all tests**

```bash
conda run -n zotero-lit python -m pytest
```

**Step 2: Build a sample**

```bash
conda run -n zotero-lit python -m zotero_lit.build \
  examples/good/minimal.yaml --out dist_phase2
```

**Step 3: Exercise real sync lifecycle**

Copy the normalized sample into a temporary Vault, run dry-run, apply, edit a human region, rebuild, verify preservation, modify a generated region, and verify conflict without overwrite.

**Step 4: Validate artifacts**

Parse manifest and all Canvas files as JSON, verify all Canvas file references exist, run `git diff --check`, and report exact test/action counts.
