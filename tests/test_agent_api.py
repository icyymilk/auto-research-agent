from __future__ import annotations

from zotero_lit.agent_api.canonical import record_to_canonical
from zotero_lit.agent_api.capabilities import build_capabilities
from zotero_lit.agent_api.contracts import (
    SCHEMA_CAPABILITIES,
    SCHEMA_CANONICAL_PAPER,
    SCHEMA_AI_DUPLICATE_DECISION,
    SCHEMA_CURATION_POLICY,
    SCHEMA_CURATION_VERSION,
    SCHEMA_ENVELOPE,
    SCHEMA_HEALTH,
    SCHEMA_IDENTITY_RESOLUTION,
    SCHEMA_PROMOTION_PLAN,
    SCHEMA_PROMOTION_BUNDLE_RECEIPT,
    SCHEMA_RECEIPT,
    SCHEMA_WRITE_AUTHORIZATION,
    contract_schemas,
)
from zotero_lit.agent_api.envelope import artifact_hash, envelope_failed, envelope_succeeded
from zotero_lit.agent_api.errors import (
    AgentError,
    ErrorCode,
    exit_code_for,
    to_typed_error,
)
from zotero_lit.model import NormalizedRecord, WarningItem


def _record(
    *,
    record_id: str = "rec-1",
    zotero_key: str | None = None,
    title: str = "Some Paper",
    doi: str | None = None,
    url: str | None = None,
    year: object = None,
    creators: list[dict] | None = None,
    publication_title: str | None = None,
    conference_name: str | None = None,
    warnings: list[WarningItem] | None = None,
) -> NormalizedRecord:
    return NormalizedRecord(
        id=record_id,
        fact={
            "zotero_key": zotero_key,
            "title": title,
            "doi": doi,
            "url": url,
            "year": year,
            "creators": creators or [],
            "publication_title": publication_title,
            "conference_name": conference_name,
        },
        management={},
        warnings=warnings or [],
        field_sources={"title": "zotero"},
    )


def test_envelope_succeeded_shape() -> None:
    env = envelope_succeeded(operation="library.status", result={"counts": {"items": 3}})
    assert env.schema_version == SCHEMA_ENVELOPE
    assert env.operation == "library.status"
    assert env.status == "succeeded"
    assert env.side_effects == "none"
    assert env.errors == []
    assert env.result == {"counts": {"items": 3}}
    assert env.operation_id.startswith("op-")


def test_contract_schemas_include_write_authorization_and_bundle_receipt() -> None:
    schemas = contract_schemas()

    assert SCHEMA_WRITE_AUTHORIZATION in schemas
    assert SCHEMA_PROMOTION_BUNDLE_RECEIPT in schemas


def test_envelope_failed_shape() -> None:
    error = AgentError(ErrorCode.ZOTERO_UNAVAILABLE, "local api down")
    fail = envelope_failed(operation="identity.resolve", error=error)
    assert fail.status == "failed"
    assert fail.operation == "identity.resolve"
    assert len(fail.errors) == 1
    assert fail.errors[0].code == "ZOTERO_UNAVAILABLE"
    assert fail.errors[0].retryable is True
    assert fail.receipt is None
    assert fail.artifact_hash is None


def test_error_metadata_mapping() -> None:
    assert to_typed_error(AgentError(ErrorCode.ZOTERO_UNAVAILABLE, "down")).retryable is True
    assert to_typed_error(AgentError(ErrorCode.ZOTERO_UNAVAILABLE, "down")).safe_to_retry is True
    assert (
        to_typed_error(AgentError(ErrorCode.WRITE_VERIFICATION_FAILED, "verify")).side_effects_may_have_occurred
        is True
    )
    ambiguous = to_typed_error(AgentError(ErrorCode.WRITE_OUTCOME_AMBIGUOUS, "unconfirmed"))
    assert ambiguous.side_effects_may_have_occurred is True
    assert ambiguous.safe_to_retry is False
    assert ambiguous.retryable is False
    assert to_typed_error(AgentError(ErrorCode.IDENTITY_AMBIGUOUS, "ambiguous")).retryable is False
    assert (
        to_typed_error(AgentError(ErrorCode.INPUT_VALIDATION_ERROR, "bad input")).side_effects_may_have_occurred
        is False
    )


