# AI 字段增强（DeepSeek 批量推断 + 置信度写回 + 图谱重要性着色）

日期: 2026-08-14

## 目标

把 AI 推断的字段用于增强：主题/标签/AI 关键词（管理层）、缺失摘要/年份（事实补全）、DOI/作者/期刊元数据（候选）、关键词子核聚类描述、以及论文重要性评级 → Obsidian 关系图谱节点颜色标注。新增第三条来源轨道 `ai`（与 `deterministic` / `external` 并列），带置信度阈值门禁。

## 已确认的安全边界（用户拍板）

1. **AI 摘要**进 `management.ai_abstract` + 阅读卡片标注展示，**不写 `fact.abstract_note`**、`missing_abstract` 警告保留；写回 Zotero 时映射为 abstractNote 并带 `ai:abstract` 标注。
2. **触发**：build 加 `--ai-enhance`（run）/ `--ai-enhance-reuse`（读缓存）开关，默认不联网不付费；面板加「AI 增强」按钮。
3. **图谱着色**：frontmatter 写 `importance` + Canvas 节点按 importance 着色 + 文档指导 Obsidian 图视图 Color groups 一次性设置。
4. **写回**：AI 内容写回 Zotero 必须带 `ai-generated` 标注，走现有双重确认（`--confirm-write` / `--confirm-tags`）；AI 年份不写 Zotero date。

## 核心原则（简洁版）

> AI 推断只补缺、不覆盖已有事实；AI 内容显式标注 `ai-generated`；写回 Zotero 走现有双重确认；AI 年份不写 Zotero date。

## 现状

- Pipeline 插入点：`build.py` 的 `enhance_records` 与 `resolve_external_candidates` 之间。
- `paper_analysis.py` 提供 `DEFAULT_OPENAI_BASE_URL` / `DEFAULT_OPENAI_MODEL` / `OpenAICompatibleClient` Protocol 可复用。
- `exporters/zotero_api.py::_zotero_tags` 原不区分 topic/tag 来源，需加 AI 标注逻辑。
- `zotero_sync.py::_update_payload_for_record` 只认 `source=="deterministic_enhancement"` 的 fact decision，AI 字段需显式映射。
- `obsidian/sync.py::plan_obsidian_sync` 调 `render_obsidian_vault` 时没传 keywords_config（build 的 Vault 渲染实际用内置默认）→ 顺带透传修复。

## 设计

### 1. 新模块 `src/zotero_lit/ai_enhance.py`

**Pydantic schema**（均 `extra="forbid"`，`confidence ∈ [0,1]`）：`MetadataCandidate`、`RecordEnhancement`、`EnhancementBatch`、`ClusterDescription`、`ClusterDescriptionBatch`。

**配置**（patch 语义，未知键忽略）：`DEFAULT_AI_ENHANCE_CONFIG` 含 `model/base_url`（默认取 DEFAULT_*）、`batch_size=10`、`max_records=None`、`thresholds{topics:.8, tags:.8, keywords:.7, abstract:.6, year:.9, importance:.7, metadata:.6}`、`cluster_descriptions{enabled, batch_size=10}`、`apply_topics_to_management=True`。`load_ai_enhance_config(path="config/ai_enhance.yaml")`。

> 注：`batch_size` 默认 10（计划初稿写 20，实施时为控制单批输出 token 截断风险改为 10）。

**`run_ai_enhance(records, config, *, client=None, keywords_config=None) -> AiEnhancementResult`**：本地 `_build_client()` 读 `DEEPSEEK_API_KEY`/`OPENAI_API_KEY`（缺 key 抛 `AiEnhanceError`）；按 batch_size 分批 `response_format={"type":"json_object"}`，批次 ValidationError → 按记录回退（坏记录进 errors，不丢整批）；聚类描述 pass 用 `preview_keyword_clusters` 拿确定性聚类。

**`apply_ai_enhance(records, result, config)`**（原地）：
- topics/tags：append-only 写 `management.topics/.tags`（元素带 `{"source":"ai"}`），已有同名不重复；低置信度 → ai_suggestions。
- ai_keywords：写 `management["ai_keywords"]`（纯文本，不生成 wiki 文件）；低置信度 → suggestion。
- abstract：`fact.abstract_note` 缺失时写 `management["ai_abstract"]`；**绝不写 fact**，`missing_abstract` 警告保留。
- year：仅 `fact.year is None` 且 conf≥0.9 → 写 `fact.year` + `field_sources["year"]="ai_source"` + Decision；不覆盖已有。
- metadata_candidates：**绝不写 fact** → ai_suggestions。
- importance：写 `management["importance"]` + `importance_reason`。

### 2. `build.py` 集成

`build(..., ai_enhance: str = "off")`（off|run|reuse）；`run` → `run_ai_enhance` + 写 `<out>/ai_enhancement.json`；`reuse` → 读缓存（缺缓存报错）；然后 `apply_ai_enhance`。`sync_obsidian_vault(..., keywords_config=kw_config, cluster_descriptions=result.cluster_descriptions)`。`summary["ai_enhancement"]` 记计数。`main()` 互斥 `--ai-enhance`（run）/ `--ai-enhance-reuse`（reuse），默认 off。

### 3. `obsidian/exporter.py`

