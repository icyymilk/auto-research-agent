"""``paperclean`` Agent CLI：所有操作统一输出 OperationEnvelope JSON。

退出码约定：0=ok、3=Zotero 不可用、4=输入校验失败、5=审批失效、
6=写验证失败、1=其它失败。与 ``build`` 的 0/1/3 对齐。
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from ..zotero_local import LocalZoteroError
from ..zotero_sync import ZoteroSyncClient
from .authorization import (
    build_promotion_bundle_receipt,
    load_operation_receipt,
    load_write_authorization,
    validate_write_authorization,
)
from .capabilities import build_capabilities
from .contracts import (
    OperationEnvelope,
    PromotionPlan,
    contract_schemas,
)
from .curation import archive_curation_version, load_ai_decisions, resolve_promotion_plan
from .envelope import envelope_failed, envelope_succeeded, input_hash
from .errors import AgentError, ErrorCode, exit_code_for, raise_typed
from .health import run_health
from .identity import resolve_candidates
from .library import library_status, load_normalized_records
from .promotion import (
    load_candidates,
    promotion_apply,
    promotion_preview,
    promotion_verify,
)


def _render(envelope: OperationEnvelope) -> str:
    return json.dumps(envelope.model_dump(mode="json", exclude_none=True), ensure_ascii=False, indent=2)


def _norm_library_type(value: str | None) -> str:
    """把 user/user-library 与 group/group-library 等别名归一到单一值用于目标比较。"""
    normalized = (value or "").strip().lower()
    if normalized in ("group", "groups", "group-library"):
        return "group"
    if normalized in ("user", "users", "user-library"):
        return "user"
    return normalized


def _check_plan_target(args: argparse.Namespace, plan: PromotionPlan, *, operation: str) -> None:
    """promotion apply/verify 的库目标必须与 plan.target 一致，禁止覆盖写目标。

    审批 hash 绑定的是 plan.target 的 Diff；若允许 CLI 覆盖实际写入库，会出现
    "审批 A 库的 Diff 却写入 B 库"的目标篡改，故目标不一致直接拒绝。
    """
    requested_id = str(args.library_id or plan.target.library_id)
    requested_type = args.library_type or plan.target.library_type
    if requested_id != str(plan.target.library_id) or _norm_library_type(requested_type) != _norm_library_type(
        plan.target.library_type
    ):
        raise_typed(
            ErrorCode.INPUT_VALIDATION_ERROR,
            f"{operation} library target must match the plan target",
            context={
                "requested": f"zotero:{requested_type}/{requested_id}",
                "plan_target": f"zotero:{plan.target.library_type}/{plan.target.library_id}",
            },
        )


def _cmd_capabilities(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    report = build_capabilities()
    envelope = envelope_succeeded(
        operation="capabilities",
        result=report.model_dump(mode="json", exclude_none=True),
    )
    return envelope, 0


def _cmd_health(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    report = run_health(
        library_id=args.library_id,
        library_type=args.library_type,
        vault=args.vault,
    )
    envelope = envelope_succeeded(
        operation="health",
        result=report.model_dump(mode="json", exclude_none=True),
    )
    return envelope, 0 if report.overall == "ok" else 3 if report.overall == "error" else 0


def _cmd_schema(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    schemas = contract_schemas()
    artifacts: list[str] = []
    if args.out:
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, schema in schemas.items():
            short = name.replace("paperclean.", "").replace(".", "-")
            target = out_dir / f"{short}.schema.json"
            target.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            artifacts.append(str(target))
    envelope = envelope_succeeded(
        operation="schema",
        artifacts=artifacts,
        result=schemas,
    )
    return envelope, 0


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
    envelope = envelope_succeeded(
        operation="library.status",
        result=result,
    )
    return envelope, 0


def _load_library_records(args: argparse.Namespace) -> list[Any]:
    try:
        return load_normalized_records(
            library_id=args.library_id,
            library_type=args.library_type,
            collection=args.collection,
        )
    except LocalZoteroError as error:
        raise_typed(ErrorCode.ZOTERO_UNAVAILABLE, "cannot read Zotero library", context={"detail": str(error)})


def _cmd_identity_resolve(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    candidates = load_candidates(args.input)
    records = _load_library_records(args)
    resolutions = resolve_candidates(candidates, records)
    envelope = envelope_succeeded(
        operation="identity.resolve",
        input_hash=input_hash([candidate.model_dump(mode="json") for candidate in candidates]),
        result=[resolution.model_dump(mode="json", exclude_none=True) for resolution in resolutions],
    )
    return envelope, 0


def _cmd_promotion_preview(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    candidates = load_candidates(args.input)
    plan = promotion_preview(
        candidates,
        library_id=args.library_id,
        library_type=args.library_type,
        collection=args.collection,
        vault=args.vault,
    )
    artifacts: list[str] = []
    if args.out:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(plan.model_dump_json(indent=2) + "\n", encoding="utf-8")
        artifacts.append(str(target))
    envelope = envelope_succeeded(
        operation="promotion.preview",
        operation_id=plan.operation_id,
        input_hash=plan.input_hash,
        artifact_hash=plan.artifact_hash,
        side_effects="preview",
        artifacts=artifacts,
        result=plan.model_dump(mode="json", exclude_none=True),
        warnings=plan.warnings,
    )
    return envelope, 0


def _cmd_promotion_apply(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    try:
        plan = PromotionPlan(**json.loads(Path(args.plan).read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "cannot read promotion plan", context={"detail": str(error)})
    _check_plan_target(args, plan, operation="promotion.apply")
    if args.authorization:
        if args.approved_hash or args.idempotency_key:
            raise_typed(
                ErrorCode.INPUT_VALIDATION_ERROR,
                "use either --authorization or legacy approval arguments, not both",
            )
        authorization = load_write_authorization(args.authorization)
        validate_write_authorization(plan, authorization)
        approved_hash = authorization.artifact_hash
        idempotency_key = authorization.idempotency_key
    else:
        if not args.approved_hash or not args.idempotency_key:
            raise_typed(
                ErrorCode.INPUT_VALIDATION_ERROR,
                "promotion.apply requires --authorization or both --approved-hash and --idempotency-key",
            )
        approved_hash = args.approved_hash
        idempotency_key = args.idempotency_key
    has_writes = any(item.action in ("create", "update") for item in plan.items)
    api_key = args.api_key or os.environ.get("ZOTERO_API_KEY")
    if has_writes and not api_key:
        raise_typed(
            ErrorCode.ZOTERO_UNAVAILABLE,
            "promotion.apply needs ZOTERO_API_KEY (--api-key or env) for create/update actions",
        )
    client = ZoteroSyncClient(
        library_id=plan.target.library_id,
        library_type=plan.target.library_type,
        api_key=api_key or "",
    ) if api_key else None
    receipt = promotion_apply(
        plan,
        approved_artifact_hash=approved_hash,
        idempotency_key=idempotency_key,
        zotero_client=client,
        rollback_out=args.rollback_out,
    )
    artifacts: list[str] = []
    if args.out:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(receipt.model_dump_json(indent=2) + "\n", encoding="utf-8")
        artifacts.append(str(target))
    envelope = envelope_succeeded(
        operation="promotion.apply",
        operation_id=receipt.operation_id,
        artifact_hash=receipt.approved_artifact_hash,
        side_effects="applied",
        artifacts=artifacts,
        result=receipt.result_summary,
        receipt=receipt,
    )
    return envelope, 0


def _cmd_promotion_verify(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    try:
        plan = PromotionPlan(**json.loads(Path(args.plan).read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "cannot read promotion plan", context={"detail": str(error)})
    _check_plan_target(args, plan, operation="promotion.verify")
    summary = promotion_verify(plan)
    envelope = envelope_succeeded(
        operation="promotion.verify",
        result=summary,
    )
    return envelope, 0


def _cmd_promotion_finalize(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    try:
        plan = PromotionPlan(**json.loads(Path(args.plan).read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "cannot read promotion plan", context={"detail": str(error)})
    authorization = load_write_authorization(args.authorization)
    # finalize 是副作用后的恢复/核验步骤；授权过期不得阻断 verify，但仍校验所有绑定字段。
    validate_write_authorization(plan, authorization, require_unexpired=False)
    apply_receipt = load_operation_receipt(args.apply_receipt)
    summary = promotion_verify(plan)
    bundle = build_promotion_bundle_receipt(plan, authorization, apply_receipt, summary)
    envelope = envelope_succeeded(
        operation="promotion.finalize",
        operation_id=apply_receipt.operation_id,
        artifact_hash=plan.artifact_hash,
        result=bundle.model_dump(mode="json", exclude_none=True),
    )
    return envelope, 0


def _cmd_curation_resolve(args: argparse.Namespace) -> tuple[OperationEnvelope, int]:
    try:
        plan = PromotionPlan.model_validate_json(Path(args.plan).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, "cannot read promotion plan", context={"detail": str(error)})
    decisions = load_ai_decisions(args.decisions)
    resolved = resolve_promotion_plan(plan, decisions)
    version = archive_curation_version(
        resolved,
        decisions,
        args.archive,
        source_plan_hash=plan.artifact_hash,
    )
    artifacts = [str(Path(args.archive) / "versions" / f"v{version.version:04d}.json")]
    if args.out:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(resolved.model_dump_json(indent=2) + "\n", encoding="utf-8")
        artifacts.append(str(target))
    return (
        envelope_succeeded(
            operation="curation.resolve",
            operation_id=resolved.operation_id,
            input_hash=resolved.input_hash,
            artifact_hash=resolved.artifact_hash,
            side_effects="preview",
            artifacts=artifacts,
            result=version.model_dump(mode="json", exclude_none=True),
        ),
        0,
    )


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
        return _cmd_identity_resolve(args)
    if args.operation == "promotion":
        action = getattr(args, "action", None)
        if action == "preview":
            return _cmd_promotion_preview(args)
        if action == "apply":
            return _cmd_promotion_apply(args)
        if action == "verify":
            return _cmd_promotion_verify(args)
        if action == "finalize":
            return _cmd_promotion_finalize(args)
    if args.operation == "curation" and getattr(args, "action", None) == "resolve":
        return _cmd_curation_resolve(args)
    raise_typed(ErrorCode.INPUT_VALIDATION_ERROR, f"unknown operation: {args.operation}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="paperclean", description="PaperClean Agent Facade")
    sub = parser.add_subparsers(dest="operation", required=True)

    sub.add_parser("capabilities", help="列出当前支持的 Agent 操作与版本")

    parser_health = sub.add_parser("health", help="探测 Zotero/Vault/DeepSeek 健康状态")
    parser_health.add_argument("--vault", default=None)
    parser_health.add_argument("--library-id", default="0")
    parser_health.add_argument("--library-type", default="user")

    parser_schema = sub.add_parser("schema", help="导出数据契约 JSON Schema")
    parser_schema.add_argument("--out", default=None)

    parser_library = sub.add_parser("library", help="只读库查询")
    library_sub = parser_library.add_subparsers(dest="action", required=True)
    parser_library_status = library_sub.add_parser("status", help="库计数与 CanonicalPaper 投影")
    parser_library_status.add_argument("--library-id", default="0")
    parser_library_status.add_argument("--library-type", default="user")
    parser_library_status.add_argument("--collection", default=None)
    parser_library_status.add_argument("--limit", type=int, default=None)
    parser_library_status.add_argument("--no-papers", action="store_true")

    parser_identity = sub.add_parser("identity", help="canonical identity 与查重")
    identity_sub = parser_identity.add_subparsers(dest="action", required=True)
    parser_identity_resolve = identity_sub.add_parser("resolve", help="候选与 Zotero 库做身份匹配")
    parser_identity_resolve.add_argument("--input", required=True)
    parser_identity_resolve.add_argument("--library-id", default="0")
    parser_identity_resolve.add_argument("--library-type", default="user")
    parser_identity_resolve.add_argument("--collection", default=None)

    parser_promotion = sub.add_parser("promotion", help="候选 → 联合 Diff → 审批 → apply → verify")
    promotion_sub = parser_promotion.add_subparsers(dest="action", required=True)
    parser_preview = promotion_sub.add_parser("preview", help="生成 Zotero/Vault 联合 Diff 与 artifact_hash")
    parser_preview.add_argument("--input", required=True)
    parser_preview.add_argument("--library-id", default="0")
    parser_preview.add_argument("--library-type", default="user")
    parser_preview.add_argument("--collection", default=None)
    parser_preview.add_argument("--vault", default=None)
    parser_preview.add_argument("--out", default=None)

    parser_apply = promotion_sub.add_parser("apply", help="针对已审批 Diff 执行写入")
    parser_apply.add_argument("--plan", required=True)
    parser_apply.add_argument("--authorization", default=None)
    parser_apply.add_argument("--approved-hash", default=None)
    parser_apply.add_argument("--idempotency-key", default=None)
    parser_apply.add_argument("--library-id", default=None)
    parser_apply.add_argument("--library-type", default=None)
    parser_apply.add_argument("--api-key", default=None)
    parser_apply.add_argument("--rollback-out", default=None)
    parser_apply.add_argument("--out", default=None)

    parser_verify = promotion_sub.add_parser("verify", help="重读库验证写入结果")
    parser_verify.add_argument("--plan", required=True)
    parser_verify.add_argument("--library-id", default=None)
    parser_verify.add_argument("--library-type", default=None)

    parser_finalize = promotion_sub.add_parser("finalize", help="验证 apply 并生成联合 PromotionBundleReceipt")
    parser_finalize.add_argument("--plan", required=True)
    parser_finalize.add_argument("--authorization", required=True)
    parser_finalize.add_argument("--apply-receipt", required=True)

    parser_curation = sub.add_parser("curation", help="AI 判重消歧与整理方案版本归档")
    curation_sub = parser_curation.add_subparsers(dest="action", required=True)
    parser_curation_resolve = curation_sub.add_parser("resolve", help="应用 AI 判重决定并保存新版方案")
    parser_curation_resolve.add_argument("--plan", required=True)
    parser_curation_resolve.add_argument("--decisions", required=True)
    parser_curation_resolve.add_argument("--archive", required=True)
    parser_curation_resolve.add_argument("--out", default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    operation = getattr(args, "operation", "capabilities")
    try:
        envelope, exit_code = _dispatch(args)
    except AgentError as error:
        envelope = envelope_failed(operation=operation, error=error)
        exit_code = exit_code_for(error.code)
    except Exception as error:  # pragma: no cover - defensive boundary
        envelope = envelope_failed(
            operation=operation,
            error=AgentError(ErrorCode.INTERNAL_ERROR, str(error)),
        )
        exit_code = 1
    print(_render(envelope))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
