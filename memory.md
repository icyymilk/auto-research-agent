# 项目记忆:Zotero 文献整理收纳系统

## 2026-09-07：课题资产外置为 ResearchTopics

- 代码审计确认实验与 PaperClean 没有运行时 import 耦合，但已在仓库职责、Git 历史、文档索引和图谱配置上高度耦合。
- 建立相邻 `ResearchTopics` 仓库，用于 Agent 信用分配和多目标对齐的综述、Idea、推导、实验、评审和图谱；初始提交 `28532db`。
- PaperClean 只保留通用 Zotero/Obsidian 基础设施、安全执行层和 Plugin。课题资产通过显式外部配置路径接入，不新增数据库或编排器。
- 下方 AC/KCD/PC-RACO 等条目保留为 PaperClean 曾经承载课题资产的历史；当前研究状态以 `ResearchTopics/HANDOFF.md` 为准。

## 2026-09-05：多目标四 Idea 候选赛

- CAM、BS-RACO、CABS、SACR 共用一套可复现 CPU 合成实验；独立评审从 Major 经修订到 Pass，但 Pass 仅表示否定性结论可信。
- CAM 的行内/跨行分解依赖样本行表示，当前又被 coefficient-only 100% 基线击败；SACR 存在生成器—策略循环论证，原始梯度版本只在手工成本惩罚足够大时有微弱效用优势。
- BS-RACO 因约九成不确定率淘汰为独立路线；CABS 只保留为工程基线。下一步不做确认性训练，只做去混杂、强基线和不变性约束下的真实 autograd instrumentation。

## 2026-09-05：AC-RACO 证书触发 Idea

- 数据一致性 gate、无误差界代理梯度和固定周期复用均不足以形成新的优化定理，最终主线收敛为 Anchor-Certified RACO。
- 核心证书以锚点 Gram 和梯度光滑性下界当前 $g_i^\top g_w$，再用 anchor-only $U_w(D)$ 在 backward 前认证固定步长；失败时直接回退 RACO。
- 独立评审发现并推动修复晚拒绝成本漏洞；确定性 SGD 版本通过复审，但随机 DPO、AdamW、真实加速和新颖性仍是开放问题。
- AC-RACO 已进入多目标优化专题和语义图谱；当前优先级是小规模证书覆盖率 pilot，而不是直接训练大模型。

## 2026-09-04：多目标优化六篇核心论文深读

- 为解决综述和精读难找的问题，建立 `10_专题/多目标优化/`人可读入口，集中综述、六篇精读、Idea 和实验索引；图谱节点保持为单独机器层。决策见 D054。
- Codex 本地深读 RACO、GAPO/P-GAPO、SIPO、Reward Consistency、PAMA 和 OrthAlign，未调用 DeepSeek；6/6 结构化笔记已写入 Obsidian。
- 方法谱被细化为梯度合成、数据去冲突、advantage 代理和参数子空间四类；新增不确定性门控 RACO 和代理方向忠实度审计。
- 真实 Vault 图谱最终复验为 56 skip，冲突和重复新增均为 0；全量回归 334 passed。

## 2026-09-01：跨仓写授权与联合回执

- 独立 ResearchOrchestrator 已冻结为历史原型；日常科研由 Codex + Plugin/Skill 编排，PaperClean 继续拥有副作用前最终校验权。
- `promotion finalize` 将 apply receipt 与 verify 结果汇总为 `paperclean.promotion-bundle-receipt.v1`；Zotero/Vault 采用 saga 语义，不宣称原子事务。
- 本切片只通过离线契约测试，真实写入为 0；Vault apply 和生产 apply gate 仍未开放。决策见 D051。

## 2026-09-01：简化为自动去重与版本化整理

- 用户明确个人工作流不需要逐项审批：确定性查重后，疑似项由 AI 自行判断复用或新建；整理同样由 AI 调整。
- 自动化硬边界是只补空字段、不覆盖人工事实或 Obsidian human 区、不永久删除，并完整保存判断与方案版本。
- v1 已实现 AI 决策契约、conflict 消歧、v1/v2 归档和 fill-only 更新；真实自动 apply 仍待接入。决策见 D052。

## 2026-09-07：PC-RACO 系数语义审计

