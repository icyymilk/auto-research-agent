# 主会话交接文档

日期: 2026-08-07

## 2026-08-07 交互面板 + 配置数据化 + 沉淀 zotero-ops skill（优先阅读）

- 新增 Flask 交互面板 `zotero_lit.panel`（console script `zotero-lit-panel`），启动：
  `conda run -n zotero-lit python -m zotero_lit.panel [--config-dir config] [--records dist_vault_demo/records.normalized.json] [--vault <vault>]`，浏览器打开 http://127.0.0.1:8787。
- 面板三块：①配置区（关键词词表 / 增强策略 / 主题映射 三 tab）；②预览区（改完词表点“预览聚类”，只读不落盘，看每个子核覆盖篇数）；③动作区（build / sync dry-run / apply / 最近 summary）。API 全 JSON，PUT 用原子写（temp file + rename）。
- 配置数据化（安全旋钮，不暴露正则）：
  - `config/keywords.yaml`（词表 + min_cluster_size/max_per_topic/max_per_paper）：文件存在则整体替换内置词表（文件为权威），缺失→内置默认。`obsidian/exporter.py` 新增 `load_keywords_config` / `preview_keyword_clusters`，`render_obsidian_vault(records, keywords_config=...)`。
  - `config/enhance.yaml`（9 条增强规则 enabled 开关 + 两个安全参数）：逐条规则 patch 覆盖默认，缺省回落默认。`enhancer.py` 新增 `DEFAULT_ENHANCE_CONFIG` / `load_enhance_config`；`enhance_records(records, config=None)` 纯默认不读文件，旧调用不变。
  - `config/topic_map.yaml` 沿用已有 `load_topic_map`；`build()` 新增 `config_dir` 参数，`main()` 新增 `--config-dir`（默认 config）。
- 面板只写 config/、build 输出目录与 Vault，绝不写真实 Zotero；改配置后必须重新 build 才生效（预览不落盘）。
- 沉淀 Claude Code skill `.claude/skills/zotero-ops/SKILL.md`（`/zotero-ops` 调用），含命令配方、三个配置文件 schema、标准工作流（改配置→预览→build→sync→看 Vault）与禁区。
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
- 生成 JSON Canvas 总览和主题地图。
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
- 保持 ZotLit frontmatter 兼容，未来插件化优先上游贡献或 MIT fork。
- 不复制 GPL/AGPL 项目代码进入核心。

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

当前主输入是用户导出的真实 Zotero CSV:

```text
我的文库.csv
```

不要修改这个文件。它是 baseline / gold-ish sample, 用来证明 pipeline 不会把 Zotero 导出的正确数据读坏。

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
128 passed
```

真实 CSV 构建已通过:

```bash
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real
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

- 不要修改 `我的文库.csv` 原始文件。
- 真实模型只允许走 D030 的单篇、显式 `--run-api`、schema 验证和事实隔离边界。
- 不要向真实 Zotero library 写入, 除非用户明确要求并通过既有双重确认。
- 不要让 AI 或程序编造 DOI、摘要、作者、PDF 等事实字段。
- 不要让 suggestion 覆盖 `fact`。
- 不要让 external resolver 覆盖 `fact`;只能写 `external_candidates`、network logs、warning / summary。
- 不要默认写入、覆盖、删除或合并 Zotero 条目。Zotero sync 默认 dry-run;真实写入必须显式 `--sync-zotero --confirm-write`。
- 写回(update)不得 fallback 为 create:无 `zotero_key` 的记录只跳过并警告,绝不新建重复项。写回 payload 含 `tags` 时缺 `--confirm-tags` 直接报错。任何目标条目 GET 失败必须整轮零写入。
- 写回前必须先落盘 `zotero.rollback.json` 再 PATCH;不要删除或覆盖回滚快照,否则无法恢复。

## 7. 下一步建议

建议下一位 agent 优先做:

1. 对真实 Zotero 库做写回 + 回滚人工验收(需 API key):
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

## 8. 文档维护规则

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

## 9. 可直接复制给下一位 Agent 的提示词

```text
请先阅读 AGENTS.md，再按 docs/INDEX.md 的顺序阅读 HANDOFF.md、spec.md、problem.md、memory.md、docs/decisions.jsonl 和当前任务计划。

当前项目是 Zotero → Obsidian 科研知识系统。真实 Zotero CSV `我的文库.csv`
已能只读构建到 `dist_real/`；阶段 3 已完成 Pyzotero Local API 只读
adapter、ZotLit frontmatter、annotation 聚合阅读卡片和标题文件名安全迁移。
阶段 4 已完成单篇 PDF source-check、DeepSeek Flash 全文分析、关键公式与
图表裁剪的真实验收。测试当前 80 passed。第三讲材料仅作为历史和工程实践资产。

不要修改 `我的文库.csv`。PDF/真实模型仅允许按 D030 对用户显式选择的
单篇论文执行；默认 source-check，只有 `--run-api` 才调用 DeepSeek
compatible 端点，只有 `--apply` 才写 Vault。不要真实写入 Zotero,除非用户
明确要求并使用 `--sync-zotero --confirm-write`。Crossref 只能通过显式
`--resolve-external` 开关调用,且请求/响应日志必须进入 evidence。不要让
suggestion、模型分析或 external resolver 覆盖 fact 字段。

当前已完成 YAML/CSV loader、column mapping report、creator 类型映射、CSV bad cases、deterministic enhancement layer、本地 LLM advisor stub、CSL JSON/evidence/HTML/summary 输出。HTML evidence dashboard 已支持 warning code 筛选、creator 类型展示、CSV mapping 和 row format warnings 展示。External resolver 已有 Crossref DOI 查询骨架,默认关闭,显式 `--resolve-external` 时联网,请求/响应日志进入 evidence。Zotero sync 已支持 dry-run 写入计划和显式确认后的 Web API create item 请求。

下一步优先:
1. 评估增量 `since` 拉取、group library 和 stale 回收站。
2. 增加会议、专利、法律、媒体类字段，或继续改进 HTML evidence dashboard。
3. 后续再评估 external resolver 扩展与多模型评分稳定性。

验收标准:
conda run -n zotero-lit python -m pytest
conda run -n zotero-lit python -m zotero_lit.build examples/good/zotero-export-sample.csv --out dist_csv
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real

完成后同步更新 HANDOFF.md、docs/INDEX.md、memory.md、docs/decisions.jsonl 和必要的 spec.md。
```
