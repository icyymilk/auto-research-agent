# 主会话交接文档

日期: 2026-09-20

## 2026-09-20 Zotero LOCAL_ONLY 写入纠正

- 独立子 Agent 审核确认：现有 `promotion apply`、`ZoteroSyncClient` 和 bundle 脚本是 Web API 远端写入，不是本地写入。它们在 `research-workbench` 的 LOCAL_ONLY 模式下现已禁止。
- Skill 契约升级为 v3：只允许 Zotero 10+ loopback Local API `users/0`；禁止 Web API、Connector、GUI、Run JavaScript、SQLite 及任何回退；PDF 只允许 `linked_file`。
- 新增只读 `local_zotero_preflight.py --require-write-ready`。当前 Zotero 9.0.6，缺 server ID/本地 key，且本地 writer 未经真实 E2E；预检退出码 2，所以后续 Zotero apply 零写入阻断。
- 唯一凭据文件为 `/Users/cyx/Downloads/GIT仓库/PaperClean/.env`，权限已收紧为 `0600`。本地 key 名为 `ZOTERO_LOCAL_API_KEY`；旧 `ZOTERO_API_KEY` 是远端 key，LOCAL_ONLY 流程不读取、不使用。
- 若 Zotero Desktop 开启数据同步，本地写入的元数据仍可能由 Zotero 随后同步到云端；`linked_file` PDF 文件本体不上传。
- 删除已被当前插件替代的 `.claude/skills/zotero-ops/`，以及只走 Web API 的一次性 `scripts/apply_zotero_bundle.py` 和专属测试。通用历史 `zotero_sync`/`promotion` 仍有库内调用者，保留但由 LOCAL_ONLY Skill 明确禁止。

## 2026-09-16 深读来源与 MCP v0.4.0

- ResearchTopics 的 `literature/zotero-deep-readings/<date>/` 现为全文核读与深读正文的权威来源，Obsidian 由 PaperClean 定向投影；2026-09-16 真实批次已核验 17 Markdown / 15 images。
- 新增 artifact-hash 绑定的 deep-reading preview/apply/verify 和薄 MCP stdio adapter；MCP 共 5 个工具，不增加后台服务或第二套状态库。
- research-workbench 与 paper-analyze Skill 已明确：Zotero 补齐已核实发表状态、venue/year；未确认会议写 preprint；PDF 使用本地持久链接，不上传 Zotero Storage。
- Plugin 升级 v0.4.0，并以 `paperclean-research-workbench@personal` 安装启用；定向测试 5 passed，Plugin/Skill 校验通过。验收见 `docs/reports/2026-09-16-deep-reading-mcp-acceptance.md`。
- 后续质量审计确认 9 月 16 日 15 篇全文范围笔记未达到 9 月 11 日深读基准，现标记 `needs-upgrade`。MCP/哈希验收只证明同步一致，不能替代 `paper-analyze` 的内容覆盖验收。

## 2026-09-08 Research Workbench fast ingest v0.3.0

- 独立子 agent 完成对抗性审计；v0.3.0 将规则收敛为七条最小安全内核：稳定身份、事实补空、人工作品保护、禁止永久删除、PDF 可追溯、模糊写入先精确重读、一次 preview/一个逻辑 apply/一次定向 verify。
- 批次改为逐项容错并持续写 receipt checkpoint；单篇失败不再使整批无回执中止。对话默认只输出计数和失败项，完整响应仅按需查看。
- `--item-key` 通过一次批量 Local API 读取只同步目标 reading cards；不触碰首页、MOC、关键词页、manifest stale 或 graph config，消除过滤记录截断全库聚合页的风险。
- PDF 优先复用父条目上的任意现有 PDF。`--attachment-mode auto` 只尝试一次 stored upload；遇配额错误后清理失败壳条目，并把本批余项复制到 `--linked-root` 持久目录后创建 linked attachment。
- `research-workbench` 主 Skill、fast-ingest 参考和旧 `zotero-ops` 入口已去重；契约升级 v2，状态名统一为 `present/attached_stored/attached_linked/downloaded_unattached/unavailable/failed`。
- 定向验收 `39 passed, 5 warnings`，warning 均为既有 SWIG deprecation；未执行真实 Zotero/Vault 写入。先前 10 篇真实批次的 8 个链接仍指向当时的 `dist_moo_survey_import_20260908/pdfs`，本轮未擅自迁移。

## 2026-09-07 科研课题与 PaperClean 已拆仓

- 具体课题的综述、Idea、推导、实验、评审、Vault 导航源文件和综合研究图谱已迁往相邻仓库 `/Users/cyx/Downloads/GIT仓库/ResearchTopics`，初始提交为 `28532db`。
- PaperClean 现在只保留 Zotero/Obsidian 可信事实、查重整理、图谱渲染、preview/apply/verify、evidence 和人工内容保护。Research Workbench Plugin 继续属于 PaperClean。
- 外部图谱继续由 PaperClean `--knowledge-graph-config` 读取，不形成 Python import 依赖。候选图谱保持 26 documents / 74 entities / 98 relations / 100 notes。
- 本文下方 2026-08-31 至 2026-09-07 的课题详情保留为历史证据；其中 `docs/ideas`、`docs/derivations`、`experiments` 等旧路径表示事件发生时的位置，不再是当前入口。
- 当前 PaperClean 分支：`feat/research-topic-separation-v1`。拆分前课题全量基线：`7b483b8`；拆分设计检查点：`5e0c2a2`；迁移提交：`68faaae`。
- 拆分验收见 `docs/reports/2026-09-07-research-topic-repository-separation-acceptance.md`；两个仓库当前都仅有本地 Git 历史，尚未配置远端备份。
- 拆分本身不修改 Zotero 条目、PDF 或 Obsidian 人工内容。

## 2026-09-07 PC-RACO 故事优先探索

- 从 RACO/CAGrad/MGDA 空白重新按“承诺→矛盾→优化对象→性质→反例→实验”构思。固定预算 BM-RACO 能约束归一化后系数，但明显增加 CAGrad dual gap，已降级为消融。
- 当前保留的 PC-RACO 不是新梯度聚合器，而是 `RACO correction-coefficient auditing + minimum relaxation certificate`：对指定 dual-gap 消除率，求最小 $\max_i q_i/w_i$；超出硬预算则报告不可行。
- 已证明一族真实 RACO dual 最优解 $G=[1,-a]$、$w=(1-\epsilon,\epsilon)$ 产生 $q_2/w_2=1/\epsilon\to\infty$；另有固定 SPD 条件数 $10^6$ 使欧氏 RACO 加权方向翻转的构造。
- 微型实验含 180 个随机问题和两种权重分布；共 9350 次求解、失败 0。温和权重下消除 50%/90% dual gap 的平均最小松弛约 1.68/4.48，偏斜权重下约 14.42/607.67；这些不是行为偏好倍数。
- 独立评审从 Major→Minor→Pass；Pass 只认可理论、数值和审计定位内部一致，不认可真实 LLM 效果、完整 MAdam 比较或投稿级新颖性。
- Obsidian graph-only apply 为 add 16 / update 1 / skip 83 / conflict 0 / stale 0；最终 dry-run skip 100。图谱现为 26 documents / 74 entities / 98 relations / 100 notes，三个专题导航文件哈希一致。本轮未修改 Zotero。
- 入口：`docs/ideas/2026-09-05-pc-raco-preference-contract.md`、`docs/derivations/2026-09-05-pc-raco-preference-contract-derivation.md`、`docs/reports/2026-09-05-pc-raco-micro-experiment.md`、`docs/reports/2026-09-07-pc-raco-independent-review.md`、`experiments/bm_raco_micro/`。
- 下一步仅允许 LoRA/AdamW instrumentation pilot：加入完整 MAdam 强基线，并检验证书能否预测 primal worst-objective improvement 与最终行为偏移。

## 2026-09-05 多目标四 Idea 候选赛

- 从既有 RACO 综述的冲突来源、噪声、batch 波动和按需处理四个空白提出 CAM-DPO、BS-RACO、CABS-DPO、SACR-DPO，并用统一 CPU/NumPy 合成实验比较。
- 独立评审首轮为 Major：CAM 的行内/跨行分解不具样本拆分不变性，且 coefficient-only 基线 100% 击败 CAM；SACR 的生成器同时规定类别和哪个处理器占优，构成循环论证，v1 还误用了逐目标归一化梯度。
- v2 已改用原始目标梯度、加入强基线和 4×5 敏感性网格，并将结论降级。最终独立复审 Pass，但只认可否定性结论：没有一个 Idea 可以直接进入确认性训练。
- BS-RACO 的 90% bootstrap 门在三类噪声下误触发率 0%–0.67%，但召回仅 8.67%–11.33%、不确定率 90%–92%，淘汰为独立路线。CABS 的 oracle 联合分层使 Gram 误差降低 11.51%、符号误判降低 9.95%、batch 方差降低 20%，仅作工程基线。
- CAM/SACR 只保留为去混杂科学问题；下一步最多做真实 DPO pair 的 autograd instrumentation smoke test，不能宣称算法有效。
- Obsidian graph-only apply 为 add 11 / update 7 / skip 66 / conflict 0 / stale 0；最终 dry-run skip 84。当前图谱为 19 documents / 65 entities / 85 relations / 84 notes；两个专题索引已同步。本轮未修改 Zotero。
- 入口：`docs/reports/2026-09-05-multi-objective-four-idea-tournament.md`、`docs/reports/2026-09-05-multi-objective-four-idea-independent-review.md`、`experiments/moo_idea_tournament/`。

## 2026-09-05 KCD-RACO 新 Idea 与 CPU 微型实验

