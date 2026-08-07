# 系统交互面板 + 沉淀操作系统 Skill

日期: 2026-08-07

## 目标

1. 做一个**交互面板**：调整关键词词表、增强策略（安全旋钮）以及其他系统相关内容（主题映射、构建/同步动作）。
2. **沉淀一个操作系统 Skill**，把整套操作流程固化成 Claude Code 可复用技能。

## 已确认的技术取舍

- 面板 = **Flask Web 面板**（新增 flask 依赖）。
- 增强策略调节粒度 = **安全旋钮**：规则 `enabled` 开关 + 少量安全参数，不暴露正则（正则带命名组，面板改动容易改坏）。
- Skill 位置 = `.claude/skills/zotero-ops/`（标准项目 skill，随仓库提交）。

## 现状

- `src/zotero_lit/enhancer.py`：9 条规则硬编码，无条件执行。
- `src/zotero_lit/obsidian/exporter.py`：`KEYWORD_LEXICON`、`MAX_TOPIC_KEYWORDS`/`MAX_PAPER_KEYWORDS`/min cluster size≥2 硬编码在 `_assign_keywords`。
- `build.py:build()` 只读默认 `config/topic_map.yaml`；`main()` 只有 `--out`/`--resolve-external`。
- 仓库已有 config 驱动先例：`config/topic_map.yaml` + `classifier.load_topic_map()`（文件缺失→{}）。
- 仓库无 `.claude/` 目录、无 skill、无 Web 依赖。

## 设计

### 1. 配置数据化（关键词词表）

- `DEFAULT_KEYWORD_LEXICON` + `DEFAULT_KEYWORD_PARAMS`（min_cluster_size=2 / max_per_topic=6 / max_per_paper=3）。
- `load_keywords_config(path="config/keywords.yaml") -> {"lexicon": {...}, **params}`：文件缺失→默认；文件存在→**整体替换**（文件为权威，与 topic_map 惯例一致）。
- `render_obsidian_vault(records, *, keywords_config=None)` 把 config 传给 `_assign_keywords(records, topics, config)`。
- 新增公开 `preview_keyword_clusters(records, keywords_config) -> {topic: {label: count}}`（只读预览，不写盘）。

### 2. 配置数据化（增强策略，安全旋钮）

- `DEFAULT_ENHANCE_CONFIG`（9 条规则全 `enabled: true`，两条带默认参数）与 `load_enhance_config(path="config/enhance.yaml")`：文件缺失→默认；文件存在→**逐条规则 patch 覆盖**，缺省回落默认。
- `enhance_records(records, config=None)`：None→纯默认（不读文件），旧调用不受影响。
- 安全参数仅两条：`check_duplicate_dois.min_group`(int)、`record_string_preservation.fields`(list[str])。

### 3. build 接入配置

- `build(input, out, *, resolve_external=False, config_dir="config")`：`load_topic_map(config_dir/"topic_map.yaml")`、`load_enhance_config(config_dir/"enhance.yaml")`。
- `main()` 加 `--config-dir`（默认 config）。

### 4. Flask 交互面板

- 新增 `src/zotero_lit/panel.py` + `src/zotero_lit/panel_html.py`（HTML 以字符串内嵌，沿用 render_html 惯例）。
- pyproject.toml + environment.yml 加 `flask`；新增 console script `zotero-lit-panel = "zotero_lit.panel:main"`。
- `main()`：`--host`(127.0.0.1) / `--port`(8787) / `--config-dir`(config) / `--records`(dist_vault_demo/records.normalized.json) / `--csv`(我的文库.csv) / `--vault`。
- API（全 JSON）：
  - `GET /` → 面板 HTML。
  - `GET /api/config` → `{keywords, enhance, topic_map}`（生效配置）。
  - `PUT /api/config/{keywords|enhance|topic_map}` → 校验后**原子写**（temp file+rename）对应 yaml；malformed→400。topic_map 用迷你 YAML（列表项缩进两格）保证 `_parse_simple_yaml` 可读。
  - `POST /api/preview/keywords` → 内存预览聚类计数。
  - `POST /api/build` / `POST /api/sync` / `GET /api/summary`。
- UI 三块：配置区（三 tab）/ 预览区 / 动作区。面板只写 config/、dist/、Vault，绝不写真实 Zotero。

### 5. 沉淀 Skill `.claude/skills/zotero-ops/SKILL.md`

frontmatter + 命令配方 + 三个配置文件 schema + 标准工作流 + 禁区。

### 6. 测试

- `tests/test_enhance_config.py`（新）、`tests/test_panel.py`（新）、`tests/test_obsidian_exporter.py`（扩展）。
- 所有 loader 接受 `path`/`config_dir` 参数，测试全走 tmp 目录，绝不写仓库真实 `config/`。

## 验证

- `pip install -e .`（装 flask）；`pytest` 全绿（128 passed）。
- 无配置文件时 build 回归与现状完全一致（184 条 / 368 warnings）。
- 面板真实启动：`/`、`/api/config`、`/api/preview/keywords`、`/api/summary` 均 200。

## 边界与预期

- 关键词词表文件**整体替换**；增强 config **patch 覆盖**。二者缺失时行为与现在完全一致。
- 面板只提供安全旋钮，不暴露正则编辑；改词表/规则后必须重建才生效（预览不落盘）。
- 真实 Zotero 写回仍走 `zotero_sync --update` 与双重确认，面板不碰。
- Skill 随仓库提交，`/zotero-ops` 即可调用。

## 状态

已实施。决策见 `docs/decisions.jsonl` D035。
