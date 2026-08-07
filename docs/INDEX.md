# 文档索引

日期: 2026-08-02

## 推荐阅读顺序

1. [Agent 项目工作规约](../AGENTS.md)
2. [主会话交接文档](../HANDOFF.md)
3. [目标 Spec](../spec.md)
4. [项目问题定义](../problem.md)
5. [项目记忆与决策索引](../memory.md)
6. [决策 JSONL 日志](decisions.jsonl)
7. [Mac 本地开发环境说明](mac-dev-environment.md)
8. [当前 annotation 索引修复计划](plans/2026-08-02-zotero-annotation-index-fix.md)
9. [较大规模真实 Vault 验收计划](plans/2026-08-02-large-zotero-vault-acceptance.md)
10. [较大规模真实 Vault 验收报告](reports/2026-08-02-large-zotero-vault-acceptance.md)
11. [两级科研文献笔记设计](plans/2026-08-02-two-tier-paper-notes-design.md)
12. [两级科研文献笔记实施计划](plans/2026-08-02-two-tier-paper-notes-implementation.md)
13. [Paper Analyze 模板与格式修正](plans/2026-08-02-paper-analyze-template-fidelity.md)
14. [论文标题文件名与安全迁移设计](plans/2026-08-02-title-based-paper-filenames-design.md)
15. [Pyzotero / ZotLit 阶段 3 实施计划](plans/2026-08-02-pyzotero-zotlit-phase-3.md)
16. [首次真实 Zotero 端到端验收](reports/2026-08-02-zotero-e2e-acceptance.md)
17. [开源生态调研](research/2026-08-01-open-source-literature-landscape.md)
18. [阶段 4 PDF 与 DeepSeek 分析计划](plans/2026-08-02-openai-paper-analysis-phase-4.md)
19. [阶段 4 DeepSeek Flash 验收](reports/2026-08-02-phase-4-deepseek-acceptance.md)
20. [系统交互面板 + 沉淀操作系统 Skill 计划](plans/2026-08-07-control-panel-and-zotero-ops-skill.md)
21. [zotero-ops Skill](../.claude/skills/zotero-ops/SKILL.md) — `/zotero-ops` 操作系统的命令配方、配置 schema 与禁区

## 项目定义类文档

