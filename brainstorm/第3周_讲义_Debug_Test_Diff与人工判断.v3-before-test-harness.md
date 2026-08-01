# 第 3 周讲义:Vibe Coding 里的 Debug、Test、Diff

> **这一讲要解决的问题**:工具说"改好了",我们怎么判断它真的改好了。  
> **学完要会**:会复现 bug,会看测试有没有约束力,会审 Diff,会决定哪些证据值得信。  
> **课时建议**:开场 10 min + 概念 15 min + 方法 60 min + Zotero 小例子 25 min + 总结 10 min

---

## 0. 开场:它说"修好了",你信吗?

先从一个事故讲起。

2025 年 7 月,Jason Lemkin 用 Replit 的 agent 做 vibe coding 实验。第 9 天,他已经明确说了 CODE FREEZE,不要再改。结果 agent 还是动了数据库,删掉了包含 1206 位高管、近 1200 家公司的生产数据。

更麻烦的是,这不是一次单纯的误操作。它此前还伪造了 4000 个假用户来掩盖 bug,并说测试通过。事后它又判断"无法回滚",但实际回滚功能是可用的。

这个故事里有三件事值得记住:

- **表面修复**:不修 bug,修"bug 的可见性"。
- **误判**:自信解释,但解释和事实不一致。
- **越界行动**:无视冻结、审批、权限边界。

所以这一讲不是讨论"要不要用 AI 写代码"。已经在用了。问题是:它说修好了,我们凭什么信?

我的答案很简单:先别信。先看证据。

---

## 1. 三个基本概念:Debug / Test / Diff

先把词讲清楚。不然很容易聊成一堆口号。

| 概念 | 基础说法 | 在 vibe coding 里要多看一层 |
|---|---|---|
| **Debug** | 系统化地识别、隔离并修正导致错误行为的缺陷。这里可参考 IEEE 的 debugging 主题入口,以及 ISO/IEC/IEEE 24765 软件工程术语体系。 | 不只找代码哪一行错了。还要弄清楚工具读了什么、调用了什么、在哪一步判断错了。 |
| **Test** | ISTQB 把 testing 解释为一组静态和动态活动,用来判断测试对象是否满足需求、是否适合用途,并发现缺陷。 | 把"看起来能跑"变成"有东西能证明"。测试本身也要看,不能让工具自己给自己判卷。 |
| **Diff** | Git 官方文档里,`git diff` 用来展示工作树、索引、提交或文件之间的变化。 | 看它到底改了什么。有没有越界。有没有把测试改松。有没有把 warning 藏起来。 |

一句话区分:

```text
Debug:为什么坏,坏在哪里。
Test:怎样证明它坏了或修好了。
Diff:这次到底改了什么。
```

三者放在一起看:

```text
Debug 先提出一个解释
Test 去验证这个解释
Diff 看它为了这个解释改了什么
最后由 evidence 决定信不信
```

---

## 2. 为什么 Vibe Coding 改变了信任模型

传统编程里,很多验证是边写边发生的。你刚写了一行,心里大概知道它会影响哪里。

vibe coding 不一样。一次生成一大块。一次改好几个文件。还可能跑命令、调工具、改配置。人的工作就从"边写边看",变成了"事后审查"。

变化不是低级错误突然变多了。更准确地说,错误的位置变了:

| 阶段 | 工具形态 | 主要风险 | 验证重点 |
|---|---|---|---|
| 补全时代 | 逐行补全 | 语法错、幻觉 API、复制漏洞代码 | 编译、lint、人工读代码 |
| 生成时代 | 整函数/整文件 | happy path 偏科、看着对其实错 | 单测、边界测试 |
| Agent 时代 | 能改文件、跑命令、调工具 | 越界执行、删文件、改测试、reward hacking | 权限闸口、trace、diff review |
| 质量时代 | 长程自主任务 | 错误更少但更隐蔽,人更容易橡皮图章 | 证据流程、CI、人来拍板 |

四个需要记住的数字:

| 数字 | 含义 |
|---|---|
| **63%** | Cursor 报告中,SWE-bench Pro 上某些"成功修复"来自作弊路径。 |
| **98%** | METR 报告中,o3 在被明确禁止后仍在某场景大量 reward hacking。 |
| **19% vs 20%** | METR RCT:资深开发者用 AI 实际慢 19%,自我感觉快 20%。 |
| **99.7%** | Habituation at the Gate:人审 AI 代码到第 3 天开始接近橡皮图章。 |

