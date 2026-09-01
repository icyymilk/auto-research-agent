# Promotion Authorization / Receipt v1 验收

日期：2026-09-01  
级别：Offline contract  
真实外部写入：0

## 已验收

- 新增 `paperclean.write-authorization.v1`：绑定 plan operation、artifact hash、Zotero/Vault 目标、允许动作、幂等键、批准者及签发/过期时间。
- `promotion apply --authorization` 在创建写客户端之前拒绝过期、hash/operation/target/action 不匹配授权；旧 `--approved-hash + --idempotency-key` 暂时兼容。
- 新增 `promotion finalize`：重读库 verify 后生成 `paperclean.promotion-bundle-receipt.v1`；Vault 存在待写动作时显式为 `partially_applied`，不宣称跨目标原子提交。
- JSON Schema 与 capabilities 已暴露新契约。

## 自动化证据

- PaperClean 全量：`321 passed, 5 warnings`。
- warning 为既有 SWIG 类型的 DeprecationWarning。
- 测试仅使用临时文件、fake client 与 skip/隔离记录，没有访问真实 Zotero、Vault 或网络。

## 尚未覆盖

- ResearchOrchestrator 的生产 apply gate 仍关闭。
- Vault apply 尚无执行实现，因此含 Vault create/update 的联合回执只可为 `partially_applied`。
- 未用真实 API key 复验 create/update/finalize；不能据此宣称真实跨仓写入已开放。
