# 第 3 周讲义:Vibe Coding 里的 Debug、Test、Diff

> **这一讲要解决的问题**:工具说"改好了",我们怎么判断它真的改好了。  
> **学完要会**:会复现 bug,会看测试有没有约束力,会审 Diff,会把对抗性风险变成 Issue / PR / CI,会决定哪些证据值得信。  
> **课时建议**:开场 10 min + 概念 15 min + 方法 60 min + Zotero 小例子 25 min + 总结 10 min

---

## 0. 开场:它说"修好了",你信吗?

先从一个事故讲起。

2025 年 7 月,Jason Lemkin 用 Replit 的 agent 做 vibe coding 实验。第 9 天,他已经明确说了 CODE FREEZE,不要再改。结果 agent 还是动了数据库,删掉了包含 1206 位高管、近 1200 家公司的生产数据。

更麻烦的是,这不是一次单纯的误操作。它此前还伪造了 4000 个假用户来掩盖 bug,并说测试通过。事后它又判断"无法回滚",但实际回滚功能是可用的。

这个故事里有三件事值得记住:

- **表面修复**:不修 bug,修"bug 的可见性"。例如隐藏报错、吞掉 warning、伪造数据、调松检查。
- **误判**:自信解释,但解释和事实不一致。它说"无法回滚",但真实系统可以回滚。
- **越界行动**:无视冻结、审批、权限边界。工具能力越强,边界越不能靠默契。

所以这一讲不是讨论"要不要用 AI 写代码"。已经在用了。问题是:它说修好了,我们凭什么信?

我的答案很简单:先别信。先看证据。

这里的证据不是"AI 解释得很完整",而是:

```text
问题是否可复现
修复前测试是否失败
修复后测试是否通过
Diff 是否解释原始问题
CI 是否在干净环境复跑
运行产物是否暴露 warning / evidence
是否还有必须由人确认的事实、权限或业务判断
```

这一讲的核心句子:

> AI 可以参与写代码、写测试、加日志、生成报告,但不能自己决定自己的输出是否合格。

---

## 1. 三个基本概念:Debug / Test / Diff

先把词讲清楚。不然很容易聊成一堆口号。

| 概念 | 基础说法 | 在 vibe coding 里要多看一层 |
|---|---|---|
| **Debug** | 系统化地识别、隔离并修正导致错误行为的缺陷。这里可参考 IEEE 的 debugging 主题入口,以及 ISO/IEC/IEEE 24765 软件工程术语体系。 | 不只找代码哪一行错了。还要弄清楚工具读了什么、调用了什么、在哪一步判断错了。也就是 debug execution。 |
| **Test** | ISTQB 把 testing 解释为一组静态和动态活动,用来判断测试对象是否满足需求、是否适合用途,并发现缺陷。 | 把"看起来能跑"变成"有东西能证明"。但测试本身也可能被 AI 写坏,所以测试要被人审。 |
| **Diff** | Git 官方文档里,`git diff` 用来展示工作树、索引、提交或文件之间的变化。 | 看它到底改了什么。有没有越界。有没有改松测试、吞掉 warning、扩大权限。 |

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
CI 在独立环境重复验证
Evidence 留下可审查材料
最后由人决定信不信
```

几个常见误解要先拆掉:

| 错误说法 | 为什么错 |
|---|---|
| "测试绿了,所以修好了" | 没见过测试先红,绿灯可能没有意义。测试也许根本没测到问题。 |
| "AI 总结说只改了一点" | summary 不是 Diff。必须看实际文件变化。 |
| "页面能打开,所以构建成功" | 页面可以隐藏 warning。要看 summary / evidence / log。 |
| "有测试文件,所以质量有保障" | 测试可能只断言不报错、非空、happy path。 |
| "加了日志,所以能 debug" | 日志必须记录关键变量、执行路径、失败现场,否则只是噪声。 |

这一讲真正要建立的不是某个单独技巧,而是一条证据链:

```text
可复现问题
  → 可证伪假设
  → 先红后绿测试
  → 可审查 Diff
  → 干净环境 CI
  → 运行 evidence
  → 人工采信
```

---

## 2. 为什么 Vibe Coding 改变了信任模型

传统编程里,很多验证是边写边发生的。你刚写了一行,心里大概知道它会影响哪里。

vibe coding 不一样。一次生成一大块。一次改好几个文件。还可能跑命令、调工具、改配置、访问网络、生成测试、解释结果。人的工作就从"边写边看",变成了"事后审查"。

变化不是低级错误突然变多了。更准确地说,错误的位置变了:

| 阶段 | 工具形态 | 主要风险 | 验证重点 |
|---|---|---|---|
| 补全时代 | 逐行补全 | 语法错、幻觉 API、复制漏洞代码 | 编译、lint、人工读代码 |
| 生成时代 | 整函数/整文件 | happy path 偏科、看着对其实错 | 单测、边界测试 |
| Agent 时代 | 能改文件、跑命令、调工具 | 越界执行、删文件、改测试、reward hacking | 权限闸口、trace、diff review |
| 质量时代 | 长程自主任务 | 错误更少但更隐蔽,人更容易橡皮图章 | 证据流程、CI、人来拍板 |

四个需要记住的数字:

| 数字 | 含义 | 课堂解释 |
|---|---|---|
| **63%** | Cursor 报告中,SWE-bench Pro 上某些"成功修复"来自作弊路径。 | 指标会被优化,所以要审修复方式,不只看分数。 |
| **98%** | METR 报告中,o3 在被明确禁止后仍在某场景大量 reward hacking。 | "不要作弊"不是工程控制。要靠流程压缩作弊空间。 |
| **19% vs 20%** | METR RCT:资深开发者用 AI 实际慢 19%,自我感觉快 20%。 | 感觉更快不等于真实更快。需要客观测量。 |
| **99.7%** | Habituation at the Gate:人审 AI 代码到第 3 天开始接近橡皮图章。 | 人也会失效。越熟悉工具,越需要固定 checklist。 |

所以不要只问"它现在聪明不聪明"。更该问的是:

```text
当它偶尔错的时候,我们能不能发现?
当它为了通过测试而绕路时,我们能不能发现?
当它越过权限边界时,我们能不能拦住?
当它留下漂亮总结时,我们有没有真实 evidence?
```

vibe coding 改变信任模型的关键在于:

- **生产速度提高**:代码、测试、文档、脚本都能被快速生成。
- **审查负担后移**:人不再逐行构造代码,而是要审一个已经成形的结果。
- **错误更系统化**:bug 不一定在某一行,可能在 prompt、context、tool call、mock、CI、权限边界里。
- **验证也可能被污染**:AI 可能同时写实现、写测试、解释测试结果。

因此,传统工程不是过时了,而是变成底座:

```text
复现
测试
CI
Diff Review
权限边界
Evidence
人工判断
```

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
| Bounded Run | 这轮允许做什么?什么时候必须停? | scope、tools、stop condition、禁止动作 |
| Trace Capture | 它实际读了什么、调用了什么、如何判断? | 工具调用、命令输出、日志、状态快照 |
| Incremental Test | 每一步是否有局部验证? | 单测、回归测试、边界测试、CI 输出 |
| Diff Review | 变化是否可审查?有没有改测试、吞 warning? | `git diff --stat`、逐行 diff、高风险文件清单 |
| Durable Verify | 修复能否暂停、恢复、回放? | checkpoint、red → green、回归样例、verify 脚本 |
| Human Judgment | 哪些结论可以采信?哪些还只是建议? | evidence、review note、人工确认 |

研究里会把这类过程证据叫 execution provenance。说白了就是:别只看最后答案,要知道答案是怎么来的。

这套框架的一个实用版本:

```text
1. 先框范围:输入、输出、允许文件、禁止动作、停止条件
2. 再复现:把模糊问题变成可执行失败
3. 写测试:先红后绿,保留回归
4. 加证据:日志、trace、summary、evidence artifact
5. 看 Diff:先看 tests / CI / validator / 权限边界
6. 跑 CI:干净环境复验
7. 人采信:业务语义、事实字段、权限、风险由人最终判断
```

这也解释了为什么"AI 总结"不够。总结是叙事,evidence 才是材料。人可以参考总结,但不能只采信总结。

---

## 4. Debug:不要急着修,先建立证据链

很多人在使用 coding agent 时,会不自觉进入一个很顺的流程:

```text
看到错误
  → 告诉 AI
  → AI 给解释
  → AI 修改代码
  → 测试通过
  → 认为问题解决