- 在 AC-RACO 之外新增更具结构性的新方向 `KCD-RACO`：对同批 response pair 的多目标 DPO 梯度精确分解为 `G=JA`、`H=A^TKA`。`A` 表示偏好标签/置信度，`K=J^TJ` 表示模型切空间几何；Idea 卡位于 `docs/ideas/2026-09-05-kcd-raco-kernel-conflict-decomposition.md`。
- 经独立评审，新颖性下调为 4/10、overlap medium-high。Jacobian Descent/TorchJD 已覆盖通用 Jacobian Gramian 和 instance-wise 目标；候选增量只保留 DPO 专用解释、标签—模型诊断和端到端净节省。尚未完成投稿级系统查重。
- CPU/NumPy v2 微型实验已完成：独立有限差分 DPO 梯度误差 `6.19e-9`；固定同一系数矩阵改变几何时，identity-kernel 系数代理的冲突 F1 为 0.303–0.515、漏报率 45.0%–66.1%；内在 rank-3/rank-4 的冲突 F1 为 1，簇结构 rank-8 为 0.9988，各向同性 rank-4 的修正方向余弦仅 0.812。
- 结论只支持“机制与条件性可压缩”，不支持真实 LLM 加速。下一步唯一优先项是在小 Transformer 或 Qwen 0.5B LoRA/head 上测真实 kernel、两次聚合 backward、显存、wall-clock 与 Pareto 指标。
- Obsidian 已新增 KCD Idea、两轮实验和评审文档，并按“问题→分解→近似→正/负实验”更新关系；图谱当前为 13 documents / 60 entities / 74 relations。全部 apply 均为 conflict 0，最终幂等 dry-run 应为 `skip 73`，三个导航文件哈希一致。
- 第一轮独立评审为 Major Revision、v2 复审为 Minor Revision；已修复循环验证、代理误命名、系数—几何混杂、类别不平衡、求解器未收敛、证书未实测及八项报告语义问题。高精度基准 KKT 残差均值低于 `7.3e-10`。实验报告和评审回执位于 `docs/reports/2026-09-05-kcd-raco-*.md`；可复现入口位于 `experiments/kcd_raco_micro/`。
- 后续冻结非线性特征头 v2 pilot 使用 3 data seeds × 3 nested sketch seeds 和随机交错计时：在已物化 $F,A$ 的 CPU 算子层，显式 pair kernel 相对直接目标梯度 Gram 在 B=32/128/512 时 median 慢 1.42×/4.44×/84.91×；rank-8 sketch 也慢 1.17×/1.61×/2.36×，Gram median 误差 0.610/0.581/0.536。
- 因此 full-kernel 加速主张已删除，KCD 状态收缩为“诊断假设 + TorchJD/LoRA 真实 autograd pilot 待做”。冻结头 v2 独立复审为 Pass，但不能外推 Transformer backward/GPU/训练 Pareto；报告位于 `docs/reports/2026-09-05-kcd-raco-frozen-head-pilot.md`。

## 2026-09-05 AC-RACO Idea 与数学推导

- 从 RACO、PSMGD、FAMO、GAPO/P-GAPO 等工作提炼出 `AC-RACO`：用锚点 Gram、有效梯度光滑上界与累计真实参数位移，在当前 backward 前认证固定用户加权梯度；证书失败才执行完整 RACO。
- 完整推导位于 `docs/derivations/2026-09-05-ac-raco-mathematical-derivation.md`，包含稳健 Gram 下界、聚合共同下降、固定步长逐目标下降、RACO 型 $O(1/T)$ 加权驻点界、`T+(m-1)K` objective-backward 成本和七类反例。
- 独立子 Agent 首轮给出 Major Revision，指出晚拒绝使成本与固定步长收敛不一致；新增 anchor-only 范数上界 $U_w(D)$ 后复审降为 Minor，完成边界修订后确定性版本 Pass。报告见 `docs/reports/2026-09-05-ac-raco-independent-review.md`。
- 新颖性从 7/10 下调到 5/10、medium-high overlap：PSMGD 已覆盖周期复用与 BP complexity；潜在贡献只限于状态证书、固定用户权重、不复用旧方向和 RACO 回退的组合。
- 真实 Obsidian 已新增 AC-RACO Idea、推导、PSMGD、锚点证书、证书审计和 AC-RACO 图谱节点；图谱为 9 documents / 53 entities / 64 relations。最终幂等 dry-run 为 `skip 62`，其余动作全 0；专题首页与 Idea 索引和仓库源文件哈希一致。
- 数值检查：修订后 30,000 组随机几何、693,524 个不等式/上界检查无违例；RACO 方向系数另做 1,000,000 组随机扫描无负 gap。
- 尚未完成：随机小批量全局收敛、DPO 可计算浓缩半径、AdamW 理论、有效深网光滑常数估计、真实 wall-clock 加速和投稿级新颖性确认。下一步只应先做二维二次函数与 0.5B pilot。
- 自动化全量回归：`341 passed, 5 warnings`，warning 均为既有 SWIG `DeprecationWarning`。

## 2026-09-04 多目标优化六篇核心论文深读

- 多目标优化已建立人可读专题入口 `/Users/cyx/Documents/论文阅读/10_专题/多目标优化/00 专题首页.md`。两篇综述、六篇精读、Idea 索引和实验索引已集中到该专题；`40 知识图谱` 只承担机器关系层。迁移图谱 apply 为 `move 2 / update 26 / skip 28 / conflict 0 / stale 0`，二次 dry-run 为 `skip 56`，全量回归 `341 passed, 5 warnings`。
- 用户要求不调用 DeepSeek，由 Codex 基于 Zotero 已关联的本地 PDF 深度分析 RACO、GAPO/P-GAPO、SIPO、Reward Consistency、PAMA 和 OrthAlign。6/6 source-check 成功，共 146 页，版本与全文文本哈希见 `docs/reports/2026-09-04-multi-objective-core-paper-deep-reading.md`。
- 6 篇 Level 2 笔记已迁移到真实 Vault `/Users/cyx/Documents/论文阅读/10_专题/多目标优化/20 论文精读/`，迁移前后 SHA-256 一致；5 篇嵌入精确裁剪图表。PAMA 自动裁剪退化为整页，依 D031 不嵌入。
- 图谱新增 6 个具体方法、2 个问题、2 个实验和 18 条 provenance 关系。首次 apply `add 11 / update 11 / skip 34 / conflict 0 / stale 0`；最终 dry-run `skip 56`。图谱当前为 7 documents / 49 entities / 56 relations。
- 核心判断：RACO 的真正边界是无显式 reward model 的多目标 DPO 加用户权重裁剪 CAGrad；不能声称它首次解决多目标梯度冲突。优先 Idea 细化为 uncertainty-gated RACO，并新增 proxy-direction fidelity audit。
- 本轮 Zotero 仅读，未更改条目、集合或附件；未向外部模型发送 PDF 或未公开思路。深读验收见 `docs/reports/2026-09-04-multi-objective-core-paper-deep-reading-acceptance.md`，目录迁移验收见 `docs/reports/2026-09-04-multi-objective-vault-topic-layout-acceptance.md`。

## 2026-09-01 RACO / 冲突目标的 Reward-free Alignment 新方向

- 用户确认不再把独立 ResearchOrchestrator 作为生产总编排。当前路线是：Codex 日常对话负责高层判断，科研方法作为 Skill，Plugin 打包 Skill 与 PaperClean 工具，PaperClean 继续负责 Zotero/Obsidian 确定性执行和版本留档。D053 已替代 D039/D041；ResearchOrchestrator 冻结为历史原型。
- `feat/research-workbench-plugin-v1` 已建立仓库内 `paperclean-research-workbench` Plugin：第一版只包含自动发现的 `research-workbench` Skill，复用现有 `paperclean` CLI，没有 MCP、后台服务、独立 UI 或新状态库。官方 Plugin/Skill 校验、3 项插件契约测试和全量 `334 passed, 5 warnings` 已通过；尚未安装到个人 marketplace，也未触碰真实 Zotero/Vault。
- 用户要求把个人科研流程简化为“自动查重 + AI 判断疑似项 + 自动整理 + 每版方案留档”，尽量不做逐项审批。`curation resolve` 已接收 AI reuse/create 决定、消除 ambiguous conflict、保存不可变版本链；Zotero 更新只补空字段，并在执行时重读嵌套字段。下一步由 Codex 通过新 Plugin Skill 自动产出决定并调用 CLI，再接安全自动 apply/回退。

- 工作流 P0 首个整改切片已实现于 `codex/promotion-authorization-v1`：新增版本化 `WriteAuthorization`，PaperClean 在副作用前校验 plan operation/hash/target/action/expiry/idempotency；`promotion finalize` 生成 `PromotionBundleReceipt`，显式区分 `promoted / partially_applied / failed`。全量 `321 passed, 5 warnings`，真实写入 0。ResearchOrchestrator 生产 apply gate 仍关闭，Vault apply 尚未实现。

- 用户将新研究方向指定为 *Reward-free Alignment for Conflicting Objectives* (RACO)。以用户提供的题名/作者/摘要为锚点，运行一次 arXiv `multi-objective alignment` + `cs.CL` relevance 检索，取 20 篇，总计纳入 21 篇。RACO 未进入该检索 top-20，arXiv ID/日期未验证，文档明确保留该证据边界。
- 最近邻工作：GAPO/P-GAPO（多梯度 + 用户权重）、OrthAlign（参数正交子空间）、PAMA（闭式 Pareto RLHF）、CTWA（协方差干扰与动态调权）、SIPO/Reward Consistency（数据端解冲突）。RACO 的真正差异是 pairwise direct loss + clipped conflict-averse direction + 不训显式 RM，不只是“多目标 DPO”。
- 建议的三个切口：Noisy-RACO（偏好噪声/循环）、Prompt-Adaptive RACO（权重随 prompt 变）、Data-consistent RACO（只对冲突样本启用裁剪）。
- RACO 文献地图已升级为可直接阅读的系统综述：补充 APA/范围元数据、中心新颖性判断、五层方法谱系、最小深读路线和选题优先级。当前建议 `Data-consistent RACO > Noisy-RACO > Prompt-Adaptive RACO`，但三者均尚未被用户正式选定为 Idea。
- `docs/guides/2026-09-01-current-research-workflow-overview.md` 记录的是 D053 之前的两仓工作流，现已标记为历史基线；当前入口改为 Plugin 设计与实施计划。
- 工作流架构评审的 P0 契约切片已完成离线实现；尚缺生产 apply gate 与真实隔离库验收。P1 仍是贯穿 Candidate/Zotero/Vault/Review/Idea/Experiment 的 Research Object、不可变 Evidence/Idea Snapshot，以及外部 Skill 任务回流事件。
- RACO 写入已完成：Zotero“强化学习”新增 20 篇，写后 20/20 唯一存在、错集合 0。RACO 锚点保留附件证据更完整的条目；较早重复项已在备份后移入回收站，可恢复。Obsidian 图谱 apply add 26 / skip 19 / conflict 0 / stale 0；二次 dry-run skip 45。验收见 `docs/reports/2026-09-01-raco-zotero-obsidian-acceptance.md`。
- 详细报告：`docs/reports/2026-09-01-raco-conflicting-objectives-literature-map.md`；包含 A/B/C 级阅读顺序、方法矩阵、5 个主题、21 篇注释和 APA 参考文献。后续已完成 Zotero/Obsidian 入库、双重分类、PDF 关联以及六篇核心论文全文深读。

