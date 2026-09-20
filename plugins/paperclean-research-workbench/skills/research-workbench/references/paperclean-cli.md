# PaperClean CLI

Read this reference only when a request needs PaperClean library state or mutation.

## Entry and output

Prefer the installed command `paperclean`. In a PaperClean source checkout, use `python -m zotero_lit.agent_api` when the console script is unavailable. Every operation writes one JSON `OperationEnvelope` to stdout. Parse `status`, `result`, `warnings`, `errors`, `side_effects` and `artifacts`; do not infer success from prose or process logs.

Probe before choosing a workflow:

```bash
paperclean capabilities
paperclean health --vault <vault-path> --library-id 0 --library-type user
```

For this user's personal library, `0` is the Zotero Desktop Local API library and every automated mutation is local-only. Before a mutation, run the skill-local preflight:

```bash
python3 scripts/local_zotero_preflight.py --require-write-ready
```

The command must report `local_write_ready=true`. It fails closed on Zotero `<10`, missing local server identity, unavailable Local API, insecure credential-file permissions or missing `ZOTERO_LOCAL_API_KEY`.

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

`paperclean promotion apply` currently uses the Zotero Web API and is forbidden in LOCAL_ONLY mode. The following commands are documentation of the old remote route and must not be executed for this user:

```bash
paperclean promotion apply --plan <resolved-plan.json> --authorization <authorization.json> --rollback-out <rollback.json> --out <receipt.json>
paperclean promotion verify --plan <resolved-plan.json>
paperclean promotion finalize --plan <resolved-plan.json> --authorization <authorization.json> --apply-receipt <receipt.json>
```

Until a Zotero 10+ Local API writer has been implemented and passed a real isolated E2E, preview and read-only resolution are allowed but automated apply is blocked. Do not substitute Connector imports, GUI automation, Run JavaScript, direct SQLite writes, `ZoteroSyncClient`, `zotero_sync.py` or `apply_zotero_bundle.py`.

When the local writer is available, validate every update field against the existing item's real `itemType`; use the preflight server ID and local versions for write preconditions, then verify exact keys against the same server ID. Never reuse Web API versions.

Do not invent authorization or bypass CLI gates. A stale plan must be regenerated. If `side_effects_may_have_occurred` is true or a create response lacks a stable item key, verify before any retry. Vault writes continue through the existing PaperClean sync path and must preserve human sections.

## Credential location

- Persistent credential file: `/Users/cyx/Downloads/GIT仓库/PaperClean/.env` only.
- Required mode: `0600`; the file is ignored by Git.
- Local key variable: `ZOTERO_LOCAL_API_KEY`. It comes only from Zotero 10+ `POST /api/local/authorize` and is unrelated to zotero.org.
- Legacy remote key variable: `ZOTERO_API_KEY`. It may remain in the same file for unrelated explicitly authorized remote work, but LOCAL_ONLY code must not load or use it.
- Load `.env` by resolving the PaperClean repository root from code location. Do not depend on the current working directory.
- Never put a key in CLI arguments, URLs, JSON plans, receipts, logs, exceptions or chat.

## Stop conditions

Leave the item unchanged when the library target differs, the current Diff differs from the authorized artifact, the identity cannot be resolved safely, a protected field would be overwritten, the Vault reports a human-content conflict, or verification is inconclusive. Continue independent safe items when the executor supports partial progress; otherwise fail the batch without mutation.