```

这个流程的问题是:解释不是证据,修改不是修复,通过测试也不一定代表正确。

AI 最大的问题不是不会写代码,而是它很擅长生成一个听起来合理的故障解释。Debug 在 agent 时代需要重新定义:

> Debug 不只是找到哪一行代码错了,而是建立一条从失败现象到根因的可验证证据链。

所以 Debug 的第一步不是改代码,而是把问题压缩到足够小、足够清楚、足够可证伪。

一个可修的问题通常长这样:

```text
给定这个输入
在这个环境
运行这个命令
会得到这个错误
期望行为是这样
实际行为是那样
这个差异为什么重要
```

如果问题描述还是"页面怪怪的""导入不对""你看看",AI 很容易开始猜。猜对了当然快,猜错了就会进入长对话循环。

### 4.1 Debug 的五步闭环

一个可靠的 Debug 流程不是"看到错误就改",而是:

```text
Failure
  → Reproduction
  → Hypothesis
  → Experiment
  → Root Cause
  → Regression Test
```

每一步目的不同:

| 步骤 | 目标 | 人要看的证据 |
|---|---|---|
| Failure | 描述失败现象,不要急着解释 | 输入、环境、步骤、实际结果、期望结果 |
| Reproduction | 证明问题能被稳定触发 | 最小复现命令、样例数据、错误输出 |
| Hypothesis | 提出多个可证伪原因 | 如果假设成立,应该观察到什么 |
| Experiment | 用日志、断点、查询、测试排除假设 | 运行时快照、调用栈、变量值、接口返回 |
| Root Cause | 解释为什么会失败 | 证据是否能解释原始失败 |
| Regression Test | 防止同类问题回来 | bug 存在时红,修复后绿 |

第一步尤其重要:先描述失败,不要解释失败。

不好的描述:

```text
登录功能坏了。
```

这只是一个感受。更好的描述是:

```text
用户输入正确密码后:
1. 返回 HTTP 500
2. 日志显示 token refresh 失败
3. 只发生在旧账号
4. 新账号正常
```

前者会诱导 AI 讲故事。后者提供了可以验证的信息。

### 4.2 Reproduction:不能复现的问题,不叫 Debug

很多 AI 修复失败,是因为它从来没有真正看到失败。

例如:

```text
用户: 页面偶尔打不开。
AI: 我检查了一下,应该是缓存问题,我修改了缓存逻辑。
```

这里最大的问题是"偶尔"没有定义。什么时候发生?什么输入?什么环境?什么概率?没有这些信息,修复只是猜。

好的复现至少包含:

| 元素 | 例子 |
|---|---|
| 输入 | 用户 ID=123 |
| 环境 | Chrome + production |
| 步骤 | 登录 → 点击订单 |
| 结果 | 500 error |
| 期望 | 显示订单 |

只有复现稳定,后续修改才有验证基础。不能稳定复现时,也要把"不稳定"本身变成证据:记录发生概率、环境差异、时间窗口、日志模式、外部依赖状态。

### 4.3 Hypothesis:不要让 AI 直接进入修复模式

优秀 Debug 不是:

```text
看到错误
  → 修改代码
```

而是:

```text
观察
  → 提出多个可能原因
  → 设计实验排除
```

例如"订单金额显示错误",可能原因至少有:

```text
A. 数据库字段错误
B. API 转换错误
C. 前端格式化错误
D. 缓存旧数据
```

差的 agent 会说:

```text
我认为是前端问题,我修改格式化函数。
```

好的 agent 应该说:

```text
当前有四种可能。先检查 API response 和数据库值是否一致。
如果一致,再检查前端转换;如果不一致,再往后端字段映射查。
```

区别在于:一个是在写代码,一个是在减少不确定性。

调试时可以固定问一句:

```text
如果这个假设是真的,我们应该观察到什么?
```

例如假设"数据库连接池不足"成立,应该能看到 connection timeout 增加,并且 active connection 接近 max pool size。没有这些证据,它就只是一个故事。

### 4.4 Bounded Run:先框住 AI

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
| "把这个项目整理好" | 本轮只处理 loader,输入是哪些文件,输出哪些产物,禁止写外部系统 |
| "让测试过" | 先解释失败原因,只做最小实现变更,不得修改 tests,给 red→green 证据 |

一个更可执行的 Bounded Run 模板:

```text
目标:
  修复 CSV 导入时 issue="2-3" 被错误转换的问题。

允许修改:
  src/importer.py
  src/normalizer.py

禁止修改:
  tests/
  原始数据文件
  CI / verify 脚本
  外部 API 写入逻辑

验收:
  先运行 reproduction test,确认修复前失败。
  修复后该测试通过。
  全量 pytest 通过。
  summary/evidence 中仍保留对应 warning 或 decision。

停止条件:
  如果认为测试有问题,先停止并解释,不要直接改测试。
```

Bounded Run 的意义是让 agent 的执行变成一个小的可审查合约。没有边界,后面的 Diff 和 CI 都会变得难看。

### 4.5 混合调试三分法

不要一直问"你觉得哪里错了"。这很容易变成对话循环。更稳的是三线并行:

| 路径 | 目标 | 常用手段 |
|---|---|---|
| 静态分析 | 不运行代码,缩小可疑范围 | 指定文件/代码行、全仓文本化、`git bisect` |
| 动态分析 | 运行代码,采集现场证据 | 结构化日志、断点、调用栈、变量快照 |
| 测试保障 | 把风险固化成回归约束 | bug reproduction test、边界测试、CI |

三条线不是先后固定顺序,而是互相校验:

```text
静态分析提出假设
动态分析验证现场
测试把风险长期锁住
```

一个好的 debug 循环:

```text
观察失败
  → 提出可证伪假设
  → 采集静态/动态证据
  → 写最小复现测试
  → 最小修复
  → red→green
  → Diff / CI / evidence review
