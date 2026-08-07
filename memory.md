# 项目记忆:Zotero 文献整理收纳系统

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
| D003 | active | `我的文库.csv` 是真实 Zotero baseline / gold-ish sample |
| D004 | superseded | 五产物限制已被 Obsidian 目录产品替代 |
| D005 | active | spec 同时保留概念层和实现层数据结构映射 |
| D006 | active | HTML 筛选视图后置 |
| D007 | completed-active | deterministic enhancement layer 已实现 |
| D008 | completed-active | 本地 LLM advisor stub 已实现 |
| D009 | active | 原始 `我的文库.csv` 只读, 不得修改 |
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
| D021 | active | 组合式开源采用策略 |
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

## 4. 已稳定的项目原则

- 本地优先,先可演示、可测试、可复现。
- 缺失就是缺失,不能为了页面完整而编造。
- CSV / Zotero 中已有事实字段优先, suggestion 不覆盖事实字段。
- 通用建议型 LLM 输出只能进入 `ai_suggestions` 或 evidence；经全文、schema
  和显式单篇门禁验证的重点论文分析可进入 `management.paper_analysis`。
- Zotero 写入、覆盖、删除、合并必须人工确认。
- 规范化增强字段与整理 tags 可按 Key 更新写回同一 Zotero 库（不新建重复项）；写回前必须落盘回滚快照，任一 GET 失败整轮零写入。
- 第三讲材料要从真实命令、测试、Diff、summary/evidence 中取例子。
- 教学材料不再决定产品范围。
- Obsidian 自动内容与人工内容必须有明确所有权边界。

## 5. 重要历史节点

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

## 6. 当前可验证状态

最新已知验证:

```bash
conda run -n zotero-lit python -m pytest
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real
```

最新测试结果：

```text
128 passed
```

真实 CSV build 摘要:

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
