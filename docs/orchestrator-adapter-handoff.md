# 总调度系统 Adapter 交接：PaperClean Agent Facade（历史）

> 2026-09-01 起，D053 将生产入口改为 Codex 日常对话 + Plugin/Skill。本文件保留 CLI/JSON 契约证据，可供新 Plugin 参考，不再表示 ResearchOrchestrator 是运行前置。

> 本文档给 **ResearchOrchestrator（总调度系统）** 的开发 Agent 对齐用。
> 权威接口归属 PaperClean；ResearchOrchestrator 侧只消费本仓库的 `paperclean` CLI 与
> 结构化 JSON，禁止 `import zotero_lit` 或共享依赖/数据库/虚拟环境（见
> `ResearchOrchestrator/docs/architecture/repository-map.md`）。

## 0. 一句话定位

PaperClean 是上层 Agent 可信任的**"文献基础设施 + 安全执行层"**（科研系统的"编译器 +
数据库事务层"，不是大脑）。它回答"这篇论文到底是谁、数据从哪来、怎么安全进入
Zotero/Obsidian、写完是否正确"。所有机器接口统一走 `paperclean` CLI，返回单一结构的
`OperationEnvelope` JSON，Agent 不读日志/HTML。

## 1. 能力状态（截至 2026-08-17）

- **P0 只读基础**（真实可用）：`capabilities` / `health` / `schema` / `library status` /
  `identity resolve` + `CanonicalPaper` 投影。
- **P1 promotion 纵向切片**（真实可用、已 E2E 验收，**不再是 simulation**）：
  `promotion preview`（Zotero/Vault 联合 Diff + artifact_hash）→ 审批 →
  `promotion apply`（需 approved hash + idempotency key）→ `promotion verify` → receipt。
- 全量测试 **290 passed**；promotion 已对隔离测试 group 6633124 走通真实写入
  apply → verify → 幂等 skip 全链路（见 §9）。apply/verify 还带**目标一致性门禁**
  （写目标必须与 plan.target 一致）、**DOI 冲突→conflict 不自动覆盖**、**verify
  核对 update 实际字段值**、**PATCH 失败抛 WRITE_VERIFICATION_FAILED**。
- `paperclean capabilities` 可枚举当前可用操作与版本；`promotion.apply` /
  `promotion.verify` 已标记 `available=true`。

## 2. 仓库与运行时边界

```text
ResearchOrchestrator
  → 生成 CandidatePaper / promotion request（JSON 文件或 stdin）
  → 调用 `paperclean ... ` 子进程（CLI + JSON）
PaperClean
  → 返回版本化 OperationEnvelope / PromotionPlan / OperationReceipt
  → 在自身安全门内 preview → 审批 → apply → verify
```

- 首选进程边界：CLI + JSON。以后可在不改变契约的前提下增加 HTTP/MCP adapter。
- PaperClean 不承载编排状态：幂等靠"重新解析当前状态"，**不引入 state store**。
- 契约版本 `schema_version` 即兼容性判据（升级据此判断 SCHEMA_INCOMPATIBLE）。

## 3. 操作清单

所有操作由 `paperclean <operation> [action] [flags]` 调用，stdout 输出 `OperationEnvelope`
JSON，非零退出码表错误。

| 操作 | 命令 | 关键参数 | write_mode | 说明 |
|---|---|---|---|---|
| 能力发现 | `paperclean capabilities` | — | read_only | 枚举操作、版本、schema |
| 健康探测 | `paperclean health` | `--vault` `--library-id` `--library-type` | read_only | Zotero/Vault/DeepSeek/写模式探针 |
| Schema 导出 | `paperclean schema --out <dir>` | `--out` | read_only | 7 个契约 JSON Schema 落盘 |
| 库状态 | `paperclean library status` | `--library-id` `--library-type` `--collection` `--limit` `--no-papers` | read_only | 库计数 + CanonicalPaper 列表 |
| 身份查重 | `paperclean identity resolve --input <candidates.json>` | `--input` `--library-id` `--library-type` `--collection` | read_only | 候选 ↔ 库确定性身份匹配 |
| 联合 Diff | `paperclean promotion preview --input <candidates.json>` | `--input` `--library-id` `--library-type` `--collection` `--vault` `--out` | preview | 生成 PromotionPlan + artifact_hash |
| 执行写入 | `paperclean promotion apply --plan <plan.json>` | `--plan` `--approved-hash` `--idempotency-key` `--library-id` `--library-type` `--api-key` `--rollback-out` `--out` | applied | 需审批 hash + 幂等键 + API key |
| 写入验证 | `paperclean promotion verify --plan <plan.json>` | `--plan` `--library-id` `--library-type` | read_only | 重读库逐项核对 create/update |

默认 `--library-id 0 --library-type user`（Zotero 7 Local "My Library"）；目标库用
`--library-id <id> --library-type user|group` 显式指定。

## 4. OperationEnvelope 契约

所有操作返回同一信封（schema `paperclean.agent.v1`）：

