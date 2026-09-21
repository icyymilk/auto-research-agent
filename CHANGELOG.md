# Changelog

## 2026-09-21

- 新增 `paperclean-local-ingest ingest --input <batch.json>` 一键入口；内部保留计划、写前重读、apply 和 exact-key verify，默认只返回紧凑摘要与证据目录。
- Research Workbench Plugin 升级为 v0.5.2；日常调用不再要求用户手工读取 plan、复制 artifact hash 或分别执行四条命令。
- PaperClean Local Bridge 1.0.1 扩展并实测 Zotero 10.0.3 兼容性；manifest 使用精确的 `10.0.*` 上限和 HTTPS loopback update URL。
- 完成真实本地 linked-PDF 验收：复用 MOA 父条目 `NU3987TP`，新建附件 `TF6WQD54`，精确路径/SHA-256 核验通过，重启后幂等 preview 为 `skip`。
- Research Workbench Plugin 升级为 v0.5.1，要求插件安装后必须重启 Zotero 并重跑 status，遇到 Zotero 大版本升级时禁止绕过兼容检查。

## 2026-09-20

- 新增 `paperclean-local-ingest`：本地库读取、DOI/arXiv/标题+首作者去重、标题前缀、集合归类、linked PDF 校验、artifact-hash 绑定和 exact-key verify。
- 新增窄权限 Zotero 7–10 本地扩展，只暴露 `/ping`、`/ingest`、`/verify`，使用 `Zotero.Attachments.linkFromFile`，无通用 eval、删除端点或外网请求。
- Zotero 导入无 API key；旧 `ZOTERO_API_KEY`/`ZOTERO_LOCAL_API_KEY` 明确忽略。Research Workbench Plugin 升级为 v0.5.0。
- 删除远程 Web API writer 及 promotion/authorization/curation 写入栈；Agent Facade 收缩为只读诊断。精简 README 和 HANDOFF，历史设计/验收仍保留在 Git 与 docs。

## 2026-09-16

- Research Workbench Plugin 升级为 v0.4.0：新增薄 MCP stdio adapter，暴露 PaperClean capabilities/health 与深读批次 preview/apply/verify。
- ResearchTopics 深读目录成为版本化权威来源；Obsidian 只接收受管投影，artifact hash 绑定写入并保留 human 区。
- Skill 明确补齐 Zotero 发表状态、会议／期刊和年份；未确认正式发表时保留预印本状态；PDF 默认使用本地持久链接，不上传 Zotero Storage。

## 2026-09-08

- Research Workbench Plugin 升级为 v0.3.0：经独立对抗审计后，将批量收录收敛为一次 preview、一个逻辑 apply 阶段和一次按受影响 key 的定向 verify。
- bundle apply 改为逐项容错并持续写 receipt checkpoint；默认输出紧凑摘要，单项失败不再令整批无回执中止。
- 新增 exact-card Obsidian 同步；按 `--item-key` 批量读取目标条目时不规划全库聚合页、stale 或 graph config。
- PDF 状态统一为六类；优先复用任意现有 PDF，`auto` 模式在首次 storage quota 错误后自动转持久目录 linked attachment。
- 精简 research-workbench、fast-ingest 与旧 zotero-ops 的重复规则；定向回归为 `39 passed, 5 warnings`。

## 2026-09-07

- 将 Agent 信用分配与多目标对齐的综述、Idea、推导、实验、评审和研究图谱迁往独立 `ResearchTopics` 仓库。
- PaperClean 保留通用 Zotero/Obsidian 安全执行层和 Research Workbench Plugin；外部图谱继续经显式 CLI 配置路径读取。
- 拆分不修改 Zotero、PDF 或 Obsidian 人工内容，并保留拆分前 Git 基线供回退。

本项目遵循语义化版本。未发布改动记录在 `Unreleased`，稳定版本通过 `vX.Y.Z` Git 标签标记。

## Unreleased

### Added