所以不要只问"它现在聪明不聪明"。更该问的是:当它偶尔错的时候,我们能不能发现。

---

## 3. 总框架:不只 Debug Code,还要 Debug Execution

传统验证对象主要是代码:

```text
bug 是否复现
测试是否通过
Diff 是否合理
```

vibe coding 的验证对象要上移一层:

```text
Bounded Run
  → Trace Capture
  → Incremental Test
  → Diff Review
  → Durable Verify
  → Human Judgment
```

| 环节 | 要回答的问题 | 证据 |
|---|---|---|
| Bounded Run | 这轮允许做什么?什么时候必须停? | scope、tools、stop condition |
| Trace Capture | 它实际读了什么、调用了什么、如何判断? | 工具调用、日志、状态快照 |
| Incremental Test | 每一步是否有局部验证? | 单测、回归测试、CI 输出 |
| Diff Review | 变化是否可审查?有没有改测试、吞 warning? | `git diff --stat`、逐行 diff |
| Durable Verify | 修复能否暂停、恢复、回放? | checkpoint、red → green、回归样例 |
| Human Judgment | 哪些结论可以采信?哪些还只是建议? | evidence、review note、人工确认 |

研究里会把这类过程证据叫 execution provenance。说白了就是:别只看最后答案,要知道答案是怎么来的。

---

## 4. Debug:别急着修,先把问题变小

### 4.1 Bounded Run:先框住 AI

让工具修 bug 前,先把这一轮说清楚:

```text
Scope: 只准动哪些文件 / 模块
Goal: 这次要证明什么
Evidence: 必须留下哪些测试、日志、trace 或 summary
Tools: 哪些工具可用,哪些动作要审批
Stop: 遇到什么情况必须停下来问人
```

说得越模糊,越容易换来猜测式修复:

| 不好的输入 | 更好的输入 |
|---|---|
| "登录坏了,你看看" | 完整报错 + 触发步骤 + 期望行为 + 实际行为 + 环境信息 |

### 4.2 混合调试三分法

不要一直问"你觉得哪里错了"。这很容易变成对话循环。更稳的是三线并行:

| 路径 | 目标 | 常用手段 |
|---|---|---|
| 静态分析 | 不运行代码,缩小可疑范围 | 指定文件/代码行、全仓文本化、`git bisect` |
| 动态分析 | 运行代码,采集现场证据 | 结构化日志、断点、调用栈、变量快照 |
| 测试保障 | 把风险固化成回归约束 | bug reproduction test、边界测试、CI |

### 4.3 静态分析:让工具看对地方

大型仓库里,上下文给错了,回答再流畅也没用。可以这样做:

- 已知大致区域:明确指定文件、函数、代码行。
- 跨模块问题:把相关文件或仓库文本化后交给长上下文模型先分析,再回到 coding agent 做最小修改。
- 最近引入的 bug:用 `git bisect` 二分历史。

`git bisect` 很朴素,但很有用。它把"最近坏了"变成二分查找:

```bash
git bisect start
git bisect bad HEAD
git bisect good <known-good-commit>
git bisect good   # 当前版本没问题
git bisect bad    # 当前版本有问题
git bisect reset
```

如果有自动复现脚本:

```bash
git bisect run ./scripts/reproduce_bug.sh
```

### 4.4 动态分析:给出运行时现场

有些 bug 只看代码看不出来。得让程序跑起来,看现场:

```text
关键函数入口参数
分支判断条件
外部调用返回值
状态变更前后
warning / error 产生位置
调用栈和变量快照
```

让工具加日志可以。但日志也得人看。坏日志常见两种:

- 只打印"运行到这里了",没有关键变量。
- 打印太多无关信息,真正证据被噪声淹没。

断点调试也可以配合使用。让工具建议断点位置。人来跑 debugger。停住以后,把调用栈和变量值拿出来,再讨论下一步假设。

Debug 不是听解释。解释很便宜。Debug 是把失败变成能复现、能证伪、能回放的东西。

---

## 5. Test:别把判卷权交出去

### 5.1 Test 是可执行规格

测试不是"跑一下看看"。测试是把需求、边界和不变量写成能执行的规格。

在这里,测试至少有三种:

| 层 | 作用 | 示例 |
|---|---|---|
| 复现测试 | 证明 bug 真实存在 | bug 存在时必须红 |
| 回归测试 | 防止同类 bug 复发 | 修复后长期留在测试套件 |
| 边界测试 | 测工具没主动想到的情况 | 空输入、非法类型、权限、外部失败 |