```json
{
  "schema_version": "paperclean.agent.v1",
  "operation": "promotion.preview",
  "operation_id": "op-...",
  "status": "succeeded",
  "input_hash": "sha256...",
  "artifact_hash": "sha256...",
  "side_effects": "preview",
  "artifacts": ["/path/to/preview.json"],
  "result": { "...操作专属结果..." },
  "warnings": [{"code": "...", "message": "...", "field": "..."}],
  "errors": [{"code": "...", "message": "...", "retryable": false, "safe_to_retry": true, "side_effects_may_have_occurred": false, "context": {}}],
  "receipt": { "...OperationReceipt..." }
}
```

7 个契约版本（`paperclean schema --out` 导出完整 JSON Schema）：

| schema_version | 契约 |
|---|---|
| `paperclean.agent.v1` | OperationEnvelope（所有操作统一信封） |
| `paperclean.canonical-paper.v1` | CanonicalPaper：身份 + 可信事实（稳定文献对象） |
| `paperclean.identity-resolution.v1` | identity resolve 输出 |
| `paperclean.promotion-plan.v1` | PromotionPlan：待审批的 Zotero/Vault 联合 Diff |
| `paperclean.operation-receipt.v1` | OperationReceipt：apply 后的可追踪写入结果 |
| `paperclean.capabilities.v1` | CapabilityReport |
| `paperclean.health.v1` | HealthReport |

`input_hash` 由候选输入确定性计算；`artifact_hash` 由 Diff 内容确定性计算（对
operation_id 不敏感，可复现，用于审批绑定）。

## 5. promotion 工作流与审批绑定

```text
promotion preview → 生成 PromotionPlan（每候选 action=create/update/skip/conflict + ZoteroDiff + VaultDiff）
        + plan.artifact_hash（= 该 Diff 的审批绑定哈希）
   ↓  Agent 审阅 Diff，决定批准
promotion apply --plan <plan> --approved-hash <artifact_hash> --idempotency-key <key>
        → 先【重算当前库状态】的 preview
        → 校验 approved hash == 重算 Diff 的 artifact_hash，否则 STALE_APPROVAL（退出码 5）
        → 按 action 执行：create 走 ZoteroSyncClient.create_items、update 走 update_items、
          skip 不动；create 无返回 key 抛 WRITE_OUTCOME_AMBIGUOUS
        → 返回 OperationReceipt（created/updated/skipped/conflicts + planned）
promotion verify --plan <plan>
        → 重读库逐项核对 create/update 目标已按预期身份存在；update 再核对实际字段值
          （DOI / publicationTitle 与候选一致），存在性或字段值不符都抛
          WRITE_VERIFICATION_FAILED（退出码 6）
```

**幂等（关键语义）**：不引入 state store。同一 idempotency_key 重复 apply 时，apply 先
重算 preview，二次身份查重命中"已在库"→ action 变 skip → 零写入。**Diff 变化后旧审批
失效**：库状态一变，artifact_hash 就变，旧 approved hash 必触发 STALE_APPROVAL，Agent
须重新 preview 拿新 hash 再走审批，杜绝"旧审批写错新库"。

**目标一致性门禁**：apply/verify 的 `--library-id`/`--library-type` 必须与 plan.target
一致，否则 `INPUT_VALIDATION_ERROR`（退出码 4）；promotion_apply 内部对传入写客户端再
校验目标，杜绝"审批 A 库的 Diff 却写入 B 库"。

**DOI 冲突→conflict**：候选与库内记录都带归一 DOI 但不一致（同标题同作者、DOI 不同）
→ `doi_conflict`，preview 标 conflict，禁止把库内真实 DOI 覆盖成候选值。

身份查重顺序（`identity resolve`）：`zotero_key` 精确 → 归一 DOI 精确 → 归一标题 +
首作者姓；同一层多个命中 → `ambiguous`（IDENTITY_AMBIGUOUS），证据不足不自动合并；
带 DOI 但库内同标题同作者的记录 DOI 不同 → 也标 ambiguous/conflict。

## 6. 错误与重试语义

错误统一 `TypedError` 进 envelope.errors；Agent 依据三个布尔字段决定动作：

| 字段 | 含义 |
|---|---|
| `retryable` | 底层是否可能瞬时失败（如 Zotero 不可用） |
| `safe_to_retry` | 重试是否不会造成重复副作用 |
| `side_effects_may_have_occurred` | 失败时副作用可能已发生（必须 verify 再决定重试） |

关键错误码：`ZOTERO_UNAVAILABLE`（retryable=True/safe_to_retry=True）、
`WRITE_VERIFICATION_FAILED`（side_effects_may_have_occurred=True，退出码 6）、
**`WRITE_OUTCOME_AMBIGUOUS`**（create 响应未返回 key，写结果未确认：
side_effects_may_have_occurred=True / safe_to_retry=False，Agent 必须先 verify，
**不要盲目重试**，否则可能重复 create）、`STALE_APPROVAL`（safe_to_retry=True，
重新 preview 换新 hash 即可）。

## 7. 退出码

`0`=ok、`3`=Zotero 不可用、`4`=输入校验失败（含"写目标与 plan 不一致"）、
`5`=审批失效（STALE_APPROVAL）、`6`=写验证失败（含 PATCH 失败与 verify 字段值
不符）、`1`=其它（含 WRITE_OUTCOME_AMBIGUOUS、IDENTITY_AMBIGUOUS 等）。

