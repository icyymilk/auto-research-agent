# 科研课题仓库拆分验收报告

日期：2026-09-07

## 结论

具体科研课题资产已经从 PaperClean 拆分到相邻的独立 Git 仓库
`/Users/cyx/Downloads/GIT仓库/ResearchTopics`。PaperClean 不再包含具体课题的
综述、Idea、数学推导、实验代码、独立评审和研究图谱源文件，只保留 Zotero、
Obsidian、查重整理、图谱渲染、安全写入、evidence 与 Plugin 接口。

本次验收通过。两个仓库之间没有 Python import、共享虚拟环境或第二套事实数据库；
ResearchTopics 仅通过显式文件路径调用 PaperClean CLI。

## 版本点与恢复点

- PaperClean 工作分支：`feat/research-topic-separation-v1`
- 拆分前完整基线：`7b483b8`
- 拆分设计检查点：`5e0c2a2`
- PaperClean 迁移提交：`68faaae`
- ResearchTopics 初始提交：`28532db`
- 如需回看或恢复旧布局，应从 `7b483b8` 读取旧文件，不需要覆盖当前仓库或删除新仓库。

## 迁移范围

- 从 PaperClean 迁出 62 个既有受跟踪文件，包括 `experiments/`、`docs/ideas/`、
  `docs/derivations/`、具体课题的 plans/reports/guides、Vault 专题导航源和综合研究图谱。
- ResearchTopics 初始版本共 70 个受跟踪文件，其中 `topics/` 60 个、`graphs/` 1 个、
  `workflow/` 2 个，其余为仓库说明、依赖锁定和工作规约。
- PaperClean 迁移后共 170 个受跟踪文件：`src/` 42 个、`tests/` 36 个、
  `plugins/` 5 个、`docs/` 52 个、`experiments/` 0 个。本报告加入后文档数为 53。
- 未复制虚拟环境、缓存、真实 Vault、Zotero 数据、PDF、API 密钥或临时结果。

## 自动化与隔离验收

### PaperClean

- 全量测试：`341 passed, 5 warnings`；warning 均为既有 SWIG `DeprecationWarning`。
- `src/`、`tests/` 和 `plugins/` 中未发现对已迁出实验或课题文档的运行时引用。
- 实验目录计数为 0，通用系统代码、测试和 Plugin 保持在原仓库。

### ResearchTopics

- PC/BM-RACO verifier：确定性、求解器、预算、trust-region、自适应预算和反例检查通过。
- 四 Idea 候选赛 verifier：确定性和核心数值断言通过。
- KCD 微型实验重新执行后与保存结果逐字节一致。
- KCD 冻结头实验完成 72 个 case，有限差分最大误差 `7.586e-09`。
- 所有实验 Python 文件通过语法编译检查。
- Python 版本约束为 3.12，NumPy 固定为 2.3.5；结果校验不再把 Python patch
  版本或平台字符串当成科学结果变化，但仍校验 NumPy、设备和数值载荷。

### 研究图谱与 Obsidian

- 外置图谱通过结构检查：26 documents、74 entities、98 relations、100 notes；
  所有关系端点和源文件都可解析。
- 首次真实 Vault preview 为 `update 26 / skip 74 / conflict 0 / stale 0`；26 个更新均是
  机器生成笔记中的 `source_path` 从 PaperClean 旧路径改为 ResearchTopics 新路径。
- apply 与 preview 一致；最终 dry-run 为 `skip 100`，其余动作均为 0。
- 未修改 Obsidian 人工区内容，未新增、删除或修改 Zotero 条目及 PDF 附件。

## 当前边界

| 仓库 | 权威内容 | 不负责 |
|---|---|---|
| PaperClean | Zotero/Obsidian 事实编排、查重整理、图谱渲染、preview/apply/verify、evidence、人工内容保护、Plugin | 具体课题综述、Idea、推导和实验 |
| ResearchTopics | 具体课题的文献、Idea、推导、实验、评审、专题导航和研究关系图 | Zotero/Vault 写入实现、科研总调度器、第二套文献数据库 |

## 尚未覆盖与风险

- 两个仓库当前都只有本地 Git 历史，尚未配置远端备份；本地磁盘损坏不在 Git 回退能力内。
- ResearchTopics 暂时保留一份跨课题综合图谱，以维持跨专题关系和单配置 manifest 的简单性；
  尚未拆成多个独立图谱配置。
- PaperClean 的历史报告仍会提到迁移前路径，这是发生时的证据而不是当前入口；
  当前入口以 `docs/INDEX.md`、`HANDOFF.md` 和 ResearchTopics `README.md` 为准。
