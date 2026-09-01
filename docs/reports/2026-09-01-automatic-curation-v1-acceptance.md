# Automatic Curation v1 验收

日期：2026-09-01  
级别：Offline contract  
真实 Zotero/Vault 写入：0

## 已完成

- `AIDuplicateDecision` 只允许 AI 对 ambiguous 项选择“复用已有条目”或“作为新论文”，并强制保存信心、理由、证据、模型和时间。
- `curation resolve` 校验 AI 决定完整且无多余项，生成零 conflict 的新 PromotionPlan，并重新计算稳定 artifact hash。
- 每次整理保存不可变 `versions/vNNNN.json`，`latest.json` 指向最新版；v2 明确引用 v1，供下一次 AI 调整时读取。
- Zotero metadata update 改为 fill-only：只填写空 DOI/venue，不覆盖任何已有非空事实。
- Obsidian 继续复用 generated/human 所有权协议，本轮未改变或触碰真实 Vault。

## 自动化证据

- 全量测试：`331 passed, 5 warnings`。
- 新测试覆盖 AI reuse/create、决定缺失、reuse key 校验、v1/v2 版本链、CLI 归档、非空 venue 不覆盖、空 venue 可补充，以及执行时嵌套字段已被人工填写后的安全 skip。
- warning 均为既有 SWIG DeprecationWarning。

## 尚未完成

- ResearchOrchestrator/Codex 尚未自动调用 `curation resolve`；当前契约和 CLI 已就绪。
- 真实 Zotero 自动 apply、执行回执与安全回退尚未接入；因此不宣称“全自动导入”已经上线。
- 版本归档当前覆盖整理方案；Zotero 新建条目的可恢复撤销仍需单独实现。