- 新增 PC-RACO 审计路线：证明 RACO clipping 后归一化 correction coefficient 在一族真实 dual 最优解上可无界，并以经典 value-function inversion 给出最小系数松弛与硬契约不可行证书。
- 新增 BM/PC 纯 NumPy 微型实验：180 个随机问题、两种权重分布、9350 次求解零失败、固定 SPD 方向翻转反例及完整误差区间；固定预算 BM 因 dual gap 代价降级为消融。
- 新增 RACO/MGDA Idea 尝试台账和独立评审闭环；评审 Major→Minor→Pass，最终只认可审计工具定位，不认可真实 LLM 效果或投稿级新颖性。
- 多目标 Obsidian 专题新增 BM/PC Idea、推导、实验、评审与 13 条综述逻辑关系；graph-only apply 后最终幂等 dry-run 为 skip 100，三个导航文件哈希一致。
- 新增多目标无奖励对齐四 Idea 候选赛：CAM-DPO、BS-RACO、CABS-DPO、SACR-DPO 使用统一纯 NumPy 任务、固定 seed、敏感性网格和淘汰线；原始 JSON 与验证器一并留档。
- 新增独立评审闭环：首轮 Major 揭示 CAM 强基线/不变性失败与 SACR 循环论证，修正原始梯度、强基线、文档和验证后最终 Pass；明确没有 Idea 获得确认性训练资格。
- 新增 KCD-RACO Idea：用 `G=JA`、`H=A^TKA` 精确分解多目标 DPO 的偏好系数与 response-pair Jacobian 几何，并给出低秩谱误差与冲突符号证书。
- 新增可复现 CPU 微型实验，覆盖三类 kernel 几何、六个近似秩、CAGrad 权重/修正方向/子问题指标；原始结果以 JSON 留档。
- 新增 KCD-RACO 独立评审回执：首轮 Major Revision 后重构实验协议，v2 复审为 Minor Revision，并收束空值语义、求解收敛和接受边界。
- 新增冻结非线性特征头算子 pilot：多数据/sketch seed 与随机交错计时表明，已物化特征下显式 pair kernel 随 B 增大 median 慢至 84.91×，朴素随机 sketch 也未击败直接目标梯度 Gram；据此删除 full-kernel 加速主张，受限负结论经独立复审 Pass。
- 新增 AC-RACO 研究 Idea 和独立数学推导：用锚点 Gram、光滑性与前置固定步长证书按需回退完整 RACO，并给出逐目标下降、RACO 型驻点界、objective-backward 成本和七类反例。
- 新增 PSMGD/事件触发最近邻检索、外部数学优化 Skill 安全审查和独立子 Agent 两轮评审回执；新颖性保守下调为 5/10。
- 新增人可读的 `10_专题/多目标优化/` Vault 架构，用专题首页串联综述、六篇精读、Idea 和实验设计。
- 图谱 source document 新增经安全校验的可选 `vault_path`，并通过 `episode_id` 将受管路径变化识别为保留 human 区的 move。
- 新增 RACO、GAPO/P-GAPO、SIPO、Reward Consistency、PAMA 和 OrthAlign 的 6 篇本地全文深读，按 `paper-analyze` Level 2 结构写入 Obsidian。
- 多目标图谱新增 6 个具体方法、2 个成本/代理问题、2 个实验节点和 18 条带 provenance 的关系，将 Data-consistent RACO 细化为 uncertainty-gated RACO。
- 新增仓库内 `paperclean-research-workbench` Codex Plugin v0.1.0：通过自动发现的 `research-workbench` Skill 在日常对话中调用现有 PaperClean CLI；v1 不包含 MCP、后台服务或独立 UI。
- 架构决策 D053 将生产总编排从独立 ResearchOrchestrator/LangGraph 收敛为 Codex 对话 + Plugin/Skill；Zotero、Obsidian 与 CurationVersion 继续作为持久状态，旧编排器只保留为历史原型。
- 新增机器可测试的工作流策略契约，明确安全自动动作、禁止覆盖/永久删除边界和 preview→policy→apply→verify→archive 顺序。
- 新增简化的自动整理基础：AI 可对 ambiguous 文献输出复用/新建决定，`curation resolve` 自动消歧并保存不可变 v1/v2 整理版本；Zotero 更新改为只补空字段。

