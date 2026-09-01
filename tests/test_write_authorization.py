from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from zotero_lit.agent_api.authorization import validate_write_authorization
from zotero_lit.agent_api.contracts import (
    AuthorizationTarget,
    CandidatePaper,
    WriteAuthorization,
)
from zotero_lit.agent_api.errors import AgentError, ErrorCode
from zotero_lit.agent_api.promotion import promotion_preview


def _plan():
    return promotion_preview(
        [CandidatePaper(candidate_id="c1", title="New paper", doi="10.1/new")],
        library_id="0",
        library_type="user",
        records=[],
    )


def _authorization(plan, **updates) -> WriteAuthorization:
    now = datetime.now(timezone.utc)
    payload = {
        "authorization_id": "auth-1",
        "plan_operation_id": plan.operation_id,
        "artifact_hash": plan.artifact_hash,
        "target": AuthorizationTarget(library_type="user", library_id="0", vault=None),
        "allowed_actions": ["create"],
        "idempotency_key": "idem-1",
        "approved_by": "researcher",
        "issued_at": now,
        "expires_at": now + timedelta(minutes=15),
    }
    payload.update(updates)
    return WriteAuthorization(**payload)


def test_valid_authorization_binds_exact_plan() -> None:
    plan = _plan()
    authorization = _authorization(plan)

    validate_write_authorization(plan, authorization)


@pytest.mark.parametrize(
    ("updates", "message"),
    [
        ({"plan_operation_id": "op-other"}, "operation"),
        ({"artifact_hash": "stale"}, "artifact hash"),
        ({"target": AuthorizationTarget(library_type="group", library_id="0")}, "target"),
        ({"allowed_actions": []}, "actions"),
    ],
)
def test_tampered_authorization_is_rejected_before_writes(updates, message) -> None:
    plan = _plan()

    with pytest.raises(AgentError, match=message) as caught:
        validate_write_authorization(plan, _authorization(plan, **updates))

    assert caught.value.code is ErrorCode.STALE_APPROVAL


def test_expired_authorization_is_rejected_before_writes() -> None:
    plan = _plan()
    now = datetime.now(timezone.utc)
    authorization = _authorization(
        plan,
        issued_at=now - timedelta(hours=2),
        expires_at=now - timedelta(hours=1),
    )

    with pytest.raises(AgentError, match="expired") as caught:
        validate_write_authorization(plan, authorization, now=now)

    assert caught.value.code is ErrorCode.STALE_APPROVAL


def test_expired_authorization_can_still_bind_post_write_verification() -> None:
    plan = _plan()
    now = datetime.now(timezone.utc)
    authorization = _authorization(
        plan,
        issued_at=now - timedelta(hours=2),
        expires_at=now - timedelta(hours=1),
    )

    validate_write_authorization(plan, authorization, now=now, require_unexpired=False)