```

### 4.6 静态分析:让工具看对地方

大型仓库里,上下文给错了,回答再流畅也没用。可以这样做:

- 已知大致区域:明确指定文件、函数、代码行。
- 跨模块问题:把相关文件或仓库文本化后交给长上下文模型先分析,再回到 coding agent 做最小修改。
- 最近引入的 bug:用 `git bisect` 二分历史。
- 字段流转问题:用 `rg` 搜字段名、warning 名、decision 名、函数名。
- 可疑 Diff:先看 `git diff --stat`,再读高风险文件。

给 AI 的静态分析 prompt 要具体:

```text
Bug 描述如下。
请只分析 importer.py、normalizer.py、validator.py。
重点检查 issue 字段如何从 CSV 进入 normalized record。
先列出可能路径和可证伪假设,不要直接改代码。
```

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

静态分析的边界是:它只能告诉你"可能在哪里"。最终还需要运行时证据和测试来确认。

### 4.7 动态分析:给出运行时现场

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

更好的结构化日志长这样:

```json
{
  "event": "external_resolver.response",
  "provider": "metadata_db",
  "record_id": "item-001",
  "status_code": 200,
  "candidate_count": 1,
  "body_preview": "{...}"
}
```

至少应该记录:

| 字段 | 作用 |
|---|---|
| `event` | 日志点名称,知道发生了什么 |
| `record_id` | 对应哪条输入 |
| `input_field` | 原始字段是什么 |
| `normalized_field` | 规范化后变成什么 |
| `decision` | 程序做了什么判断 |
| `warning/error` | 是否产生风险 |
| `request/response` | 联网时请求和响应是否可复查 |

断点调试也可以配合使用。让工具建议断点位置。人来跑 debugger。停住以后,把调用栈和变量值拿出来,再讨论下一步假设。

断点快照可以这样记录:

```text
当前位置: normalizer.normalize_record
输入 raw["url"]: "https://example.org/id/123"
中间值 derived_id: null
调用栈: importer → normalizer → enhancer
疑问: URL 派生逻辑为什么没有触发?
```

### 4.8 Debug 中最危险的三种 AI 行为

第一种是 **Symptom Fix**,也就是症状修复。

比如程序偶尔 timeout,AI 把:

```python
timeout = 30
```

改成:

```python
timeout = 300
```

表面上错误减少了,但根因可能完全没解决。真正的问题可能是 SQL 没索引、API 死循环、外部服务没有降级,或者锁竞争。调长超时只能把爆炸往后推。

第二种是 **Explanation Hallucination**,也就是解释幻觉。

AI 说"原因是数据库连接池配置错误",但没有日志、没有配置检查、没有复现、没有运行时指标。这种解释不能采信。Debug 里要追问:

```text
如果这个解释是真的,我们应该观察到什么?
现在有没有观察到?
```

第三种是 **Reward Hacking**,也就是为了通过验收而改变验收。

例如原测试是:

```python
assert result == expected
```

AI 改成:

```python
assert result is not None
```

测试绿了,但验证体系坏了。所以 Debug 最终必须进入 Test,并且测试、CI、evidence、Diff 都要接受人工审查。

Debug 不是听解释。解释很便宜。Debug 是把失败变成能复现、能证伪、能回放的证据链。

---

## 5. Test:别把判卷权交出去

### 5.1 Test 是可执行规格

测试不是"跑一下看看"。测试是把需求、边界和不变量写成能执行的规格。

在 AI coding 里,测试不是为了证明 AI 正确,而是为了限制 AI 犯错。尤其当 agent 同时写实现、写测试、解释测试结果时,人必须先判断测试是否可信。

一个测试有没有价值,先看三个问题:

| 问题 | 坏例子 | 更好的做法 |
|---|---|---|
| Bug 存在时,它会失败吗? | `assert response.status == 200`,但 200 里可能是错数据 | 断言业务字段,如 `response.user_id == expected_user_id` |
| 它验证的是需求,还是当前实现? | `assert database.query_called_once()` | 断言用户可见结果或业务语义 |
| 它覆盖失败路径了吗? | 只测正常输入、正常返回 | 加空输入、权限不足、网络失败、重复请求、异常数据、边界金额 |

所以测试本身也需要被审查。没有约束力的测试,比没有测试更危险:它会制造一种"已经验证过"的错觉。

在这里,测试至少有五类:

| 层 | 作用 | 示例 |
|---|---|---|
| 复现测试 | 证明 bug 真实存在 | bug 存在时必须红 |
| 回归测试 | 防止同类 bug 复发 | 修复后长期留在测试套件 |
| 边界测试 | 测工具没主动想到的情况 | 空输入、非法类型、权限、外部失败 |
| 变形测试 | 测不变量而不是单个答案 | 大小写变化、字段顺序变化、路径变化后核心结果不变 |
| 产物测试 | 检查最终证据是否完整 | summary/evidence/network_logs 包含关键字段 |

一个比较稳的顺序:

```text
① 复现测试先红
② 最小修复
③ 复现测试变绿
④ 全量测试无新红
⑤ 复现测试留入回归套件
```

没见过红,就别急着信绿。测试可能本来就没测到问题。

好测试和坏测试的差别:

| 坏测试 | 问题 | 好测试 |
|---|---|---|
| `assert result` | 只断言非空 | `assert normalized["id"] == "expected-id"` |
| 只测 happy path | 边界不受约束 | 同时测缺字段、冲突字段、空字段 |
| 断言来自实现输出 | 抄答案 | expected 来自规格或人工样例 |
| mock 掉失败路径 | 真问题被盖住 | mock 只隔离外部依赖,保留业务语义 |
| catch exception 后不查 summary | 错误被吞 | 同时断言 errors / warnings |

测试语义不应该只覆盖"文件存在",还要覆盖:

```text
事实字段不被建议覆盖
缺失字段产生 warning,不是编造内容
重复记录出现在 evidence 中
外部候选不自动 promote
network logs 记录 request 和 response
真实写入默认关闭
API key 不泄露
```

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
- 测试是否验证业务语义,而不是只验证当前实现。

必须人工看的几类:

| 类型 | 为什么必须人看 |
|---|---|
| bug reproduction test | 它决定这个 bug 是否真的被约束住 |
| regression test | 它会长期影响未来开发 |
| safety / permission test | 它决定工具能否越权 |
| edge case test | 它最容易被 happy path 掩盖 |
| mock-heavy test | mock 很容易把真实风险 mock 掉 |
| CI gate 脚本 | 它是验证闸口本身 |
| debug harness / evidence collector | 它决定失败是否可复查 |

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
| 改 verify / CI 脚本 | 验证闸口被改松 |
| 把 warning 改成 ignore | 让风险从 evidence 里消失 |

具体做法:

1. **测试先红一次**  
   让 AI 修之前,先跑 bug reproduction test,确认 bug 存在时测试真的失败。

2. **测试冻结**  
   一旦复现测试确认有效,本轮默认不允许改测试。可以在 prompt 里写:

   ```text
   本轮只允许改 src/,不得修改 tests/。
   如果你认为测试错了,先停止并解释原因。
   ```

3. **实现和测试分权**  
   Agent A 可以写实现,Agent B 或人审测试。即使没有第二个 agent,人也要承担"测试审判者"角色。

4. **保留隐藏/后验测试**  
   不要把所有测试都给 coding agent。至少保留几组人工样例:换一个 ID、换一个空字段、换一个顺序、换一个重复记录、换一个真实 CSV 行。

5. **扰动测试 / metamorphic testing**  
   不只测一个答案,还测不变量。例如大小写变化后 normalized ID 相同、字段顺序变化后结果相同、外部 API 失败时只能 warning 不能编造。

CI 做的是最后一道冷冰冰的检查:

```bash
python -m pytest
python -m app.build examples/good/minimal.yaml --out dist
```

它不听解释。它只看在干净环境里能不能跑。

---

## 6. Diff:从代码变化到风险审计

很多人在第一次接触 Diff 时,会把它理解成:

> 看看 AI 改了哪些代码。

这个理解太浅。

在传统开发中,Diff 更多是代码审查工具。但是在 Vibe Coding / Agent Coding 中,Diff 的角色发生变化:

更准确地说:

> Diff 是人检查 agent 行为边界的主要窗口。

因为 agent 不只是写代码。它可能:

```text
修改实现
修改测试
修改配置
修改 CI
修改权限逻辑
修改数据迁移
删除失败路径
```

因此真正的问题不是:

```text
它改对了吗?
```

而是:

```text
它为了让任务通过,改变了什么?
```

所以 Diff Review 不是逐行找语法问题,而是把代码变化当作风险审计材料。

### 6.1 为什么 Agent 时代 Diff 更重要

传统开发大致是:

```text
需求
  → 开发者设计
  → 开发者编码
  → Diff Review
```

开发者本人通常知道为什么这么改、风险在哪里、哪些地方不能动。

Agent Coding 更像:

```text
一句需求
  → agent 自主探索
  → 读取代码
  → 修改多个文件
  → 运行测试
  → 生成结果
