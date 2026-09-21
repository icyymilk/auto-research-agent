# Fast ingest

Use this path when the user asks to save a paper batch.

## Input

Create one JSON file:

```json
{
  "schema_version": "paperclean.local-ingest-input.v1",
  "collection": "多目标优化问题",
  "linked_root": "/Users/cyx/Documents/ZoteroLinkedPapers/<batch>",
  "papers": [
    {
      "paper_id": "stable-id",
      "title": "Original title without prefix",
      "year": 2026,
      "venue": "ICLR",
      "publication_status": "conference",
      "doi": "10.1234/example",
      "arxiv_id": "2601.01234",
      "creators": [{"given": "Ada", "family": "Lovelace", "creator_type": "author"}],
      "pdf_path": "/Users/cyx/Documents/ZoteroLinkedPapers/<batch>/paper.pdf"
    }
  ]
}
```

`venue` must be verified. Omit it only for a preprint; the loader then uses `arXiv`. Put downloaded PDFs in the persistent linked root before ingest.

## One command

From `/Users/cyx/Downloads/GIT仓库/PaperClean`:

```bash
paperclean-local-ingest ingest --input <input.json>
```

If the console script is unavailable, replace `paperclean-local-ingest` with `conda run -n zotero-lit python -m zotero_lit.local_ingest`.

The command writes `plan.json`, `receipt.json` and `verify.json` into a unique temporary evidence directory and prints only a compact result. It internally rebuilds the plan immediately before apply; the user does not copy a hash or approve a routine low-risk batch. `conflict` items stay unchanged while independent safe items may proceed. A partial result exits non-zero and reports the exact evidence directory.

Use explicit `status`, `preview`, `apply` and `verify` only to diagnose an unavailable bridge, resolve a conflict, inspect a stale plan or perform a requested audit. Never bypass the one-command failure by switching transports.

## PDF rules

- Try arXiv, a user-supplied matching URL, then traceable DOI-associated open sources.
- Never bypass login, CAPTCHA, paywalls or certificate warnings.
- Require an absolute path under `linked_root`, `%PDF-`, non-zero size and SHA-256.
- Never use `importFromFile`, stored attachments, file-upload endpoints or Zotero Storage uploads.
- Existing stored PDFs are preserved; PaperClean may add a separate linked copy. A different existing linked path is a conflict.

PDF states are `present | attached_linked | downloaded_unattached | unavailable | failed`. `attached_stored` is forbidden.

## Output

The one-command runner keeps plan/receipt/verify JSON in an isolated task artifact automatically. In chat report only counts, elapsed time, evidence directory and failed/ambiguous items. Never include API keys; this workflow has none.
