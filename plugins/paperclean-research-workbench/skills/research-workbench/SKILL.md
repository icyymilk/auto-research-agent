---
name: research-workbench
description: "Use PaperClean during everyday Codex conversations to discover, deduplicate, organize and version literature in Zotero and Obsidian. Apply when a research request includes library import, PDF association, collection cleanup, review-graph updates, or reuse of a previous curation plan; do not use for a standalone explanation that does not touch the research library."
---

# PaperClean Research Workbench

Treat the current Codex conversation as the research supervisor. Do not require or start ResearchOrchestrator, LangGraph, a background service, or a second research-state database.

## Responsibilities

- Use the best available specialist Skill for discovery, paper analysis, systematic review, graph synthesis, Idea generation or experiments.
- Use PaperClean for canonical identity, Zotero/Obsidian preview and writes, verification, evidence receipts and immutable curation versions.
- Treat Zotero as citation/PDF storage, Obsidian as human-readable synthesis, and `CurationVersion` as the history of organization decisions.
- Keep transient reasoning in the conversation. Do not duplicate durable library state inside the Plugin.

## Route the request

1. Determine whether the user wants discovery, reading, synthesis, organization, ideation, experiments, or a combination.
2. For research-method work, invoke the relevant installed Skill and keep source evidence with its output.
3. If the request reads or changes the library, probe PaperClean and use its structured JSON interface. Read [PaperClean CLI](references/paperclean-cli.md) only for those operations.
4. Before any library mutation, read [Workflow contract](references/workflow-contract.json) and preserve every protected boundary.

## Organize with low interruption

- Start from the latest curation version when one exists. Compare the proposed organization with that version and archive only the new adjustment as the next immutable version.
- Resolve DOI, arXiv ID and Zotero key matches deterministically.
- For ambiguous candidates, judge autonomously from title, authors, publication version, abstract/method and source URLs. Emit `AIDuplicateDecision` with confidence, rationale and concrete evidence.
- Prefer reusing one canonical parent item and adding collections/tags/PDF relationships over creating duplicate Zotero items.
- Do not ask for item-by-item approval. Ask only when a material scientific choice cannot be inferred or when every safe option would cross a protected boundary.

## Mutation boundary

Automatically allowed after preview and policy validation:

- create a missing paper item;
- reuse an existing canonical item;
- add collection membership, tags, or a verified PDF relationship;
- fill an empty factual field;
- refresh PaperClean-managed Obsidian generated content;
- archive a new curation version.

Never automatically:

- overwrite a non-empty Zotero fact;
- overwrite Obsidian human content;
- permanently delete a paper, PDF, note or collection;
- force-merge unresolved identities;
- claim that a write succeeded without verification.

When blocked, keep the affected item unchanged, record the reason, continue safe independent items, and report a compact summary rather than requesting broad approval.

## Completion report

Report the curation version plus counts for created, reused, enriched, reorganized, skipped and failed items. Distinguish automated tests, isolated/preview evidence and real Zotero/Vault verification. State any remaining manual scientific decision without exposing internal implementation detail.
