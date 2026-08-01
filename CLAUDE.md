# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目性质

这是第三讲 "Debug / Test / Diff 与人工判断" 课程的本地教学案例项目。它本身是一个本地优先的 Zotero 文献整理收纳 CLI pipeline。讲义主题是 Debug/Test/Diff/Verification；Zotero pipeline 只是贯穿小例子，不要把这里改造成 Zotero 项目课。

阅读入口（按顺序）：

- `HANDOFF.md`：主会话交接文档，含 TL;DR、当前状态、验收命令、禁区。
- `docs/INDEX.md`：文档地图。
- `spec.md`：目标 spec、数据结构、概念层 ↔ 实现层字段映射。
- `problem.md`：项目问题定义。
- `memory.md` + `docs/decisions.jsonl`：历史决策索引。

当方向或关键阶段发生变化时，需要同步更新 `HANDOFF.md`、`docs/INDEX.md`、`memory.md`、`docs/decisions.jsonl`，必要时更新 `spec.md`。`docs/decisions.jsonl` 每行一个 JSON 对象，字段包括 `id, date, status, decision, context, rationale, supersedes, overturned_by, history, current_implication`。

课程讲义原稿和讲义素材不在项目核心源码内，集中在 `brainstorm/`（讲义 v3/v4、问题诊断与改造范式、debug-test-diff.md、项目汇报.md、`图片/`）。改讲义改这里，不要混进 `src/` 或 `docs/`。

## 此仓库使用 git

默认分支 `main`。`我的文库.csv`、`dist*/`、`outputs/`、`__pycache__/`、`.pytest_cache/`、`.env*`、`*.log` 已在 `.gitignore` 中忽略——它们是私人输入或本地生成产物，不要强制 `git add -f` 加入。其中 `我的文库.csv` 是 baseline/gold-ish sample，禁止修改其内容。

教学用的坏 Diff 样例在 `exercises/bad-diff/patch.diff`，是手工维护文件而非真实 git diff。

## 环境与常用命令

Python 3.12 + Conda 环境，环境名为 `zotero-lit`。`pyproject.toml` 使用 `src/` 布局，安装后才能用 `python -m zotero_lit...` 运行 CLI。

```bash
# 一次性环境准备
conda env create -f environment.yml
conda activate zotero-lit
python -m pip install -e .

# 全量测试（最新已知结果 35 passed）
conda run -n zotero-lit python -m pytest

# 单个测试文件 / 单个用例
conda run -n zotero-lit python -m pytest tests/test_enhancer.py
conda run -n zotero-lit python -m pytest tests/test_enhancer.py::test_specific_name

# YAML smoke 与 CSV 构建
conda run -n zotero-lit python -m zotero_lit.build examples/good/minimal.yaml --out dist
conda run -n zotero-lit python -m zotero_lit.build examples/good/zotero-export-sample.csv --out dist_csv
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real

# 一键验证脚本（pytest + YAML smoke + CSV 样例）
conda run -n zotero-lit bash scripts/verify.sh

# 显式联网（默认关闭；打开后请求/响应预览进 evidence.json，候选只进 external_candidates）
conda run -n zotero-lit python -m zotero_lit.build examples/good/crossref-known.yaml \
  --out dist_external_crossref_known --resolve-external

# Zotero Web API dry-run / 写入（默认 dry-run）
conda run -n zotero-lit python -m zotero_lit.zotero_sync dist_real/records.normalized.json \
  --library-id "$ZOTERO_LIBRARY_ID" --out dist_real/zotero.write_plan.json
# 真实写入必须同时给 --sync-zotero 和 --confirm-write，并带 --api-key
```

每条 build 输出固定 5 个产物到 `--out` 目录：`records.normalized.json`、`zotero.csl.json`、`evidence.json`、`index.html`、`summary.json`。默认不联网时 `summary.external_resolution` 应为 `{enabled: false, requests: 0, candidates: 0, errors: 0}`。