## 2026-08-31 长时程 Agent 信用分配文献综述

- 完成 `Compute-Efficient Credit Assignment for Long-Horizon LLM Agents` 范围综述，核验 22 篇方法/实证论文与 1 篇 2026 系统综述；报告位于 `docs/reports/2026-08-31-compute-efficient-agent-credit-assignment-literature-review.md`。增量补充 TRCA、ABSeeker、Memory-R2、HiPER、VinePPO 和 horizon-length study。
- 在 SkillHub 选择并安全审查 ByteDance DeerFlow `systematic-literature-review` skill；已安装到用户级 Codex skill 目录。主 arXiv 精确查询仅命中 COSAC，报告透明记录该限制，并以原始标题/术语族检索补充语料，没有伪称 PRISMA 全召回。
- 核心结论：1.5B–4B 足以研究信用分配；最关键空白是统一环境调用、生成 token、scoring、critic 与恢复成本后的 budget-matched 比较，以及直接的 failure-localization 正确性指标。
- 推荐下一课题更新为 `Stage-Adaptive Budgeted Credit Assignment (SABCA)`：早期稀疏 rubric、中期低成本 anchor、estimator 分歧高时选择性 suffix branching；优先先做离线 credit correctness/cost pilot，再启动在线 GRPO。
- Zotero 真实导入已完成：二次核验 selected target=“强化学习”后导入 21 篇。Local API 复验为 **21/21 标题各一条、missing 0、duplicate 0、wrong collection 0**；GiGPO 和 VinePPO 全库仍各 1 条。
- Zep 启发的轻量语义图谱已 apply 到本地 `<OBSIDIAN_VAULT>`：3 source episode、16 实体、21 条 provenance 关系，首次 **add 19 / conflict 0**；二次 dry-run **skip 19 / conflict 0 / stale 0**，幂等性成立。
- 通俗指南已落盘 `docs/guides/2026-08-31-agent-credit-assignment-plain-language-and-advisor-guide.md`；SABCA 正式卡已写入科研 Vault `论文阅读/30_Ideas/SABCA：阶段自适应预算信用分配.md`，与仓库审核版 SHA-256 一致；`创意索引.md` 已更新且 SABCA 只出现 1 次。自动 arXiv 查重因会外发未公开 Idea 组合关键词而未执行。
- 真实写入验收报告：`docs/reports/2026-09-01-agent-credit-zotero-obsidian-acceptance.md`。
- 实现与回归：`src/zotero_lit/obsidian/knowledge_graph.py`、exporter/sync/CLI 覆盖层及测试；全量 **309 passed, 5 warnings**。设计/实施/预演证据见相关 plans 与 report。

## 2026-08-17 Agent Facade P0+P1：PaperClean 定位"文献基础设施 + 安全执行层"（优先阅读）

- 用户明确 PaperClean 不是"科研 Agent 本身"，而是上层 Agent 可信任的
  **"文献基础设施 + 安全执行层"**（科研系统的"编译器 + 数据库事务层"）。新增
  `src/zotero_lit/agent_api/`（console script `paperclean`）作为统一机器接口：
  **所有操作返回 `OperationEnvelope` JSON**（schema_version/operation/
  operation_id/status/input_hash/artifact_hash/side_effects/artifacts/warnings/
  errors/receipt），Agent 只解析这一种结构，不读日志/HTML。契约版本
  `paperclean.*.v1`（envelope/canonical-paper/identity-resolution/promotion-plan/
  operation-receipt/capabilities/health），可 `paperclean schema --out` 导出 JSON Schema。
- **P0 只读基础**：`capabilities` / `health` / `schema` / `library status` /
  `identity resolve` + `CanonicalPaper` 投影（`record_to_canonical`，arxiv_id 只进
  `identity` 不写回 fact）。纯增量，未触碰 build/zotero_sync/obsidian_sync 现有写入逻辑。
- **P1 promotion 纵向切片**：`identity resolve` 确定性查重（zotero_key 精确 →
  归一 DOI → 归一标题+首作者，同层多命中 ambiguous 不自动合并）→ `promotion preview`
  生成 Zotero/Vault 联合 Diff + `artifact_hash` → 审批 → `promotion apply` →
  `promotion verify` → `OperationReceipt`。
- **审批绑定与幂等**：apply 先重算当前库状态 preview，`--approved-hash` 必须等于当前
  Diff 的 artifact_hash 否则 `STALE_APPROVAL`（退出码 5）；**幂等不引入 state store**
  （D041）——重复 promote 命中"已在库"→ skip。审批绑定是 agent 级门禁，**不替代**
  既有 `--sync-zotero --confirm-write` / `--confirm-tags` 人工确认。
- **退出码**：0=ok、3=Zotero 不可用、4=输入校验、5=审批失效、6=写验证失败、1=其它；
  错误统一 `TypedError`（retryable/safe_to_retry/side_effects_may_have_occurred）。
  `WRITE_OUTCOME_AMBIGUOUS`（退出码 1）：create 响应未返回 item key，写结果未确认，
  side_effects_may_have_occurred=True / safe_to_retry=False，Agent 先 verify 再决定重试。
- **测试**：新增 tests/test_agent_api.py + test_health.py + test_identity.py +
  test_promotion.py（44 例，含 CLI capsys + FakeZoteroClient apply/幂等/STALE_APPROVAL/
  WRITE_OUTCOME_AMBIGUOUS/verify）。全量 **300 passed**（深审修复 +20 回归 + 中低危项
  收束 +10 回归；见下方两个修复块）。
- **E2E 验收（已完成，2026-08-17）**：对隔离测试 group 6633124 走通真实写入全链路：
  干净 preview（create 1）→ apply（创建 BZ2NEUMV，receipt.created=[BZ2NEUMV]）→
  verify（verified=True, checked=1）→ 重放同一 plan 触发 **STALE_APPROVAL**（退出码 5，
  因库状态变化 diff 改变）→ 全新 preview 变 skip（幂等靠重解析成立，matched
  BZ2NEUMV）→ 再 apply 纯 skip 零写入。**E2E 抓到真 bug**：Zotero Web API 写响应是
  `{"successful": {"0": {"key": ...}}, "failed": {}}` 而非扁平数组，原解析逻辑误报
  "无 key"→ 已修 `_extract_created_keys` + 引入 `WRITE_OUTCOME_AMBIGUOUS`。测试条目
  （78E2HD27/DNUG48WZ/RFDHJC5N/BZ2NEUMV）均已清理。
- **冒烟**（Zotero 运行中）：`capabilities`、`schema --out`（7 文件）、`health`（Local
  API ok）、`library status --limit 3`（真实库 3 篇 in_library）、`identity resolve`
  （命中 PPO in_library / 未命中 not_in_library）、`promotion preview` 对隔离测试
  group 6633124 生成 create 计划。
- **跨仓交接**：给总调度系统 ResearchOrchestrator 的 adapter 交接文档已就绪
  （`docs/orchestrator-adapter-handoff.md`，含操作清单/Envelope 契约/promotion 审批/
  幂等/退出码/安全边界/E2E 验收证据/接入步骤）；`capabilities` 已把 `promotion.apply`/
  `promotion.verify` 标记为 `available=true`（P1 验收后翻转）。
- 决策见 `docs/decisions.jsonl` D046；计划见
  `docs/plans/2026-08-17-agent-facade-p0-p1.md`；契约见 `spec.md` §8.6。
- **深审修复（2026-08-17，写入可信度）**：按深审结论修复"写失败记为成功"等设计问题。
  1. apply/verify **写目标必须与 plan.target 一致**（CLI 覆盖 → INPUT_VALIDATION_ERROR
     退出码 4；promotion_apply 内部对写客户端再校验）；
  2. **DOI 冲突→conflict**：候选与库内记录 DOI 不同不再自动 update 覆盖，preview 标
     conflict；
  3. **统一写返回检查**：`zotero_sync` create/update/rollback 都核对 successful/failed，
     失败进 plan（`failed`/`failures`）且 CLI 退出码非零；promotion update PATCH 失败抛
     WRITE_VERIFICATION_FAILED；
  4. **verify 核对 update 实际字段值**（DOI/publicationTitle），不只查存在性；
  5. **中文标题去重**：`_normalized_title_key` 保留 Unicode，空 key 不分组，杜绝中文
     论文假重复丢笔记；
  6. **tags 合并保留 type**（0=automatic/1=manual），消除重复 PATCH 与 type 丢失。
  全量 **300 passed**；详见 `spec.md` §8.6 与交接文档。
- **中低危项收束（2026-08-17，#80）**：逐项评估后修复 7 个真实问题。
  1. **normalizer 空值健壮**：YAML 显式 `topics:`/`authors:` 等空值（PyYAML→None）不再
     TypeError，`_as_list` 统一兜底，单字符串也按单元素包裹；
  2. **Local API limit>100 翻页**：`fetch_local_records` 不再 `min(limit,100)` 静默截断，
     改按 start/limit 翻页；
  3. **面板 ai_enhance 配置不丢**：`_validate_ai_enhance` 补 `thinking`/`retry` 校验透传，
     此前保存会静默剥掉这两个配置块；
  4. **`_safe_filename` 按 UTF-8 字节截断**：120 字符中文 label（360+ 字节）超过文件系统
     255 字节组件上限会 ENAMETOOLONG，现与 paper 文件名一致走 `_truncate_filename`；
  5. **关键词路径碰撞防护**：两个 label 经清洗映射到同一 `30 关键词/.../label.md` 不再
     静默互相覆盖，直接抛 keyword path collision；
  6. **graph.json symlink 保护**：`.obsidian/graph.json` 是 symlink 时跳过写入，不穿透
     也不覆盖用户的链接文件；
  7. **CSL type 词表映射**：Zotero item_type（bookSection/conferencePaper…）不再原样
     当 CSL type 输出（非法 CSL），按 `ZOTERO_TO_CSL_TYPE` 映射，未映射回落 generic
     `article`。
  全量 **300 passed**（净增 10 回归）。