- `render_obsidian_vault(records, *, keywords_config=None, cluster_descriptions=None)`。
- `_render_paper_note`：frontmatter 加 `importance` / `ai_keywords`；核心信息加「重要性」「AI 关键词」行；摘要区 `management.ai_abstract` 存在时渲染「AI 推断摘要（置信度 xx%）」标注块，`fact.abstract_note` 缺失文案原样保留。
- `_render_keyword_note`：`# {label}` 后插入 `cluster_descriptions.get((topic,label))` 描述段（generated 区内）。
- `_render_canvas`：论文节点加 `"color": _importance_color(record)`。色阶 5→`#e74c3c`、4→`#f39c12`、3→`#2ecc71`、2→`#3498db`、1→`#95a5a6`；无 importance 返回 None。
- `_render_home`：featured = `paper_analysis 非空 或 importance >= 4`。

### 4. `obsidian/sync.py`

`plan_obsidian_sync` / `sync_obsidian_vault` 各加 keyword-only `keywords_config=None, cluster_descriptions=None`，透传给 `render_obsidian_vault`。

### 5. `panel.py` + `panel_html.py`

- `CONFIG_FILENAMES` 加 `"ai_enhance"`；`_effective_config` / `_write_config`（`_validate_ai_enhance`）/ `GET /api/config` 加分支。
- `PanelApp.__init__` 加 `ai_client` 注入点。
- 新 `POST /api/ai-enhance`：payload{records, out, mode} → run/reuse + `apply_ai_enhance` → 写回 records.normalized.json + ai_enhancement.json。
- 配置区加第 4 个 tab「AI 增强」（阈值滑杆 + 开关 + 批参数），动作区加「AI 增强」按钮。

### 6. Zotero 写回（带 AI 标注）

- `exporters/zotero_api.py::_zotero_tags`：允许 AI 来源 topic/tag 进入 tags；item 级统一加 `ai-generated`，按字段加 `ai:<field>`（AI topics/tags → `ai:tags`）；已有同名 tag 不重复。
- `zotero_sync.py::_update_payload_for_record`：显式把 `management.ai_abstract` → payload `abstractNote`（本地 records 仍不写 `fact.abstract_note`），并加 `ai:abstract` + `ai-generated` 标注。
- **年份不写 Zotero date**：`FACT_TO_ZOTERO_FIELDS` 无 `year` 键，AI year 只进本地 `fact.year`（`source="ai_source"`），天然不会写回。
- 写回仍走 write-ahead `zotero.rollback.json`；`--rollback` 恢复。

### 7. 测试

- `tests/test_ai_enhance.py`（新，37 例）：schema 越界/extra、分批与顺序、usage 汇总、聚类描述 pass、置信度门禁、摘要/年份/元数据/重要性边界、缓存 round-trip、缺 key 报错、配置 patch。
- `tests/test_panel.py`（扩展 +7）：GET /api/config 含 ai_enhance、PUT round-trip、malformed/out-of-range 400、POST /api/ai-enhance 注入 ai_client、reuse 缺缓存 400、reuse 读缓存。
- `tests/test_obsidian_exporter.py`（扩展 +8）：frontmatter importance/ai_keywords、AI 摘要标注 + 缺失文案保留、canvas color、featured importance≥4、cluster description 经 sync 透传。
- `tests/test_zotero_update.py`（扩展 +4）：AI topic 标记 ai-generated/ai:tags、ai_abstract→abstractNote+ai:abstract、AI year 不进 payload、AI markers 触发 --confirm-tags 门禁。

### 8. 文档

本计划对应文件；spec §8.5、decisions.jsonl D036、memory.md、HANDOFF.md、docs/INDEX.md、CLAUDE.md、SKILL.md、README.md 均已更新。原则措辞统一为简洁版。

## 验证

```bash
conda run -n zotero-lit python -m pytest                          # 184 passed
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real   # 回归一致
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real_ai --ai-enhance
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real_ai --ai-enhance-reuse
conda run -n zotero-lit python -m zotero_lit.zotero_sync dist_real_ai/records.normalized.json --update \
  --library-id "$ZOTERO_LIBRARY_ID" --out dist_real_ai/zotero.update_plan.json   # dry-run 看 ai-generated 标注
```

## 边界与预期

- 成本控制：`max_records`/`batch_size` 封顶，reuse 零 API；批次坏记录按记录回退。
- AI topics 会新建 MOC/Canvas：append-only + `source="ai"` + `apply_topics_to_management` 开关可控。
- AI 写回 Zotero 带 `ai-generated` + `ai:<field>` 标注，走现有 `--confirm-write` / `--confirm-tags` 双重确认；AI 年份不写 Zotero date；写回仍有 write-ahead `zotero.rollback.json` 可回滚。
- fact 的 AI 补全（year）不落入 generic deterministic 循环——`_update_payload_for_record` 只显式映射 `management.ai_abstract`→abstractNote，AI 字段写回路径完全显式可控。
- 兼容性：render/sync 新参均为默认 None 的 keyword-only；`_importance_color` 无 importance 返回 None——现有测试不破。
- 图谱着色：不自动写 `.obsidian/`；`importance` 为数据源，Canvas 直接用色，图视图靠文档指导 Color groups 一次性设置。
- Local API 同步（`zotero_obsidian_sync`）v1 不接入 AI 增强（仅 build 管线 + 面板）。
