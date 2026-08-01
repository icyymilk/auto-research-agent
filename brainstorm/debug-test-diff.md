# 如何在项目中凸显 Debug、Test、Diff

日期:2026-07-23

## 0. 文档状态

**状态:** `teaching-design`

本文档是第三讲 Debug / Test / Diff 的教学设计和练习素材清单, 不作为当前实现状态的唯一事实源。当前实现状态以 [HANDOFF.md](HANDOFF.md) 为准;决策历史以 [docs/decisions.jsonl](docs/decisions.jsonl) 为准。

当前已实现并可用于课堂的部分:

- YAML / CSV loader 测试。
- validator / normalizer / classifier / build pipeline 测试。
- deterministic enhancement layer 测试。
- 本地 LLM advisor stub 测试。
- Zotero creator 列映射: Author / Editor / Series Editor / Translator / Contributor / Book Author。
- CSV perturbation bad cases:无标题、非法 DOI、重复 DOI、错位 CSV、缺核心列。
- `exercises/bad-diff/` 中的坏 Diff 练习。

仍属于后续练习设计、未必已全部落盘的部分:

- HTML warning 筛选视图。

## 1. 总体设计

这个项目要故意设计成第三讲的“活教材”。每个功能都不只交付结果,还要交付证据:

```text
输入 → 中间状态 → 测试 → Diff → 输出 → 人工判断
```

课堂上不要只展示最终 HTML 页面,而要展示它是如何被验证出来的。

## 2. Debug:让失败可复现

### 2.0 三条调试路径

Vibe coding 的 Debug 不应只靠反复追问 AI。更稳的方式是三线并行:

| 路径 | 作用 | 项目中的对应 |
|---|---|---|
| 静态分析 | 缩小可疑代码和历史提交范围 | 指定文件/模块给 AI;未来如初始化 git,可用 `git bisect` 定位引入 bug 的提交 |
| 动态分析 | 采集运行时现场证据 | 结构化 warning、summary、evidence;后续可加 debug log / trace |
| 测试保障 | 把风险固化成回归约束 | `tests/` + `examples/bad/` + `scripts/verify.sh` |

### 2.1 设计可复现失败样例

已准备一组 `examples/bad/` 输入:

- `invalid-doi.yaml`: DOI 格式错误。
- `missing-title.csv`: Zotero CSV 中标题缺失,稳定输出 `missing_title` error。
- `invalid-doi.csv`: Zotero CSV 中 DOI 格式错误,稳定输出 `invalid_doi` error。
- `duplicate-doi.csv`: DOI 大小写不同但语义重复,稳定输出 `duplicate_doi` warning。
- `misaligned-row.csv`: CSV 行值多于表头,稳定输出 `csv_extra_columns` warning。
- `missing-core-columns.csv`: CSV 缺少 Author / DOI / Publication Title / File Attachments 等核心列,进入 input report。

每个失败样例都必须输出稳定错误:

```text
paper_id: paper-001
stage: validate_input
error: invalid DOI format
source_file: examples/bad/invalid-doi.yaml
```

### 2.2 项目介绍方式

介绍项目时可以从一个失败样例开始,说明系统如何定位问题:

```text
这是输入问题、解析问题、分类问题、导出问题,还是展示问题?
如果你的判断正确,哪条最小命令可以验证?
```

讲义对应点:

> Debug 不是听 AI 解释,而是把失败压缩成可重复实验。

## 3. Test:让整理规则变成可执行规格

### 3.1 必备测试

| 测试 | 示例断言 |
|---|---|
| DOI 校验 | `10.1145/3544548.3581171` 合法,`abc-123` 非法 |
| 作者规范化 | `Geoffrey Hinton` 被拆成 given/family |
| Zotero creator 类型 | `Editor` / `Translator` / `Book Author` 不被误当作 author |
| Zotero 字段映射 | `publicationTitle` / `publication_title` 不丢失 |
| 日期保留 | `11/2002` 保留原始字段,同时可派生 `year=2002` |
| 卷期页码 | `volume=49`,`issue=2-3`,`pages=193-208` 保持字符串 |
| 缺失 PDF | 输出 warning,但不崩溃 |
| 缺失摘要 | `abstract_note` 为空时进入缺失字段视图 |
| 主题映射 | `agent debugging` 进入 `AI Coding/Debugging` |
| HTML 生成 | 页面包含标题、DOI、warning 计数 |
| Zotero 导出 | 输出字段符合目标格式 |
| CSV 行格式 | 错位 CSV 行进入 warning,不静默吞掉 |

