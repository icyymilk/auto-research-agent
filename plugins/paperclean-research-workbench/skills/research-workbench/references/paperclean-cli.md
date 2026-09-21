# PaperClean CLI

## Zotero mutation

Use only `paperclean-local-ingest` for import, collection membership, title-prefix updates and local linked PDFs:

```bash
paperclean-local-ingest ingest --input <input.json>
```

The one-command path writes internal plan/receipt/verify evidence, rebuilds the plan at write time, applies through the bridge and performs targeted verification. It uses no Zotero API key. A successful routine import requires no manual preview or copied hash.

Advanced diagnosis and audit commands remain available:

```bash
paperclean-local-ingest status
paperclean-local-ingest preview --input <input.json> --out <plan.json>
paperclean-local-ingest apply --plan <plan.json> --approved-hash <artifact_hash> --out <receipt.json>
paperclean-local-ingest verify --plan <plan.json> --receipt <receipt.json> --out <verify.json>
```

Use these only after a conflict, stale plan, ambiguous result or explicit audit request. Apply recomputes the current plan and rejects a stale approval. Verify reads only the exact parent keys returned in the receipt.

Do not use the retired commands `zotero_sync.py`, `paperclean promotion apply`, `promotion finalize`, or any Web API key. `paperclean library status` and `paperclean identity resolve` remain read-only diagnostics, but they are not the import executor.

## Obsidian/deep reading

Zotero ingest and ResearchTopics-to-Obsidian projection are separate side effects. Complete and verify Zotero first, then use PaperClean's deep-reading preview/apply/verify tools for the exact source directory and Vault target. A Vault conflict must not be hidden or treated as a Zotero rollback.

## Stop conditions

Do not mutate when status fails, collection resolution is not unique, identity is ambiguous, the PDF is invalid or outside the linked root, a non-empty fact would be overwritten, the plan hash is stale, or exact-key verification is inconclusive.