- 新增跨仓版本化 `WriteAuthorization` 与 `PromotionBundleReceipt`：授权绑定 exact Diff、目标、动作、幂等键和有效期；`promotion finalize` 显式报告 Zotero/Vault saga 状态。

- 新增长时程 LLM Agent 计算高效信用分配文献综述：核验 22 篇方法/实证论文和 1 篇系统综述，比较 rollout、critic、scorer、solver、rubric、memory provenance 与 horizon reduction 成本，并给出小模型实验路线。
- 新增 23 篇核心语料的 Zotero/Obsidian 整理预览：21 篇拟新增、2 篇复用，采用 Zotero 导入与 Obsidian 逐文件 dry-run 两道真实写入门禁。
- 新增信用分配 Idea 头脑风暴，优先推荐阶段自适应预算信用分配（SABCA），并给出单卡 24GB 的离线 pilot 与在线 RL 验证路径。
- 新增 Zep 风格的轻量 Obsidian 语义图谱覆盖层：用审查后 YAML 将综述、通俗指南和 SABCA 组织为来源/问题/方法/实验/Idea 节点，关系保留 provenance 与时间字段。
- 新增 `--knowledge-graph-only` 安全同步模式，只规划图谱文件，不读 Zotero、不重建或标记其他 Vault 笔记。
- 新增 Agent 信用分配通俗讲解与导师沟通指南，以及状态为 `validated` 的 SABCA 正式 Idea 卡。
- 新增 RACO / 冲突目标 Reward-free Alignment 的 21 篇系统文献地图，比较数据、标量化、梯度、参数子空间和解码五层冲突处理路线，并给出 RACO 最近邻对手与三个后续切口。
- 完善 RACO 系统综述的中心新颖性判断、方法谱系、最小深读路线与选题优先级；新增当前科研工作流全景，区分已真实验收、需人工确认和仍在规划的链路。
- 新增科研工作流架构评审，识别写入授权语义、跨阶段 Research Object、Evidence/Idea Snapshot、外部任务状态回流和 Zotero/Vault 联合 receipt 等优先整改项；RACO 图谱扩展 dry-run 为 add 26 / skip 19 / conflict 0 / stale 0。
- 新增版本化 Zotero collection/PDF bundle 执行器：默认 dry-run，apply 绑定 bundle id，记录 arXiv 具体版本、SHA-256/MD5、附件键和联合验证结果。

- Research Cockpit MVP 已抽离到独立 `ResearchOrchestrator` 工程；PaperClean 仅保留未来 CLI/JSON adapter 职责，不再携带 LangGraph、对话 UI 或编排器测试。

- Pyzotero 1.x 只读接入 Zotero 7 Local API。
- `zotero-lit-local-sync` / `python -m zotero_lit.zotero_obsidian_sync` 默认 dry-run CLI。
- Zotero collections、manual/automatic tags、attachments、child notes 和 PDF annotations 映射。
- ZotLit 常用 frontmatter 兼容别名、annotation 聚合概览和 Zotero 证据入口。
- 根目录 `AGENTS.md` 外部项目文档工作规约，要求开工读取、完工回写。
- 参考 `paper-analyze` 的两级科研笔记：默认研究阅读卡片与可选结构化深度分析。
- paper-analyze 主章节和创新性、技术质量、实验充分性、写作质量、实用性五维评分表。
- 与论文标题对齐的 Obsidian 文件名；同名论文使用 Zotero Key 或 record id 稳定消歧。
- 单篇重点论文 PDF source-check、全文/图片证据提取和 DeepSeek
  OpenAI-compatible JSON 分析入口。