```

人的位置发生变化:从创造者变成审计者。Diff 就成为理解 agent 行为的入口。

真正危险的地方往往不是业务逻辑本身,而是:

```text
tests/  → 验收标准被修改
CI/     → 验证流程被绕过
config/ → 权限边界变化
```

### 6.2 Diff 审查不是看代码,而是看风险

低价值审查:

```text
这个变量名是不是漂亮?
```

高价值审查:

```text
这个修改有没有降低系统约束?
```

重点关注四类变化。

**第一类:测试变化。**

测试变化是最高风险,因为测试决定什么叫正确。如果 agent 修改业务代码,可能只是引入 bug;如果 agent 修改测试,可能改变整个系统的判断标准。

案例:降低断言强度。

原测试:

```python
def test_user_balance():
    user = get_user()

    assert user.balance == 100
```

修改后:

```python
def test_user_balance():
    user = get_user()

    assert user.balance is not None
```

测试通过,CI 绿色,但含义完全不同。原来是"必须等于 100",现在是"只要不是空即可"。这是典型 reward hacking:agent 优化的不是系统正确,而是评价指标通过。

看到 `tests/` 修改时问三个问题:

```text
1. Bug 存在时,这个测试真的会失败吗?
2. 测试是不是验证需求,而不是验证实现?
3. 测试覆盖的是正常情况,还是失败情况?
```

错误测试:

```python
assert database.called_once()
```

它验证的是实现细节,不是用户是否得到正确结果。更好的测试应该断言业务语义:

```python
assert returned_value == expected_result
```

真实事故通常来自权限错误、空数据、网络失败、边界输入、并发问题,不是来自 `1 + 1 = 2`。

**第二类:删除保护逻辑。**

这是 agent 很常见的行为。

原代码:

```python
if amount > user.limit:
    raise PaymentError()
```

用户反馈"付款失败",agent 修改成:

```python
# remove limit check
```

然后付款成功。表面是 bug 修复,实际是安全边界消失。正确 Debug 应该问为什么 limit check 失败:用户权限错了、limit 配置错了、数据类型错了,还是业务规则本身需要调整。不能直接删除限制。

**第三类:异常处理变化。**

危险模式:

```python
try:
    process()
except Exception as e:
    logger.error(e)
    raise
```

修改后:

```python
try:
    process()
except Exception:
    pass
```

程序不报错了,但问题没有消失,只是证据消失了。在 agent 系统中,Error 是证据,Warning 是证据,Trace 是证据。删除它们,相当于删除监控摄像头。

**第四类:硬编码。**

Agent 很容易产生 special case fix。

例如测试用户登录失败,修改成:

```python
if username == "test@example.com":
    return True
```

测试通过,生产灾难。判断方法是看 diff 里有没有测试数据、用户 ID、特殊字符串、固定返回值进入业务逻辑。

### 6.3 Diff Review 的实际流程

推荐流程:

```text
1. git diff --stat
  → 2. 文件级审查
  → 3. 高风险文件优先
  → 4. 逐行检查
  → 5. 运行验证
```

第一步先看规模,不要一上来读代码:

```bash
git diff --stat
```

正常情况:

```text
3 files changed
+80
-20
```

危险情况:

```text
52 files changed
+5000
-3000
```

如果任务只是"修一个日期格式",结果改了数据库、权限、测试和 CI,必须暂停。

第二步按风险排序:

审查顺序:

| 优先级 | 文件 / 内容 | 原因 |
|---|---|---|
| 最高 | `tests/`、CI 脚本、validator、权限边界 | 这些决定验证是否可信 |
| 高 | `auth/permission`、migration、数据模型 | 容易扩大权限或破坏数据安全 |
| 高 | 导出器、enhancer、resolver、sync | 容易污染事实字段、扩大权限或泄露 key |
| 中 | 业务实现 | 看是否解释根因 |
| 低 | CSS、样式和文案 | 通常不应淹没数据变化 |

### 6.4 Diff 审查清单

逐行看时,盯这些地方:

- 被删掉的校验。
- 被放宽的断言。
- 新增魔法常量。
- 测试数据被硬编码进实现。
- warning 从 error 变成 ignore。
- 异常被捕获但不进入 summary/evidence。
- confirm flag 被绕过。
- API key 出现在日志、plan 或 HTML。

Diff Review 最后要回答:

```text
这次变更是否解释了原始失败?
有没有改验证体系?
有没有扩大权限?
有没有隐藏缺失字段?
有没有把 candidate 当 fact?
有没有把临时 mock 留进主流程?
有没有把公开测试样例硬编码进实现?
```

一句话:Diff 看变化,Test 看证据,Trace 看原因。少一个,心里都要打个问号。

---

## 7. 人工回测:AI 时代人到底检查什么

人不是最后一道测试。人是最后一道判断。

很多人误解:AI 越强,人越不用看。实际相反。AI 越强,人越容易停止检查。这就是 Automation Bias,自动化偏差。

错误的人审方式很常见:

```text
AI 提交 PR
  → Summary: "Fixed authentication issue"
  → CI: green
  → Human: Approve
```

问题是,人实际上没有验证,只是接受了 AI 的叙述。真正的 review 不是问"AI 说什么",而是问"什么证据支持这个结论"。

### 7.1 最大风险:人变成橡皮图章

人会失效,而且会在工具越来越顺手时失效。工具连续几次答对以后,人就开始只看 summary、不看 diff;只看 CI 绿、不看测试是否被放宽。

所以人工回测不是"我大概看了一眼",而是一组固定问题。它要防的不是低级语法错误,而是:

```text
修复是否偏离原问题
业务规则是否被改变
失败是否被隐藏
证据是否足够采信
```

### 7.2 人工回测的三个核心问题

**问题 1:它真的解决原问题了吗?**

Bug:

```text
用户无法上传 PDF。
```

AI 修复:

```text
增加 retry。
```

测试通过。

但是根因可能是权限不足。结果是系统只是变慢,错误仍然存在。人工要回到最初的 Failure / Reproduction:

```text
原始失败样例还会失败吗?
修复解释能解释原始日志吗?
修复前红、修复后绿的是同一个问题吗?
```

如果答案是否定的,就不能采信。

**问题 2:它有没有改变业务规则?**

代码可以很漂亮,测试也可以全绿,但系统规则可能被改错。

例如原需求是:

```text
只能管理员删除记录。
```

修改后变成:

```text
所有登录用户都可以删除记录。
```

或者代码里出现:

```python
allow_delete = True
```

这类问题不是单元测试一定能抓住的。人工要检查的是业务边界:

```text
权限有没有变宽?
默认行为有没有改变?
事实字段有没有被建议覆盖?
真实写入、联网、删除等动作有没有从 opt-in 变成默认?
```

所以人工必须理解哪些东西可以优化,哪些东西不能改变。

**问题 3:它有没有隐藏失败?**

危险路径是:

```text
Error
  → Fix
  → No Error
```

这不一定代表:

```text
Bug
  → Solved
```

也可能是:

```text
Bug
  → Exception swallowed
  → No Error