## 架构

入口在 `src/zotero_lit/build.py:build()`，pipeline 是固定的线性流水线，每一步都把中间结果保留进 evidence 供 debug 和课堂演示：

```
load_records(input)            # loader.py: 调度 YAML / CSV，CSV 走 Zotero column mapping
  → normalize_record(raw)     # normalizer.py: Zotero 元数据规范化、creator 类型拆分
  → classify_record(norm, map) # classifier.py: topic → collection 规则，topic_map 来自 config/topic_map.yaml
  → enhance_records(records)  # enhancer.py: DOI/URL/ISSN/date-year/重复 DOI 等 deterministic 派生，只派生可证明字段
  → resolve_external_candidates(records, enabled)  # resolver.py: Crossref DOI 查询骨架，默认禁用
  → attach_stub_suggestions   # llm_advisor.py: 本地 deterministic stub，只写 ai_suggestions
  → 写五类产物 + summary + evidence
```

数据模型在 `model.py`：`NormalizedRecord` 是核心，字段是 `fact / management / warnings / field_sources / decisions / ai_suggestions / external_candidates`。

### 三层边界（最重要的设计约束）

文档里有两套命名——概念层 `zotero_item / local_management / evidence` ⟷ 实现层 `fact / management / warnings / field_sources / decisions / ai_suggestions`（见 `spec.md` §3.1 映射表）。**两套不是冲突，是概念层与实现层的对应关系。当前 JSON 契约以实现层为准。** 后续如要统一命名，先改测试和 `spec.md` 再改代码，不要在未同步文档的情况下单独改输出结构。

字段层 vs 管理层 vs 证据层的边界必须严格保持：

- `fact`：Zotero 事实字段（title、creators、doi、publication_title、volume、issue、pages…）。CSV/Zotero 中已有的事实字段优先，缺失就是缺失。
- `management`：本地管理字段（topics、collections、tags、pdf、attachments）。
- `warnings` / `field_sources` / `decisions`：证据层。
- `ai_suggestions` / `external_candidates`：**只能作为 evidence，永远不能覆盖 `fact`**。从 `date` 派生 `year` 这种可证明字段可以写回 `fact` 但必须标注来源；从 DOI 派生 URL、从标题猜主题、解释缺失字段，只能进 suggestion/evidence。

### 禁区（不要踩）

- 不要修改 `我的文库.csv` —— 它是 baseline/gold-ish sample，用来证明 pipeline 不会把 Zotero 导出的正确数据读坏。
- 不要接入真实 LLM，除非用户明确要求。当前 `llm_advisor.py` 是 deterministic stub。
- 默认不联网；联网必须是显式 `--resolve-external`，且 request/response 预览必须进 `evidence.json`，候选只进 `external_candidates`，不覆盖 `fact`。敏感 header（Authorization/Cookie/API key）必须脱敏。
- 不要默认写入、覆盖、删除或合并 Zotero 条目。Zotero sync 默认 dry-run；真实写入必须同时给 `--sync-zotero` 和 `--confirm-write`。API key 不能进入写入日志或 plan 明文。
- 不要让 AI 或程序编造 DOI、摘要、作者、PDF 等缺失事实字段来消除 warning。
- 不要修改测试文件以让构建通过——测试本身是教学素材，`exercises/bad-diff/patch.diff` 演示的就是"含硬编码、吞 warning、削弱测试的坏 Diff"。

## 测试约定

`tests/` 下按模块分文件，已覆盖：loader、csv_loader、csv_bad_cases、csv_build、real_csv_contract、build、validator、normalizer、enhancer、classifier、llm_advisor、resolver、external_build、render_html、zotero_export。CSV bad cases 包括无标题、非法 DOI、重复 DOI、错位 CSV、缺核心列（在 `examples/bad/` 下）。新增功能按相同分层补测试；负例和回归用例与正例同等重要。
