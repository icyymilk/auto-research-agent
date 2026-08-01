#!/usr/bin/env bash
set -euo pipefail

python -m pytest
python -m zotero_lit.build examples/good/minimal.yaml --out dist
python -m zotero_lit.build examples/good/zotero-export-sample.csv --out dist_csv