## 8. 安全边界

- **apply 真实写入**需 `ZOTERO_API_KEY`（`--api-key` 或 env）+ 显式 target（
  `--library-id`/`--library-type`）；候选含 create/update 而无 key 时直接
  ZOTERO_UNAVAILABLE 拒绝。
- **审批绑定是 agent 级门禁，不替代人工确认**：真实库写入仍要求既有
  `--sync-zotero --confirm-write` / `--confirm-tags` 双重人工确认。
- update 写前会落盘 rollback 快照（`--rollback-out`，schema `zotero.promotion.rollback.v1`）。
- 只读操作（capabilities/health/schema/library status/identity resolve）零副作用。

## 9. 验收证据（2026-08-17）

- 自动化：全量 `pytest` **290 passed**（含 agent_api 44 例：envelope 形状、错误码→retryable
  映射、canonical、capabilities、schema 导出、health 探针、identity 匹配、promotion
  preview/apply/verify/幂等/STALE_APPROVAL/WRITE_OUTCOME_AMBIGUOUS、CLI capsys + 退出码；
  新增回归：目标一致性门禁、DOI 冲突→conflict、PATCH 失败上报、verify 字段值核对、
  中文标题去重、tag type 保留）。
- 真实写入 E2E（隔离测试 group 6633124，全部测试条目已清理）：
  1. 干净 `preview` → `create: 1`、`not_in_library`，artifact_hash `2eeacea…`；
  2. `apply` → 创建 `BZ2NEUMV`，receipt.created=`["BZ2NEUMV"]`，side_effects=applied；
  3. `verify` → `{"verified": true, "checked": 1, "failures": []}`；
  4. 重放同一 plan → **STALE_APPROVAL**（退出码 5，approved ≠ current hash，库状态已变）；
  5. 全新 `preview` → `skip: 1`、matched `BZ2NEUMV`（幂等靠重解析成立），再 apply 纯 skip 零写入。
- E2E 还抓到并修复了一个真 bug：Zotero Web API 写响应是 `{"successful": {...}}` 而非扁平
  数组，原解析误报"无 key"→ 已修解析 + 引入 `WRITE_OUTCOME_AMBIGUOUS` 语义。

## 10. 给 RO 的接入步骤示例

```bash
# 1) 确认能力与契约
conda run -n zotero-lit python -m zotero_lit.agent_api.cli capabilities
conda run -n zotero-lit python -m zotero_lit.agent_api.cli schema --out /tmp/paperclean_schema
conda run -n zotero-lit python -m zotero_lit.agent_api.cli health

# 2) 只读摸底：库状态 + 候选身份查重
conda run -n zotero-lit python -m zotero_lit.agent_api.cli library status --limit 5
conda run -n zotero-lit python -m zotero_lit.agent_api.cli identity resolve --input candidates.json

# 3) promotion 全链路（候选 → 审批 → 写入 → 验证）
conda run -n zotero-lit python -m zotero_lit.agent_api.cli promotion preview \
  --input candidates.json --library-id 6633124 --library-type group \
  --out preview.json
#   从 preview.json 取 artifact_hash 作为 --approved-hash
conda run -n zotero-lit python -m zotero_lit.agent_api.cli promotion apply \
  --plan preview.json --approved-hash <hash> --idempotency-key promo-001 \
  --library-id 6633124 --library-type group --api-key "$ZOTERO_API_KEY" --out receipt.json
conda run -n zotero-lit python -m zotero_lit.agent_api.cli promotion verify \
  --plan preview.json --library-id 6633124 --library-type group
```

推荐 Agent 侧策略：先 `capabilities`/`schema` 拿契约，`identity resolve` 预查重，
`preview` 生成 Diff 供人工审阅，审批通过后 `apply`（记录 idempotency_key + approved hash），
最后 `verify`；任何 `side_effects_may_have_occurred=true` 错误先 `verify` 再决定重试。

## 11. 边界与未覆盖

- **Vault 真实写入**不在 promotion apply 内执行：VaultDiff 在 preview 中规划（路径/
  action/reason），真实写入仍走既有 `obsidian_sync --apply` 流程（conflict 零写入 /
  human 区保护）。
- **rollback 恢复**不在 agent_api 内暴露：apply 的 update 会写 rollback 快照
  （`--rollback-out`），恢复走既有 `zotero_sync --rollback`（同样需双确认）。
- `arxiv_id`/`openreview_id` 只进 `CanonicalPaper.identity`，**不写回 fact**。
- 身份查重是确定性规则，不做语义模糊匹配；ambiguous 一律不自动合并。

## 12. 相关文档

- 契约定义：PaperClean `spec.md` §8.6（Agent Facade，D046）
- 计划/决策：PaperClean `docs/plans/2026-08-17-agent-facade-p0-p1.md`、`docs/decisions.jsonl` D046
- 跨仓边界：ResearchOrchestrator `docs/architecture/repository-map.md`、`system-overview.md`