## 2026-08-15 总编排曾从 PaperClean 抽离（历史）

> 本节记录 ResearchOrchestrator 原型的真实历史。2026-09-01 起由 D053 替代，不再作为当前生产架构或下一步路线。

- Research Cockpit vertical slice 已完成运行时验证，随后按用户要求抽离为独立 `ResearchOrchestrator` 工程。它拥有独立 package、依赖、测试和 Git 历史；PaperClean 不再包含 `zotero_lit.research`、LangGraph 依赖、编排器 CLI 或前端。
- 独立编排器增加了始终可见的持续对话输入框和确定性 Supervisor。可询问当前进度、解释某篇候选、用“继续/拒绝/排除第 N 篇并继续”驱动审批；只读对话不会吞掉 LangGraph interrupt。独立测试 13 passed。
- PaperClean 的边界保持为可信文献事实、Zotero/Obsidian、安全 preview/apply/rollback/verify。未来由 ResearchOrchestrator 经版本化 CLI/JSON adapter 调用，禁止 import 本仓库内部 Python 实现。
- 两个工程现已是同级目录：`/Users/cyx/Downloads/GIT仓库/PaperClean` 与 `/Users/cyx/Downloads/GIT仓库/ResearchOrchestrator`。Git、分支、依赖和测试互不影响，PaperClean 不再需要忽略或排除编排器目录。
- 编排器当前 discovery/promotion 仍是 deterministic demo/simulation，真实写入为 0。下一阶段在独立工程内定义 adapter manifest 和调用契约，再接真实 discovery；PaperClean 侧只实现 adapter，不承载编排状态。
- D039 保留技术选型，D040 作为历史 vertical slice，D041 确立独立工程边界。

## 2026-08-15 Obsidian 关系图谱重构：主主题 + 细分，去中心化（D043）

- 用户反馈图谱不符合常理（LLM 子分类超级小、大量孤立点、主题间该连的没连上）。根因有二：① **键名 bug**：`ai_enhance.py::_apply_topics` 只认 `name`/`label`，但 AI 输出缓存里 topics 用 `topic`(112)/`label`(31)/`name`(8) 三种键 → 74% 标签被静默丢弃 → 184 篇仅 12 篇有主题、172 篇是图谱孤立点；② AI 主题是细粒度自由标签 → 碎片化 + 大小写分裂（`large language models` / `Large Language Models`）。
- **修复 + 聚合主主题**：`ai_enhance.py` 修键名兼容 `topic/name/label`；`RecordEnhancement` 新增 `parent_topic`（粗粒度聚合主主题），`_batch_system_prompt` 要求稳定大类（LLM/RL/Robotics/Math…）；新增 `_apply_parent_topic` 按 `thresholds.topics` 门禁写 `management.parent_topics`；`AI_ENHANCE_VERSION` 1→2 强制全量重跑（付费 DeepSeek，新 out `dist_real_user_ai3`）。
- **图谱两层**：`exporter.py` 新增 `_collect_topic_hierarchy`；`20 主题/` 同时生成**主主题 MOC**（`## 子主题` 区块链向细分 + 相关主题）与**细分 MOC**（`## 所属主主题` 回链父），frontmatter 带 `parent`/`children`；`_collect_topics` 合并读 `parent_topics`+`topics` 并按 (record, key) 去重。
- **去中心化**：`_render_home` 完全退出图谱——不含任何 wikilink，仅统计 + 入口说明；图谱不再有星形中心（home 连全部主题的大 hub 消失）。
- **链接改进**：`_compute_topic_links` 多信号评分（共享细分 Jaccard / 共享文献 / 标题词，排除父子对），取代单标题词 intersection≥3（原噪声边如 Alignment→drug discovery）。
- **测试**：+6 用例（键名回归 / parent_topic 写 management / 低于阈值进 suggestion / 缺失 noop / round-trip 带 parent_topic / 主细层次 / 首页无链接），2 个旧 v1 缓存测试改用 `AI_ENHANCE_VERSION`。全量 **219 passed**。
- 决策见 `docs/decisions.jsonl` D043。真实 Vault 需重跑 AI 后 dry-run + apply 验收图谱（Obsidian Cmd+R 重载）。

## 2026-08-15 废弃 Canvas，Obsidian 关系图谱配色（D042）

- 用户要求「关系图谱需要有颜色，而不是 canvas，废弃掉 canvas 这条路线」。已废弃 JSON Canvas 生成：`obsidian/exporter.py` 删除 `MAPS_DIR`、`_render_canvas`、`_stable_id` 与 topics 循环里的 `.canvas` 生成，summary key `canvases` → `graph_color_groups`。
- **配色机制**：新增 `build_graph_color_groups()`（exporter.py），生成 6 组 colorGroups（query 顺序即匹配优先级）：`path:"00 首页"` 黄 `#f1c40f` / `path:"20 主题"` 紫 `#9b59b6` / `path:"30 关键词"` 青 `#16a085` / `path:"10 文献" [importance:>=5]` 红 `#e74c3c` / `>=4` 橙 `#f39c12` / `>=3` 绿 `#2ecc71`。`rgb = int(hex.lstrip('#'), 16)`，第一个匹配优先（最具体在前）。
- **写入**：sync `--apply` 且无 conflict 时 `_write_graph_color_config` 合并写 `.obsidian/graph.json` 的 `colorGroups`（我们 6 组在前、用户已有分组追加在后，其余键原样保留）；`_atomic_write` 自动建目录。
- **删除**：apply 时删除 manifest 追踪过的 stale `90 地图/*.canvas`（`_is_abandoned_canvas` + `_safe_unlink`，symlink 与未追踪个人 canvas 一律不碰）。graph.json 是 Obsidian 应用配置，不做 manifest 追踪。
- **测试**：新增 `test_build_graph_color_groups` + 5 个 sync 用例（apply 写 graph.json 6 组首组 home 黄、缺失时创建、保留用户 colorGroups 与其他键、dry-run 不写、删除废弃 canvas 保留个人 canvas）；exporter 删 3 个 canvas 用例；`test_build`/`test_zotero_obsidian_sync` 的 add/skip/stale 计数随 canvas 移除更新（6→4、4→3、3→2）。全量 **214 passed**。
- 决策见 `docs/decisions.jsonl` D042。Obsidian 若正在运行，改图谱设置关窗时会重写 graph.json → 提示重载 Vault。

## 2026-08-14 封存 CSV，主工作流切换为 Zotero key 读入/写入（优先阅读）

- 用户要求「以后都走 key 读入和写入，不要再去管 csv 数据了」。`我的文库.csv` 已移到 `archives/我的文库.csv`（内容零改动，冻结基线），`tests/test_real_csv_contract.py` 改指该路径继续当回归证据。
- **key 读取**：`build.py` 新增 `--local` 源模式——`build [--local] [--library-id 0] [--library-type user|group] [--collection <key>] [--limit N] --out <dir> [--ai-enhance|--ai-enhance-reuse]`。走与 CSV build 相同的全流水线（normalize→classify→enhance→[ai_enhance]→resolve_external→stub→五产物+obsidian/），产出 `records.normalized.json` + `ai_enhancement.json`。Local API 读入的 RawRecord 天然带 `zotero_key`，打通「key 读入 → 增强 → Web API 按 key 写回」闭环。`summary.input.format == "zotero"`，含 `items/attachments/notes/annotations/library_id/library_type/collection` 计数。
- **key 写入**：`zotero_sync --update` 不变（按 `fact.zotero_key` PATCH，`--confirm-write` / `--confirm-tags` 双重确认 + write-ahead `zotero.rollback.json` + `--rollback`）。
- **tags 写回改合并**：修复真实写回时「tags 整体替换导致库内已有 tags 丢失」的数据安全 bug。`exporters/zotero_api.py` 新增 `merge_zotero_tags(existing, target)`（按 tag 名 union，existing 在前、target 补缺）；`zotero_sync.py::sync_updates_from_records_file` 字段循环对 `tags` 先合并再比对，target ⊆ existing 判 `unchanged` 不 PATCH；rollback 快照仍记写前原 tags 可精确恢复。
- **面板默认源切 Local API**：`PanelApp` 构造 `csv` 默认 `""`（legacy），新增 `library_id/library_type/collection/limit`；`POST /api/build` 加 `source`（默认 `local`，`csv` 走旧路径）；`panel_html.py` build 表单加数据源下拉。`zotero_obsidian_sync.py` 保留为 Vault-only 快捷同步（无五产物）。
- **测试**：196 passed。新增 tests/test_build_local.py（5 例：local 全产物、reuse 缓存、缺缓存报错、CLI 校验）+ test_zotero_update.py +4 合并用例 + test_panel.py +1 local 源。
- 决策见 `docs/decisions.jsonl` D037。

## 2026-08-14 AI 字段增强（DeepSeek 批量推断 + 置信度写回 + 图谱重要性着色）