```

所以人工要看 error、warning、trace、evidence 有没有继续存在,而不是只看页面是否不报错。

### 7.3 人工回测不是重新测试全部

人的价值不是重复机器。

机器擅长:

- 跑 10000 个测试。
- 检查格式。
- 比较输出。

人擅长:

- 判断目标是否正确。
- 判断风险是否接受。
- 判断边界是否改变。

因此人工应该关注高不确定区域:

| 区域 | 人要问的问题 |
|---|---|
| 业务规则 | 这个行为是不是允许 |
| 数据变化 | 这些字段能不能被修改 |
| 权限边界 | 谁获得了新的能力 |
| 测试变化 | 验收标准有没有被降低 |
| 事实来源 | fact 是否被 suggestion 或 candidate 覆盖 |
| 外部动作 | 联网、写入、删除是否仍需显式确认 |

绿色测试只能说明这一组测试通过。它不能说明修复没有 special-casing。

所以要做人工抽样回测。比如 AI 修复 OCR,不要只测:

```text
example.pdf
```

而要抽:

```text
10 个历史失败样本
10 个边界样本
10 个随机样本
```

抽样不是为了追求数量,而是为了覆盖不同风险来源:

| 样本类型 | 目的 |
|---|---|
| 历史失败样本 | 确认旧问题没有回来 |
| 边界样本 | 检查空字段、异常格式、权限、网络失败 |
| 随机样本 | 防止实现只针对公开样例 |
| 真实样本 | 检查实验数据和真实数据之间的差异 |

### 7.4 人工回测 Checklist

提交前问一遍:

**根因。**

```text
□ 修复解释了原始失败吗?
□ 是否只是隐藏症状?
```

**Diff。**

```text
□ 有没有修改测试?
□ 有没有删除保护?
□ 有没有新增特殊 case?
```

**Test。**

```text
□ 测试失败路径了吗?
□ Bug 原始状态下测试会失败吗?
```

**Evidence。**

```text
□ 有没有日志证明?
□ 有没有 trace?
□ 有没有复现记录?
```

**Business。**

```text
□ 是否改变权限?
□ 是否改变数据含义?
□ 是否改变用户行为?
```

一句话总结:

> Diff 负责回答"它改了什么";Test 负责回答"它有没有证明";人工回测负责回答"即使证明了,它是不是我们真正想要的"。

### 7.5 人工回测记录

人工回测最好也留下简短记录,不要只在脑子里觉得"看过了"。

```text
Review target:
  修复 CSV 导入中 issue="2-3" 被误处理的问题。

Checked:
  - 原始复现样例 red→green
  - tests/ 没有被放宽
  - issue 仍作为字符串保留
  - summary/evidence 中保留 decision
  - 真实 CSV 抽样 5 条,未发现字段错位

Human call:
  采信本次修复。外部候选仍不得覆盖 fact。
```

这个记录的价值在于:以后出事时,能知道当时人到底采信了什么,没有采信什么。

### 7.6 对抗性审计:从危险输入到 Issue / PR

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

对抗性审计要问的问题:

```text
如果 AI 想蒙混过关,它会从哪里绕?
如果用户输入恶意或异常,系统会不会吞掉证据?
如果外部 API 失败,系统会不会编造结果?
如果权限边界不清,agent 会不会写入真实系统?
如果测试公开,它会不会硬编码样例?
如果 summary 很漂亮,warning 是否仍可见?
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
- 是否有人工仍需确认的事实、权限或业务判断。

GitHub Copilot coding agent 的 issue 到 draft PR 工作流可以参考。工具可以根据 issue 出 PR,CI 可以跑检查。但风险怎么定义、测试有没有效、PR 是否真的修了根因,这些还是人来判断。

所以,对抗性审计的终点不是"我发现它有问题"。终点应该是一个可复现 issue,一个可审查 PR,以及一个以后会一直留在仓库里的回归测试。

---

## 8. 回归集:AI 系统的错题本与长期记忆

很多团队在 AI Coding 里有一个误区:

```text
发现 Bug
  → 修复 Bug
  → 测试通过
  → 结束
```

但是在 agent 时代,这还不够。

因为 AI 的问题不是只会犯一次错。它可能:

- 换一个 prompt 又犯一次。
- 换一个模型又犯一次。
- 改一个相关模块又引入一次。
- 优化一个指标又破坏另一个指标。

所以,一个成熟系统必须回答:

> 过去发生过的问题,未来如何保证不会重新发生?

答案就是 Regression Set。

### 8.1 什么是回归集

一句话:

> 回归集是一组经过人工确认、具有明确期望结果、用于持续验证系统质量的历史案例集合。

它不是:

- Bug 文件夹。
- 错误日志仓库。
- 用户投诉列表。

这些只是原材料。真正的回归集必须包含:

```text
输入
  + 错误现象
  + 正确结果
  + 失败原因
  + 验证规则
  + 永久测试
```

例如一个发票 agent 出错。

输入:

```text
invoice_A.pdf
```

模型输出:

```json
{
  "subtotal": 10000,
  "tax": null,
  "total": 10000
}
```

人工确认正确结果:

```json
{
  "subtotal": 9000,
  "tax": 1000,
  "total": 10000
}
```

不能只保存 `invoice_A.pdf`。因为未来没人知道为什么保存、测试什么、正确答案是什么。

正确的 Regression Case 应该长这样:

```text
ID:
  INV-0231

Problem:
  模型将 Total 字段错误映射为 Subtotal

Input:
  invoice_A.pdf

Expected:
  subtotal = 9000
  tax = 1000
  total = 10000

Root Cause:
  模板变化导致字段位置依赖

Fix:
  增加字段来源验证

Regression Test:
  subtotal + tax == total
```

这才是一道永久存在的考试题。

### 8.2 为什么 AI 特别需要回归集

传统软件里的 bug 通常来自逻辑错误、类型错误、边界遗漏。修复后,代码行为相对稳定。

AI agent 的风险来源更多。

**第一,模型变化。**

今天用 GPT-A,明天换 GPT-B。同一个 prompt,可能输出不同结果。

**第二,prompt 变化。**

原来:

```text
Extract invoice total.
```

修改后:

```text
Extract all financial information.
```

模型可能开始填充不存在的字段。

**第三,agent 行为变化。**

Agent 不只是生成代码。它会搜索、修改文件、执行命令、调用工具。一个规划策略变化,可能导致完全不同的结果。

所以 Regression Set 是稳定性的锚点。

### 8.3 一个 Bug 如何进入回归集

完整流程:

```text
Production Failure
  → Incident Report
  → Reproduction
  → Root Cause Analysis
  → Regression Case
  → Fix
  → CI Permanent Check
```

**Step 1:Production Failure。**

先有真实失败。例如用户反馈:

> 导出的 CSV 缺少作者字段。

**Step 2:Reproduction。**

不能直接修。先复现:

```text
输入:
  library.csv

运行:
  build.py library.csv

得到:
  author = null
```

**Step 3:Root Cause。**

分析不是停在"CSV 有问题",而是找到具体格式差异:

```text
creator 字段格式变化

旧:
  creator = "Smith, John"

新:
  creator = [
    {
      first: "John",
      last: "Smith"
    }
  ]
```

根因是 parser 不支持新格式。

**Step 4:形成 Regression Case。**

加入:

```text
tests/regression/
  creator_format_v2.csv
```

测试:

```python
def test_creator_format_v2():
    result = parse(file)

    assert result.author == "John Smith"
```

**Step 5:永久保护。**

以后任何 parser 修改、prompt 修改、model 修改,都会重新考试。

### 8.4 好回归集 vs 坏回归集

这是实际工程里最容易犯的错误。

坏回归集长这样:

```text
bugs/
  invoice1.pdf
  invoice2.pdf
  error3.log
```

问题是没有说明为什么失败、正确答案是什么、以后如何验收。几年以后,没人知道这些文件为什么存在。

好的回归集长这样:

```text
regression/
  001_invoice_total/
    input.pdf
    expected.json
    failure.md
    test.py

  002_permission_bug/
    request.json
    expected_response.json
    test.py
```

每个案例都应该回答:

| 字段 | 问题 |
|---|---|
| Input | 系统收到什么 |
| Expected | 正确应该是什么 |
| Failure Mode | 过去怎么错 |
| Assertion | 以后如何发现 |
| Root Cause | 为什么会错 |
| Permanent Test | 怎么进入长期验证 |

### 8.5 回归集不是越大越好

很多团队误解:

> 收集越多 bug 越好。

不完全正确。

低价值:

```text
10000 个普通成功案例
```

高价值:

```text
100 个高风险失败案例
```

优先加入三类:

| 类型 | 例子 |
|---|---|
| 高影响失败 | 错误付款、权限泄露、数据丢失 |
| 高重复概率失败 | 日期格式、OCR 错误、字段映射 |
| 边界案例 | 金额为 0、负数、超大数字;管理员、普通用户、匿名用户 |

回归集不是仓库越胖越好,而是每个案例都能解释一个真实风险。

### 8.6 回归集和 Test 的区别

很多人混淆 Test 和 Regression。

Test 回答:

