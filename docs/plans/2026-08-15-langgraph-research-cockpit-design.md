# LangGraph 科研总编排与 Research Cockpit 设计

日期：2026-08-15  
状态：已确认架构方向，尚未实施  
关联决策：D038、D039

## 1. 结论

系统级总编排采用 **LangGraph**，跨模块数据契约继续采用 **Pydantic v2**，第一版交互界面复用并改造 **Agent Chat UI / Next.js**。PydanticAI 不再作为默认的最外层工作流运行时，但可在需要强类型 Agent、MCP 或结构化生成的模块内部继续使用；CrewAI 只作为可替换的创意讨论、模拟审稿和多视角批评子模块，不进入核心控制面。

选择的不是“让多个 Agent 自由聊天”，而是：

```text
一个 Research Supervisor
  + 一张可持久化、可中断、可恢复的科研工作流图
  + 一组职责单一、结构化、可替换的模块工具
  + PaperClean 掌管的高影响副作用门禁
```

该决定细化 D038 的“独立科研模块 + Agent 编排”，不改变 PaperClean 的可信事实、Zotero/Obsidian、安全写入与人工数据保护职责。

## 2. 需求与约束

### 2.1 功能需求

- 用户可以像使用 Codex/Trae 一样，用自然语言创建、追问和修改科研任务。
- 界面可以持续显示当前节点、工具调用、候选集、报告、Idea、实验和写作产物。
- 人工可以在检索范围确认、论文筛选、Zotero/Vault 写入、证据采信、Idea 接受和实验结论确认处批准、编辑或拒绝。
- 长任务可以在进程重启、等待人工数小时或数天后继续，而不是从头运行。
- 每个外部科研模块都可独立替换，失败不得静默污染 PaperClean 的事实层或真实科研资产。

### 2.2 非功能需求

- 本地优先、个人使用优先，不先建设 SaaS、多租户和复杂权限系统。
- 状态、产物、来源、成本、错误和人工决策必须可追溯。
- 所有跨模块输入输出通过 Pydantic 模型与 JSON Schema 校验。
- 对 LLM/API、文件写入和外部程序调用设计幂等键、重试边界与副作用隔离。
- 默认 dry-run；编排器不能用“用户在聊天里说过一次同意”替代具体执行 Diff 的审批。

## 3. 备选方案与取舍

| 方案 | 优势 | 主要不足 | 定位 |
|---|---|---|---|
| PydanticAI 总编排 | 与现有 Pydantic 2 契合，类型安全，Agent/MCP/结构化输出易用 | durable execution 主要通过 Temporal、DBOS、Prefect、Restate 等集成获得；科研 Cockpit 的 thread/checkpoint/interrupt 链路需要额外拼装 | 保留为模块内 Agent 工具箱，不做默认总运行时 |
| LangGraph 总编排 | persistence、checkpoint、thread、interrupt、streaming、time travel 是核心抽象；Agent Chat UI 可直接复用 | 状态图和节点粒度需要纪律；恢复语义要求副作用幂等 | **采用为系统级控制面** |
| CrewAI 总编排 | 角色、Crew、Task 表达直观，快速形成多角色研究流程 | 自由多 Agent 对话成本高、结果较难审计；主科研流程更像带门禁的状态机 | 仅作可选创意型子模块 |

PydanticAI 官方支持 durable execution，但依赖其列出的外部执行方案；LangGraph 则将 durable execution、streaming、human-in-the-loop 和 persistence 定义为运行时核心能力。CrewAI Flow 已支持路由和 human feedback，但本项目没有必要同时维护第二套核心编排语义。

## 4. 总体架构

```mermaid
flowchart TB
    UI["Research Cockpit<br/>Agent Chat UI / Next.js"]
    API["本地 Agent Server<br/>Streaming / Thread / Interrupt"]
    LG["LangGraph Research Supervisor"]
    CP["Checkpoint Store<br/>开发期 SQLite"]
    META["Run Metadata<br/>线程、审批、模块运行"]
    ART["Artifact Store<br/>JSON/JSONL/Markdown/报告/日志"]

    UI <-->|"对话、事件、审批、恢复"| API
    API <--> LG
    LG <--> CP
    LG <--> META
    LG --> ART

    LG --> D["Discovery / Screening<br/>SLR-Engine + ASReview"]
    LG --> P["PaperClean Adapter<br/>preview / apply / rollback"]
    LG --> R["Reading / Evidence<br/>GROBID / Docling / PaperQA2"]
    LG --> V["Review<br/>STORM 等"]
    LG --> I["Idea<br/>ResearchAgent / 可选 CrewAI"]
    LG --> E["Experiment Adapter"]
    LG --> W["Writing Adapter"]

    P --> Z["Zotero / Obsidian"]
```

