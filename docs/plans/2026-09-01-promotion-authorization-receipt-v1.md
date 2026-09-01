# Promotion Authorization / Receipt v1 实施计划

状态：Implemented  
日期：2026-09-01

## 目标

在不触碰真实 Zotero/Vault 的前提下，补齐 ResearchOrchestrator → PaperClean 的写入安全契约：审批结果成为不可歧义、可校验、可审计的版本化 `WriteAuthorization`；PaperClean apply/verify 返回可供编排器判定最终状态的 `PromotionBundleReceipt`。

## 安全边界

- 所有测试使用临时计划、fake client 或纯 `skip` 计划，真实写入为 0。
- 授权必须绑定 plan 的 `operation_id`、`artifact_hash`、目标和允许动作，并有过期时间与幂等键。
- PaperClean 拥有最终校验权；缺失、过期、目标不匹配或动作越权均在副作用前拒绝。
- Zotero 与 Vault 不宣称原子事务；联合回执显式表达各目标状态和部分完成。
- 保留旧 CLI 参数一段兼容期，但新编排器只使用授权文件。

## 实施步骤

1. 先写契约失败测试：有效授权、过期授权、hash/target/action 不匹配、schema 导出。
2. 在 Agent Facade 增加 `WriteAuthorizationV1`、目标契约和 `PromotionBundleReceiptV1`。
3. `promotion apply` 支持 `--authorization`，执行前校验授权；生成结构化 bundle receipt。
4. 保持现有 `--approved-hash + --idempotency-key` 兼容路径并标记 deprecated warning。
5. 在 ResearchOrchestrator 增加对应的本地严格模型和 adapter 调用；人工批准后生成授权，但默认 apply gate 仍关闭。
6. 用 fake PaperClean CLI 做跨进程契约测试，覆盖授权序列化、命令参数和 receipt 验证。
7. 更新两仓 Spec、ADR/decision ledger、HANDOFF、memory、INDEX、CHANGELOG 和隔离验收报告。

## 验收

- 两仓定向测试和全量测试通过。
- JSON Schema 可独立导出，ResearchOrchestrator 不 import `zotero_lit`。
- 错误授权在任何写动作前失败。
- 测试证据明确 `real_writes=0`，不把离线 fake 验收描述成真实 apply 已开放。