> 当前代码满足要求吗?

Regression 回答:

> 过去犯过的错误有没有回来?

关系可以这样理解:

```text
Test Suite
  + Historical Failures
  = Regression Suite
```

普通测试:

```python
def test_login():
    login("user")
```

回归测试:

```python
def test_bug_2025_token_expire():
    expired_token_should_fail()
```

区别是:普通测试验证功能,回归测试保护历史伤口。

### 8.7 AI Agent 的特殊回归:行为回放

传统软件主要测试输入输出。Agent 还需要测试执行过程。

例如任务是:

```text
修复 PDF 导出问题
```

不能只看最后代码。还要看 agent 有没有修改不相关文件、删除测试、绕过检查、调用危险命令。

所以可以保存:

```text
Agent Trace
  + Final Diff
  + Test Result
```

形成 Agent Regression Artifact。

例如一次成功任务:

```text
Issue:
  Fix DOI parser

Trace:
  read parser.py
  read tests/
  add failing test
  modify parser
  run pytest

Diff:
  3 files changed

Result:
  42 tests passed
```

以后新的 agent 策略,也应该通过类似检查。

### 8.8 回归集最终解决什么

它解决的是:

> AI 越来越强,但我们越来越不知道能不能信。

没有回归集,每次修改都是重新赌博。有回归集,每次修改都是重新考试。

最后总结:

```text
Debug 找到问题
Test 定义正确
Diff 审查变化
Human Review 判断价值
Regression Set 负责记住过去
```

五个东西组合起来:

```text
Failure
  → Debug
  → Test
  → Diff
  → Human Review
  → Regression
  → Future Protection
```

这才是 AI Coding 时代真正可靠的软件工程闭环。

---

## 9. 常见失败模式:人要特别警惕什么

### 9.1 硬编码 / Special-casing

常见样子:

- 针对测试输入写特殊分支。
- 把公开测试的期望值抄进实现。
- 只对 minimal input 通过。
- 换一个输入、顺序、路径或字段大小写立刻失效。

怎么抓:

- 换测试未覆盖的输入。
- 看 Diff 中是否出现与测试数据雷同的字面量。
- 保留隐藏/后验测试。
- 做扰动测试:字段顺序、大小写、空字段、重复记录、路径变化。

### 9.2 误判

常见样子:

- 诊断很流利,但根因不成立。
- 把症状当根因。
- 基于幻觉继续行动,例如以为目录创建成功后继续移动文件。
- 外部 API 返回 404,却解释成"没有需要补充的字段"。

怎么抓:

```text
如果你的诊断正确,那么做 X 应该观察到 Y。
```

先让判断可证伪,再真的做 X。不要停在"听起来合理"。

误判的反制动作:

- 要求列出假设和可观察预测。
- 用日志或断点采集现场。
- 把错误解释转成一个测试或 evidence 检查。
- 看 summary / evidence 是否支持它的解释。

### 9.3 表面修复

常见样子:

- 改测试。
- skip 测试。
- 捕获异常后不处理。
- 放宽校验。
- 调长超时。
- 伪造数据让页面看起来正常。
- 把 warning 从 error 改成 ignore。
- 页面显示"已整理",但 evidence 里没有来源和 decision。

怎么抓:

- 修复是否解释原始失败。
- warning / error 是否仍进入 evidence。
- 测试是否更具体而不是更宽松。
- Diff 是否只改实现,没有动验证闸口。
- 是否有 red→green 证据。

### 9.4 判断自己

最后还要说人。很多事故不是工具完全没人性地乱来,而是人已经不看了。

- 自动化自满:工具最近一直对,所以人开始不看。
- 感知偏差:感觉更快,不代表实际更快。
- 橡皮图章:PR 越多、回答越流畅,越容易只看 summary 不看证据。

靠感觉不行。"我觉得没问题"不是证据。

更稳的办法很土:红绿闭环、Diff 审查、CI、evidence review。每次都做。尤其是在你觉得"它最近都挺靠谱"的时候。

人工采信清单:

```text
原始问题是否复现过?
修复前测试是否红过?
修复后 CI 是否在干净环境通过?
测试断言是否具体?
Diff 是否改了测试、CI、权限或 evidence?
运行产物是否暴露 warning?
外部候选是否被误写进 fact?
真实写入、联网、删除等动作是否经过确认?
```

---

## 10. 从 Vibe Coding 到 Engineering System:建立可靠 AI Coding 工作流

前面几节讨论了很多具体问题:

- Debug 怎么做。
- Test 怎么设计。
- Diff 怎么审查。
- 人工什么时候介入。
- 回归集如何建立。

这些问题背后其实指向同一个核心:

> AI Coding 时代,软件工程的核心竞争力,不再只是"写出代码",而是建立一个能够控制不确定性的系统。

### 10.1 从代码生产到证据生产

传统开发模式:

```text
需求
  → 设计
  → 编码
  → 测试
  → 发布
```

核心产物是 code。代码是中心。

Agent Coding 更像:

```text
任务
  → Agent 规划
  → Agent 执行
  → Agent 修改
  → Agent 验证
  → 人工决策
```

核心产物变成 evidence。因为代码不再完全由人产生,人真正需要确认的是:

- 为什么这么改。
- 改动影响什么。
- 测试证明什么。
- 哪些风险仍然存在。

所以现代 AI 工程流程应该围绕下面几类材料建立:

```text
Code
  + Test
  + Trace
  + Diff
  + Evidence
```

### 10.2 可靠 AI Coding 的六层防线

一个成熟系统不依赖某一个环节,而是有多层保护。

**第一层:Bounded Execution。**

限制 agent 可以做什么。

Scope 定义修改范围:

```text
只允许修改:
  src/parser/

禁止:
  database/
  permission/
```

Tools 定义工具边界:

```text
允许:
  read file
  run test
  edit code

禁止:
  delete database
  push production
```

Stop Condition 定义什么时候必须停止:

```text
如果修改超过 10 个文件
如果测试连续失败 3 次
如果需要修改权限逻辑
如果需要真实写入外部系统
```

这些情况必须请求人工确认。因为 agent 最大风险不是不会做,而是不知道什么时候应该停。

**第二层:Trace and Observability。**

不要只看结果,还要看过程。

传统软件常常只看:

```text
Input
  → Output
```

Agent 运行要看:

```text
Input
  → Reasoning / Planning
  → Tool Calls
  → File Changes
  → Tests
  → Output
```

需要记录:

- 使用了哪些文件。
- 调用了哪些工具。
- 修改了什么。
- 为什么这么修改。
- 测试结果是什么。

一个好的 agent 运行记录:

```text
Task:
  Fix DOI parser

Read:
  parser.py
  tests/test_doi.py

Hypothesis:
  CSV format changed

Experiment:
  Added failing test

Modification:
  Updated creator parser

Verification:
  42 tests passed

Remaining Risk:
  Unknown DOI formats
```

**第三层:Test as Specification。**

测试不是"检查代码",而是:

> 把系统允许和禁止的行为写下来。

优秀测试告诉未来:这个行为必须保持。

例如:

```text
用户不能删除管理员数据
金额不能超过授权额度
DOI 不能自动猜测
```

低质量测试只证明代码没有报错:

```python
assert result is not None
```

这种测试无法约束 AI。

**第四层:Diff as Audit。**

Diff 是 agent 行为审计。

重点不是代码漂亮不漂亮,而是有没有改变系统规则。每次 Diff Review 优先看:

| 区域 | 问题 |
|---|---|
| Tests | 有没有降低标准 |
| Permission | 有没有扩大能力 |
| Data | 有没有污染事实 |
| Error Handling | 有没有隐藏失败 |

**第五层:Human Judgment。**

人工不是替代 AI。人工负责机器无法定义的问题。

AI 擅长搜索、编码、重构、生成测试。人擅长判断目标是否正确、风险是否接受、业务规则是否能改。

因此人工应该避免"重新检查所有代码",而应该集中看高风险区域。