| 文档 | 作用 | 状态 |
|---|---|---|
| [AGENTS.md](../AGENTS.md) | 规定基于外部项目文档开工、实施、验收和完工回写的强制流程 | 最新 |
| [problem.md](../problem.md) | 定义为什么做这个项目、解决什么用户问题和教学问题 | 已确认 |
| [spec.md](../spec.md) | 定义输入、输出、字段映射、模块和验收标准 | 已确认 |
| [HANDOFF.md](../HANDOFF.md) | 给主会话接手的当前状态、约束和下一步 | 最新 |
| [memory.md](../memory.md) | 历史记忆和决策索引, 不重复完整交接状态 | 已重构 |
| [docs/decisions.jsonl](decisions.jsonl) | 逐条记录决策状态、历史、是否被推翻 | 最新 |
| [项目汇报.md](../项目汇报.md) | 面向汇报的项目目标、系统流程、实现进展、验证结果和路线图 | 已新增 |
| [CHANGELOG.md](../CHANGELOG.md) | 稳定版本和未发布变更记录 | 已新增 |
| [CONTRIBUTING.md](../CONTRIBUTING.md) | main、feat/*、验证和发布规范 | 已新增 |

## 技术路线与实施文档

| 文档 | 作用 | 状态 |
|---|---|---|
| [docs/mac-dev-environment.md](mac-dev-environment.md) | Mac / Conda / Python / 依赖 / LLM 与 Zotero 配置说明 | 已新增 |
| [docs/plans/2026-07-23-zotero-literature-system.md](plans/2026-07-23-zotero-literature-system.md) | 历史 MVP 实现计划, 已被真实 CSV / enhancement 主线替代 | 历史归档 |
| [docs/plans/2026-08-01-obsidian-vault-phase-1.md](plans/2026-08-01-obsidian-vault-phase-1.md) | Obsidian Markdown、MOC、JSON Canvas 阶段 1 | 已实施 |
| [docs/plans/2026-08-02-obsidian-incremental-sync-phase-2.md](plans/2026-08-02-obsidian-incremental-sync-phase-2.md) | Obsidian manifest、dry-run、合并与冲突阶段 2 | 已实施 |
| [docs/plans/2026-08-02-pyzotero-zotlit-phase-3.md](plans/2026-08-02-pyzotero-zotlit-phase-3.md) | Pyzotero 本地 API、ZotLit frontmatter 与 annotations 阶段 3 | 已实施 |
| [docs/plans/2026-08-02-zotero-annotation-index-fix.md](plans/2026-08-02-zotero-annotation-index-fix.md) | 修复 Local API annotation 索引并定向回归真实标注 | 已实施 |
| [docs/reports/2026-08-02-zotero-e2e-acceptance.md](reports/2026-08-02-zotero-e2e-acceptance.md) | 9 篇真实 Zotero 文献及 annotation 修复后的定向端到端验收证据 | 已通过，manual tag 待补测 |
| [docs/plans/2026-08-02-large-zotero-vault-acceptance.md](plans/2026-08-02-large-zotero-vault-acceptance.md) | 47 篇真实文献和 667 条 annotation 的隔离 Vault 扩容验收步骤 | 已实施 |
| [docs/reports/2026-08-02-large-zotero-vault-acceptance.md](reports/2026-08-02-large-zotero-vault-acceptance.md) | 较大规模真实同步、性能、幂等性、Canvas 与 manifest 证据 | 已通过，manual tag 待补测 |
| [docs/plans/2026-08-02-two-tier-paper-notes-design.md](plans/2026-08-02-two-tier-paper-notes-design.md) | 参考 paper-analyze 的阅读卡片与重点论文深度分析设计 | 已确认 |
| [docs/plans/2026-08-02-two-tier-paper-notes-implementation.md](plans/2026-08-02-two-tier-paper-notes-implementation.md) | annotation 聚合、paper_analysis 契约和真实 Vault 迁移 | 已实施 |
| [docs/plans/2026-08-02-paper-analyze-template-fidelity.md](plans/2026-08-02-paper-analyze-template-fidelity.md) | 合法 tags、HTML/LaTeX、无人工 comment 和五维评分一致性 | 已实施 |
| [docs/plans/2026-08-02-title-based-paper-filenames-design.md](plans/2026-08-02-title-based-paper-filenames-design.md) | 标题文件名、同名消歧与 human 区安全迁移 | 已实施 |
| [docs/plans/2026-08-02-openai-paper-analysis-phase-4.md](plans/2026-08-02-openai-paper-analysis-phase-4.md) | 单篇 PDF 证据、DeepSeek compatible JSON 分析与双门禁 | 已实施 |
| [docs/reports/2026-08-02-phase-4-deepseek-acceptance.md](reports/2026-08-02-phase-4-deepseek-acceptance.md) | frontmatter 迁移、两篇真实 PDF、Flash 用量成本与 Level 2 验收 | 已通过，2026-08-03 补充 |
| [docs/plans/2026-08-07-control-panel-and-zotero-ops-skill.md](plans/2026-08-07-control-panel-and-zotero-ops-skill.md) | Flask 交互面板、关键词词表/增强策略配置数据化、沉淀 zotero-ops skill | 已实施 |
| [docs/research/2026-08-01-open-source-literature-landscape.md](research/2026-08-01-open-source-literature-landscape.md) | GitHub 开源生态、复用和许可证策略 | 已完成 |

## 讲义与教学材料

| 文档 | 作用 | 状态 |
|---|---|---|
| [第3周_讲义_Debug_Test_Diff与人工判断.v4-detailed.md](../第3周_讲义_Debug_Test_Diff与人工判断.v4-detailed.md) | 按参考 PPT 详细程度重写的第 3 周教案母稿, 每条规则含机制、失败原因、错误/正确写法、落地动作和 Zotero 项目承载 | 已新增 |
| [第3周_讲义_Debug_Test_Diff与人工判断.v3-before-test-harness.md](../第3周_讲义_Debug_Test_Diff与人工判断.v3-before-test-harness.md) | 当前第 3 周讲义 v3 主体 | 待继续改造 |
| [第3周_讲义问题诊断与改造范式.md](../第3周_讲义问题诊断与改造范式.md) | 指出现有讲义“带过点、不实际”的问题, 提出 Evidence Ladder | 已确认 |
| [debug-test-diff.md](../debug-test-diff.md) | Debug / Test / Diff 教学设计和练习素材清单 | 教学设计 |

## 代码与示例入口

| 路径 | 作用 | 状态 |
|---|---|---|
| [environment.yml](../environment.yml) | Conda 环境定义, 对齐 Mac 本地开发环境 | 已创建 |
| [pyproject.toml](../pyproject.toml) | Python 包配置, 支持 `src/` 布局和 editable install | 已创建 |
| [src/zotero_lit/__init__.py](../src/zotero_lit/__init__.py) | Python package 初始化 | 已创建 |
| [src/zotero_lit/model.py](../src/zotero_lit/model.py) | Warning / Decision / RawRecord / NormalizedRecord 数据模型 | 已创建 |
| [src/zotero_lit/loader.py](../src/zotero_lit/loader.py) | YAML 输入 loader | 已创建 |
| [src/zotero_lit/validator.py](../src/zotero_lit/validator.py) | DOI / 缺字段 / PDF 校验 | 已创建 |
| [src/zotero_lit/normalizer.py](../src/zotero_lit/normalizer.py) | DOI、作者、Zotero 字段规范化 | 已创建 |
| [src/zotero_lit/enhancer.py](../src/zotero_lit/enhancer.py) | 本地 deterministic enhancement: DOI/URL/ISSN/年份/重复 DOI 检查 | 已创建 |
| [src/zotero_lit/llm_advisor.py](../src/zotero_lit/llm_advisor.py) | 本地 LLM advisor stub, 只写入 `ai_suggestions` | 已创建 |
| [src/zotero_lit/classifier.py](../src/zotero_lit/classifier.py) | 规则主题分类 | 已创建 |
| [src/zotero_lit/build.py](../src/zotero_lit/build.py) | 本地 CLI pipeline 入口 | 已创建 |
| [src/zotero_lit/render_html.py](../src/zotero_lit/render_html.py) | HTML evidence dashboard, 支持 warning 筛选、creator 类型、CSV mapping 展示 | 已增强 |
| [src/zotero_lit/resolver.py](../src/zotero_lit/resolver.py) | External resolver, 支持显式 Crossref DOI 查询和 request/response 日志 | 已新增 |
| [src/zotero_lit/exporters/zotero_api.py](../src/zotero_lit/exporters/zotero_api.py) | Zotero Web API item payload 映射 | 已新增 |
| [src/zotero_lit/zotero_sync.py](../src/zotero_lit/zotero_sync.py) | Zotero sync dry-run/write + 按 Key 更新写回 + 回滚 CLI | 已新增 |
| [src/zotero_lit/obsidian/exporter.py](../src/zotero_lit/obsidian/exporter.py) | Obsidian Markdown、主题 MOC、关键词子核、去重与关系图谱分层导出；每主题 Canvas | 已新增 |
| [src/zotero_lit/obsidian/sync.py](../src/zotero_lit/obsidian/sync.py) | manifest、同步规划、人工区合并、冲突与原子写入 | 已新增 |
| [src/zotero_lit/obsidian_sync.py](../src/zotero_lit/obsidian_sync.py) | 默认 dry-run 的 Obsidian 同步 CLI | 已新增 |
| [src/zotero_lit/zotero_local.py](../src/zotero_lit/zotero_local.py) | Pyzotero 只读本地 API adapter、附件/笔记/annotations 映射 | 已新增 |
| [src/zotero_lit/zotero_obsidian_sync.py](../src/zotero_lit/zotero_obsidian_sync.py) | Zotero 7 Local API → Obsidian 默认 dry-run CLI | 已新增 |
| [src/zotero_lit/panel.py](../src/zotero_lit/panel.py) | Flask 交互面板（配置/预览/build/sync/summary API），console script `zotero-lit-panel` | 已新增 |
| [src/zotero_lit/panel_html.py](../src/zotero_lit/panel_html.py) | 面板单页前端（HTML+CSS+JS 字符串） | 已新增 |
| [.claude/skills/zotero-ops/SKILL.md](../.claude/skills/zotero-ops/SKILL.md) | Claude Code 操作系统 skill（`/zotero-ops`）：命令配方、配置 schema、标准工作流、禁区 | 已新增 |
| [examples/good/minimal.yaml](../examples/good/minimal.yaml) | 成功样例输入 | 已创建 |
| [examples/bad/invalid-doi.yaml](../examples/bad/invalid-doi.yaml) | 失败样例输入, 用于复现 invalid DOI / missing PDF | 已创建 |
| [examples/good/crossref-known.yaml](../examples/good/crossref-known.yaml) | 已知 Crossref DOI 样例, 用于小规模 external resolver 测试 | 已创建 |
| [examples/bad/missing-title.csv](../examples/bad/missing-title.csv) | CSV 失败样例:标题缺失 | 已创建 |
| [examples/bad/invalid-doi.csv](../examples/bad/invalid-doi.csv) | CSV 失败样例:非法 DOI | 已创建 |
| [examples/bad/duplicate-doi.csv](../examples/bad/duplicate-doi.csv) | CSV 失败样例:重复 DOI | 已创建 |
| [examples/bad/misaligned-row.csv](../examples/bad/misaligned-row.csv) | CSV 失败样例:行值多于表头 | 已创建 |
| [examples/bad/missing-core-columns.csv](../examples/bad/missing-core-columns.csv) | CSV 失败样例:缺核心列 | 已创建 |
| [config/topic_map.yaml](../config/topic_map.yaml) | 规则分类 topic → collection 映射 | 已创建 |
| [scripts/verify.sh](../scripts/verify.sh) | 本地一键验证:测试 + 构建样例 | 已创建 |
| [examples/good/zotero-export-sample.csv](../examples/good/zotero-export-sample.csv) | Zotero CSV 脱敏样例, 用于 CSV loader 测试 | 已创建 |
| [exercises/bad-diff/README.md](../exercises/bad-diff/README.md) | 第三讲 Diff Review 练习说明 | 已创建 |
| [exercises/bad-diff/patch.diff](../exercises/bad-diff/patch.diff) | 含硬编码、吞 warning、削弱测试的坏 Diff | 已创建 |

## 文档维护规则

- 所有 Agent 必须先遵守 [AGENTS.md](../AGENTS.md)；开工基于文档，完工回写文档。
- 新增需求、范围或验收标准: 优先更新 [spec.md](../spec.md)。
- 新增背景、用户痛点或教学目标: 优先更新 [problem.md](../problem.md)。
- 新增开发环境、依赖或密钥配置: 更新 [docs/mac-dev-environment.md](mac-dev-environment.md)。
- 新增执行任务列表: 放入 `docs/plans/`。
- 新增、完成、推翻或替代关键决策: 更新 [docs/decisions.jsonl](decisions.jsonl), 必要时同步 [memory.md](../memory.md) 的索引。
- 新增主会话交接信息: 更新 [HANDOFF.md](../HANDOFF.md)。
- 新增文档后, 必须同步更新本索引。

## 当前最小验收目标

```bash
conda run -n zotero-lit python -m pytest
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real
conda run -n zotero-lit python -m zotero_lit.panel  # 交互面板 http://127.0.0.1:8787
```

生成:

```text
dist_real/
  records.normalized.json
  zotero.csl.json
  evidence.json
  index.html
  summary.json
  obsidian/
    00 首页/
    10 文献/
    20 主题/
    90 地图/
```

并且满足:

- 缺失字段不会被 AI 或程序补假。
- 分类决策有来源。
- warning 可在 evidence 和 HTML 中看到。
- summary 中能看到真实 Zotero CSV 的 warning 分布。
- evidence 中能看到 CSV column mapping / unmapped columns / missing core columns。
- summary 中能看到 deterministic enhancement 和 LLM stub suggestion 计数。
- 本地测试能覆盖 YAML loader、CSV loader、validator、normalizer、classifier、enhancer、LLM advisor stub、build pipeline。
- Zotero creator 列能保留类型: Author / Editor / Series Editor / Translator / Contributor / Book Author。
- CSV bad cases 能稳定产出 error / warning / input report。
- HTML evidence dashboard 能展示 warning filters、creator types、CSV column mapping、row format warnings。
- External resolver 默认关闭;显式开启时 request/response 日志进入 evidence,候选结果进入 `external_candidates`。
- 小规模联网测试已验证 Crossref 成功候选和 Crossref 404 响应日志;arXiv DOI 需要后续 fallback resolver。
- Zotero sync 默认 dry-run 生成写入计划;真实写入必须 `--sync-zotero --confirm-write`。
- Zotero 写回（`--update`）按 zotero_key 批量 PATCH 更新同一条目（不新建重复项），只写回增强字段 + 整理 tags；写回前落盘 `zotero.rollback.json`，`--rollback` 恢复。
- Obsidian exporter 只使用可信事实和已确认主题，生成内容具有确定性。
- Canvas 文件节点全部引用真实存在的 Vault 文件。
- 真实 Vault 默认 dry-run；manifest 管理增量更新，conflict 零写入，stale 不删除。
- Zotero 7 Local API 只读接入；manual tags 可进入主题图，automatic tags 不进入。
- ZotLit 常用 frontmatter 与 PDF annotations 可确定性生成，human 区更新时保留。

## 后续重点

已完成第一版:

- DOI / URL / ISSN / date-year / duplicate DOI / 卷期页码字符串保留等事实字段增强。
- deterministic enhancement layer。
- 本地 LLM advisor stub, 只写入 `ai_suggestions` 或 evidence, 不覆盖事实字段。
- 对上述增强和 suggestion 写测试。

后续建议:

- 增加更多 Zotero 条目类型专用字段映射, 如会议、专利、法律、媒体类字段。
- 继续改进 HTML evidence dashboard 的组合筛选、record detail、field_sources / ai_suggestions 展示。
- 扩展 external resolver:优先 arXiv fallback,再做 Semantic Scholar、OpenAlex;设计 candidate promote / manual confirmation。
- 后续再评估 Zotero PDF attachment 上传、collection key 映射、PDF 解析和真实 LLM。