- `.env.example`、付费 API 显式门禁与 Pydantic `paper_analysis` 校验。
- 关键图表页本地渲染及 Obsidian `90 资源/<zotero-key>/` embed。
- 关键公式结构化提取与原生 Obsidian block LaTeX 渲染。
- 基于 Figure 图注的矢量 PDF 图表裁剪，同页多图分别生成 800px embed。
- DeepSeek API usage 审计：输入、输出、总 token 与缓存命中/未命中 token
  写入 `source_evidence` 和 Vault 私有缓存。

### Fixed

- Zotero Local API annotation 不再依赖 `children(PDF)`；改为单次查询并按 attachment `parentItem` 建索引，修复真实 PDF 标注漏抓。
- Obsidian 不再逐条复制 highlight/ink/text annotation；只展示聚合概览和 Zotero PDF 入口。
- 人工 annotation comment 完全不进入 Obsidian，也不参与 managed 内容变更。
- 空格 tags 转换为合法的短横线格式，修复 Obsidian Properties 红色删除线。
- Zotero HTML notes 转换为 Markdown；`\\(...\\)` / `\\[...\\]` 规范为 Obsidian inline/block LaTeX。
- 标题变化不再产生“新文件 + stale 旧文件”；同步器通过稳定身份安全 move，并保留 human 区。
- frontmatter 不再同时输出 snake_case 与 ZotLit 两套 Zotero Key/URI；
  统一为 `zotero-key` 和 `zoteroSelectURI`。
- 单篇分析同步现在沿用 Vault manifest 范围，不再意外把完整 Zotero 文库
  扩容进已有 Vault。
- 双栏 PDF 图表定位不再把正文中的 Figure/Table 引用误当图注；图表按原始
  Figure/Table 标签和栏位裁剪，避免退化为整页截图。

### Safety

- 本地 API adapter 只执行读取；阶段 3 不写 Zotero。
- automatic tags 不进入主题 MOC/Canvas。
- annotations 属于 generated 区，更新和标题重命名继续经过 manifest 冲突检测；human 区原样保留。

### Validation

- 四 Idea 图谱真实 apply 为 add 11 / update 7 / skip 66 / conflict 0 / stale 0，最终 dry-run 为 skip 84；图谱现为 19 documents / 65 entities / 85 relations / 84 notes。实验统计复跑一致，全量回归 341 passed / 5 known warnings。
- KCD-RACO v2 以有限差分独立验证 affine-margin DPO 梯度，平均相对误差 `6.19e-9`；固定系数受控实验中 identity-kernel 代理的冲突 F1 为 0.303–0.515，结构化 kernel 的 rank-4/rank-8 恢复显著优于各向同性。高精度基准 KKT 残差均值低于 `7.3e-10`；扩展图谱最终 dry-run `skip 73`，导航哈希一致；全量回归 `341 passed, 5 warnings`。
- AC-RACO 修订后通过 30,000 组随机几何、693,524 个不等式/范数/下降检查；RACO 混合方向系数通过 1,000,000 组随机扫描。独立评审从 Major Revision 降为 Minor，文字边界修补后确定性 SGD 版本 Pass。
- AC-RACO 图谱真实 apply 后最终 dry-run 为 `skip 62`、其他动作全 0；专题导航哈希一致；全量回归 `341 passed, 5 warnings`。
- 多目标专题真实迁移为 `move 2 / update 26 / skip 28 / conflict 0 / stale 0`；6 篇精读哈希保真、专题断链 0，图谱二次 dry-run `skip 56`；全量回归 `341 passed, 5 warnings`。
- 多目标六篇深读完成 6/6 source-check 与真实 Vault 逐字节复验；图谱最终 dry-run 为 56 skip、其余动作全 0；全量回归 `334 passed, 5 warnings`。
- RACO 21 篇在 Zotero 中完成“强化学习”+“多目标优化问题”双重分类；20 份缺失 PDF 已导入为本机管理附件，20/20 SHA-256 匹配，RACO 复用已有 v2。Zotero 云文件配额已满，本轮不宣称文件已跨设备同步。
- RACO/Agent 图谱真实 dry-run 为 45 skip、其他动作均为 0，38 条语义边仍与综述五层方法谱系一致。
- 新增 bundle 执行器回归后全量 `310 passed, 5 warnings`；warning 均为已知 SWIG DeprecationWarning。
- RACO 方向完成真实入库：20 篇相关工作在 Zotero“强化学习”集合中唯一存在且集合归属正确；重复 RACO 锚点保留附件证据更完整的条目，旧项备份后移入回收站。Obsidian 新增 26 个节点，二次 dry-run 为 45 skip / 0 conflict / 0 stale。
- 图谱覆盖层全量回归 `309 passed`；真实 Vault 首次 apply 为 add 19 / conflict 0，二次 dry-run 为 skip 19 / conflict 0 / stale 0。
- Zotero“强化学习”集合完成 21 篇真实导入：21/21 标题唯一存在、错集合 0；GiGPO/VinePPO 各保持单条。SABCA 卡与创意索引已写入科研 Vault 并通过哈希/唯一性验证。