LangGraph 只拥有“推进工作流”的权限，不直接拥有 Zotero/Vault 写权限。所有真实写入仍通过 PaperClean adapter 暴露的 `preview`、`apply`、`rollback` 等受控操作完成。

## 5. 核心组件

### 5.1 Research Supervisor

第一阶段只实现一个 Supervisor。它把自然语言转换为结构化 `ResearchPlan`，再根据确定性路由调用模块；不让多个常驻 Agent 彼此自由对话。专用 Agent 节点只用于无法由确定性代码完成的任务，例如证据综合、Idea 生成和审稿意见归类。

首条工作流为：

```text
ResearchRequest
→ QueryPlan
→ 人工确认检索边界
→ SLR-Engine 发现与 canonical 去重
→ Candidate Pool
→ ASReview 人工筛选
→ included records
→ PaperClean promotion preview
→ 人工审批具体 Diff
→ Zotero/Obsidian apply
→ 验收与运行证据
```

### 5.2 统一数据契约

使用 Pydantic v2 定义并导出 JSON Schema：

- `ResearchRequest`、`ResearchPlan`
- `CanonicalPaper`、`CandidateSet`、`ScreeningDecision`
- `ModuleManifest`、`ModuleRun`、`RunEvent`
- `ResearchArtifact`、`EvidenceReference`
- `ApprovalRequest`、`ApprovalDecision`
- `IdeaProposal`、`ExperimentPlan`、`WritingDraft`

所有 adapter 输出先验证再进入 graph state。大文件、PDF、报告正文和模型日志只在 artifact store 保存；graph state 保存 URI、哈希、schema version、provenance 和摘要，避免 checkpoint 膨胀。

### 5.3 模块接口

每个模块至少提供：

```text
manifest      能力、版本、来源、许可证、输入输出 schema、副作用
healthcheck   环境与依赖检查
plan/preview  生成结构化执行计划，不产生高影响副作用
run           执行纯计算或只读操作
apply         执行已批准的写入
rollback      在模块支持时恢复
```

优先采用 CLI + JSON；需要流式或长期驻留时增加 HTTP/MCP/Python API。外部仓库放在独立环境、容器或 gitignored 模块目录，通过 adapter 接入，不把其内部数据模型扩散进 PaperClean 核心。

### 5.4 Research Cockpit

第一阶段直接复用 Agent Chat UI，获得实时聊天、工具/结果展示、interrupt、历史线程、time-travel/state fork 和 artifact 侧栏；保留现有 Flask 配置页，不立即重写。

第二阶段在 Next.js 前端增加：

- Candidate Pool 表格与筛选状态；
- 论文详情、证据与 PDF 阅读抽屉；
- Zotero promotion Diff 和审批卡片；
- 报告、Idea、实验、写作产物页；
- 节点状态、失败原因、重试和运行历史。

第三阶段在 Web 版稳定后再评估 Tauri 桌面壳。AG-UI 作为中期的前后端协议候选，不在 MVP 先做一层抽象；只有当第二种运行时或第二个客户端真的出现时再引入。

## 6. 状态、持久化与恢复

开发期采用本地 SQLite checkpoint/store 与文件型 artifact store。概念上区分：

- `thread`：用户可持续进入的研究会话；
- `run`：一次计划执行；
- `checkpoint`：节点边界状态快照；
- `artifact`：候选集、报告、Idea、Diff 等不可变或带版本的产物；
- `approval`：针对特定 artifact hash 和操作的人工决定。

审批必须绑定 `operation + target + artifact_hash + expires_at/版本`。输入或 Diff 改变后，旧审批自动失效。

LangGraph 的 durable execution 不是数据库事务。interrupt 恢复时，包含 interrupt 的节点会重新从头执行；节点失败后的恢复也以 checkpoint/任务边界为基础。因此：

- interrupt 之前不放不可重复副作用；
- 外部调用使用 `idempotency_key = run_id + node_id + input_hash`；
- 写入拆成 `prepare/preview → interrupt → apply → verify`；
- `apply` 由 PaperClean 自己做写前快照、乐观锁、原子替换和 rollback；
- 进程恢复后先查询外部真实状态，再决定继续、跳过或进入人工修复。

## 7. 失败模式与安全边界

