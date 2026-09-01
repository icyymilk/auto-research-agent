from __future__ import annotations

from datetime import datetime, timezone
import json

import pytest
from pydantic import ValidationError

from zotero_lit.agent_api.contracts import AIDuplicateDecision, CandidatePaper
from zotero_lit.agent_api.cli import main
from zotero_lit.agent_api.curation import (
    archive_curation_version,
    load_latest_curation_version,
    resolve_promotion_plan,
)
from zotero_lit.agent_api.errors import AgentError
from zotero_lit.agent_api.promotion import promotion_preview
from zotero_lit.model import NormalizedRecord


def _record(key: str, doi: str) -> NormalizedRecord:
    return NormalizedRecord(
        id=f"rec-{key}",
        fact={
            "zotero_key": key,
            "title": "Same Paper",
            "doi": doi,
            "creators": [{"family": "Lee", "given": "M"}],
            "publication_title": "Venue",
        },
        management={},
    )


def _conflict_plan():
    candidate = CandidatePaper(
        candidate_id="candidate-1",
        title="Same Paper",
        doi="10.1/candidate",
        venue="Venue",
        creators=[{"family": "Lee", "given": "M"}],
    )
    return promotion_preview([candidate], records=[_record("KEY1", "10.1/library")])


def _decision(kind: str = "reuse_existing") -> AIDuplicateDecision:
    return AIDuplicateDecision(
        candidate_id="candidate-1",
        decision=kind,
        matched_zotero_key="KEY1" if kind == "reuse_existing" else None,
        confidence=0.93,
        rationale="Title, authors and abstract describe the same work.",
        evidence=["same title", "same authors"],
        decided_by="codex",
        decided_at=datetime(2026, 9, 1, tzinfo=timezone.utc),
    )


def test_reuse_decision_resolves_conflict_and_preserves_ai_evidence() -> None:
    plan = _conflict_plan()

    resolved = resolve_promotion_plan(plan, [_decision()])

    assert resolved.items[0].action == "skip"
    assert resolved.items[0].matched_zotero_key == "KEY1"
    assert resolved.items[0].evidence[-1]["signal"] == "ai_duplicate_judgment"
    assert resolved.stats == {"skip": 1}
    assert resolved.artifact_hash != plan.artifact_hash


def test_create_decision_resolves_conflict_as_new_paper() -> None:
    resolved = resolve_promotion_plan(_conflict_plan(), [_decision("create_new")])

    assert resolved.items[0].action == "create"
    assert resolved.items[0].matched_zotero_key is None
    assert resolved.stats == {"create": 1}


def test_ai_decisions_must_cover_exactly_all_conflicts() -> None:
    with pytest.raises(AgentError, match="exactly"):
        resolve_promotion_plan(_conflict_plan(), [])


def test_reuse_decision_requires_existing_key() -> None:
    with pytest.raises(ValidationError, match="matched_zotero_key"):
        AIDuplicateDecision(
            candidate_id="candidate-1",
            decision="reuse_existing",
            confidence=0.9,
            rationale="same",
            decided_by="codex",
            decided_at=datetime.now(timezone.utc),
        )


def test_reuse_decision_must_choose_one_of_the_ambiguous_items() -> None:
    decision = _decision().model_copy(update={"matched_zotero_key": "UNRELATED"})

    with pytest.raises(AgentError, match="ambiguous Zotero items"):
        resolve_promotion_plan(_conflict_plan(), [decision])


def test_curation_archive_links_versions_and_loads_latest(tmp_path) -> None:
    source = _conflict_plan()
    decision = _decision()
    resolved = resolve_promotion_plan(source, [decision])

    first = archive_curation_version(
        resolved,
        [decision],
        tmp_path,
        source_plan_hash=source.artifact_hash,
    )
    second = archive_curation_version(
        resolved,
        [decision],
        tmp_path,
        source_plan_hash=source.artifact_hash,
    )
    latest = load_latest_curation_version(tmp_path)

    assert first.version == 1
    assert first.previous_version is None
    assert second.version == 2
    assert second.previous_version == 1
    assert latest == second
    assert (tmp_path / "versions" / "v0001.json").exists()
    assert (tmp_path / "versions" / "v0002.json").exists()


def test_cli_resolves_ai_decisions_and_archives_version(tmp_path, capsys) -> None:
    plan = _conflict_plan()
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    decisions_path = tmp_path / "decisions.json"
    decisions_path.write_text(
        json.dumps({"decisions": [_decision().model_dump(mode="json")]}, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    archive = tmp_path / "curation"
    out = tmp_path / "resolved.json"

    assert main(
        [
            "curation", "resolve",
            "--plan", str(plan_path),
            "--decisions", str(decisions_path),
            "--archive", str(archive),
            "--out", str(out),
        ]
    ) == 0
    envelope = json.loads(capsys.readouterr().out)

    assert envelope["operation"] == "curation.resolve"
    assert envelope["result"]["version"] == 1
    assert envelope["result"]["resolved_plan"]["stats"] == {"skip": 1}
    assert out.exists()
    assert (archive / "latest.json").exists()