- 固定预算 BM-RACO 在 toy 中严格守住 correction coefficient cap，但明显牺牲 CAGrad dual optimality，已降级为消融。
- PC-RACO 的稳固贡献边界是：RACO 归一化后系数的 RACO-optimal 无界构造，以及通过经典 value-function inversion 计算指定 dual 阈值的最小 coefficient relaxation；它不是新聚合器。
- 独立评审 Major→Minor→Pass，推动 dual/primal 术语纠正、9350 次全部内部求解证书、两种权重分布和固定 SPD/AdamW 边界。
- Obsidian 多目标专题已加入完整 Idea 尝试台账、BM/PC 推导、实验和评审，图谱幂等为 skip 100。下一步只做真实 instrumentation，不做确认性训练。

日期:2026-08-02

## 1. 文档职责

`memory.md` 只记录项目历史记忆和决策索引, 不再重复完整交接清单。当前事实状态以 [HANDOFF.md](HANDOFF.md) 为准;目标契约以 [spec.md](spec.md) 为准;详细决策历史以 [docs/decisions.jsonl](docs/decisions.jsonl) 为准。

## 2. 决策日志格式

决策日志使用 JSONL, 每行一个决策对象。字段约定:

| 字段 | 含义 |
|---|---|
| `id` | 稳定决策编号 |
| `date` | 决策日期 |
| `status` | `active` / `completed-active` / `superseded` / `reversed` |
| `decision` | 决策内容 |
| `context` | 当时背景 |
| `rationale` | 为什么这样选 |
| `supersedes` | 被它替代的旧决策或旧方向 |
| `overturned_by` | 如果被推翻, 记录推翻它的决策 id |
| `history` | 关键演化事件 |
| `current_implication` | 对当前开发的影响 |

## 3. 当前关键决策索引

