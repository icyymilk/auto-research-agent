from __future__ import annotations

from pathlib import Path

import pytest

from zotero_lit.deep_reading_sync import (
    DeepReadingSyncError,
    apply_deep_reading_sync,
    plan_deep_reading_sync,
    verify_deep_reading_sync,
)


def test_deep_reading_sync_preserves_human_region_and_is_idempotent(tmp_path: Path) -> None:
    source = tmp_path / "research" / "batch"
    images = source / "images"
    images.mkdir(parents=True)
    (source / "README.md").write_text(
        "---\ntype: deep-reading-batch\nvault_filename: 00 index.md\n---\n\n"
        "# Index\n\n[[Paper|Paper]]\n"
    )
    (source / "Paper.md").write_text(
        "---\ntype: paper-deep-reading\npaper_id: p1\nzotero_key: ABCD1234\n"
        "venue: TestConf 2026\nyear: 2026\npublication_status: published\n"
        "vault_filename: paper.md\n---\n\n# Paper\n\n![Figure](images/figure.png)\n"
    )
    (images / "figure.png").write_bytes(b"PNG")
    vault = tmp_path / "vault"
    vault.mkdir()
    preview = plan_deep_reading_sync(
        source,
        vault,
        vault_relative_dir="10 topic/readings/batch",
        resource_relative_dir="90 resources/batch",
    )
    assert preview["counts"]["add"] == 2
    applied = apply_deep_reading_sync(
        source,
        vault,
        vault_relative_dir="10 topic/readings/batch",
        resource_relative_dir="90 resources/batch",
        expected_artifact_hash=preview["artifact_hash"],
    )
    assert applied["verification"]["verified"] is True
    paper = vault / "10 topic/readings/batch/paper.md"
    content = paper.read_text()
    content = content.replace("<!-- zotero-lit:human:start -->\n", "<!-- zotero-lit:human:start -->\nkeep me\n")
    paper.write_text(content)
    preview2 = plan_deep_reading_sync(
        source,
        vault,
        vault_relative_dir="10 topic/readings/batch",
        resource_relative_dir="90 resources/batch",
    )
    assert preview2["counts"]["skip"] == 2
    assert "keep me" in preview2["_plan"].actions[1].content
    assert verify_deep_reading_sync(
        source,
        vault,
        vault_relative_dir="10 topic/readings/batch",
        resource_relative_dir="90 resources/batch",
    )["verified"] is True


def test_deep_reading_asset_update_requires_exact_target_hash(tmp_path: Path) -> None:
    source = tmp_path / "research" / "batch"
    images = source / "images"
    images.mkdir(parents=True)
    (source / "README.md").write_text(
        "---\ntype: deep-reading-batch\nvault_filename: 00 index.md\n---\n\n# Index\n"
    )
    image = images / "figure.png"
    image.write_bytes(b"old")
    vault = tmp_path / "vault"
    vault.mkdir()
    options = {
        "vault_relative_dir": "10 topic/readings/batch",
        "resource_relative_dir": "90 resources/batch",
    }
    first = plan_deep_reading_sync(source, vault, **options)
    apply_deep_reading_sync(
        source,
        vault,
        expected_artifact_hash=first["artifact_hash"],
        **options,
    )

    image.write_bytes(b"new")
    changed = plan_deep_reading_sync(source, vault, **options)
    asset = changed["asset_actions"][0]
    assert asset["action"] == "conflict"
    assert asset["target_sha256"]
    with pytest.raises(DeepReadingSyncError, match="preview contains conflicts"):
        apply_deep_reading_sync(
            source,
            vault,
            expected_artifact_hash=changed["artifact_hash"],
            **options,
        )

    applied = apply_deep_reading_sync(
        source,
        vault,
        expected_artifact_hash=changed["artifact_hash"],
        expected_target_hashes={asset["target"]: asset["target_sha256"]},
        **options,
    )
    assert applied["asset_actions"][0]["action"] == "update"
    assert applied["verification"]["verified"] is True
    assert (vault / asset["target"]).read_bytes() == b"new"