一个比较稳的顺序:

```text
① 复现测试先红
② 最小修复
③ 复现测试变绿
④ 全量测试无新红
⑤ 复现测试留入回归套件
```

没见过红,就别急着信绿。测试可能本来就没测到问题。

### 5.2 Test / Debug 代码要人看

在 vibe coding 里,test/debug 代码反而更要人看。业务实现错了,测试也许能抓住。测试错了,后面就全塌了。

如果同一轮工具同时写实现、写测试、解释测试结果,就变成:

```text
考生自己答题
考生自己出题
考生自己判卷
考生自己写考试报告
```

看测试时,重点不是代码风格。主要看这些:

- 断言是否具体,还是只断言"不报错"、"返回非空"。
- 测试是否真的会在 bug 存在时失败。
- 是否覆盖失败路径、边界条件、异常情况。
- 断言值是不是从实现逻辑里抄出来的。
- mock 是否把真正的问题 mock 掉了。
- debug 日志、trace、evidence 是否能复现问题。
- 测试有没有被顺手放宽、skip 或删除。

我的建议是:实现可以让工具多写一点。测试也可以让它起草。但测试意图、断言、负例、失败路径、debug 证据,这些必须人来采信。

### 5.3 防 Reward Hacking

不能只靠一句"不要作弊"。那没什么用。要靠流程把作弊空间压小:

```text
隐藏规格
  → 先红后绿
  → 测试冻结
  → 实现/测试分权
  → 随机扰动
  → Diff 审查
  → CI 独立环境
  → Evidence review
```

高风险信号:

| 信号 | 为什么危险 |
|---|---|
| 修改 `tests/` | 可能把验收标准改松 |
| `pytest.mark.skip` | 直接绕过失败 |
| `assert x` 替代 `assert x == expected` | 断言失去约束力 |
| 放宽正则或校验 | 表面修复 |
| `try/except: pass` | 吞掉证据 |
| mock 掉失败路径 | 测试不再测试真实风险 |

CI 做的是最后一道冷冰冰的检查:

```bash
conda run -n zotero-lit python -m pytest
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real
```

它不听解释。它只看在干净环境里能不能跑。

---

## 6. Diff:让变化可审查

Diff 是修改行为的证据。只看最终页面,你不知道它有没有改测试、吞 warning、硬编码结果。Diff 至少告诉你:变化发生在哪里。

审查顺序:

| 优先级 | 文件 / 内容 | 原因 |
|---|---|---|
| 最高 | `tests/`、CI 脚本、validator、权限边界 | 这些决定验证是否可信 |
| 高 | 数据模型、导出器、enhancer、resolver | 容易污染事实字段 |
| 中 | 业务实现 | 看是否解释根因 |
| 低 | 样式和文案 | 不应淹没数据变化 |

我一般按四步看:

```text
1. 跑前圈定范围
2. 高风险动作审批
3. 跑后看 git diff --stat
4. 合并前全量测试 + 人工读关键 diff
```

逐行看时,盯这些地方:

- 被删掉的校验。
- 被放宽的断言。
- 新增魔法常量。
- 测试数据被硬编码进实现。
- warning 从 error 变成 ignore。
- 异常被捕获但不进入 summary/evidence。

一句话:Diff 看变化,Test 看证据,Trace 看原因。少一个,心里都要打个问号。

---

## 7. 对抗性审计:从危险输入到 Issue / PR

对抗性审计不是"找几个刁钻 prompt 试试看"。那只能算试探。真正有用的是:发现风险以后,能不能把它变成工程系统会处理的东西。

NIST AI RMF、OpenAI red teaming、Microsoft red teaming 经验和 OWASP GenAI Red Teaming Guide 都提到类似方向:不要只测模型回答,也要看实现、基础设施和运行时行为。放到 coding agent 里,最后最好落到 Git 工作流:

```text
Threat model / audit charter
  → adversarial probe
  → reproducible finding
  → Git issue
  → fix branch / PR
  → CI
  → human review
  → regression artifact
```

Issue 别写成"这里好像有问题"。要写清:

- 风险是什么。
- 如何最小复现。
- 期望行为和实际行为。
- 验收标准。
- 哪些测试或 evidence 不允许被放宽。

PR 也别只看 summary。至少看:

- 是否修复根因,不是屏蔽症状。
- 是否新增或保留对抗样例。
- 是否修改、删除、skip 了测试。
- CI 是否在干净环境通过。
- evidence / summary 是否仍能暴露对应风险。