| id | 状态 | 摘要 |
|---|---|---|
| D001 | active | 第一阶段采用本地 CLI pipeline, 不做 Web App |
| D002 | superseded | MVP 不接真实 LLM/PDF 的阶段限制已被 D030 的单篇显式分析边界替代 |
| D003 | active | `我的文库.csv` 是真实 Zotero baseline / gold-ish sample（已封存 archives/，仅回归） |
| D004 | superseded | 五产物限制已被 Obsidian 目录产品替代 |
| D005 | active | spec 同时保留概念层和实现层数据结构映射 |
| D006 | active | HTML 筛选视图后置 |
| D007 | completed-active | deterministic enhancement layer 已实现 |
| D008 | completed-active | 本地 LLM advisor stub 已实现 |
| D009 | active | 原始 `我的文库.csv` 只读, 不得修改（现为 archives/ 冻结基线） |
| D010 | superseded | 旧 YAML MVP plan 已被 CSV baseline 主线替代 |
| D011 | active | 真实 Zotero 写入必须显式人工确认 |
| D012 | completed-active | Zotero CSV creator 列已保留角色类型 |
| D013 | completed-active | CSV bad cases 已成为回归测试材料 |
| D014 | completed-active | HTML evidence dashboard 已增强为基础审查页 |
| D015 | completed-active | External resolver 骨架已加入,联网日志进入 evidence |
| D016 | completed-active | 小规模 Crossref 联网测试已完成 |
| D017 | completed-active | Zotero sync dry-run/write CLI 已实现 |
| D018 | active | 项目升级为长期维护的 Zotero → Obsidian 科研知识系统 |
| D019 | completed-active | Obsidian Markdown/MOC/JSON Canvas 阶段 1 已实现 |
| D020 | completed-active | generated/human 内容所有权与合并保护已实现 |
| D021 | superseded | 旧组合式开源策略及许可证前置限制，已被 D038 的个人本地、模块化 Agent、复用优先原则替代 |
| D022 | completed-active | manifest v1 与安全增量同步已实现 |
| D023 | active | main 稳定发布、feat/* 新阶段开发 |
| D024 | completed-active | Pyzotero 本地只读 adapter 与 ZotLit/annotations 阶段 3 已实现 |
| D025 | completed-active | annotation 改为全局查询并按 attachment `parentItem` 建索引 |
| D026 | completed-active | Obsidian 改为阅读卡片 + 重点论文深度分析的两级笔记 |
| D027 | completed-active | 对齐 paper-analyze 模板、五维评分、LaTeX 与合法 tags；人工 comment 不进入笔记 |
| D028 | completed-active | 文献文件名对齐论文标题，并通过稳定身份执行 human-safe move |
| D029 | completed-active | frontmatter 只写一套 ZotLit Zotero Key/URI，旧字段继续兼容读取 |
| D030 | completed-active | 单篇本地 PDF 证据 + DeepSeek Flash 分析阶段 4 已真实验收 |
| D031 | completed-active | 付费分析保存 API usage；Figure/Table 双栏裁剪不得以整页截图通过验收 |
| D032 | completed-active | Zotero 写回按 zotero_key 批量 PATCH（不新建重复项）；tags 需 --confirm-tags；写前快照 zotero.rollback.json + --rollback 恢复 |
| D033 | completed-active | Obsidian 导出加细胞式关系图谱链接（主题内互链 + 跨主题桥 + MOC 互链）与库内去重（标题+DOI/首作者身份判重，canonical 记 duplicate_keys） |
| D034 | completed-active | 消除单核：首页只链主题+重点文献、移除总览 Canvas、新增关键词子核 note（home→topic→keyword→paper 分层，size≥2 才建、纯展示层不回流 Zotero） |
| D035 | completed-active | Flask 交互面板 + 配置数据化（安全旋钮）：config/keywords.yaml 词表整体替换、config/enhance.yaml 规则 patch 覆盖、build 接 config_dir；沉淀 .claude/skills/zotero-ops skill |
| D036 | completed-active | AI 字段增强轨道（ai_source）：DeepSeek 批量推断主题/标签/AI关键词/缺失摘要/年份/元数据候选/聚类描述/重要性评级，置信度门禁写回；build --ai-enhance / --ai-enhance-reuse；importance → Obsidian frontmatter + Canvas 着色 + 首页 featured；Zotero 写回带 ai-generated / ai:<field> 标注走现有双重确认，AI 年份不写 date |
| D037 | active | 主输入切 key：我的文库.csv 封存 archives/（冻结基线，仅回归测试）；build --local 走 Zotero 7 Local API 读入跑全流水线产出 records.normalized.json，Web API zotero_sync --update 按 zotero_key 写回；tags 写回与库内现有 tags 合并（merge_zotero_tags），绝不整体替换 |
| D038 | active | 系统长期形态改为“独立科研模块 + Agent 编排”；复用/adapter/CLI/API/fork 优先于自研；个人本地使用不以商业分发许可证兼容性作为前置选型门槛，PaperClean 聚焦可信数据与安全编排 |
| D039 | superseded by D053 | 历史方案：独立 LangGraph 总编排与 Research Cockpit；已由日常 Codex 对话 + Plugin/Skill 路线替代 |
| D040 | superseded | Research Cockpit vertical slice 曾集成在 PaperClean 内，已被 D041 的独立工程边界替代 |
| D041 | superseded by D053 | ResearchOrchestrator 的仓库隔离仍是历史事实，但它不再是生产工作流依赖 |
| D053 | active | 用户与 Codex 日常对话承担总编排；科研方法以 Skill 沉淀并由 Plugin 打包，PaperClean 是唯一 Zotero/Obsidian 确定性执行层；不新增独立总状态机 |
| D056 | superseded by D057 | 批量文献收录采用一次 preview、一次 apply、一次定向 verify；完整 JSON 落盘、对话只读摘要；默认尝试合法开放 PDF，失败逐项报告；第二次完整 dry-run 仅用于异常恢复或专门幂等性验收 |
| D057 | superseded by D058 | 历史 fast-ingest 安全内核；其 Web/stored 后自动切 linked 路由已被 LOCAL_ONLY 零远端回退约束取代 |
| D058 | active | `research-workbench` Zotero mutation 改为 LOCAL_ONLY：仅 Zotero 10+ loopback Local API，禁止 Web/Connector/GUI/回退；当前 Zotero 9.0.6 且本地 writer 未经真实 E2E，apply 必须 `LOCAL_WRITE_UNSUPPORTED` 零写入；唯一凭据文件为仓库根 `.env` 0600，本地 key 为 `ZOTERO_LOCAL_API_KEY` |
| D054 | active | Vault 的人可读科研内容按 `10_专题/<专题>` 组织，图谱保持机器关系层；受管综述可用安全 `vault_path` 落到专题目录 |
| D042 | active | 废弃 JSON Canvas 路线：不再生成 90 地图/*.canvas；Obsidian 关系图谱配色写 .obsidian/graph.json colorGroups（分层 + importance：home 黄/topic 紫/keyword 青/paper importance≥5 红 ≥4 橙 ≥3 绿，query 顺序即匹配优先级）；apply 时删除 manifest 追踪过的废弃 canvas（未追踪个人 canvas 保留）；graph.json 是 Obsidian 应用配置，不做 manifest 追踪 |
| D043 | active | Obsidian 关系图谱重构：AI 新增 parent_topic 聚合主主题（写 management.parent_topics）+ 细分 topics 两层；修复 AI topics 键名兼容 bug（topic/name/label，原 74% 标签被丢弃致 172/184 文献无主题）；AI_ENHANCE_VERSION 2 强制重跑；20 主题 生成主/细 MOC 层次（子主题/所属主主题区块）；首页完全退出图谱（无 wikilink）；主题间链接多信号评分（共享细分/共享文献/标题词，排除父子对） |
| D044 | active | AI 字段增强默认关 DeepSeek thinking：config/ai_enhance.yaml 新增 thinking{mode: disabled|enabled, effort}，默认 disabled+low（reasoning_effort=low + thinking.type=disabled），避免推理模型把 max_tokens 烧光在 reasoning 上返回空 JSON（v1 曾 35 调用/11 errors/仅 70/184 items）；实测 1.2s/11 completion tokens |
| D045 | active | Obsidian 主题名同义词归一：exporter 加 TOPIC_ALIASES/_canonical_topic，AI 同义拼写归一到规范名（Large Language Models/LLMs→LLM；MCTS/Monte-Carlo Tree Search/tree search→Monte Carlo Tree Search），collect/hierarchy/paper note 统一应用；修复 LLM/Large Language Models 分裂成两簇、MCTS/tree search 互不相连；真实数据 LLM 37 篇/MCTS 17 篇，LLM↔MCTS 互连 |
| D046 | active | PaperClean 定位“文献基础设施 + 安全执行层”：新增 agent_api Facade（console script `paperclean`），所有操作统一返回 OperationEnvelope JSON；P0 只读操作（capabilities/health/schema/library status/identity resolve + CanonicalPaper）；P1 promotion 纵向切片（identity 确定性查重 → Zotero/Vault 联合 Diff + artifact_hash 审批绑定 → apply→verify→receipt）；幂等靠重解析当前状态不引入 state store；审批绑定不替代人工确认 |
| D049 | active | 参考 Zep/Graphiti 的 episode–entity–fact/provenance 思路，在 Obsidian 实现审查后 YAML 语义图谱覆盖层；`--knowledge-graph-only` 只管理 `40 知识图谱` 范围，不读 Zotero、不扰动文献笔记，真实写入仍经 preview→Diff 审批→apply→verify |
| D050 | active | 论文可同时属于多个 Zotero 集合，PDF bundle 固定来源版本和哈希；云文件配额不足时可回落到本机 Zotero 管理副本，但 receipt 不得声称已完成云文件同步 |

## 4. 已稳定的项目原则

- 本地优先,先可演示、可测试、可复现。
- 系统按论文发现、筛选、整理、分析、综述、Idea、实验和写作拆分为可独立调用的模块，由 Agent 通过结构化接口编排；PaperClean 保持可信数据、Zotero/Obsidian、evidence 和安全门禁核心职责。
- 系统级高层运行时就是当前 Codex 对话；Skill 决定方法，Plugin 提供可发现封装，Pydantic v2 继续定义 PaperClean 的跨模块 JSON 契约。跨会话状态落在 Zotero、Obsidian 和不可变 CurationVersion，不另建总编排数据库。
- checkpoint 只恢复流程，不替代业务事务：外部副作用必须幂等，写入保持 preview → 针对具体 Diff 审批 → apply → verify，输入或 Diff 改变后旧审批失效。
- 复用优先于自研：先调查并尝试成熟开源项目、官方 API、CLI、adapter 或 fork，只有数据契约、安全边界或真实验收无法满足时才写最小自研补丁。
- 当前仅服务个人本地科研，不为商业化、多租户或公开分发优化；许可证类型不作为本地集成的前置淘汰条件，但来源、版本、许可证和明确义务仍需记录，未来分发时重新审查。
- 缺失就是缺失,不能为了页面完整而编造。
- CSV / Zotero 中已有事实字段优先, suggestion 不覆盖事实字段。
- 通用建议型 LLM 输出只能进入 `ai_suggestions` 或 evidence；经全文、schema
  和显式单篇门禁验证的重点论文分析可进入 `management.paper_analysis`。
- Zotero 写入、覆盖、删除、合并必须人工确认。
- 规范化增强字段与整理 tags 可按 Key 更新写回同一 Zotero 库（不新建重复项）；写回前必须落盘回滚快照，任一 GET 失败整轮零写入。
- AI 字段增强原则：AI 推断只补缺、不覆盖已有事实；AI 内容显式标注 `ai-generated`；写回 Zotero 走现有双重确认（`--confirm-write` / `--confirm-tags`）；AI 年份不写 Zotero date。
- 第三讲材料要从真实命令、测试、Diff、summary/evidence 中取例子。
- 教学材料不再决定产品范围。
- Obsidian 自动内容与人工内容必须有明确所有权边界。

## 5. 重要历史节点

- 2026-09-01：长时程 Agent 信用分配语料完成真实入库与图谱验收。Zotero“强化学习”新增 21 篇，标题/集合/重复复验全通过；Obsidian 语义图谱首次 add 19、二次 skip 19；SABCA 正式卡与创意索引写入完成。证据见 `docs/reports/2026-09-01-agent-credit-zotero-obsidian-acceptance.md`。
- 2026-09-01：用户的新研究方向切换为 RACO（冲突目标的 reward-free direct alignment）。当日先完成 1 篇用户锚点 + 20 篇 arXiv 相关工作的文献地图；最近邻为 GAPO/P-GAPO、OrthAlign、PAMA、CTWA、SIPO 和 Reward Consistency。这条是入库前的历史节点，后续已完成 Zotero/Obsidian 写入。
- 2026-09-01：RACO 文献地图进一步完善为系统综述，补充新颖性判据、五层方法谱系、最小深读路线和研究优先级；同时形成当前科研工作流全景，明确 ResearchOrchestrator 已真实打通发现/Candidate Pool/promotion preview，PaperClean 底层写入已验收，但跨仓 apply 与深读→综述→Idea→实验的一键贯通仍未开放。
- 2026-09-01：完成科研工作流架构评审和 RACO 真实入库。20 篇相关工作已进入 Zotero“强化学习”且唯一；RACO 保留附件证据更完整的条目，重复项备份后进入回收站；Obsidian 图谱新增 26 个节点并二次 skip 45。核心工作流 P0 仍是跨仓 WriteAuthorization 语义未统一，等待用户确认整改方案。
- 2026-09-01：RACO 语料完成双重分类和 PDF 版本管理。21/21 同时归入“强化学习”与“多目标优化问题”；20 份新 PDF 作为本机 Zotero 管理附件导入且哈希一致，RACO 复用 v2。云文件配额 300 MB 已满，本轮只验收本机可用，不声称跨设备文件同步。
- 2026-09-04：完成 RACO 及五个最近邻的 146 页本地全文深读，6 篇 Level 2 笔记和 5 份精确图表已写真实 Vault；图谱增至 49 实体/56 关系。
- 2026-09-05：KCD-RACO 作为 DPO 专用诊断候选：多目标 DPO 梯度满足 `H=A^TKA`；独立评审把新颖性降至 4/10，并推动 CPU toy v2 加入有限差分、固定系数受控几何、冲突 F1、KKT residual 和符号证书覆盖率。低秩恢复只在 kernel 有结构时成立，真实 LLM 加速仍待验证。
- 2026-09-05：冻结非线性特征头多 seed pilot 否定显式 full-kernel 效率路线：已物化特征时 B=512 的 kernel/direct median 为 84.91×，随机 sketch 也更慢且误差较大。KCD 后续只保留冲突诊断和 TorchJD/LoRA 真实 autograd 验证。

| 时间 | 事件 | 当前状态 |
|---|---|---|
| 2026-07-23 | 从第三讲讲义扩展为 Zotero 文献整理项目 | active |
| 2026-07-23 | 确认 Zotero 真实字段和三层模型 | active |
| 2026-07-23 | 实现 YAML MVP pipeline | completed |
| 2026-07-23 | 用户导出 Zotero CSV, CSV 成为 baseline | active |
| 2026-07-23 | 实现 CSV loader、column mapping report、真实 CSV build | completed-active |
| 2026-07-23 | 决定 HTML 筛选视图后置, 先做字段增强和 LLM stub | active |
| 2026-07-23 | 实现 deterministic enhancement layer 和 LLM advisor stub | completed-active |
| 2026-07-23 | 实现 creator 类型映射和 CSV bad cases | completed-active |
| 2026-07-23 | 增强 HTML evidence dashboard:warning 筛选、creator 类型、CSV mapping、row warnings | completed-active |
| 2026-07-23 | 实现默认关闭的 Crossref external resolver 骨架和 request/response 日志 | completed-active |
| 2026-07-23 | 小规模联网测试:已知 Crossref DOI 成功, arXiv DOI 在 Crossref 返回 404 | completed-active |
| 2026-07-23 | 实现 Zotero Web API item payload 映射和 dry-run/write sync CLI | completed-active |
| 2026-08-01 | 产品升级为 Zotero → Obsidian 科研知识系统 | active |
| 2026-08-01 | 完成开源生态调研，确定 Pyzotero / JSON Canvas / ZotLit 路线 | active |
| 2026-08-01 | 实现 Obsidian 文献笔记、主题 MOC 和 Canvas 阶段 1 | completed-active |
| 2026-08-02 | 实现 manifest、dry-run、人工区保护、冲突和 stale 检测 | completed-active |
| 2026-08-02 | 建立 v1.0.0、CHANGELOG 和 main/feat 分支治理 | active |
| 2026-08-02 | 完成 Pyzotero 本地只读接入、ZotLit frontmatter 和 annotations 阶段 3 | completed-active |
| 2026-08-02 | 首次 Local API 连接被拒；启动 Zotero 后复测成功 | resolved-environment |
| 2026-08-02 | 启动 Zotero 后完成 9 篇真实文献到隔离测试 Vault 的首次端到端验收 | completed-with-manual-tag-gap |
| 2026-08-02 | 修复 `children(PDF)` 导致的 annotation 漏抓，24 条真实标注完成定向复验 | resolved-verified |
| 2026-08-02 | Zotero 9.0.6 上完成 47 篇文献、667 条 annotation 的较大规模隔离 Vault 验收 | completed-verified |
| 2026-08-02 | 参考 paper-analyze 将逐条 annotation 镜像改为两级科研笔记；47 篇测试 Vault 完成迁移 | completed-verified |
| 2026-08-02 | 修复 Obsidian 空格 tag、HTML/LaTeX、人工 comment 和 paper-analyze 五维评分一致性 | completed-verified |
| 2026-08-02 | 47 篇测试 Vault 从 Zotero Key 文件名安全迁移为论文标题，Canvas 与 human 区复验通过 | completed-verified |
| 2026-08-02 | 47 篇测试 Vault 移除重复 Zotero Key/URI，二次 dry-run 49 skip | completed-verified |
| 2026-08-02 | 阶段 4 完成 DeepSeek Flash 真实单篇分析：6 个公式、6 个裁剪图表、8.4/10，二次同步 186 skip | completed-verified |
| 2026-08-03 | 第二篇 TRPO Flash 成本验收：22,597 tokens、约 0.032122 元；修复双栏 PDF 整页截图回退，4 张图表目检通过 | completed-verified |
| 2026-08-07 | 实现 Zotero 按 Key 更新写回（--update）+ 写前快照回滚（--rollback）；全量 95 passed；真实 baseline 离线 dry-run 184 条全 no_changes | completed-verified |
| 2026-08-07 | 关键词子核 note + 首页去中心 + 移除总览 Canvas，真实 Vault 重新生成；全量 102 passed | completed-verified |
| 2026-08-07 | Flask 交互面板 + 关键词词表/增强策略配置数据化 + 沉淀 zotero-ops skill；全量 128 passed，build 回归与现状一致 | completed-verified |
| 2026-08-14 | AI 字段增强轨道（DeepSeek 批量推断 + 置信度门禁 + 图谱重要性着色 + Zotero 写回 ai-generated 标注）；全量 184 passed，build 回归一致 | completed-verified |
| 2026-08-14 | 封存 CSV：我的文库.csv → archives/（冻结基线仅回归）；build --local 走 Zotero Local API key 读入全流水线；tags 写回改合并不替换；面板默认源切 Local API；全量 196 passed | completed-verified |
| 2026-08-14 | 用户确认系统长期采用“独立科研模块 + Agent 编排”，开源项目整体复用/adapter/CLI/API/fork 优先于自研；个人本地使用不以商业分发许可证兼容性作为前置门槛，D038 替代 D021 | active |
| 2026-08-15 | 新增持续自然语言交互、可视化工作流、人工审批和长任务恢复为一级需求；D039 选定 LangGraph + Pydantic v2 + Agent Chat UI，CrewAI/PydanticAI 降为可选子模块 | active-design |
| 2026-08-15 | Research Cockpit MVP 完成：三段 interrupt、SQLite 重启恢复、Candidate Pool、Promotion Diff、artifact hash 审批与三栏前端；全量 214 passed，真实写入 0 | completed-verified-mvp |
| 2026-08-15 | Research Cockpit 抽离为独立 ResearchOrchestrator；增加持续对话输入和确定性 Supervisor；独立 13 passed，PaperClean 移除 LangGraph 与编排代码 | completed-verified-decoupling |
| 2026-08-15 | 废弃 Canvas 路线：Obsidian 关系图谱配色写 .obsidian/graph.json colorGroups（分层 + importance），apply 时删除废弃 90 地图/*.canvas 保留个人 canvas；全量 214 passed | completed-verified |
| 2026-08-17 | Agent Facade P0+P1：agent_api 包统一 OperationEnvelope 机器接口 + identity/promotion 纵向切片（审批绑定 artifact_hash、幂等靠重解析）；新增 43 测试，全量 269 passed；P0 冒烟与 promotion preview 对隔离测试 group 6633124 通过（apply/verify 真实写入人工验收待 API key） | completed-verified |
| 2026-08-31 | 完成长时程 LLM Agent 计算高效信用分配范围综述：SkillHub 安装并使用 systematic-literature-review，增量补充 TRCA、ABSeeker、Memory-R2、HiPER、VinePPO 与 horizon-length study，最终原文核验 22 篇方法/实证论文 + 1 篇系统综述 | completed-research |
| 2026-08-31 | 完成 23 篇核心语料的 Zotero 去重与写入预览：GiGPO/VinePPO 已存在，21 篇待导入“强化学习”；真实 Zotero 与 Obsidian 仍等待逐 Diff 审批，尚未写入 | preview-awaiting-approval |
| 2026-08-31 | 完成三路线 Idea 头脑风暴，优先 SABCA（阶段自适应 rubric/anchor/branching 预算路由）；初步新颖性检索未发现直接同构方法，正式 Idea 卡与实验需用户选定后落盘科研 Vault | ideation-awaiting-selection |
| 2026-09-05 | 完成 KCD-RACO 新颖性初检、核分解和修订版 CPU 微型实验；真实 Vault 图谱 71 笔记幂等，下一步为小模型真实 autograd/wall-clock 验证 | toy-dpo-gradient-validated |

## 6. 当前可验证状态

最新已知验证:

```bash
conda run -n zotero-lit python -m pytest
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real   # key 读入（需 Zotero 运行）
conda run -n zotero-lit python -m zotero_lit.build archives/我的文库.csv --out dist_archived_regression  # 归档回归
```

最新测试结果：

```text
269 passed
```

归档 CSV（真实 Zotero 导出）build 摘要:

```json
{
  "records": 184,
  "errors": 0,
  "warnings": 368,
  "warning_counts": {
    "duplicate_doi": 16,
    "missing_abstract": 52,
    "missing_authors": 16,
    "missing_doi": 87,
    "missing_pdf": 13,
    "missing_topics": 184
  },
  "decision_counts": {
    "deterministic_enhancement:suggested_field": 62
  },
  "ai_suggestion_counts": {
    "missing_field_explanation": 184,
    "summary_suggestion": 184,
    "topic_suggestion": 184
  }
}
```

## 7. 后续开放问题

- 真实 Zotero 库的写回与回滚人工验收（需 API key + `--sync-zotero --confirm-write [--confirm-tags]`）；写回字段目前只有 DOI/ISSN/tags，后续增强字段自动覆盖。
- stale 文件的删除/归档是否需要独立确认计划和回收站。
- manifest 损坏时如何提供备份恢复与重建审计。
- 是否扩展更多 Zotero 条目类型专用字段,如会议、专利、法律、媒体类字段。
- HTML evidence dashboard 是否进入下一阶段, 加入组合筛选、record detail、field_sources / ai_suggestions 展示。
- 是否优先扩展 arXiv fallback resolver,再做 Semantic Scholar、OpenAlex resolver,以及 candidate promote / manual confirmation 流程。
- 是否实现 Zotero PDF attachment 上传和 collection key 映射。
- 后续如何做多模型/多次运行的评分稳定性与成本评估。
- 是否为 group library、超大文库和增量 `since` 同步增加真实库性能测试。
