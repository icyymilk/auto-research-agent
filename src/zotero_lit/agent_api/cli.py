"""PaperClean 精简只读 Agent CLI。

Zotero 写入仅由 ``paperclean-local-ingest`` 执行。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from ..zotero_local import LocalZoteroError
from .capabilities import build_capabilities
from .contracts import CandidatePaper, OperationEnvelope, contract_schemas
from .envelope import envelope_failed, envelope_succeeded, input_hash
from .errors import AgentError, ErrorCode, exit_code_for, raise_typed
from .health import run_health
from .identity import resolve_candidates
from .library import library_status, load_normalized_records


def _render(envelope: OperationEnvelope) -> str:
    return json.dumps(envelope.model_dump(mode="json", exclude_none=True), ensure_ascii=False, indent=2)


def _load_candidates(path: str | Path) -> list[CandidatePaper]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "cannot read candidates", context={"detail": str(error)})
    if isinstance(data, dict):
        data = data.get("candidates", data)
    if not isinstance(data, list):
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "candidates input must be a list or {candidates: [...]}")
    try:
        return [CandidatePaper.model_validate(item) for item in data]
    except ValidationError as error:
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "invalid candidate entry", context={"detail": error.errors()[:3]})


def _cmd_capabilities(_: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    report = build_capabilities()
    return envelope_succeeded(operation="capabilities", result=report.model_dump(mode="json")), 0


def _cmd_health(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    report = run_health(library_id=args.library_id, library_type=args.library_type, vault=args.vault)
    return envelope_succeeded(operation="health", result=report.model_dump(mode="json")), 0 if report.overall != "error" else 3


def _cmd_schema(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    schemas = contract_schemas()
    artifacts: list[str] = []
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        for name, schema in schemas.items():
            target = out / f"{name.replace('paperclean.', '').replace('.', '-')}.schema.json"
            target.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            artifacts.append(str(target))
    return envelope_succeeded(operation="schema", artifacts=artifacts, result=schemas), 0


def _cmd_library_status(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    try:
        result = library_status(
            library_id=args.library_id,
            library_type=args.library_type,
            collection=args.collection,
            limit=args.limit,
            include_papers=not args.no_papers,
        )
    except LocalZoteroError as error:
        raise_typed(ErrorCode.ZOTERO_UNAVAILABLE, "cannot read Zotero library", context={"detail": str(error)})
    return envelope_succeeded(operation="library.status", result=result), 0


def _cmd_identity(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    candidates = _load_candidates(args.input)
    try:
        records = load_normalized_records(
            library_id=args.library_id,
            library_type=args.library_type,
            collection=args.collection,
        )
    except LocalZoteroError as error:
        raise_typed(ErrorCode.ZOTERO_UNAVAILABLE, "cannot read Zotero library", context={"detail": str(error)})
    result = resolve_candidates(candidates, records)
    return envelope_succeeded(
        operation="identity.resolve",
        input_hash=input_hash([candidate.model_dump(mode="json") for candidate in candidates]),
        result=[item.model_dump(mode="json", exclude_none=True) for item in result],
    ), 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="paperclean", description="PaperClean read-only Agent Facade")
    sub = parser.add_subparsers(dest="operation", required=True)
    sub.add_parser("capabilities")
    health = sub.add_parser("health")
    health.add_argument("--vault", default=None)
    health.add_argument("--library-id", default="0")
    health.add_argument("--library-type", default="user")
    schema = sub.add_parser("schema")
    schema.add_argument("--out", default=None)
    library = sub.add_parser("library")
    library_sub = library.add_subparsers(dest="action", required=True)
    status = library_sub.add_parser("status")
    status.add_argument("--library-id", default="0")
    status.add_argument("--library-type", default="user")
    status.add_argument("--collection", default=None)
    status.add_argument("--limit", type=int, default=None)
    status.add_argument("--no-papers", action="store_true")
    identity = sub.add_parser("identity")
    identity_sub = identity.add_subparsers(dest="action", required=True)
    resolve = identity_sub.add_parser("resolve")
    resolve.add_argument("--input", required=True)
    resolve.add_argument("--library-id", default="0")
    resolve.add_argument("--library-type", default="user")
    resolve.add_argument("--collection", default=None)
    return parser


def _dispatch(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    if args.operation == "capabilities":
        return _cmd_capabilities(args)
    if args.operation == "health":
        return _cmd_health(args)
    if args.operation == "schema":
        return _cmd_schema(args)
    if args.operation == "library":
        return _cmd_library_status(args)
    if args.operation == "identity":
        return _cmd_identity(args)
    raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, f"unknown operation: {args.operation}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        envelope, code = _dispatch(args)
    except AgentError as error:
        envelope = envelope_failed(operation=args.operation, error=error)
        code = exit_code_for(error.code)
    except Exception as error:
        envelope = envelope_failed(operation=args.operation, error=AgentError(ErrorCode.INTERNAL_ERROR, str(error)))
        code = 1
    print(_render(envelope))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
