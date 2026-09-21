---
name: research-workbench
description: "Import, deduplicate, attach PDFs, or organize research literature in Zotero and Obsidian with PaperClean. Use for library mutations; not for standalone research explanations."
---

# PaperClean Research Workbench

Use PaperClean as the only Zotero/Obsidian mutation layer. Zotero holds citation records and local linked PDFs; ResearchTopics holds versioned research content; Obsidian is a managed reading projection.

## Route

- For paper batches, read [Fast ingest](references/fast-ingest.md).
- Before any Zotero mutation, read [Local-only Zotero](references/local-only-zotero.md).
- For exact commands, read [PaperClean CLI](references/paperclean-cli.md).
- Read [Workflow contract](references/workflow-contract.json) only while implementing or auditing this workflow.

## Non-negotiable local boundary

The write path is `paperclean-local-ingest` plus the installed **PaperClean Local Bridge** inside Zotero Desktop:

- reads: Zotero Desktop Local API at `http://127.0.0.1:23119/api`, user library `users/0`;
- writes: `http://127.0.0.1:23119/paperclean-bridge/ingest`;
- bridge source: `/Users/cyx/Downloads/GIT仓库/PaperClean/zotero-plugin/paperclean-bridge/`;
- bridge exposes only `ping`, `ingest` and exact-key `verify`; it has no generic JavaScript evaluator and no delete endpoint.

This workflow needs **no Zotero API key**. It must not read `ZOTERO_API_KEY` or `ZOTERO_LOCAL_API_KEY`. An old key may exist in the ignored repository `.env`, but it is unrelated and forbidden here. Never call `api.zotero.org`, `/connector/saveItems`, the retired `ZoteroSyncClient`, `zotero_sync.py`, or `paperclean promotion apply`.

Run `paperclean-local-ingest status` before preview. If Local API or bridge is unavailable, stop with zero writes. Do not fall back to Web API, generic Connector imports, GUI data entry, Run JavaScript, or direct SQLite writes.

## Ingest invariants

1. Match by DOI, then arXiv ID, then title without `【YEAR VENUE】` plus first author. Ambiguous matches are conflicts, never forced merges.
2. Resolve the collection name/key fresh from the local library. Current/recent MOO, MTL and multi-objective alignment papers go to `多目标优化问题`.
3. Titles are `【YEAR VENUE】Original Title`. Use a verified venue acronym; if no formal venue is verified, use `arXiv`. Replace an old prefix instead of stacking prefixes.
4. Existing non-empty facts are fill-only. The one permitted presentation update is replacing the verified title prefix while preserving the original title text.
5. PDFs must be valid local files under `/Users/cyx/Documents/ZoteroLinkedPapers/<batch>/` and are attached only through `Zotero.Attachments.linkFromFile`.
6. Apply requires the exact preview `artifact_hash`. If the library, collection, candidate metadata or PDF hash changed, regenerate the preview.
7. Verify only the parent and attachment keys returned by apply. Check title, collection key, `linkMode=linked_file`, absolute path and PDF hash before reporting success.

Do not permanently delete or force-merge. Do not overwrite Obsidian human regions. Independent safe items may continue after another candidate conflicts; an ambiguous HTTP outcome must be verified by exact key before any retry.

## Deep readings

Keep complete reading Markdown and original figures under the active ResearchTopics topic at `literature/zotero-deep-readings/<date>/`. Sync that durable source to Obsidian through PaperClean; do not leave the only complete note in Zotero, a task artifact or the Vault.

## Report

Report target library/collection, created/reused/skipped/failed counts, linked PDF count, and `verify: passed/total`. State:

- transport is local bridge;
- no Zotero API key was used;
- PDF files are local `linked_file` attachments and were not uploaded to Zotero Storage;
- Zotero Desktop may still sync bibliographic metadata if the user's own data sync is enabled.
