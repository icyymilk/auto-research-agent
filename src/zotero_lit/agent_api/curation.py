"""AI 判重结果的确定性校验、PromotionPlan 消歧与版本归档。"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .contracts import (
    AIDuplicateDecision,
    CurationPolicy,
    CurationVersion,
    PromotionItem,
    PromotionPlan,
    VaultDiff,
    ZoteroDiff,
)
from .envelope import artifact_hash, input_hash, new_operation_id
from .errors import ErrorCode, raise_typed


def load_ai_decisions(path: str | Path) -> list[AIDuplicateDecision]:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            payload = payload.get("decisions")
        if not isinstance(payload, list):
            raise ValueError("decisions must be a list or {decisions: [...]}")
        return [AIDuplicateDecision.model_validate(item) for item in payload]
    except (OSError, ValueError, ValidationError) as error:
        raise_typed(
            ErrorCode.INPUT_VALIDATION_ERROR,
            "cannot read AI duplicate decisions",
            context={"detail": str(error)},
        )


def _resolved_hash_content(plan: PromotionPlan) -> dict[str, Any]:
    return {
        "schema_version": plan.schema_version,
        "operation": plan.operation,
        "target": plan.target.model_dump(mode="json", exclude_none=True),
        "items": [item.model_dump(mode="json", exclude_none=True) for item in plan.items],
        "stats": plan.stats,
    }


def resolve_promotion_plan(
    plan: PromotionPlan,
    decisions: list[AIDuplicateDecision],
) -> PromotionPlan:
    conflict_ids = {item.candidate_id for item in plan.items if item.action == "conflict"}
    decision_by_id = {decision.candidate_id: decision for decision in decisions}
    if len(decision_by_id) != len(decisions):
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "AI decisions contain duplicate candidate ids")
    if set(decision_by_id) != conflict_ids:
        raise_typed(
            ErrorCode.INPUT_VALIDATION_ERROR,
            "AI decisions must cover exactly the ambiguous candidates",
            context={
                "missing": sorted(conflict_ids - set(decision_by_id)),
                "extra": sorted(set(decision_by_id) - conflict_ids),
            },
        )
    candidates = {candidate.candidate_id: candidate for candidate in plan.target.candidates}
    resolved_items: list[PromotionItem] = []
    for item in plan.items:
        if item.action != "conflict":
            resolved_items.append(item)
            continue
        decision = decision_by_id[item.candidate_id]
        candidate = candidates[item.candidate_id]
        ai_evidence = {
            "signal": "ai_duplicate_judgment",
            "decision": decision.decision,
            "confidence": decision.confidence,
            "rationale": decision.rationale,
            "evidence": decision.evidence,
            "decided_by": decision.decided_by,
            "decided_at": decision.decided_at.isoformat(),
        }
        evidence = [*item.evidence, ai_evidence]
        if decision.decision == "reuse_existing":
            key = str(decision.matched_zotero_key)
            allowed_keys = {
                str(option)
                for entry in item.evidence
                if entry.get("signal") == "identity_conflict_options"
                for conflict in entry.get("conflicts", [])
                for option in conflict.get("library_keys", [])
            }
            if key not in allowed_keys:
                raise_typed(
                    ErrorCode.INPUT_VALIDATION_ERROR,
                    "AI reuse decision must select one of the ambiguous Zotero items",
                    context={"candidate_id": item.candidate_id, "selected": key, "allowed": sorted(allowed_keys)},
                )
            resolved_items.append(
                PromotionItem(
                    candidate_id=item.candidate_id,
                    canonical_id=f"zotero:{key}",
                    action="skip",
                    library_status="in_library",
                    matched_zotero_key=key,
                    zotero_diff=ZoteroDiff(
                        action="skip",
                        zotero_key=key,
                        reason="AI judged candidate to be an existing item; preserve existing facts",
                    ),
                    vault_diff=VaultDiff(action="skip", reason="reuse existing paper identity"),
                    evidence=evidence,
                )
            )
        else:
            payload_fields = []
            if candidate.doi:
                payload_fields.append("DOI")
            if candidate.venue:
                payload_fields.append("publicationTitle")
            resolved_items.append(
                PromotionItem(
                    candidate_id=item.candidate_id,
                    canonical_id=item.canonical_id,
                    action="create",
                    library_status="not_in_library",
                    zotero_diff=ZoteroDiff(
                        action="create",
                        payload_fields=payload_fields,
                        reason="AI judged candidate to be a distinct paper",
                    ),
                    vault_diff=VaultDiff(action="create", path=item.vault_diff.path, reason="new paper note"),
                    evidence=evidence,
                )
            )
    stats: dict[str, int] = {}
    for item in resolved_items:
        stats[item.action] = stats.get(item.action, 0) + 1
    resolved = PromotionPlan(
        operation_id=new_operation_id(),
        input_hash=input_hash(
            {
                "source_plan_hash": plan.artifact_hash,
                "decisions": [decision.model_dump(mode="json") for decision in decisions],
            }
        ),
        artifact_hash="",
        target=plan.target,
        items=resolved_items,
        stats=stats,
        warnings=[warning for warning in plan.warnings if warning.code != "identity_ambiguous"],
    )
    resolved.artifact_hash = artifact_hash(_resolved_hash_content(resolved))
    return resolved


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def load_latest_curation_version(archive_dir: str | Path) -> CurationVersion | None:
    archive = Path(archive_dir)
    pointer = archive / "latest.json"
    if not pointer.exists():
        return None
    try:
        latest = json.loads(pointer.read_text(encoding="utf-8"))
        version_path = archive / str(latest["path"])
        return CurationVersion.model_validate_json(version_path.read_text(encoding="utf-8"))
    except (OSError, KeyError, ValueError, ValidationError) as error:
        raise_typed(
            ErrorCode.INPUT_VALIDATION_ERROR,
            "cannot read latest curation version",
            context={"detail": str(error)},
        )


def archive_curation_version(
    resolved_plan: PromotionPlan,
    decisions: list[AIDuplicateDecision],
    archive_dir: str | Path,
    *,
    source_plan_hash: str,
    policy: CurationPolicy | None = None,
    outcome: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> CurationVersion:
    archive = Path(archive_dir)
    previous = load_latest_curation_version(archive)
    version_number = 1 if previous is None else previous.version + 1
    version = CurationVersion(
        version=version_number,
        previous_version=previous.version if previous else None,
        created_at=now or datetime.now(timezone.utc),
        source_plan_hash=source_plan_hash,
        resolved_plan=resolved_plan,
        decisions=decisions,
        policy=policy or CurationPolicy(),
        outcome=outcome,
    )
    relative = Path("versions") / f"v{version_number:04d}.json"
    target = archive / relative
    if target.exists():
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "curation version already exists")
    _atomic_json(target, version.model_dump(mode="json"))
    _atomic_json(
        archive / "latest.json",
        {"schema_version": "paperclean.curation-latest.v1", "version": version_number, "path": str(relative)},
    )
    return version