- 新增第三条来源轨道 `ai`（`ai_source`），模块 `src/zotero_lit/ai_enhance.py`。Pydantic schema（`extra="forbid"`、`confidence ∈ [0,1]`）、`DEFAULT_AI_ENHANCE_CONFIG`（batch_size=10、thresholds{topics .8/tags .8/keywords .7/abstract .6/year .9/importance .7/metadata .6}、cluster_descriptions{enabled, batch_size=10}、apply_topics_to_management=True）、`load_ai_enhance_config`（patch 语义，未知键忽略）、`run_ai_enhance`（DeepSeek OpenAI-compatible 分批 JSON 输出 + 聚类描述 pass + usage 汇总 + 按记录回退）、`apply_ai_enhance`（置信度门禁）、`AiEnhancementResult` 缓存。
- **触发（默认 off、零 API）**：build 互斥 `--ai-enhance`（run，需 `.env` 有 `DEEPSEEK_API_KEY`）与 `--ai-enhance-reuse`（读 `<out>/ai_enhancement.json`）；`summary.ai_enhancement` 记计数。面板新增第 4 tab「AI 增强」（阈值滑杆/批参数/开关）+ 动作区「AI 增强」按钮（`POST /api/ai-enhance`，注入 ai_client），`PUT /api/config/ai_enhance` 原子写 `config/ai_enhance.yaml`。
- **核心原则（简洁版）**：AI 推断只补缺、不覆盖已有事实；AI 内容显式标注 `ai-generated`；写回 Zotero 走现有双重确认（`--confirm-write` / `--confirm-tags`）；AI 年份不写 Zotero date。
- **落点**：topics/tags append-only（`source="ai"`）；ai_keywords 写 `management.ai_keywords`；AI 摘要只写 `management.ai_abstract`（**绝不写 `fact.abstract_note`**，`missing_abstract` 警告保留）；year 仅 `fact.year` 缺失且 conf≥0.9 写本地 fact + `field_sources["year"]="ai_source"`；metadata_candidates 永远只进 ai_suggestions；importance 写 `management.importance` + `importance_reason`。
- **Obsidian**：frontmatter 加 `importance`/`ai_keywords`；关系图谱按 importance 上色（`build_graph_color_groups()` → `.obsidian/graph.json` colorGroups：home 黄 / topic 紫 / keyword 青 / paper importance≥5 红 ≥4 橙 ≥3 绿，canvas 路线已废弃）；首页 featured = paper_analysis 非空 或 importance≥4；关键词子核 note 渲染 `cluster_descriptions` 描述（generated 区）；`sync_obsidian_vault`/`plan_obsidian_sync` 透传 `keywords_config` + `cluster_descriptions`。
- **Zotero 写回（带 AI 标注，走现有双重确认）**：`_zotero_tags` 允许 AI 来源 topic/tag 并加 `ai-generated`/`ai:tags`；`_update_payload_for_record` 显式映射 `management.ai_abstract` → `abstractNote`（加 `ai:abstract` + `ai-generated`）；AI 年份因 `FACT_TO_ZOTERO_FIELDS` 无 `year` 键不写 date；写回仍走 write-ahead `zotero.rollback.json` + `--rollback`。
- 决策见 `docs/decisions.jsonl` D036；计划见 `docs/plans/2026-08-14-ai-field-enhancement.md`。全量测试 **196 passed**（新增 tests/test_ai_enhance.py 37 例 + test_panel/test_obsidian_exporter/test_zotero_update 共 +19 + D037 新增 tests/test_build_local.py 5 例与合并/面板用例）；无 `--ai-enhance` 时 build 回归与现状完全一致（184 条 / 368 warnings）。

## 2026-08-07 交互面板 + 配置数据化 + 沉淀 zotero-ops skill（历史）

- 新增 Flask 交互面板 `zotero_lit.panel`（console script `zotero-lit-panel`），启动：
  `conda run -n zotero-lit python -m zotero_lit.panel [--config-dir config] [--records dist_vault_demo/records.normalized.json] [--vault <vault>]`，浏览器打开 http://127.0.0.1:8787。
- 面板三块：①配置区（关键词词表 / 增强策略 / 主题映射 三 tab）；②预览区（改完词表点“预览聚类”，只读不落盘，看每个子核覆盖篇数）；③动作区（build / sync dry-run / apply / 最近 summary）。API 全 JSON，PUT 用原子写（temp file + rename）。
- 配置数据化（安全旋钮，不暴露正则）：
  - `config/keywords.yaml`（词表 + min_cluster_size/max_per_topic/max_per_paper）：文件存在则整体替换内置词表（文件为权威），缺失→内置默认。`obsidian/exporter.py` 新增 `load_keywords_config` / `preview_keyword_clusters`，`render_obsidian_vault(records, keywords_config=...)`。
  - `config/enhance.yaml`（9 条增强规则 enabled 开关 + 两个安全参数）：逐条规则 patch 覆盖默认，缺省回落默认。`enhancer.py` 新增 `DEFAULT_ENHANCE_CONFIG` / `load_enhance_config`；`enhance_records(records, config=None)` 纯默认不读文件，旧调用不变。
  - `config/topic_map.yaml` 沿用已有 `load_topic_map`；`build()` 新增 `config_dir` 参数，`main()` 新增 `--config-dir`（默认 config）。
- 面板只写 config/、build 输出目录与 Vault，绝不写真实 Zotero；改配置后必须重新 build 才生效（预览不落盘）。
- 当时沉淀 Claude Code skill `.claude/skills/zotero-ops/SKILL.md`（`/zotero-ops` 调用）；该入口现已被 `paperclean-research-workbench` 替代并删除，仅保留本段历史记录。
- 新依赖 flask（pyproject.toml + environment.yml 已加；已执行 `pip install -e .`）。
- 决策见 `docs/decisions.jsonl` D035。全量测试 128 passed；真实 CSV build 回归与现状完全一致（184 条 / 368 warnings）；面板真实启动后 /、/api/config、/api/preview/keywords、/api/summary 均 200。

## 2026-08-07 关键词子核 + 首页去中心 + 移除总览 Canvas（历史）

- 用户进一步反馈图谱"很散、像单核、没有主题词、子核划分不开、缺主次和距离感"，并要求去掉重复的"文献知识库"首页与"文献知识纵览"Canvas 之一。
- 根因：首页 `00 首页/文献知识库.md` 此前列出全部 168 篇文献，形成 home→all-papers 星型单核。已改为首页只链 **6 个主题 + 重点文献（有 paper_analysis 的深度分析论文）**，不再链接全部文献。
- 新增**主题内关键词子核**（`30 关键词/<topic>/<label>.md`）：`KEYWORD_LEXICON` 按主题给出关键词与标题子串匹配，聚类 size ≥ 2 才建子核，每主题最多 6 个、每篇最多 3 个关键词。层次变为 home → topic → keyword → paper，关系图谱由此呈现"主次 + 距离"。
- 移除**总览 Canvas**（`90 地图/文献知识总览.canvas`）：只保留每主题一个 Canvas（`canvases == topics`），首页不再重复承担"知识纵览"。summary 新增 `keywords` 计数。
- 真实 Vault 已重新生成：15 add（关键词子核）、175 update、0 conflict；删除 `90 地图/文献知识总览.canvas`。关系图谱分析：0 个节点回链首页，首页只链 6 主题 + 3 重点文献；15 个关键词子核（2–40 篇/簇），生成目录内 0 断链。
- 决策见 `docs/decisions.jsonl` D034。全量测试 128 passed。

## 2026-08-07 Obsidian 关系图谱 + 去重（历史）

- 用户反馈 Canvas 思维导图"没有逻辑"，要求参考 claudian 用 Obsidian 关系图谱做出"细胞般"的图；同时指出库里有一批重复文献要去重。
- `obsidian/exporter.py` 现会在导出时生成**关系图谱链接**：主题内文献互链（每篇 4 篇）、跨主题标题关键词桥（每篇 1 篇）、主题 MOC 互链；Obsidian 关系图谱由此呈现细胞状簇。
- 导出时同时**去重**：按规范化标题 + DOI/首作者身份判重，真重复只保留一个规范笔记（优先 paper_analysis/DOI/附件/年份），被去重条目的 zotero_key 写入 canonical 笔记 `duplicate_keys` frontmatter；源 `records.normalized.json` 始终完整。
- 真实 Vault（184 条 → 168 篇笔记）已应用：15 move / 151 update / 0 conflict / 16 stale；删除 16 篇重复生成笔记。4 个 Canvas 因旧 manifest hash 失配曾产生 conflict，经校验为未人工修改的旧生成布局后 reconcile manifest 再应用。
- 打开 Obsidian 关系图谱即可看到细胞状簇；孤立节点 = 尚未人工整理主题的文献（如 URL/错误页等噪声条目）。
- 决策见 `docs/decisions.jsonl` D033。

## 2026-08-01 产品升级（优先阅读）

用户已明确项目不再以教程为目标，而是长期维护的 Zotero → Obsidian 科研知识系统。旧教学描述仅作为历史背景。

阶段 1、阶段 2 和阶段 3 已完成：

- `build` 新增 `obsidian/` Vault 输出。
- 每篇记录生成稳定 Markdown 文献笔记。
- 已确认 topic 生成主题 MOC。
- 曾生成 JSON Canvas 总览和主题地图（D042 起废弃，改由 `.obsidian/graph.json` colorGroups 给关系图谱配色）。
- 笔记包含 `zotero-lit:generated` 与 `zotero-lit:human` 所有权标记。
- AI topic suggestion 不进入主题图。
- `.zotero-lit/manifest.json` 记录程序管理内容哈希。
- `obsidian_sync` 默认 dry-run，`--apply` 才写入真实 Vault。
- 人工区域在更新时原样保留。
- 自动区、frontmatter 或 ownership marker 被修改时产生 conflict。
- 任意 conflict 会阻止整轮 apply。
- stale 只报告、不删除；add/update 使用原子替换。
- Pyzotero 1.x 只读读取 Zotero 7 Local API。
- 已核对 Pyzotero 使用 Blue Oak Model License 1.0.0；项目仅依赖调用，未复制源码。
- 读取 collections、attachments、child notes；annotation 通过全局 `itemType=annotation` 查询后按 attachment `parentItem` 建索引。
- manual tags 可作为确认主题，automatic tags 不进入主题图。
- 文献笔记兼容 ZotLit 常用 frontmatter，并采用参考 `paper-analyze` 的两级笔记：默认研究阅读卡片，重点论文结构化深度分析。
- `zotero_obsidian_sync` 默认 dry-run，`--apply` 才写 Vault；阶段 3 不写 Zotero。

开源路线：

