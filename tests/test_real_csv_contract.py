import json
from pathlib import Path
from tempfile import TemporaryDirectory

from zotero_lit.build import build


def test_real_zotero_csv_builds_without_modifying_source():
    # 我的文库.csv 已封存为 archives/ 冻结基线（主工作流走 Zotero key 读入）。
    source = Path("archives/我的文库.csv")
    if not source.exists():
        return

    before_size = source.stat().st_size
    with TemporaryDirectory() as temp_dir:
        summary = build(source, temp_dir)
        evidence = json.loads((Path(temp_dir) / "evidence.json").read_text(encoding="utf-8"))

    assert source.stat().st_size == before_size
    assert summary["input"]["format"] == "csv"
    assert summary["records"] > 100
    assert summary["errors"] == 0
    assert "missing_topics" in summary["warning_counts"]
    assert "summary_suggestion" in summary["ai_suggestion_counts"]
    assert "Link Attachments" in summary["input"]["unmapped_columns"]
    assert summary["input"]["column_mapping"]["Editor"] == "editors"
    assert "Editor" not in summary["input"]["unmapped_columns"]
    assert evidence["input"]["missing_core_columns"] == []
