# Local-only Zotero

Read this before every Zotero mutation. `LOCAL_ONLY` means the agent sends mutation requests only to Zotero Desktop on loopback. It never sends a mutation to zotero.org.

## Non-negotiable gate

From this skill directory run:

```bash
python3 scripts/local_zotero_preflight.py --require-write-ready
```

Proceed only when the JSON output contains all of:

```json
{
  "write_mode": "LOCAL_ONLY",
  "local_write_ready": true,
  "local_api_base": "http://127.0.0.1:23119/api",
  "local_user_library": "users/0",
  "remote_fallback": false
}
```

Any other result is a hard stop with zero Zotero mutation. In particular, an unimplemented/unvalidated local writer, Zotero `<10`, no `Zotero-Server-ID`, missing/expired local key, denied authorization or an unavailable local API is `LOCAL_WRITE_UNSUPPORTED`. Do not repair this by using Connector, GUI automation, Run JavaScript, direct SQLite writes or Web API.

The currently installed `/Applications/Zotero.app` is version 9.0.6, and PaperClean does not yet have a real-E2E-validated Zotero 10 local writer, so automated local apply is currently blocked. Read-only local discovery and preview remain allowed. Upgrading Zotero alone does not remove the writer-validation gate.

## Allowed and forbidden transports

Allowed after preflight succeeds:

- Read/write: `http://127.0.0.1:23119/api/users/0/...`.
- Authorization: `POST http://127.0.0.1:23119/api/local/authorize`.
- All preview, apply and verify requests must use the same `Zotero-Server-ID`.

Forbidden:

- Any mutation to `https://api.zotero.org`.
- `ZoteroSyncClient`, `paperclean promotion apply`, `zotero_sync.py`, and any retired Web bundle executor.
- Zotero Connector imports as an automated fallback.
- UI automation, Zotero Run JavaScript and direct writes to `zotero.sqlite`.
- File-upload endpoints, `stored_file`, `imported_file` and `imported_url`.

## Keys and configuration

There are two different keys. Never substitute one for the other.

| Key | Variable | Used in LOCAL_ONLY | Persistent location |
|---|---|---:|---|
| Zotero 10+ local authorization key | `ZOTERO_LOCAL_API_KEY` | Yes | `/Users/cyx/Downloads/GIT仓库/PaperClean/.env` only, mode `0600` |
| zotero.org Web API key | `ZOTERO_API_KEY` | No | Same ignored `.env`, retained only for separately authorized remote tasks |

Local reads need no key. For local writes, obtain a local key from `/api/local/authorize`. Persist it only when Zotero returns `remember=true`; otherwise keep the single-use key in memory for that write and never save it.

Never print a key or put it in a CLI argument, URL, plan, receipt, log, exception or chat. Code must locate the PaperClean root from its own file path and load that exact `.env`; it must not search the current working directory.

## Mechanical workflow

1. Preflight and stop unless local write is ready.
2. Read `/api/`, capture `Zotero-Server-ID`, and use Local API `users/0` for deduplication and collection resolution.
3. Produce preview and policy artifacts. Assert every planned mutation URL is loopback-only and every PDF action is `linked_file` under `/Users/cyx/Documents/ZoteroLinkedPapers/`.
4. Apply with the local key, same server ID and local object versions. Abort on `401`, `412`, `428` or a changed server ID; read exact affected keys before considering a retry.
5. Verify exact parent keys, collection membership, attachment keys, `parentItem`, `linkMode`, absolute path, `%PDF-`, size and SHA-256 through the same local server.
6. Report `transport=local-only`, preflight state, counts and failures. Report zero file uploads.

Local API writes change the local database. If Zotero Desktop data sync is enabled, Zotero itself may later sync bibliographic metadata to zotero.org. A `linked_file` PDF is not uploaded. Do not claim metadata can never reach the cloud unless data sync is independently confirmed disabled.

Authoritative behavior: [Zotero Local API](https://www.zotero.org/support/dev/web_api/v3/local_api) and [Write Requests](https://www.zotero.org/support/dev/web_api/v3/write_requests).