- JSON Canvas 直接遵循官方开放格式。
- 阶段 2/3 优先采用 Pyzotero，不继续扩张自写 Zotero HTTP 层。
- 保持 ZotLit frontmatter 兼容；后续论文发现、筛选、全文解析、综述、Idea、实验和写作优先复用成熟开源项目，通过 CLI/API/adapter/fork 作为独立模块接入，由 Agent 编排。
- 当前是个人、本地科研系统，不以商业化、多租户或公开分发的许可证兼容性作为选型门槛；仍记录项目来源、版本和许可证，不删除署名或规避明确义务。若未来对外分发或商业化，再重新做完整许可证审查。
- PaperClean 不继续膨胀成包办全部科研环节的单体；它保留 Zotero/Obsidian、可信事实、evidence、安全写入与人工数据保护职责，外部模块通过稳定结构化接口协作。
- Agent 编排不能绕过 dry-run、显式确认、冲突零写入、建议不覆盖事实等安全边界。

阶段 3 已完成，首次真实端到端验收也已通过：9 篇真实文献、13 个附件和 4 条 child notes 已同步到隔离测试 Vault；首次 apply 11 add，二次 apply 11 skip，人工区保留，generated 区篡改产生 conflict 并整轮零写入。后续发现旧 adapter 依赖 `children(PDF)` 导致 annotation 漏抓，现已改为单次查询 annotation 并按 `parentItem` 建索引；带标注文献的定向复验成功读取 24 条 annotation（19 highlight、5 text），24 个页码、PDF 深链和稳定 block id 均进入隔离 Vault。当前仅 manual tag → topic MOC/Canvas 仍缺真实数据验收。详细证据见 `docs/reports/2026-08-02-zotero-e2e-acceptance.md`。

较大规模复验也已完成：在 Zotero 9.0.6 上，从最多 50 个 top-level item 得到 47 篇文献、58 个附件、8 条 child notes 和 667 条 annotation；首次扩容 38 add、3 update、8 skip、0 conflict，第二次 dry-run 为 49 skip。47 篇笔记 ownership/frontmatter 全部有效，Canvas 48 个文件节点无断链，human 区人工验收文字仍保留。详细证据见 `docs/reports/2026-08-02-large-zotero-vault-acceptance.md`。

用户确认逐条复制 Zotero 原始标注对 Obsidian 没有阅读价值。当前 renderer 已参考 `paper-analyze` 改为两级模式：Level 1 对所有文献生成研究阅读卡片，只显示 annotation 类型/数量/页码聚合和 Zotero PDF 入口，人工 comment 也完全不进入 Obsidian；Level 2 仅渲染显式提供的 `management.paper_analysis`，采用摘要翻译、研究背景、研究问题、方法、实验、深度分析、相关论文对比、技术路线、未来工作、综合评价、相关论文和外部资源结构，并使用创新性、技术质量、实验充分性、写作质量、实用性五维评分。未读取全文时明确显示“待深度分析”，不得根据摘要或高亮编造。tags 中空格统一转为短横线；Zotero HTML notes 和 `\\(...\\)` / `\\[...\\]` 公式会转换为 Obsidian Markdown/LaTeX。47 篇测试 Vault 已迁移，人工 comment 展示为 0，human 区保留，第二次 dry-run 49 skip。

文献文件名现与论文标题对齐。非法文件名/Obsidian 链接字符会转换为 `-`，stem 同时限制为 120 字符和 200 UTF-8 字节；清理后同名时才追加 Zotero Key 或 record id。同步器新增安全 move：优先用 frontmatter Zotero Key 匹配身份，无 Key 时回退 record id；先验证旧 managed hash 和 ownership marker，原子写入新路径后才移除旧路径。47 篇真实测试 Vault 已从旧 `zotero-KEY.md` 迁移为标题文件名，结果为 47 move、2 update、0 conflict、0 stale；旧命名为 0，Canvas 断链为 0，human 区保留，二次 dry-run 49 skip。

frontmatter 重复属性已经修复：新笔记只写 `zotero-key` 和
`zoteroSelectURI`，同步器仍兼容读取旧 `zotero_key`。47 篇隔离测试
Vault 完成 47 update、0 conflict；复验 `zotero_key`/`zotero_uri` 均为
0，human marker 为 47，二次 dry-run 49 skip。

阶段 4 已完成真实验收：可按 Zotero Key 选择单篇重点论文，解析 attachment
或 `~/Zotero/storage` 中的 PDF，提取全文、文本哈希和嵌入图片，并按模型
返回页码裁剪关键图表；DeepSeek OpenAI-compatible `/chat/completions`
使用 JSON Output，再通过 Pydantic 验证 paper-analyze 契约与五维评分。
默认只做 source-check，`--run-api` 才付费调用，`--apply` 才写 Vault。
真实目标论文为 35 页、111762 个文本字符；用户明确批准发送全文后，最终
`deepseek-v4-flash` 结果为 8.4/10、6 个关键公式和 6 个裁剪图表，所有
embed 有效。测试 Vault 扩展为 184 篇后，二次同步 186 skip、0 conflict，
human 验收文字保留。单篇入口曾意外同步完整文库，现已按 manifest 限定
现有 Vault 范围。

2026-08-03 又完成《Trust region policy optimization》成本复验：9 页、
41910 个文本字符，`deepseek-v4-flash` 使用 13072 个输入 token 和 9525
个输出 token，缓存命中 0，总计 22597 tokens；按当日人民币单价核算约
0.032122 元。结果为 8.6/10、6 个关键公式和 4 个图表。真实视觉验收发现
旧定位器在中文图表标题缺少原始编号时会退化为整页截图，现已要求模型保留
`Figure N` / `Table N`，并修复双栏 caption block 定位。4 张资源重新生成
并人工目检；最终 dry-run 为 186 skip、0 conflict、0 stale。API usage 已
写入私有分析缓存，80 个自动化测试通过。详细证据见阶段 4 验收报告。

Git 治理：

- `main` 对应稳定 `v1.0.0` 基线。
- 阶段 4 在 `feat/phase-4-deepseek-analysis` 开发。
- 发布和合并门槛见 `CONTRIBUTING.md`，版本历史见 `CHANGELOG.md`。

## 0. 给新 Agent 的 TL;DR

这是一个为“第三讲 Debug / Test / Diff 与人工判断”准备的本地案例项目。项目目标是:

```text
读取 Zotero 文献库导出的 CSV
  → 保真规范化 Zotero 元数据
  → 做本地字段校验与 deterministic enhancement
  → 生成 Zotero-ready CSL JSON、evidence、HTML、summary
  → 用真实测试和 Diff 作为讲义素材
```

当前不是 Web App；默认不联网查询 Crossref。阶段 4 仅对显式选择的单篇论文
允许本地 PDF 解析和 DeepSeek compatible 分析，并具有独立的 API/写入门禁。
Zotero Local API 仍只读；Zotero Web API 写入（create 新建或按 Key 更新写回）
仍需双重显式确认，更新写回另有 tags 确认门槛并写前快照、可 `--rollback` 回滚。核心原则是:

> CSV / Zotero 中已有事实字段优先。缺失就是缺失。AI 或程序不得编造事实字段。

注意:当前已加入 external resolver 骨架,但默认关闭。只有显式传 `--resolve-external` 才会联网查询 Crossref。联网请求和响应预览必须进入 evidence,且查询结果只进入 `external_candidates`,不得自动覆盖 `fact`。

讲义主题仍然是 Debug / Test / Diff / Verification 知识本身。Zotero 项目只是贯穿小例子,用于把知识点落到真实输入、测试、Diff、summary 和 evidence 上,不要把教案改成 Zotero 项目课。

2026-07-23 已根据用户贴出的《Vibe coding Debug》实践文章内容,将“静态分析 / 动态分析 / 测试保障”三分法整合进第 3 周讲义。要点包括:限定 AI 上下文、全仓文本化给长上下文模型、`git bisect`、结构化日志、断点调试、AI 生成测试但由人审断言与边界。

2026-07-23 已补充“AI 对抗性审计 → Git issue → PR → CI → evidence review”闭环。资料来源包括 NIST AI RMF / OpenAI red teaming / Microsoft red teaming lessons / OWASP GenAI Red Teaming Guide / GitHub Copilot coding agent issue-PR 工作流。教案中强调:对抗性审计的终点不是发现问题,而是把发现转成可复现 issue、可审查 PR、可回归测试和可采信 evidence。

主输入已切换为 Zotero key 读入（Zotero 7 Local API）：

```text
build --local [--library-id 0] [--library-type user|group] [--collection <key>] [--limit N] --out <dir>
```

原真实 Zotero CSV `我的文库.csv` 已封存为 `archives/我的文库.csv`（冻结基线，内容零改动）。不再维护 CSV 数据；该文件仅作归档回归证据（`tests/test_real_csv_contract.py` 指向 `archives/我的文库.csv`，证明 pipeline 不会把 Zotero 导出的正确数据读坏）。

## 1. 先读哪些文档

请按顺序读:

1. [docs/INDEX.md](docs/INDEX.md): 文档地图和当前验收目标。
2. [spec.md](spec.md): 目标、数据结构、概念层与实现层 key 映射。
3. [problem.md](problem.md): 为什么做这个项目, 以及它和第三讲的关系。
4. [memory.md](memory.md): 历史记忆和决策索引。
5. [docs/decisions.jsonl](docs/decisions.jsonl): 每个关键决策的状态、历史、是否被推翻。
6. [docs/mac-dev-environment.md](docs/mac-dev-environment.md): Conda 环境和运行命令。

`docs/plans/2026-07-23-zotero-literature-system.md` 是历史 MVP 计划, 已标记为 `superseded-history`, 不要把它当当前执行计划。

## 2. 当前已完成

已完成的能力:

- 本地 CLI pipeline MVP。
- YAML 输入和 Zotero CSV 输入。
- Zotero CSV column mapping report。
- 只读构建真实 Zotero CSV, 不修改原始 CSV。
- 输出五个核心文件和一个 Obsidian 目录产品:
  - `records.normalized.json`
  - `zotero.csl.json`
  - `evidence.json`
  - `index.html`
  - `summary.json`
  - `obsidian/`
