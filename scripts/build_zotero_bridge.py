from __future__ import annotations

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).parents[1]
SOURCE = ROOT / "zotero-plugin" / "paperclean-bridge"
FILES = ("manifest.json", "bootstrap.js")


def build(output: Path) -> Path:
    manifest = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("applications", {}).get("zotero", {}).get("id") != "paperclean-local-bridge@paperclean.local":
        raise ValueError("unexpected Zotero plugin id")
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name in FILES:
            info = ZipInfo(name, date_time=(2026, 9, 20, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, (SOURCE / name).read_bytes())
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the PaperClean Zotero bridge XPI")
    parser.add_argument("--out", default="dist/paperclean-local-bridge.xpi")
    args = parser.parse_args()
    print(build(Path(args.out).resolve()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
