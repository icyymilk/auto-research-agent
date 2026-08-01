from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from zotero_lit.build import build


class BuildTests(unittest.TestCase):
    def test_build_generates_required_artifacts(self):
        with TemporaryDirectory() as temp_dir:
            summary = build("examples/good/minimal.yaml", temp_dir)
            out = Path(temp_dir)

            self.assertEqual(summary["records"], 1)
            for name in [
                "records.normalized.json",
                "zotero.csl.json",
                "evidence.json",
                "index.html",
                "summary.json",
            ]:
                self.assertTrue((out / name).exists(), name)

            normalized = json.loads((out / "records.normalized.json").read_text(encoding="utf-8"))
            self.assertEqual(normalized[0]["management"]["collections"][0], "AI Coding/Debugging")
            self.assertIn("missing_abstract", [w["code"] for w in normalized[0]["warnings"]])


if __name__ == "__main__":
    unittest.main()

