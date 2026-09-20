---
name: research-workbench
description: "Import, deduplicate, attach PDFs, or organize research literature in Zotero and Obsidian with PaperClean. Use for library mutations; not for standalone research explanations."
---

# PaperClean Research Workbench

Use PaperClean as the only Zotero/Obsidian mutation layer. Zotero holds citation records and attachments; Obsidian holds managed reading cards plus protected human text.

For a full-paper reading workflow, keep the versioned Markdown and original figures in the active topic's `ResearchTopics/topics/<topic>/literature/zotero-deep-readings/<date>/` directory. Treat that directory as the durable research source and Obsidian as a PaperClean-managed projection. Do not leave the only complete reading note in a task output directory, Zotero child note, or Vault.

## Route

- For batch save/import requests, read [Fast ingest](references/fast-ingest.md).
- Before any Zotero mutation, read and follow [Local-only Zotero](references/local-only-zotero.md). This is a hard gate, not an optional preference.
- For other library maintenance, read [PaperClean CLI](references/paperclean-cli.md).
- Read [Workflow contract](references/workflow-contract.json) only when implementing or auditing the workflow; normal ingest does not need to load it.
- Prefer the plugin's PaperClean MCP tools when they expose the required preview/apply/verify operation. Fall back to the versioned CLI/JSON interface when the MCP adapter is unavailable or does not cover the operation; both interfaces must enforce the same policy and receipt contract.
- When a managed deep-reading image changes, preview reports a conflict and the current target hash. Pass `expected_target_hashes` to apply only for the exact reviewed targets; a missing or stale old hash must remain a conflict. This permits controlled image correction without allowing blind asset overwrite.

## Fast execution

- Batch identity checks, downloads and reads. Do not query papers one by one when a batch operation exists.
- Use one preview for unchanged input, one user-visible logical apply phase, then one targeted read-back. Internal dependent writes may use several API calls; do not repeat the whole batch.
- Store full evidence in an ignored artifact. Keep stdout and conversation output to aggregate counts plus failed or ambiguous items.
- Do not run a second full dry-run for routine verification. Re-preview only after input/target changes, conflict resolution, or an ambiguous write outcome.

## Safety kernel

1. Match identity by DOI, then arXiv ID, then normalized title plus author.
2. Never overwrite a non-empty Zotero fact automatically.
3. Never overwrite Obsidian human regions; a target-card conflict makes that Vault write zero-effect.
4. Never permanently delete or force-merge.
5. Accept only traceable PDFs that pass `%PDF-`, size and SHA-256 checks; do not bypass access controls.
6. For an ambiguous write, read back the exact key before any retry.
7. Verify only affected item keys, attachment parents and card paths.

This user's Zotero write mode is **LOCAL_ONLY**. The only permitted automated mutation transport is Zotero 10+ Local API at `http://127.0.0.1:23119/api/`, library `users/0`. Never call `api.zotero.org`, `ZoteroSyncClient`, `paperclean promotion apply`, any retired Web bundle executor, Connector imports, GUI automation or Run JavaScript for this workflow. Never fall back to a remote or interactive path.

Run `python3 scripts/local_zotero_preflight.py --require-write-ready` from this skill directory before building an apply plan. An unimplemented/unvalidated local writer, Zotero below version 10, a missing `Zotero-Server-ID`, an unavailable local API, or a missing local authorization key is `LOCAL_WRITE_UNSUPPORTED`: stop with zero mutations. The currently installed Zotero 9.0.6 and the absence of a real-E2E-validated local writer mean this automated workflow is currently read-only; upgrading Zotero alone is not enough.

Local reads need no key. Local writes use `ZOTERO_LOCAL_API_KEY`, obtained at runtime from Zotero 10+ `/api/local/authorize`; it is unrelated to the legacy zotero.org `ZOTERO_API_KEY`. The only permitted persistent credential file is `/Users/cyx/Downloads/GIT仓库/PaperClean/.env`, mode `0600`, ignored by Git. Never print, log, return, commit or pass either key on a command line. Local-only execution must not read or use `ZOTERO_API_KEY`.

For every paper item, fill a verified publication status, venue and venue year. Use the formal proceedings or journal title when confirmed; otherwise record `arXiv` and `preprint`. Preserve the source/preprint date already present unless a verified publication date belongs in an empty field. Never infer a conference from topic, authors or filename.

Titles in this library use `【YEAR VENUE】Original Title`. Use the verified venue acronym for a formal conference/journal and `【YEAR arXiv】Original Title` when no formal venue is verified. Do not stack a second prefix; preserve the original title text after the prefix. A title prefix is presentation metadata, not evidence of publication status.

For multi-objective optimization, multi-task optimization, or multi-objective alignment batches in the active ResearchTopics topic, add current/recent papers to the Zotero collection `多目标优化问题` (currently key `BGF4D8T9`). Resolve the collection name/key before apply rather than trusting a stale hard-coded key. Reused parents must also be checked for collection membership.

PDFs for this user's library must be persistent local `linked_file` attachments. Never create stored attachments and never upload file bytes to Zotero Storage. Linked files must live outside task/output directories, normally under `/Users/cyx/Documents/ZoteroLinkedPapers/<batch>/`, and their local existence, `%PDF-` signature, non-zero size and SHA-256 must be verified.

Before filling any empty Zotero field on an existing item, validate that the field is legal for its actual `itemType`. If it is not, preserve the item and record the skipped enrichment; do not coerce the parent to `journalArticle` merely to accept a venue field.

Safe independent items may continue after another item fails. Do not let a Vault conflict undo already verified Zotero work.

## Report

Normally report three compact lines:

1. target library, collection and Vault;
2. reused/created parents, collection membership, linked PDF and Obsidian counts;
3. `verify: passed/total`, followed only by missing or failed items, and state that linked PDF files are local-only.

Use these mutually exclusive PDF states: `present`, `attached_linked`, `downloaded_unattached`, `unavailable`, `failed`. `attached_stored` is forbidden for this user's library. State explicitly that linked PDF files are local-only and are not uploaded to Zotero Storage.

Also report the transport as `local-only`, whether preflight passed, and whether Zotero Desktop data sync may later copy metadata to zotero.org. A local API write targets the local database, but Zotero's own enabled data sync can subsequently sync metadata; do not claim "never reaches the cloud" unless sync is independently confirmed disabled.