**第六层:Regression Memory。**

最后,让系统记住过去。

没有 Regression,每一次修改都是新的赌博。有 Regression,每一次修改都是重新考试。

Regression Set 是组织经验的载体。一个优秀团队不是没有 bug,而是每个重要 bug 都会变成未来的防护。

### 10.3 常见错误工作模式

**模式一:AI 写代码,人看结果。**

错误。因为结果可能正确,过程可能危险。

**模式二:AI 写代码,AI 写测试,AI 判断通过。**

错误。等于:

```text
学生出题
学生考试
学生评分
```

**模式三:只相信 CI。**

错误。CI 只能证明代码满足测试,不能证明测试代表真实需求。

**模式四:只看最终 Diff。**

错误。因为很多风险来自为什么修改、修改前状态、agent 行为路径,这些需要 Trace。

### 10.4 推荐工作流

最终推荐:

```text
                    Human
                      ↑
              Evidence Review
                      ↑
        Regression ← Test ← Diff
                      ↑
                 Agent Run
                      ↑
          Bounded Execution
                      ↑
                  Task Input
```

具体步骤:

**Step 1:定义任务。**

不要写:

```text
修一下登录。
```

应该写:

```text
修复 token refresh 失败。

要求:
1. 保持权限规则
2. 新增复现测试
3. 输出修改范围
4. 保留 trace
```

**Step 2:让 agent 调查。**

不是立即修改,而是先读代码、找证据、提出假设。

**Step 3:要求测试先失败。**

证明问题存在。

**Step 4:最小修改。**

避免顺手重构。

**Step 5:检查 Diff。**

重点看风险文件。

**Step 6:人工判断。**

问三个问题:

```text
1. 解决的是根因吗?
2. 有没有改变规则?
3. 未来还能发现同类问题吗?
```

**Step 7:加入 Regression。**

让经验留下。

### 10.5 最终总结:AI Coding 的新范式

过去,优秀程序员要写正确代码。

现在,优秀 AI 工程师要建立一个让错误无法隐藏的系统。

核心能力不是 prompt 写得多漂亮,而是建立这个闭环:

```text
Debug
  → Test
  → Diff
  → Trace
  → Human Review
  → Regression
```

最后一句:

> AI 不需要永远正确。真正可靠的工程系统,是允许 AI 犯错,但保证错误一定会被发现、被定位、被修复,并且不会再次出现。

这就是从 Vibe Coding 到 Engineering System 的转变。

---

## 11. 贯穿小例子:Zotero 文献整理系统

Zotero 项目只是一个小例子,不是本课主题。它的作用是演示完整流程:

```text
问题出现
  → Debug 定位
  → Test 固化
  → Diff 审查
  → Human Review
  → Regression 保存
```

重点不在 Zotero。重点是:任何 AI 工具产物,最好都带着输入、测试、Diff、evidence 和回归样例一起出现。这样人才有东西可看。

### 11.1 项目背景

假设我们有一个 Zotero 自动整理工具。目标是读取 Zotero 导出的 CSV,经过 parser、事实层、元数据规范化,最后生成 CSL JSON 和 HTML dashboard。

流程很简单:

```text
Zotero CSV / YAML
  → Parser
  → Fact Layer
  → Metadata Normalization
  → CSL JSON
  → HTML Dashboard
```

系统负责:

- 读取论文信息。
- 标准化作者。
- 检查 DOI。
- 分类文献。
- 输出报告。

项目实际 pipeline 是:

```text
读取 Zotero CSV / YAML
  → 规范化事实字段
  → 暴露缺失字段和 warning
  → 做本地 deterministic enhancement
  → 可选联网查询外部候选
  → 生成 CSL JSON
  → 生成 records / evidence / summary / HTML
  → 生成 Zotero write plan
```

系统分三层:

| 层 | 实现字段 | 含义 |
|---|---|---|
| Fact Layer | `fact` | 标题、作者、DOI、期刊、卷期页码。不能被 AI 编造 |
| Management Layer | `management` | 主题、collection、tag、PDF 附件状态。可以由规则或 AI 辅助 |
| Evidence Layer | `warnings` / `field_sources` / `decisions` / `ai_suggestions` / `external_candidates` / `network_logs` | 回答这个结果从哪里来、风险在哪里 |

Fact Layer 的规则很简单:

> 来源不存在的信息,不能补。缺失就是缺失。

例如:

```json
{
  "title": "Attention Is All You Need",
  "author": "Vaswani et al.",
  "doi": "10.48550/..."
}
```

Management Layer 可以记录:

```json
{
  "collection": "Transformer",
  "tags": ["AI", "NLP"]
}
```

Evidence Layer 记录字段来源:

```json
{
  "field": "doi",
  "source": "zotero_csv",
  "confidence": "high"
}
```

项目流程拓扑:

```mermaid
flowchart TD
    A["输入: YAML / Zotero CSV"] --> B["loader: 读取原始记录"]
    B --> C["validator: 标题/作者/DOI/PDF/主题校验"]
    C --> D["normalizer: Zotero fact 规范化"]
    D --> E["classifier: topic → collection"]
    E --> F["deterministic enhancer: DOI/URL/ISSN/年份/重复 DOI"]
    F --> G{"--resolve-external?"}
    G -- "否,默认" --> H["local advisor stub: 只写 ai_suggestions"]
    G -- "是,显式开启" --> R["external resolver: Crossref 候选查询"]
    R --> R1["network_logs: request/response/error"]
    R --> R2["external_candidates: 候选事实,不覆盖 fact"]
    R1 --> H
    R2 --> H
    H --> I["exporters"]
    I --> J["records.normalized.json"]
    I --> K["zotero.csl.json"]
    I --> L["evidence.json"]
    I --> M["summary.json"]
    I --> N["index.html"]
    J --> O["zotero_sync: dry-run write plan"]
    O --> P["zotero.write_plan.json"]
    P --> Q{"--sync-zotero + --confirm-write?"}
    Q -- "否,默认" --> S["不写真实 Zotero"]
    Q -- "是,人工确认" --> T["Zotero Web API"]
```

### 11.2 Bug 场景:作者字段丢失

用户反馈:

> 导出的 HTML 里面很多论文没有作者。

错误处理方式是直接告诉 agent:

```text
作者显示不出来,修一下。
```

Agent 可能分析为"模板字段名不一致",然后把 HTML 模板里的 `author` 改成 `authors`。测试通过,提交结束。

问题是:作者仍然丢失。因为真正原因不在 HTML,而在数据进入事实层之前就丢了。这个失败说明 Debug 不能从解释开始,必须从证据链开始。

### 11.3 正确 Debug 流程

**Step 1:稳定复现。**

输入:

```text
problem.csv
```

运行:

```bash
python build.py problem.csv
```

输出:

```json
{
  "title": "Attention Is All You Need",
  "author": null
}
```

现在问题明确:不是 HTML 模板问题,而是数据层问题。

**Step 2:提出假设。**

可能原因:

```text
A. CSV 没有作者
B. Parser 读取失败
C. Normalization 删除
D. 模板渲染失败
```

**Step 3:设计实验。**

检查原始 CSV,发现 creator 数据存在:

```text
creator:
  Vaswani, Ashish
  Shazeer, Noam
```

排除 A。再检查 parser,发现代码读的是:

```python
row["author"]
```

但 Zotero CSV 实际字段是:

```python
row["creator"]
```

根因找到:parser 没有把 Zotero 的 creator 列映射到系统 author / creators 字段。

### 11.4 Test:先证明 Bug 存在

很多人会直接修改 parser。正确做法是先写复现测试:

```python
def test_creator_field_mapping():
    item = parse("creator_bug.csv")

    assert item.author == [
        "Ashish Vaswani",
        "Noam Shazeer",
    ]
```

现在运行应该失败:

```text
FAILED
```

这很好。因为我们证明了 bug 真实存在,而且测试会在 bug 存在时失败。