def test_exit_codes() -> None:
    assert exit_code_for(ErrorCode.ZOTERO_UNAVAILABLE) == 3
    assert exit_code_for(ErrorCode.INPUT_VALIDATION_ERROR) == 4
    assert exit_code_for(ErrorCode.STALE_APPROVAL) == 5
    assert exit_code_for(ErrorCode.WRITE_VERIFICATION_FAILED) == 6
    assert exit_code_for(ErrorCode.PAPER_NOT_FOUND) == 1


def test_artifact_hash_order_insensitive() -> None:
    left = {"a": 1, "b": [2, 3]}
    right = {"b": [2, 3], "a": 1}
    assert artifact_hash(left) == artifact_hash(right)
    assert artifact_hash({"a": 1}) != artifact_hash({"a": 2})


def test_record_to_canonical_in_library_with_arxiv() -> None:
    record = _record(
        record_id="rec-attn",
        zotero_key="KEY1",
        title="Attention Is All You Need",
        doi="10.48550/arXiv.1706.03762",
        url="https://arxiv.org/abs/1706.03762",
        year=2017,
        creators=[{"family": "Vaswani", "given": "Ashish"}],
        publication_title="arXiv",
    )
    canonical = record_to_canonical(record)
    assert canonical.schema_version == SCHEMA_CANONICAL_PAPER
    assert canonical.canonical_id == "rec-attn"
    assert canonical.identity.doi == "10.48550/arxiv.1706.03762"
    assert canonical.identity.arxiv_id == "1706.03762"
    assert canonical.identity.zotero_key == "KEY1"
    assert canonical.identity.normalized_title == "attention is all you need"
    assert canonical.title == "Attention Is All You Need"
    assert canonical.creators == ["Vaswani Ashish"]
    assert canonical.year == 2017
    assert canonical.venue == "arXiv"
    assert canonical.library_status == "in_library"
    assert canonical.source == "zotero"
    assert canonical.field_sources == {"title": "zotero"}


def test_record_to_canonical_unknown_when_no_key() -> None:
    record = _record(
        record_id="rec-ext",
        title="External Paper",
        year="2020",
        conference_name="NeurIPS",
        warnings=[WarningItem(code="missing_doi", message="no doi", field="doi")],
    )
    canonical = record_to_canonical(record)
    assert canonical.library_status == "unknown"
    assert canonical.source == "external"
    assert canonical.year == 2020
    assert canonical.venue == "NeurIPS"
    assert canonical.identity.doi is None
    assert canonical.identity.zotero_key is None
    assert canonical.warnings[0].code == "missing_doi"


def test_capabilities_listing() -> None:
    report = build_capabilities()
    ops = {op.operation: op for op in report.operations}
    assert {
        "capabilities",
        "health",
        "schema",
        "library.status",
        "identity.resolve",
        "promotion.preview",
        "promotion.apply",
        "promotion.verify",
    } <= set(ops)
    assert ops["promotion.preview"].write_mode == "preview"
    assert ops["promotion.apply"].available is True
    assert ops["promotion.apply"].write_mode == "applied"
    assert report.write_mode == "read_only"
    assert report.schema_versions["envelope"] == SCHEMA_ENVELOPE
    assert report.software_versions["zotero-lit"]


def test_contract_schemas_exported() -> None:
    schemas = contract_schemas()
    assert set(schemas) == {
        SCHEMA_ENVELOPE,
        SCHEMA_CANONICAL_PAPER,
        SCHEMA_AI_DUPLICATE_DECISION,
        SCHEMA_CURATION_POLICY,
        SCHEMA_CURATION_VERSION,
        SCHEMA_IDENTITY_RESOLUTION,
        SCHEMA_PROMOTION_PLAN,
        SCHEMA_PROMOTION_BUNDLE_RECEIPT,
        SCHEMA_RECEIPT,
        SCHEMA_WRITE_AUTHORIZATION,
        SCHEMA_CAPABILITIES,
        SCHEMA_HEALTH,
    }
    env_schema = schemas[SCHEMA_ENVELOPE]
    assert "properties" in env_schema
    assert "result" in env_schema["properties"]
    assert schemas[SCHEMA_PROMOTION_PLAN]["properties"]["artifact_hash"]