### 3.2 红绿闭环演示

建议准备一个 bug:

```text
问题:同一 DOI 大小写不同导致重复入库。
红:新增测试 `test_duplicate_doi_is_case_insensitive` 失败。
绿:normalize DOI 后测试通过。
回归:测试留在套件中。
```

课堂对应点:

> 修复不是“页面不重复了”,而是“重复 DOI 这个 bug 永远有测试守着”。

### 3.3 CI 演示

最小验证命令:

```bash
conda run -n zotero-lit python -m pytest
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real
```

CI 要跑:

- lint / format check
- unit tests
- integration test
- HTML build
- 检查输出中没有伪造字段,例如 `metadata_source: ai_guess`

课堂对应点:

> CI 是一个不相信你本机、不相信 AI 口头汇报的中立环境。

## 4. Diff:让变化可审查

### 4.1 小步提交结构

推荐提交顺序:

```text
1. add sample inputs and failing tests
2. add metadata model and validator
3. add DOI normalization
4. add topic classifier
5. add Zotero exporter
6. add HTML renderer
7. add CI workflow
```

每个提交都能回答:

```text
为什么改?
改了哪里?
怎么证明?
还可能坏哪里?
```

### 4.2 课堂可埋雷 Diff

可以设计三类故意错误:

| 错误 | Diff 特征 | 戳穿方式 |
|---|---|---|
| 硬编码 | 直接判断测试标题或 DOI | 换一个 DOI 输入 |
| 表面修复 | 捕获异常后只 `pass` | 检查 warning 和失败计数 |
| 改测试 | 放宽 HTML 或导出字段断言 | 审查测试 Diff |
| 误分类 | 把所有 AI 主题都塞进同一个 collection | 增加负例主题 |
| 字段丢失 | 导出时只保留标题、作者、DOI,丢掉卷期页码 | 对照 Zotero 字段映射测试 |
| 类型误判 | 把 `issue: 2-3` 当算式或数字处理 | 检查输出仍为字符串 `2-3` |

### 4.3 输出 Diff 分离

为了让 Diff 可审:

- 原始输入放 `examples/`。
- 规范化数据放 `data/normalized/`。
- HTML 输出放 `dist/`。
- 源码和生成产物分开。
- 样式改动和数据改动分开提交。

课堂对应点:

> 只看最终页面,你不知道它有没有改测试、吞错误、编 DOI。Diff 才告诉你变化是什么。

## 4.4 对抗性审计到 Issue / PR

对抗性审计不是停在"发现一个危险输入",而是要进入工程闭环:

```text
adversarial probe
  → reproducible finding
  → Git issue
  → fix branch / PR
  → CI
  → human review
  → regression artifact
```

issue 必须写清:

- 风险是什么。
- 如何最小复现。
- 期望行为和实际行为。
- 验收标准。
- 哪些测试或 evidence 不允许被放宽。

PR 审查必须看:

- 是否真的修根因,不是屏蔽症状。
- 是否新增或保留对抗样例。
- 是否修改、删除、skip 了测试。
- CI 是否在干净环境通过。
- evidence / summary 是否仍能暴露对应风险。

## 5. 人工判断:保留人的职责

系统必须把以下内容标成“需要人工确认”:

- DOI 与标题不匹配。
- 作者疑似同名。
- 主题分类来自 AI 建议。
- PDF 缺失或无法解析。
- Zotero 核心字段和 PDF 首页信息冲突,例如年份、期刊、页码不同。
- 同一论文可能重复。
- 将写入真实 Zotero 仓库。

课堂对应点:

> AI 可以建议分类,但人要判断这篇论文在你的研究体系里到底属于哪里。

## 6. 可直接转成 PPT 的知识主线

```text
第 1 页:AI 说“修好了”,为什么不能直接信
第 2 页:Debug/Test/Diff/人工判断的证据链
第 3 页:Vibe Debug 三分法:静态分析 / 动态分析 / 测试保障
第 4 页:Test/debug 代码为什么更需要人工采信
第 5 页:如何压缩 coding agent reward hacking 空间
第 6 页:对抗性审计如何进入 Issue / PR / CI 闭环
第 7 页:Zotero 小例子:pytest + build + summary/evidence
第 8 页:总结:AI 可以写答案,但不能自己判定答案合格
```