- DOI / URL / ISSN / date-year / duplicate DOI 等 deterministic enhancement。
- 本地 LLM advisor stub, 只写入 `ai_suggestions`, 不覆盖事实字段。
- 脱敏 CSV 样例和真实 CSV contract test。
- Zotero creator 列映射: `Author` / `Editor` / `Series Editor` / `Translator` / `Contributor` / `Book Author`。
- CSV perturbation bad cases:无标题、非法 DOI、重复 DOI、错位 CSV、缺核心列。
- HTML evidence dashboard 已支持 warning code 筛选、creator 类型展示、CSV column mapping 和 row format warnings 展示。
- External resolver 骨架:Crossref DOI 查询,显式 `--resolve-external` 开启,request/response 日志进入 `evidence.json`,候选结果进入 `external_candidates`。
- Zotero sync CLI:从 `records.normalized.json` 生成 `zotero.write_plan.json`;默认 dry-run,真实写入必须 `--sync-zotero --confirm-write`。
- Zotero 写回 CLI(`--update`):按 `fact.zotero_key` 批量 `PATCH /items` 更新同一条目(不新建重复项);只写回 deterministic 增强字段(derived DOI、normalized ISSN)与整理 tags(tags 需 `--confirm-tags`);suggestion(arxiv_id、DOI→url、主题猜测)一律不写回。
- 回滚保护:写回前批量 GET 当前条目,把修改字段原值 + version 原子写入 `zotero.rollback.json`(write-ahead;任一 GET 失败整轮零写入);`--rollback <file>` 恢复原值或清除新增字段,同样需 `--confirm-write`。
- AI 字段增强轨道(`ai_source`):DeepSeek 批量推断主题/标签/AI 关键词/缺失摘要/年份/元数据候选/聚类描述/重要性评级,置信度门禁写回;`--ai-enhance` / `--ai-enhance-reuse` 触发;importance → Obsidian frontmatter + 图谱 colorGroups 着色 + 首页 featured;Zotero 写回带 `ai-generated` / `ai:<field>` 标注走现有双重确认,AI 年份不写 date。
- Pyzotero 本地只读 adapter：读取 Zotero 7 top-level items、collections、attachments、notes，并单次查询 PDF annotations 后按 `parentItem` 关联。
- ZotLit 兼容 Obsidian frontmatter、聚合 annotation 概览和 Zotero 证据入口。
- Zotero Local API → Obsidian 默认 dry-run CLI：`python -m zotero_lit.zotero_obsidian_sync --vault <vault>`。
- 第三讲 bad diff 练习。

已创建的关键代码:

- [src/zotero_lit/model.py](src/zotero_lit/model.py): 数据模型。
- [src/zotero_lit/loader.py](src/zotero_lit/loader.py): YAML / CSV loader 和 Zotero CSV column mapping。
- [src/zotero_lit/validator.py](src/zotero_lit/validator.py): 本地校验。
- [src/zotero_lit/normalizer.py](src/zotero_lit/normalizer.py): 字段规范化和来源标注。
- [src/zotero_lit/enhancer.py](src/zotero_lit/enhancer.py): deterministic enhancement。
- [src/zotero_lit/ai_enhance.py](src/zotero_lit/ai_enhance.py): AI 字段增强轨道（DeepSeek 批量推断 + 置信度门禁 + 聚类描述 + 缓存）。
- [src/zotero_lit/llm_advisor.py](src/zotero_lit/llm_advisor.py): 本地 LLM advisor stub。
- [src/zotero_lit/classifier.py](src/zotero_lit/classifier.py): topic → collection 规则分类。
- [src/zotero_lit/exporters/csl_json.py](src/zotero_lit/exporters/csl_json.py): CSL JSON 导出。
- [src/zotero_lit/exporters/zotero_api.py](src/zotero_lit/exporters/zotero_api.py): normalized records → Zotero Web API item payload。
- [src/zotero_lit/render_html.py](src/zotero_lit/render_html.py): 基础 HTML evidence dashboard。
- [src/zotero_lit/resolver.py](src/zotero_lit/resolver.py): external metadata resolver, 当前支持 Crossref DOI 查询骨架和网络日志。
- [src/zotero_lit/zotero_sync.py](src/zotero_lit/zotero_sync.py): Zotero Web API dry-run/write CLI。
- [src/zotero_lit/build.py](src/zotero_lit/build.py): CLI pipeline 入口。
- [src/zotero_lit/zotero_local.py](src/zotero_lit/zotero_local.py): Pyzotero Local API 只读 adapter。
- [src/zotero_lit/zotero_obsidian_sync.py](src/zotero_lit/zotero_obsidian_sync.py): 本地 Zotero → Obsidian 安全同步 CLI。
- [src/zotero_lit/agent_api/](src/zotero_lit/agent_api/): Agent Facade（D046）——`contracts/errors/envelope/canonical/capabilities/health/library/identity/promotion/receipts/cli`，console script `paperclean`，统一 OperationEnvelope 机器接口。

样例和教学材料:

- [examples/good/minimal.yaml](examples/good/minimal.yaml): YAML smoke test 样例。
- [examples/good/zotero-export-sample.csv](examples/good/zotero-export-sample.csv): Zotero CSV 脱敏样例。
- [examples/good/crossref-known.yaml](examples/good/crossref-known.yaml): 已知 Crossref DOI 样例, 用于小规模 external resolver 测试。
- [examples/bad/invalid-doi.yaml](examples/bad/invalid-doi.yaml): 错误 DOI 样例。
- [examples/bad/missing-title.csv](examples/bad/missing-title.csv): CSV 标题缺失样例。
- [examples/bad/invalid-doi.csv](examples/bad/invalid-doi.csv): CSV 非法 DOI 样例。
- [examples/bad/duplicate-doi.csv](examples/bad/duplicate-doi.csv): CSV 重复 DOI 样例。
- [examples/bad/misaligned-row.csv](examples/bad/misaligned-row.csv): CSV 错位行样例。
- [examples/bad/missing-core-columns.csv](examples/bad/missing-core-columns.csv): CSV 缺核心列样例。
- [exercises/bad-diff/README.md](exercises/bad-diff/README.md): Diff Review 练习说明。
- [exercises/bad-diff/patch.diff](exercises/bad-diff/patch.diff): 含硬编码、吞 warning、削弱测试的坏 Diff。

## 3. 当前验证证据

环境:

```bash
conda env create -f environment.yml
conda activate zotero-lit
python -m pip install -e .
```

当前测试已通过:

```bash
conda run -n zotero-lit python -m pytest
```

最新已知测试结果:

```text
269 passed
```

key 读入全流水线已通过（需 Zotero 7 运行）:

```bash
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real_local [--ai-enhance|--ai-enhance-reuse]
```

归档 CSV 回归基线也已通过:

```bash
conda run -n zotero-lit python -m zotero_lit.build archives/我的文库.csv --out dist_archived_regression
```

真实 CSV 摘要:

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

真实 CSV 输出目录:

```text
dist_real/
  records.normalized.json
  zotero.csl.json
  evidence.json
  index.html
  summary.json
```

也已通过:

```bash
conda run -n zotero-lit python -m zotero_lit.build examples/good/minimal.yaml --out dist
conda run -n zotero-lit python -m zotero_lit.build examples/good/zotero-export-sample.csv --out dist_csv
conda run -n zotero-lit bash scripts/verify.sh
```

默认 build 不联网,summary 中应出现:

```json
{"external_resolution": {"enabled": false, "requests": 0, "candidates": 0, "errors": 0}}
```

写回 CLI 离线 dry-run 已通过(不需 api-key/网络):

```bash
conda run -n zotero-lit python -m zotero_lit.zotero_sync dist_real/records.normalized.json --update \
  --out dist_real/zotero.update_plan.json --library-id <library-id>
```

真实 baseline 184 条当前全部 `skipped_no_changes`(无 derived DOI/ISSN 增强、topics 为空),因此首轮计划为 0 更新;本功能是后续在 Obsidian 整理 topic/tag、增强字段后回流 Zotero 的地基。真实库写回与回滚仍待人工验收(需 API key + `--sync-zotero --confirm-write [--confirm-tags]`)。

小规模联网测试结果:

```bash
conda run -n zotero-lit python -m zotero_lit.build examples/good/crossref-known.yaml --out dist_external_crossref_known --resolve-external
conda run -n zotero-lit python -m zotero_lit.build examples/good/zotero-export-sample.csv --out dist_external_sample --resolve-external
```

- `crossref-known.yaml`: 1 request, 1 candidate, 0 errors。Crossref 返回 title、authors、publication_title、year、ISSN、DOI, 写入 `external_candidates`, 未覆盖 `fact`。
- `zotero-export-sample.csv`: 2 requests, 0 candidates, 2 errors。两个 `10.48550/arxiv...` DOI 对 Crossref `/works/{doi}` 返回 404, `network_logs` 已记录 response status/header/body preview。下一步应加入 arXiv resolver fallback。

## 4. 数据结构说明

文档概念层使用:

```text
zotero_item / local_management / evidence
```

当前代码实现层使用:

```text
fact / management / warnings / field_sources / decisions / ai_suggestions
```

对应关系见 [spec.md](spec.md)。不要误以为这是两个互相冲突的 schema。当前 JSON 契约以实现层为准。

重要边界:

- `fact`: Zotero 事实字段, 例如 title、creators、doi、publication_title、volume、issue、pages。
- `management`: 本地管理字段, 例如 topics、collections、tags、pdf、attachments。
- `warnings`: 缺失和一致性问题。
- `field_sources`: 字段来源, 例如 `csv:DOI:verified_format`、`derived_from_url`、`missing`。
- `decisions`: 规则分类和 deterministic enhancement 决策。
- `ai_suggestions`: 本地 LLM advisor stub 或未来真实 LLM 的建议, 不覆盖 `fact`。
- `external_candidates`: 外部元数据源返回的候选事实, 只作为 evidence, 不覆盖 `fact`。

## 5. CSV 字段映射现状

已映射重点列:

