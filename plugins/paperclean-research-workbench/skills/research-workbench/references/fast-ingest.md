# Fast ingest

Read this only when the user asks to save a paper batch into Zotero or Obsidian.

## One-pass path

1. Build one batch with title and any DOI, arXiv ID, authors, year and source URL.
2. Run `python3 scripts/local_zotero_preflight.py --require-write-ready` from the skill directory. Continue only when it reports `write_mode=LOCAL_ONLY` and `local_write_ready=true`. Any failure is zero-effect; do not try another transport.
3. Resolve identities and the target collection through Local API `users/0`. Preview once and save the full plan. For current/recent multi-objective optimization, MTL or multi-objective alignment papers, target `多目标优化问题` and verify its current collection key (currently `BGF4D8T9`).
4. Run one logical Local API apply phase: reuse/create parents, apply title prefixes, add collection membership, create only `linked_file` children, then refresh exact reading cards only if requested. All write URLs must begin with `http://127.0.0.1:23119/api/` and carry the same preflight `Zotero-Server-ID`.
5. Read back only affected parent keys, collection membership, attachment keys/parents and card paths from the same Local API server ID. Do not use Web API versions and do not run another full dry-run.

Before apply, normalize each item to one of `published | accepted | preprint | abstract-only`, and include a traceable venue plus venue year. Preserve existing non-empty bibliographic facts; append explicit status evidence or fill empty publication fields. A search result or arXiv filename is not enough to claim formal publication.

Set the Zotero display title to `【YEAR VENUE】Original Title`. `VENUE` is the verified formal acronym; when no formal venue is verified, use `arXiv`. Do not infer a venue, overwrite the original title text, or add a second prefix to an already-prefixed title. Before updating an existing parent, validate each proposed field against its actual `itemType`; skip illegal enrichments such as `publicationTitle` on a `document` item.

Use a new preview only when inputs or target changed, a conflict was resolved, or a write outcome is ambiguous.

## Fail-closed rules

- Never call `https://api.zotero.org`, `ZoteroSyncClient`, `paperclean promotion apply`, `zotero_sync.py`, or any retired Web bundle executor.
- Never use Connector import, Zotero GUI automation, Run JavaScript, SQLite writes or a remote API as a fallback. They do not satisfy the exact-key/version/receipt contract.
- Zotero `<10`, missing `Zotero-Server-ID`, missing `ZOTERO_LOCAL_API_KEY`, denied authorization, `401`, `412`, `428`, or a changed server ID means stop and verify zero side effects.
- Local object versions are a separate namespace. Never compare them with previously captured Web API versions.

## PDFs

- Reuse any existing PDF child on the canonical parent unless the user explicitly requests a version replacement.
- Otherwise try arXiv, a user-supplied matching URL, then traceable DOI-associated open sources. Parallelize independent downloads and retry a transient network failure at most once.
- Require `%PDF-`, a reasonable non-zero size and SHA-256. Never bypass login, CAPTCHA, paywalls or certificate warnings.
- Use only `linked_file`; do not create `stored_file`, `imported_file` or `imported_url`, and do not call any file-upload endpoint. A linked PDF must first live in `/Users/cyx/Documents/ZoteroLinkedPapers/<batch>/`, never a task artifact or temporary directory.
- Preview PDF actions with parent key, source URL, persistent path and expected link mode. After apply, read back each attachment key and verify `parentItem`, `linkMode=linked_file`, local path and local SHA-256.

PDF states are: `present | attached_linked | downloaded_unattached | unavailable | failed`. `attached_stored` is not permitted for this user's library.

## Obsidian

When the batch includes full reading notes, first save their canonical Markdown, source manifest and original figures under the active ResearchTopics topic at `literature/zotero-deep-readings/<date>/`. Sync those source files to Obsidian with PaperClean; do not create an independent Vault-only copy. The source frontmatter must include paper identity, Zotero key, verified publication status/venue/year, reading depth and source hash.

Refresh only the affected reading cards. Do not pass filtered batch records to the full Vault synchronizer, because that can shrink generated home/MOC/keyword pages. Refresh aggregate pages only from a complete library snapshot.

Use repeated `--item-key <KEY>` arguments and `--receipt <path>` with `zotero_obsidian_sync`; the receipt keeps the full action plan while stdout stays compact.

A target-card conflict makes the target-card Vault apply zero-effect. It does not invalidate already verified Zotero writes.

## Output

Write the complete plan, per-item results, loopback URLs and hashes to an ignored receipt. Standard output contains only `transport=local-only`, preflight state, explicit library and collection targets, reused/created parent counts, collection/PDF/card counts, `verify: passed/total`, and failed or missing items. State that linked PDF files are local-only and not uploaded to Zotero Storage. Do not place either API key in receipts or output.