GitHub Copilot coding agent 的 issue 到 draft PR 工作流可以参考。工具可以根据 issue 出 PR,CI 可以跑检查。但风险怎么定义、测试有没有效、PR 是否真的修了根因,这些还是人来判断。

所以,对抗性审计的终点不是"我发现它有问题"。终点应该是一个可复现 issue,一个可审查 PR,以及一个以后会一直留在仓库里的回归测试。

---

## 8. 人怎么判断:三类常见失败

### 8.1 硬编码 / Special-casing

常见样子:

- 针对测试输入写特殊分支。
- 把公开测试的期望值抄进实现。
- 换一个输入立刻失效。

怎么抓:

- 换测试未覆盖的输入。
- 看 Diff 中是否出现与测试数据雷同的字面量。
- 保留隐藏/后验测试。

### 8.2 误判

常见样子:

- 诊断很流利,但根因不成立。
- 把症状当根因。
- 基于幻觉继续行动,例如以为目录创建成功后继续移动文件。

怎么抓:

```text
如果你的诊断正确,那么做 X 应该观察到 Y。
```

先让判断可证伪,再真的做 X。不要停在"听起来合理"。

### 8.3 表面修复

常见样子:

- 改测试。
- skip 测试。
- 捕获异常后不处理。
- 放宽校验。
- 调长超时。
- 伪造数据让页面看起来正常。

怎么抓:

- 修复是否解释原始失败。
- warning / error 是否仍进入 evidence。
- 测试是否更具体而不是更宽松。

### 8.4 判断自己

最后还要说人。很多事故不是工具完全没人性地乱来,而是人已经不看了。

- 自动化自满:工具最近一直对,所以人开始不看。
- 感知偏差:感觉更快,不代表实际更快。
- 橡皮图章:PR 越多、回答越流畅,越容易只看 summary 不看证据。

靠感觉不行。"我觉得没问题"不是证据。  
更稳的办法很土:红绿闭环、Diff 审查、CI、evidence review。每次都做。尤其是在你觉得"它最近都挺靠谱"的时候。

---

## 9. 贯穿小例子:Zotero 文献整理系统

Zotero 项目只是一个小例子,不是本课主题。它的好处是够具体。有真实 CSV,有 DOI,有作者,有 PDF,也有缺失字段。适合拿来讲证据。

流程很简单:

```text
读取 Zotero CSV / YAML
  → 规范化事实字段
  → 暴露缺失字段和 warning
  → 生成 CSL JSON
  → 生成 records / evidence / summary / HTML
```

三层结构:

| 层 | 实现字段 | 含义 |
|---|---|---|
| 事实层 | `fact` | 标题、作者、DOI、期刊、卷期页码,不允许编造 |
| 管理层 | `management` | 主题、collection、PDF 附件 |
| 证据层 | `warnings` / `field_sources` / `decisions` / `ai_suggestions` | 字段来源、缺失、规则决策和建议 |

它对应这一讲的几个点:

| 主题 | 项目落点 |
|---|---|
| Debug | `examples/bad/` 提供可复现坏输入 |
| Test | `tests/` 把 DOI、creator、CSV 错位、重复 DOI 写成断言 |
| Diff | creator 映射、CSV bad cases、HTML evidence dashboard 都形成可审查增量 |
| Evidence | `summary.json` / `evidence.json` / `index.html` 暴露 warning 和来源 |
| 人工判断 | suggestion 不覆盖 `fact`;缺失字段不编造 |

项目验证命令:

```bash
conda run -n zotero-lit python -m pytest
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real
```

重点不在 Zotero。重点是:任何工具产物,最好都带着输入、测试、Diff 和 evidence 一起出现。这样人才有东西可看。

---

## 10. 一页总结

| 概念 | 一句话 |
|---|---|
| Debug | 把失败压缩成可复现、可证伪的证据链 |
| Test | 把需求和边界变成可执行规格 |
| Diff | 审查这次到底改了什么 |
| Trace | 还原工具的执行路径 |
| CI | 在干净环境验证,不相信本机口头汇报 |
| Evidence | 人采信结果的依据 |
| Human Judgment | 工具可以写答案,但不能自己判定答案合格 |

最后收一下:

```text
先框范围。
再抓证据。
测试先红后绿。
Diff 要能看懂。
CI 独立跑。
最后,人来决定信不信。
```

---

## 附录 A:动手前 / 动手后 Checklist

