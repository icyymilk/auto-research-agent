# Local-only Zotero

Read this before every Zotero mutation.

## Exact transport

PaperClean uses two loopback-only interfaces:

| Purpose | Endpoint | Credential |
|---|---|---|
| read/deduplicate/verify | `http://127.0.0.1:23119/api/users/0/...` | none |
| create/reuse/collection/linked PDF | `http://127.0.0.1:23119/paperclean-bridge/ingest` | none |

The bridge runs inside Zotero Desktop and calls Zotero's own object APIs. It never edits `zotero.sqlite` directly. Its manifest currently supports Zotero 7–10; Zotero 10.0.3 is the live target.

The standard `paperclean-local-ingest ingest --input <batch.json>` path checks the Local API and bridge itself. Use `paperclean-local-ingest status` only for diagnosis; it must report Local API and bridge `ok`, `write_mode=LOCAL_BRIDGE`, and `api_key_required=false`.

## API-key rule for small-context agents

There is **no key to find, create, copy or load** for this import workflow.

- Do not read `/Users/cyx/Downloads/GIT仓库/PaperClean/.env` for Zotero import.
- Do not use `ZOTERO_API_KEY`; it is a legacy zotero.org Web API credential.
- Do not use `ZOTERO_LOCAL_API_KEY`; Zotero Desktop's loopback Local API does not provide the assumed write API, and PaperClean Bridge does not need this variable.
- Never put either variable in a command, plan, receipt, log or chat.

## Bridge install and audit

Source: `/Users/cyx/Downloads/GIT仓库/PaperClean/zotero-plugin/paperclean-bridge/`.

Build:

```bash
conda run -n zotero-lit python scripts/build_zotero_bridge.py --out /tmp/paperclean-local-bridge.xpi
```

Install the XPI once through Zotero's plugin manager and restart Zotero. Then run `paperclean-local-ingest status` again: a hot-install success is not sufficient evidence because a Zotero major-version update can disable a plugin on the next launch. The bridge has only `/ping`, `/ingest` and exact-key `/verify`; it has no arbitrary-code endpoint, no remote URL and no delete endpoint.

The manifest must use the exact tested major/minor family (`10.0.*` for the current Zotero 10.0.3) and its loopback-only `update_url` must still use HTTPS, because Zotero rejects insecure update URLs. If Zotero upgrades to a new major version, stop and update/test the manifest; do not bypass compatibility checks.

## Forbidden paths

- any mutation to `https://api.zotero.org`;
- generic `/connector/saveItems` or `/connector/import` for this workflow;
- `ZoteroSyncClient`, `zotero_sync.py`, `paperclean promotion apply` and retired bundle executors;
- Run JavaScript, direct SQLite writes, GUI data entry fallbacks;
- `importFromFile`, stored/imported attachment modes and file uploads.

On bridge failure or an ambiguous HTTP result, read back exact keys before retrying. A local write changes Zotero's local database. Zotero Desktop may later sync bibliographic metadata when its own sync is enabled; linked PDF bytes are not uploaded to Zotero Storage.