- `Key` → `zotero_key`
- `Item Type` → `item_type`
- `Publication Year` → `year`
- `Author` → `authors`
- `Editor` → `editors`
- `Series Editor` → `series_editors`
- `Translator` → `translators`
- `Contributor` → `contributors`
- `Book Author` → `book_authors`
- `Title` → `title`
- `Publication Title` → `publication_title`
- `ISBN` / `ISSN`
- `DOI`
- `Url`
- `Abstract Note`
- `Date` / `Date Added` / `Date Modified` / `Access Date`
- `Pages` / `Issue` / `Volume`
- `Journal Abbreviation`
- `Publisher` / `Place` / `Language`
- `Rights` → `license`
- `Archive` / `Archive Location`
- `Library Catalog`
- `Call Number`
- `Extra` / `Notes`
- `File Attachments` → `pdf_path`
- `Manual Tags` → `topics`
- `Automatic Tags` → `automatic_tags`

真实 CSV 中未映射但值得后续处理的列:

- `Link Attachments`
- `Num Pages`
- `Number Of Volumes`
- `Type`
- 以及专利、法律、会议、媒体类条目的专用字段。

当前 `missing_core_columns` 为 `[]`, 说明真实 CSV 核心列都存在。

## 6. 已知边界和禁区

当前边界:

- 当前不联网确认 DOI 是否真实存在。
- 当前 external resolver 只有显式开关才联网,不在默认验证中启用。
- 当前不会检查 DOI 与标题是否匹配。
- 默认同步不会解析 PDF；单篇 `paper_analyze` source-check 会本地解析全文。
- 当前支持只读 CSV/YAML 和 Pyzotero Zotero 7 Local API。
- 写回 Zotero 只按 `zotero_key` 更新同一条目,不新建重复项;写回字段仅 deterministic 增强字段 + 整理 tags。
- 当前 `Manual Tags` 被映射为 `topics`;真实文库里许多条目没有 manual tags, 所以 `missing_topics=184` 是最大 warning 来源。
- 当前 HTML evidence dashboard 已能展示 warning 筛选、creator 类型、CSV column mapping、row format warnings, 但还不是完整人工审查工作台。
- 当前 creator 已处理 `Author` / `Editor` / `Series Editor` / `Translator` / `Contributor` / `Book Author`, 其他特殊角色列暂未映射。
- 项目已经是 git repository；提交操作仍需遵守用户指令和工作区保护规则。

禁区:

- 不要修改 `archives/我的文库.csv`（冻结基线，仅回归测试用；主工作流走 key 读入/写入）。
- 真实模型只允许走 D030 的单篇、显式 `--run-api`、schema 验证和事实隔离边界。
- 不要向真实 Zotero library 写入, 除非用户明确要求并通过既有双重确认。
- 不要让 AI 或程序编造 DOI、摘要、作者、PDF 等事实字段。
- 不要让 suggestion 覆盖 `fact`。
- 不要让 external resolver 覆盖 `fact`;只能写 `external_candidates`、network logs、warning / summary。
- 不要默认写入、覆盖、删除或合并 Zotero 条目。Zotero sync 默认 dry-run;真实写入必须显式 `--sync-zotero --confirm-write`。
- 写回(update)不得 fallback 为 create:无 `zotero_key` 的记录只跳过并警告,绝不新建重复项。写回 payload 含 `tags` 时缺 `--confirm-tags` 直接报错。任何目标条目 GET 失败必须整轮零写入。
- 写回前必须先落盘 `zotero.rollback.json` 再 PATCH;不要删除或覆盖回滚快照,否则无法恢复。

## 7. 2026-09-01 RACO 双重分类与 PDF 附件

- 已建立版本分支 `codex/raco-dual-classification-pdf-v1`。
- 21 篇 RACO 语料均同时属于“强化学习”和“多目标优化问题”；新集合内 missing 0、extra 0。
- 20 份缺失 PDF 已固定 arXiv `vN` 并导入 Zotero Desktop 本机管理附件，RACO 复用已有 v2；20/20 新副本 SHA-256 一致。
- 历史上 Zotero Web API 上传因 300 MB 文件配额已满返回 413，曾由 `apply_zotero_bundle.py --attachment-mode linked` 处理；该远端执行脚本现已删除，不是当前入口。
- 图谱复验为 45 skip，add/update/move/conflict/stale 全 0；现有 38 条边已按 RACO 综述的五层方法逻辑组织。
- 新增 bundle 回归后全量测试 `310 passed, 5 warnings`；warning 为已知 SWIG DeprecationWarning。
- 详细证据见 `docs/reports/2026-09-01-raco-dual-classification-pdf-acceptance.md`。

## 8. 下一步建议

建议下一位 agent 优先做:

1. promotion apply/verify 对隔离测试 group 6633124 的真实写入人工验收（D046，需 `ZOTERO_API_KEY`）:
   - 对 `docs/plans/2026-08-17-agent-facade-p0-p1.md` 的 preview 计划执行
     `promotion apply --plan preview.json --approved-hash <hash> --idempotency-key <k> --api-key <key>`，
     再 `promotion verify --plan preview.json`，确认 receipt 与 verified 结果。
   - 二次 apply（同一 idempotency_key / 同一计划）应因 Diff 变化触发 STALE_APPROVAL，
     或重算 preview 后变 skip，绝不重复创建。
2. 对真实 Zotero 库做写回 + 回滚人工验收(需 API key):
   - 选一条有增强字段或带 topics/tags 的记录执行 `--update --sync-zotero --confirm-write [--confirm-tags]`,验证库内条目被更新而非新建。
   - 用生成的 `zotero.rollback.json` 执行 `--rollback --sync-zotero --confirm-write`,验证字段被恢复。
   - 确认 `zotero.update_plan.json` / `zotero.update_log.json` 均无 API key 明文。
2. 增加更多 Zotero 条目类型专用字段映射:
   - `Num Pages`
   - `Number Of Volumes`
   - `Type`
   - 会议、专利、法律、媒体类字段。
2. 继续改进 HTML evidence dashboard:
   - 按 warning / error / collection 做组合筛选。
   - 增加 record detail 展开区。
   - 显示 field_sources / ai_suggestions 的更完整审查视图。
3. 后续再考虑:
   - 扩展 external resolver:优先 arXiv fallback, 再考虑 Semantic Scholar、OpenAlex。
   - 设计 candidate promote / manual confirmation 流程。
   - Zotero PDF attachment 上传和 collection key 映射。
   - PDF 解析。
   - 真实 LLM topic/tag suggestion。

## 9. 文档维护规则

所有 Agent 先遵守 [AGENTS.md](AGENTS.md)，以仓库文档作为跨会话项目记忆；每次开工必须读取文档，完工必须回写受影响文档。

如果你改变项目方向或完成关键阶段:

- 更新 [HANDOFF.md](HANDOFF.md): 当前事实、下一步、验收命令。
- 更新 [docs/INDEX.md](docs/INDEX.md): 文档地图和当前验收目标。
- 更新 [memory.md](memory.md): 决策索引和历史记忆。
- 更新 [docs/decisions.jsonl](docs/decisions.jsonl): 新增、完成、替代或推翻的关键决策。
- 更新 [spec.md](spec.md): 数据结构、模块边界、验收标准变化。

`docs/decisions.jsonl` 每行一个 JSON 对象, 必须包含:

```text
id, date, status, decision, context, rationale, supersedes, overturned_by, history, current_implication
```

## 10. 可直接复制给下一位 Agent 的提示词

```text
请先阅读 AGENTS.md，再按 docs/INDEX.md 的顺序阅读 HANDOFF.md、spec.md、problem.md、memory.md、docs/decisions.jsonl 和当前任务计划。

当前项目是 Zotero → Obsidian 科研知识系统。主输入已切为 key 读入：
`build --local`（Zotero 7 Local API）跑全流水线产出 `records.normalized.json`，
Web API `zotero_sync --update` 按 key 写回。原 `我的文库.csv` 已封存为
`archives/我的文库.csv`（冻结基线，仅回归测试）。阶段 3 已完成 Pyzotero
Local API 只读 adapter、ZotLit frontmatter、annotation 聚合阅读卡片和标题
文件名安全迁移。阶段 4 已完成单篇 PDF source-check、DeepSeek Flash 全文分析、
关键公式与图表裁剪的真实验收。测试当前 196 passed。第三讲材料仅作为历史和
工程实践资产。

不要修改 `archives/我的文库.csv`（冻结基线）。PDF/真实模型仅允许按 D030 对
用户显式选择的单篇论文执行；默认 source-check，只有 `--run-api` 才调用
DeepSeek compatible 端点，只有 `--apply` 才写 Vault。不要真实写入 Zotero,
除非用户明确要求并使用 `--sync-zotero --confirm-write`（写回 payload 含
tags 时另需 `--confirm-tags`）。Crossref 只能通过显式 `--resolve-external`
开关调用,且请求/响应日志必须进入 evidence。不要让 suggestion、模型分析或
external resolver 覆盖 fact 字段。写回 tags 与库内现有 tags 合并（
`merge_zotero_tags`），绝不整体替换。

当前已完成 YAML/CSV loader、column mapping report、creator 类型映射、CSV bad cases、deterministic enhancement layer、本地 LLM advisor stub、CSL JSON/evidence/HTML/summary 输出。HTML evidence dashboard 已支持 warning code 筛选、creator 类型展示、CSV mapping 和 row format warnings 展示。External resolver 已有 Crossref DOI 查询骨架,默认关闭,显式 `--resolve-external` 时联网,请求/响应日志进入 evidence。Zotero sync 已支持 dry-run 写入计划和显式确认后的 Web API create item 请求。

下一步优先:
1. 评估增量 `since` 拉取、group library 和 stale 回收站。
2. 增加会议、专利、法律、媒体类字段，或继续改进 HTML evidence dashboard。
3. 后续再评估 external resolver 扩展与多模型评分稳定性。

验收标准:
conda run -n zotero-lit python -m pytest
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real_local   # key 读入全流水线（需 Zotero 运行）
conda run -n zotero-lit python -m zotero_lit.build archives/我的文库.csv --out dist_archived_regression  # 归档基线回归

完成后同步更新 HANDOFF.md、docs/INDEX.md、memory.md、docs/decisions.jsonl 和必要的 spec.md。
```
