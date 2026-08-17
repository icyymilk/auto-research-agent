from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from zotero_lit.build import build, main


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
                "obsidian",
            ]:
                self.assertTrue((out / name).exists(), name)

            normalized = json.loads((out / "records.normalized.json").read_text(encoding="utf-8"))
            self.assertEqual(normalized[0]["management"]["collections"][0], "AI Coding/Debugging")
            self.assertIn("missing_abstract", [w["code"] for w in normalized[0]["warnings"]])
            self.assertEqual(summary["obsidian"]["notes"], 1)
            self.assertEqual(summary["obsidian"]["topics"], 2)
            self.assertEqual(summary["obsidian"]["graph_color_groups"], 6)
            self.assertEqual(summary["obsidian"]["sync"]["add"], 4)
            self.assertTrue(summary["obsidian"]["applied"])
            self.assertTrue((out / "obsidian" / "00 首页" / "文献知识库.md").exists())
            self.assertTrue((out / "obsidian" / ".zotero-lit" / "manifest.json").exists())
            # canvas 路线已废弃，不应再生成 90 地图/*.canvas
            self.assertFalse((out / "obsidian" / "90 地图").exists())


if __name__ == "__main__":
    unittest.main()


def test_build_cli_returns_nonzero_when_obsidian_has_conflict(tmp_path: Path, capsys):
    out = tmp_path / "dist"
    assert main(["examples/good/minimal.yaml", "--out", str(out)]) == 0
    capsys.readouterr()
    paper = next((out / "obsidian" / "10 文献").glob("*.md"))
    paper.write_text(
        paper.read_text(encoding="utf-8").replace(
            "缺失；系统没有自动补写。",
            "tampered generated content",
        ),
        encoding="utf-8",
    )

    assert main(["examples/good/minimal.yaml", "--out", str(out)]) == 1
    summary = json.loads(capsys.readouterr().out)
    assert summary["obsidian"]["sync"]["conflict"] == 1
    assert summary["obsidian"]["applied"] is False