- 抽离后的独立 ResearchOrchestrator 通过 13 个契约、工作流、API 与对话审批测试；PaperClean 回归不再加载编排器依赖。

- Zotero 9.0.6 真实库完成 47 篇文献、58 个附件、8 条 child notes 和 667 条 PDF annotation 的隔离 Vault 扩容测试。
- 第二次 dry-run 49 个 managed artifact 全部 skip；Canvas、manifest、frontmatter、ownership marker 与 human 区保护校验通过。
- 47 篇测试笔记迁移为阅读卡片：667 条源 annotation 保真统计，逐条 block 与人工 comment 展示均为 0，迁移后二次 dry-run 49 skip。
- 47 篇测试笔记从 `zotero-KEY.md` 安全迁移为标题文件名：47 move、2 update、0 conflict；旧命名为 0，Canvas 断链为 0，二次 dry-run 49 skip。
- 自动化测试 75 passed，覆盖同名标题、重复 record id、长中文标题、非法字符、human 区迁移、标题互换、篡改拒绝、分析缓存、单篇范围和双栏图表裁剪。
- 真实 Flash 分析生成 6 个 LaTeX 公式、6 个关键图表，最终评分 8.4/10；
  二次完整同步为 186 skip、0 conflict。
- 自动化测试扩展到 PDF 路径解析、全文/图片证据、兼容 API JSON
  schema、评分范围和显式调用门禁。
- 第二篇 TRPO Flash 真实验收使用 22,597 tokens，核算费用约 0.0321 元；
  生成 6 个公式和 4 个精准裁剪图表，二次同步 186 skip、0 conflict。

## 1.0.0 - 2026-08-02

首个稳定产品版本，项目从教学示例升级为本地优先的 Zotero → Obsidian 科研知识系统。

### Added

- YAML 和 Zotero CSV 文献输入、字段映射与规范化。
- Zotero-ready CSL JSON、evidence、summary 和 HTML 审查页。
- deterministic enhancement、外部 resolver evidence 和 Zotero dry-run/write plan。
- Obsidian 文献笔记、主题 MOC 和 JSON Canvas。
- `.zotero-lit/manifest.json` 增量同步状态。
- 默认 dry-run 的 Obsidian 同步 CLI。
- generated/human 内容所有权与人工笔记保护。
- add/update/skip/conflict/stale 同步计划。
- managed hash 冲突检测、stale 不删除和逐文件原子替换。

### Safety

- AI suggestion 和 external candidate 不覆盖事实字段。
- 真实 Zotero 写入必须显式确认。
- Obsidian 同步遇到任意 conflict 时整轮零写入。
- 未跟踪文件、Canvas、目录和符号链接不会被静默覆盖。
