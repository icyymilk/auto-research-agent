# 计划：PaperClean Agent Facade（P0 + P1）

日期: 2026-08-17 · 状态: 已实施

## Context

用户明确 PaperClean 的新定位：不是"科研 Agent 本身"，而是上层 Agent 可信任的
**"文献基础设施 + 安全执行层"**——科研系统里的"编译器 + 数据库事务层"，而不是
大脑。ResearchOrchestrator 决定做什么，发现/阅读/综述模块负责推理，PaperClean
负责"这篇论文到底是谁、数据从哪来、怎么安全进入 Zotero/Obsidian、写完是否正确"。

本轮实施 P0 + P1：

- **P0（Agent 可调用基础）**：统一 Pydantic 契约（`CanonicalPaper` /
  `OperationEnvelope` / `TypedError` / `CapabilityReport` / `HealthReport`）、
  JSON CLI、capabilities/health、标准错误、JSON Schema 导出、`library status`
  只读证明操作。**纯增量，不动现有真实写入逻辑。**
- **P1（promotion 纵向切片）**：`identity resolve`（DOI/arXiv/OpenReview/Zotero
  key 查重）+ Zotero/Vault 联合 Diff + artifact hash 审批绑定 +
  apply/verify/receipt。先隔离环境（测试 group 6633124 + 测试 Vault）验证，
  真实库写入仍走既有双确认。

## 核心设计约束（沿袭 D041/D038）

- PaperClean 不承载编排状态——**幂等靠"重新解析当前状态"**：同一 idempotency_key
  重复 apply → 二次 identity 查重命中"已在库" → skip。不引入 state store。
- 写操作固定 `preview → 审批 artifact_hash → apply → verify → receipt`；
  **Diff 变化后旧审批失效**（STALE_APPROVAL）。
- 所有操作统一返回 `OperationEnvelope` 结构化 JSON，不让 Agent 解析日志/HTML。
- 审批绑定（approved_artifact_hash）是 agent 级门禁，**不替代**既有
  `--sync-zotero --confirm-write` / `--confirm-tags` 人工确认。

## 新增模块（src/zotero_lit/agent_api/，纯增量）

| 模块 | 职责 |
|---|---|
| `contracts.py` | Pydantic v2 契约（`extra="forbid"`）+ 7 个 schema 版本常量 + `contract_schemas()` 导出 JSON Schema |
| `errors.py` | `ErrorCode` 枚举 + 重试元数据表 + `AgentError` + `to_typed_error()` + 退出码映射（0/3/4/5/6/1） |
| `envelope.py` | `new_operation_id()` / `input_hash()` / `artifact_hash()`（sha256 规范化 JSON）+ `envelope_succeeded/partial/failed()` |
| `canonical.py` | `record_to_canonical(record)` → `CanonicalPaper`（arxiv_id 只进 identity，不写回 fact） |
| `capabilities.py` | 静态能力清单 + software/schema 版本（importlib.metadata） |
| `health.py` | 探针：zotero_local / web_api_write_config / vault_path / deepseek |
| `library.py` | `library_status()` 只读库查询 + `load_normalized_records()` |
| `identity.py` | `resolve_candidates()` 确定性查重（zotero_key → DOI → 标题+首作者，多命中 ambiguous） |
| `promotion.py` | `promotion_preview()` 联合 Diff + artifact_hash；`promotion_apply()`（重算 preview + STALE_APPROVAL 校验 + create/update/skip）；`promotion_verify()` |
| `receipts.py` | `build_receipt()` → `OperationReceipt` |
| `cli.py` / `__main__.py` | argparse 嵌套子命令，统一输出 OperationEnvelope；console script `paperclean` |

## 验证（已完成）

```bash
conda run -n zotero-lit python -m pytest tests/test_agent_api.py tests/test_health.py tests/test_identity.py tests/test_promotion.py -q   # 43 passed
conda run -n zotero-lit python -m pytest   # 全量 269 passed
conda run -n zotero-lit python -m zotero_lit.agent_api.cli capabilities      # P0 冒烟通过
conda run -n zotero-lit python -m zotero_lit.agent_api.cli schema --out dist_agent_schema   # 7 个 schema 文件
conda run -n zotero-lit python -m zotero_lit.agent_api.cli health            # Local API ok，overall degraded（env 未注入）
conda run -n zotero-lit python -m zotero_lit.agent_api.cli library status --limit 3   # 真实库 3 篇 in_library
conda run -n zotero-lit python -m zotero_lit.agent_api.cli identity resolve --input /tmp/candidates_smoke.json   # 命中 PPO in_library + 未命中 not_in_library
conda run -n zotero-lit python -m zotero_lit.agent_api.cli promotion preview --input candidates --library-id 6633124 --library-type group --vault /tmp/promotion_test_vault --out preview.json   # create 计划生成
```

## 边界

- P0 纯增量：不触碰现有写入逻辑。
- P1 apply 目标显式指定（隔离 group/vault）；真实库写入仍要求既有双确认，
  审批绑定是 agent 级门禁、不替代人工确认。
- 幂等不依赖 state store：重复 apply 靠重解析命中"已在库"变 skip。
- 无 `arxiv_id` 事实字段：`arxiv_id` 只进 `CanonicalPaper.identity`，不写回 fact。
- promotion apply/verify 对隔离测试 group 6633124 的真实写入人工验收（需
  `ZOTERO_API_KEY`）待执行。