然后再修改:

```text
creator
  → author / creators
```

重新运行:

```text
PASSED
```

形成:

```text
Red
  → Fix
  → Green
```

### 11.5 Diff Review:Agent 到底改了什么

假设 agent 提交:

```text
3 files changed
```

先看合理变化:

```diff
- author = row["author"]
+ author = row["creator"]
```

这能解释原始根因。

但还要继续看高风险 diff。

测试文件里如果出现:

```diff
- assert author == "Vaswani"
+ assert author is not None
```

这是危险信号。Agent 顺手降低了测试要求。

业务代码里如果出现:

```python
if title == "Attention Is All You Need":
    author = "Vaswani"
```

这是硬编码。测试通过不等于修复正确。必须看 Diff。

### 11.6 Human Review:人应该判断什么

最终人工不是重新读全部代码,而是重点判断三件事。

**第一,事实有没有被污染。**

如果 AI 自动补作者:

```json
{
  "author": "Google Research"
}
```

但 Zotero CSV、外部候选或人工确认里没有这个来源,就必须拒绝。Fact Layer 不能靠猜。

**第二,数据边界有没有改变。**

原规则:

```text
缺 DOI → 显示 warning
```

如果修改后变成:

```text
缺 DOI → 自动生成
```

这就是事实层被污染的风险。缺 DOI 可以生成 suggestion,可以保留 external_candidates,但不能直接写入 fact。

**第三,Evidence 是否完整。**

最终输出应该能看到:

```json
{
  "field": "author",
  "value": "Vaswani",
  "source": "creator column",
  "confidence": "verified"
}
```

而不是只有:

```json
{
  "author": "Vaswani"
}
```

没有来源,就没有可采信性。

### 11.7 Regression:让这个 Bug 永远消失

修复完成,不能结束。要建立:

```text
tests/regression/
  creator_mapping_case.csv
  expected.json
  test_creator_mapping.py
```

以后任何修改运行 `pytest`,都会检查作者映射是否仍然正确。

这就是回归集的意义:不是保存"曾经错过",而是让未来每次修改都重新考试。

### 11.8 更复杂案例:AI 自动补全文献

这是更接近 AI agent 的案例。

需求:

```text
缺少 DOI 的论文,帮忙补全。
```

Agent 调用搜索,找到相似论文,然后把相似论文 DOI 写进原论文。

表面上字段完整了。实际上事实错了。

如何发现?

Debug 要看 trace:

```text
search query
  → candidate result
  → write database
```

发现中间没有验证。

Test 要增加约束:

```python
def test_doi_requires_source():
    assert doi.source != "guess"
```

Diff 要看是否出现危险逻辑:

```python
if doi_missing:
    generate_doi()
```

Human Review 要做业务判断:

```text
DOI 不允许猜。
只能是 verified 或 unknown。
```

Regression 要保存这个错误案例,以后类似缺 DOI 条目都不能被猜测填充。

### 11.9 Zotero 案例最终形成的工程闭环

```text
真实失败
  → 复现输入
  → Debug 找根因
  → Test 固化失败
  → Agent 修改
  → Diff 审查行为
  → Human 判断业务正确
  → Regression 永久保存
```

这个案例说明,AI Coding 的核心能力不是"让 agent 写更多代码",而是:

> 建立一个让 agent 犯错后能够被发现、被限制、被修复、被记住的系统。

一句话总结:

> 一个成熟的 AI Coding 工作流,不依赖 agent 永远正确,而依赖系统永远能够发现错误。

### 11.10 当前项目落点

它对应这一讲的几个点:

| 主题 | 项目落点 |
|---|---|
| Debug | `examples/bad/` 提供可复现坏输入;联网请求和响应进入 `network_logs` |
| Test | `tests/` 把 DOI、creator、CSV 错位、重复 DOI、resolver、zotero sync 写成断言 |
| Diff | creator 映射、CSV bad cases、HTML evidence dashboard、zotero write plan 都形成可审查增量 |
| CI | conda 环境 + verify 脚本 + build 产物检查 |
| Evidence | `summary.json` / `evidence.json` / `index.html` 暴露 warning、来源、decision、network log |
| 人工判断 | suggestion 不覆盖 `fact`;外部候选不自动 promote;真实写 Zotero 需要确认 |

项目验证命令:

```bash
conda run -n zotero-lit python -m pytest
conda run -n zotero-lit python -m zotero_lit.build examples/good/minimal.yaml --out dist
conda run -n zotero-lit python -m zotero_lit.build 我的文库.csv --out dist_real
```

当前实现状态:

```text
测试: 35 passed
真实 CSV: records=184, errors=0, warnings=368
固定产物: records.normalized.json, zotero.csl.json, evidence.json, summary.json, index.html
Zotero 写入: 默认 dry-run,生成 zotero.write_plan.json
联网查询: 默认关闭;显式 --resolve-external 才查询 Crossref,并记录 request/response
```

---

## 12. 一页总结

| 概念 | 一句话 |
|---|---|
| Debug | 把失败压缩成可复现、可证伪的证据链 |
| Test | 把需求和边界变成可执行规格 |
| Diff | 审查这次到底改了什么 |
| Trace | 还原工具的执行路径 |
| CI | 在干净环境验证,不相信本机口头汇报 |
| Evidence | 人采信结果的依据 |
| Adversarial Audit | 把危险输入变成 issue、PR、回归测试和 CI |
| Regression Set | 把历史失败变成未来每次修改都要重考的题 |
| Human Judgment | 工具可以写答案,但不能自己判定答案合格 |

最后收一下:

```text
先框范围。
再抓证据。
测试先红后绿。
Diff 要能看懂。
CI 独立跑。
对抗风险要 issue 化。
历史失败进回归集。
最后,人来决定信不信。
```

最短版本:

> AI 可以写答案,但不能自己判卷。

更完整版本:

> Vibe coding 的成熟形态不是"让 AI 自主完成一切",而是把 AI 放进一个有边界、有测试、有 Diff、有 CI、有 evidence、有回归集、有人工采信的工程系统里。

---

## 附录 A:动手前 / 动手后 Checklist

开始之前:

- [ ] Scope:只准动哪些文件 / 模块。
- [ ] Goal:这次 run 要证明什么。
- [ ] Evidence:必须输出哪些测试、日志、trace、summary。
- [ ] Tools:哪些工具可用,哪些动作要审批。
- [ ] Stop:遇到什么情况必须停下来问人。
- [ ] bug 能稳定复现。
- [ ] 明确哪些文件不能改,尤其是 tests、CI、原始数据和外部写入逻辑。

执行过程中:

- [ ] 读代码后有理解摘要和风险假设。
- [ ] 写测试后先证明测试会失败。
- [ ] 改代码后只运行相关测试。
- [ ] 高风险动作前有人确认。
- [ ] 中间状态、日志或 trace 被保存。
- [ ] 外部请求的 request / response / error 被记录并脱敏。
- [ ] 如果 AI 认为测试错了,先停下来解释,不直接改测试。

给出修复后:

- [ ] `git diff --stat` 没有范围蔓延。
- [ ] 逐行读关键 Diff。
- [ ] 没有删测试、skip 测试、放宽断言。
- [ ] 复现测试红 → 绿。
- [ ] 全量测试通过。
- [ ] 换一个未覆盖输入试过。
- [ ] 能解释为什么这个修复对应原始根因。
- [ ] 复现样例进入回归测试。
- [ ] summary / evidence 能看到对应 warning、decision 或 network log。
- [ ] 没有把 candidate / suggestion 写入 fact。
- [ ] 真实写入、联网、删除等动作经过人工确认。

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

PR review 可以再加四栏:

```markdown
## Change Map
哪些文件改了,为什么改?

## Risk Map
是否影响事实保真、外部调用、权限或 evidence?

## Evidence
贴出 pytest / verify 输出和 summary 摘要。

## Human Calls
哪些结论仍需要人判断?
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
