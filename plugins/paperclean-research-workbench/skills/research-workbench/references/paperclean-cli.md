# PaperClean CLI

Read this reference only when a request needs PaperClean library state or mutation.

## Entry and output

Prefer the installed command `paperclean`. In a PaperClean source checkout, use `python -m zotero_lit.agent_api` when the console script is unavailable. Every operation writes one JSON `OperationEnvelope` to stdout. Parse `status`, `result`, `warnings`, `errors`, `side_effects` and `artifacts`; do not infer success from prose or process logs.

Probe before choosing a workflow:

```bash
paperclean capabilities
paperclean health --vault <vault-path> --library-id 0 --library-type user
```

## Read and resolve identity

```bash
paperclean library status --library-id 0 --library-type user [--collection <key>]
paperclean identity resolve --input <candidates.json> --library-id 0 --library-type user [--collection <key>]
```

Use the canonical candidate contract returned by `paperclean schema --out <directory>` when constructing input. Exact DOI/arXiv/key matches require no AI judgment.

## Preview and ambiguous decisions

```bash
paperclean promotion preview --input <candidates.json> --library-id 0 --library-type user --vault <vault-path> --out <plan.json>
paperclean curation resolve --plan <plan.json> --decisions <decisions.json> --archive <curation-dir> --out <resolved-plan.json>
```

Generate decisions only for `conflict` items and cover them exactly once. `reuse_existing` must select a Zotero key listed in the conflict evidence; otherwise use `create_new`. Preserve confidence, rationale, evidence, model identity and timestamp.

Load `<curation-dir>/latest.json` and its referenced immutable version before proposing a later organization. Never rewrite an existing `versions/vNNNN.json`.

## Apply and verify

Current production writes retain PaperClean's existing authorization arguments until safe auto-apply receives separate real-data acceptance:

```bash
paperclean promotion apply --plan <resolved-plan.json> --authorization <authorization.json> --rollback-out <rollback.json> --out <receipt.json>
paperclean promotion verify --plan <resolved-plan.json>
paperclean promotion finalize --plan <resolved-plan.json> --authorization <authorization.json> --apply-receipt <receipt.json>
```

Do not invent authorization or bypass CLI gates. A stale plan must be regenerated. If `side_effects_may_have_occurred` is true or a create response lacks a stable item key, verify before any retry. Vault writes continue through the existing PaperClean sync path and must preserve human sections.

## Stop conditions

Leave the item unchanged when the library target differs, the current Diff differs from the authorized artifact, the identity cannot be resolved safely, a protected field would be overwritten, the Vault reports a human-content conflict, or verification is inconclusive. Continue independent safe items when the executor supports partial progress; otherwise fail the batch without mutation.