| 失败 | 处理 |
|---|---|
| 外部模块不可用或输出 schema 不符 | 保存原始 stderr/响应，模块运行标记失败，不更新 canonical state |
| LLM 输出不完整或证据不足 | 降级为 suggestion，禁止写入 fact/accepted conclusion |
| checkpoint 恢复导致节点重跑 | 幂等键、已完成运行查询、写后验证 |
| 审批后输入被修改 | artifact hash 不一致，审批失效并重新 preview |
| Zotero version 冲突或 Vault managed hash 冲突 | 整轮零写入，回到人工处理节点 |
| UI/Agent Server 断开 | 后台 run 状态保留；重连按 thread/run 拉取，不凭前端内存判断完成 |
| 外部项目升级破坏接口 | adapter 固定版本，契约测试失败时阻止升级 |

真实 Zotero/Vault 写入、删除、覆盖、事实采信、Idea 接受和实验结论确认始终是显式人工门禁。CrewAI 或任何子 Agent 无权自行批准这些动作。

## 8. 验收策略

### 8.1 契约测试

- 每个 Pydantic schema 的 round-trip、版本迁移和非法输入测试；
- 每个 adapter 使用冻结 fixture 做输入输出契约测试；
- ModuleManifest 与实际命令/版本一致性测试。

### 8.2 工作流测试

- 正常发现→筛选→promotion preview 流程；
- 每个审批点的 approve/edit/reject；
- 进程在节点前、节点后和 interrupt 期间退出后的恢复；
- 模块失败、超时、输出损坏和重试耗尽；
- 同一 run 重放不产生重复 Zotero item 或重复 Vault 写入。

### 8.3 真实隔离验收

- 用小型隔离 Zotero collection 与测试 Vault 验证首条链路；
- 明确记录自动化测试通过、真实只读通过、真实写入通过和未覆盖项；
- 未验证的 UI 能力、外部项目能力和恢复语义不得标成“已完成”。

## 9. 分阶段实施

### Phase A：运行时 Spike

- 建立最小 LangGraph graph、持久化 thread/checkpoint 和三个 interrupt；
- 用 fake adapters 验证退出重启、approve/edit/reject 和 artifact hash 失效；
- 接入原版 Agent Chat UI，不改业务页面。

退出条件：本地重启后能恢复同一 thread；副作用节点重复执行测试通过。

### Phase B：第一条真实模块链

- 接入 SLR-Engine、ASReview 和 PaperClean adapter；
- 完成 Candidate Pool → 人工筛选 → promotion preview；
- 仅在隔离 Zotero collection/Vault 做 apply 验收。

退出条件：canonical identity 可追溯；所有写入有具体 Diff、审批和 rollback evidence。

### Phase C：Research Cockpit

- 改造 Agent Chat UI 为三栏科研工作台；
- 增加 Candidate Pool、Artifact、Approval、Run History 页面；
- 逐步迁入 Flask 配置功能，迁移完成前双界面并存。

### Phase D：后续科研模块

按“全文解析/证据综合 → 综述 → Idea → 实验 → 写作”顺序逐个接入。每个模块先做 reuse/adapt/fork/build 决策和契约验收，不先搭空泛的多 Agent 组织图。

## 10. 明确不做

- MVP 不同时引入 LangGraph、PydanticAI 和 CrewAI 三套编排语义。
- MVP 不先做 Tauri、云部署、多租户、复杂 RBAC。
- 不把完整 PDF、巨大候选集或长报告直接塞进 graph state。
- 不把 Agent Chat UI 的通用聊天能力误当成 Candidate Pool、证据面板和科研看板已经完成。
- 不允许 LangGraph checkpoint 取代 PaperClean 的 dry-run、write-ahead snapshot、冲突零写入和 rollback。

## 11. 官方依据

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Functional API 与幂等性](https://docs.langchain.com/oss/python/langgraph/functional-api)
- [LangGraph Agent Chat UI](https://docs.langchain.com/oss/python/langgraph/ui)
- [Agent Chat UI 源码](https://github.com/langchain-ai/agent-chat-ui)
- [PydanticAI Durable Execution](https://pydantic.dev/docs/ai/capabilities/durable_execution/overview/)
- [PydanticAI AG-UI](https://pydantic.dev/docs/ai/integrations/ui/ag-ui/)
- [CrewAI Flows](https://docs.crewai.com/en/concepts/flows)
- [AG-UI Integrations](https://docs.ag-ui.com/integrations)
- [Tauri](https://tauri.app/start/)
