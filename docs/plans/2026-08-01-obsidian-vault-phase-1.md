# Obsidian Vault Phase 1 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Extend the deterministic Zotero build so it also generates Obsidian literature notes, topic MOCs, and JSON Canvas maps in an isolated output Vault.

**Architecture:** Keep `NormalizedRecord` as the source-of-truth boundary and add a pure Obsidian exporter beneath `src/zotero_lit/obsidian/`. The exporter renders only verified facts and confirmed management topics, writes a generated region plus a protected human region, and uses the official JSON Canvas `nodes`/`edges` structure.

**Tech Stack:** Python 3.12, PyYAML, JSON Canvas, pytest.

---

### Task 1: Define the Obsidian export contract

**Files:**
- Create: `tests/test_obsidian_exporter.py`
- Create: `src/zotero_lit/obsidian/__init__.py`
- Create: `src/zotero_lit/obsidian/exporter.py`

**Step 1: Write failing tests**

Test that one normalized record produces:

- `10 文献/<stable-id>.md`
- `20 主题/<topic>.md`
- `90 地图/文献知识总览.canvas`
- `90 地图/<topic>.canvas`

Assert that the paper note contains YAML frontmatter, Zotero links, a generated region, and a human-owned region.

**Step 2: Run the focused test**

Run:

```bash
python -m pytest tests/test_obsidian_exporter.py -v
```

Expected: FAIL because `zotero_lit.obsidian` does not exist.

**Step 3: Implement the minimal exporter**

Implement:

```python
def export_obsidian_vault(
    records: list[NormalizedRecord],
    vault_dir: str | Path,
) -> dict[str, int | str]:
    ...
```

Use Zotero item keys for filenames when available and `record.id` otherwise. Render deterministic Markdown and JSON with UTF-8 encoding.

**Step 4: Run the focused test**

Run:

```bash
python -m pytest tests/test_obsidian_exporter.py -v
```

Expected: PASS.

### Task 2: Add topic MOCs and valid Canvas relationships

**Files:**
- Modify: `tests/test_obsidian_exporter.py`
- Modify: `src/zotero_lit/obsidian/exporter.py`

**Step 1: Add graph assertions**

Assert that:

- topic MOCs link only to records with confirmed topics;
- Canvas file nodes reference files that exist;
- Canvas edges reference valid node IDs;
- repeated exports produce byte-identical output.

**Step 2: Run the focused test**

Expected: FAIL until MOC links, graph references, and deterministic ordering are complete.

**Step 3: Implement deterministic graph rendering**

Sort topics and records, derive node IDs from stable content hashes, and use a fixed grid layout.

**Step 4: Run the focused test**

Expected: PASS.

### Task 3: Integrate Obsidian output into the build pipeline

**Files:**
- Modify: `src/zotero_lit/build.py`
- Modify: `tests/test_build.py`
- Modify: `tests/test_csv_build.py`

**Step 1: Extend build tests**

Assert that `build()` creates `obsidian/` and includes an `obsidian` section in `summary.json`.

**Step 2: Run build tests**

Run:

```bash
python -m pytest tests/test_build.py tests/test_csv_build.py -v
```

Expected: FAIL before pipeline integration.

**Step 3: Call the exporter**

Export to `<out>/obsidian` after normalization and include note, topic, and Canvas counts in the build summary.

**Step 4: Run build tests**

Expected: PASS.

### Task 4: Update project contracts and memory

**Files:**
- Modify: `problem.md`
- Modify: `spec.md`
- Modify: `README.md`
- Modify: `memory.md`
- Modify: `HANDOFF.md`
- Modify: `docs/INDEX.md`
- Modify: `docs/decisions.jsonl`

**Step 1: Record the product transition**

Document that the project is now a local-first Zotero-to-Obsidian research knowledge system rather than a teaching project.

**Step 2: Record architecture decisions**

Add decisions for:

- Obsidian Vault exporter as the first integration;
- generated/human content ownership;
- official JSON Canvas format;
- open-source adoption strategy using Pyzotero and ZotLit compatibility.

**Step 3: Update acceptance criteria**

Add the Obsidian directory, note/MOC/Canvas requirements, and the deterministic build guarantee.

### Task 5: Full verification

**Files:**
- Modify only files required by failing verification.

**Step 1: Run the full suite**

```bash
python -m pytest
```

Expected: all tests PASS.

**Step 2: Run a sample build**

```bash
python -m zotero_lit.build examples/good/minimal.yaml --out dist
```

Expected: zero errors and an `obsidian/` Vault containing one paper note, two topic MOCs, and three Canvas files.

**Step 3: Inspect generated contracts**

Parse every `.canvas` as JSON, confirm all file-node paths exist, and confirm the generated note contains both ownership regions.