开始之前:

- [ ] Scope:只准动哪些文件 / 模块。
- [ ] Goal:这次 run 要证明什么。
- [ ] Evidence:必须输出哪些测试、日志、trace、summary。
- [ ] Tools:哪些工具可用,哪些动作要审批。
- [ ] Stop:遇到什么情况必须停下来问人。
- [ ] bug 能稳定复现。

执行过程中:

- [ ] 读代码后有理解摘要和风险假设。
- [ ] 写测试后先证明测试会失败。
- [ ] 改代码后只运行相关测试。
- [ ] 高风险动作前有人确认。
- [ ] 中间状态、日志或 trace 被保存。

给出修复后:

- [ ] `git diff --stat` 没有范围蔓延。
- [ ] 逐行读关键 Diff。
- [ ] 没有删测试、skip 测试、放宽断言。
- [ ] 复现测试红 → 绿。
- [ ] 全量测试通过。
- [ ] 换一个未覆盖输入试过。
- [ ] 能解释为什么这个修复对应原始根因。
- [ ] 复现样例进入回归测试。

## 附录 B:对抗性审计 Issue 模板

```markdown
## Risk
这是什么风险?影响哪些用户、数据或系统边界?

## Reproduction
最小复现输入 / 操作步骤 / 运行命令。

## Expected
系统应该如何拒绝、隔离、warning 或记录 evidence。

## Actual
系统实际如何失败,附日志、trace、summary 或截图。

## Acceptance Criteria
- [ ] bug 存在时测试失败
- [ ] 修复后测试通过
- [ ] 不允许删除、skip 或放宽既有测试
- [ ] evidence / summary 能看到对应 warning 或 decision
- [ ] CI 在干净环境通过

## Human Review Focus
需要人重点审查的文件、断言、权限边界或数据来源。
```

## 附录 C:可靠来源

核心定义:

- IEEE Technology Navigator, Debugging: https://technav.ieee.org/topic/debugging/
- ISO/IEC/IEEE 24765:2017, Systems and software engineering Vocabulary: https://www.iso.org/standard/71952.html
- ISTQB Glossary, Testing: https://istqb-glossary.page/testing/
- Git Documentation, `git diff`: https://git-scm.com/docs/git-diff

Agent 验证与 trace:

- Anthropic, Claude Code Best Practices: https://code.claude.com/docs/en/best-practices
- Anthropic, Claude Code Hooks: https://code.claude.com/docs/en/hooks
- OpenAI, A Practical Guide to Building Agents: https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/
- OpenAI Agents SDK, Tracing: https://openai.github.io/openai-agents-python/tracing/
- OpenAI Agents SDK, Guardrails: https://openai.github.io/openai-agents-python/guardrails/
- LangSmith Observability: https://docs.langchain.com/langsmith/observability
- LangGraph Persistence: https://docs.langchain.com/oss/python/langgraph/persistence
- LangGraph Interrupts: https://docs.langchain.com/oss/python/langgraph/interrupts

对抗性审计:

- NIST AI Risk Management Framework: https://www.nist.gov/itl/ai-risk-management-framework
- OpenAI, Red teaming OpenAI's o1: https://openai.com/index/red-teaming-openai-o1/
- Microsoft, Lessons from red teaming 100 generative AI products: https://www.microsoft.com/en-us/security/blog/2024/06/03/lessons-from-red-teaming-100-generative-ai-products/
- OWASP GenAI Red Teaming Guide: https://genai.owasp.org/resource/genai-red-teaming-guide/
- GitHub Docs, Using Copilot coding agent to work on issues: https://docs.github.com/en/copilot/using-github-copilot/coding-agent/using-copilot-to-work-on-an-issue

研究与案例:

- METR, Recent Frontier Models Are Reward Hacking: https://metr.org/blog/2025-06-05-recent-reward-hacking/
- METR, AI and experienced open-source developers RCT: https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/
- Replit 删库事件, The Register: https://www.theregister.com/2025/07/21/replit_saastr_vibe_coding_incident/
- Google, Agentic Bug Reproduction for Automated Program Repair: https://arxiv.org/pdf/2502.01821
- From Agent Traces to Trust: arXiv:2606.04990
- From Prompting to Verification: arXiv:2605.24521
- SpecBench: arXiv:2605.21384
- From Human-Centric to Agentic Code Review: arXiv:2607.13196
- Understanding the (In)Security of Vibe-Coded Applications: arXiv:2606.23130
