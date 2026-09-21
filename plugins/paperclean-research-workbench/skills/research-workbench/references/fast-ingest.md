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

`venue` must be verified. Omit it only for a preprint; the loader then uses `arXiv`. Put downloaded PDFs in the persistent linked root before preview.

## One preview, one apply, one targeted verify

From `/Users/cyx/Downloads/GIT仓库/PaperClean`:

```bash
paperclean-local-ingest status
paperclean-local-ingest preview --input <input.json> --out <plan.json>
paperclean-local-ingest apply --plan <plan.json> --approved-hash <artifact_hash> --out <receipt.json>
paperclean-local-ingest verify --plan <plan.json> --receipt <receipt.json> --out <verify.json>
```

If the console script is unavailable, replace `paperclean-local-ingest` with `conda run -n zotero-lit python -m zotero_lit.local_ingest`.

Read the preview before apply. `conflict` items are skipped; safe independent items may proceed. Do not run a second full preview for routine verification. Re-preview only after input/target changes, conflict resolution, a stale hash or an ambiguous write.

## PDF rules

- Try arXiv, a user-supplied matching URL, then traceable DOI-associated open sources.
- Never bypass login, CAPTCHA, paywalls or certificate warnings.
- Require an absolute path under `linked_root`, `%PDF-`, non-zero size and SHA-256.
- Never use `importFromFile`, stored attachments, file-upload endpoints or Zotero Storage uploads.
- Existing stored PDFs are preserved; PaperClean may add a separate linked copy. A different existing linked path is a conflict.

PDF states are `present | attached_linked | downloaded_unattached | unavailable | failed`. `attached_stored` is forbidden.

## Output

Keep plan/receipt/verify JSON in an ignored task artifact. In chat report only counts and failed/ambiguous items. Never include API keys; this workflow has none.
