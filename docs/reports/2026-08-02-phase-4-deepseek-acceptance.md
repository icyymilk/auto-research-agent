# 阶段 4 PDF 与 DeepSeek Flash 分析验收报告

日期：2026-08-02，2026-08-03 补充成本复验
状态：两篇真实 DeepSeek Flash Level 2 验收通过

## 范围

- 修复测试 Vault 中重复的 Zotero Key/URI frontmatter。
- 对用户指出的 `EXPLORATION VS EXPLOITATION` 论文定位真实 Zotero PDF。
- 验证本地全文与图片证据提取。
- 验证 DeepSeek OpenAI-compatible JSON 分析代码的 fake API 回归。
- 不在本报告中记录 Zotero item key、PDF 正文或模型密钥。

## frontmatter 迁移

对忽略的 `dist_e2e_zotero/vault` 读取 47 篇真实文献：

```text
dry-run: 47 update / 2 skip / 0 conflict
apply:   47 update / 2 skip / 0 conflict
second:  49 skip / 0 conflict
```

迁移后结构检查：

```text
zotero-key:       47
zotero_key:        0
zoteroSelectURI:  47
zotero_uri:        0
human markers:    47
```

这证明重复展示已移除，同步幂等且 human 区仍存在。

## 真实 PDF source-check

使用 Zotero Local API 只读选择目标论文，不调用模型：

```text
匹配论文:          1
本地 PDF:          存在
页数:              35
提取文本字符:      111762
嵌入式栅格图片:    0
API 调用:          否
```

嵌入式图片为 0 不表示论文没有图表；该 PDF 的图表可能使用矢量绘制。
阶段 4 已支持根据分析结果中的页码将整页渲染为 PNG，因此不依赖 PDF
必须包含独立栅格图片对象。

## 自动化验证

当前新增覆盖：

- Zotero storage 路径回退、缺失和多 PDF 拒绝。
- PDF 全文提取、页数、文本哈希和指定页渲染。
- DeepSeek-compatible `/chat/completions` JSON Output 参数。
- Pydantic 完整 schema、五维评分 0–10 范围和超长输入拒绝。
- 默认 source-check 不调用 API、不创建 Vault。
- `--apply` 必须同时显式提供 `--run-api`。
- 关键图表页可渲染为 Obsidian embed。
- 已验证分析可从 Vault 私有缓存恢复，后续普通同步不会降级 Level 2。

## 真实 DeepSeek 验收

用户在知悉论文全文会发送到第三方端点后明确授权。最初两次请求沿用了
`.env` 当时配置的 `deepseek-v4-pro`；用户随后明确要求只用 Flash，项目
默认值和本地 `.env` 均已改为 `deepseek-v4-flash`，并重新执行分析。最终
Vault 私有缓存中唯一生效的结果来自 Flash，Pro 结果已被覆盖，不再参与同步。

最终结果：

```text
model:             deepseek-v4-flash
quality_score:     8.4/10
key_equations:     6
figure insights:   6
cropped PNG:       6
broken embeds:     0
duplicate keys:    0
human marker:      1
```

6 个公式均渲染为独立 `$$...$$`，没有公式代码围栏。6 个图表按 Figure
编号和 caption 从矢量 PDF 裁剪，不再使用整页截图；其中同一页的 Figure
2/3 能分别定位。3 张旧整页截图已移动到
`.zotero-lit/obsolete-assets/phase4-full-pages/`，可恢复但不再污染公开资源目录。

## 范围缺陷与修复

首轮单篇分析入口读取完整本地文库并把测试 Vault 从 47 篇扩展到 184 篇，
产生 `137 add / 2 move / 2 update / 45 skip / 0 conflict`。写入仅发生在
Git 忽略的隔离测试 Vault，Zotero 写入为 0。扩容后的测试 Vault 被保留，
作为更大规模验收数据。

代码随后修复为：单篇分析从 manifest 读取当前受管理文献身份，只同步现有
Vault 范围并加入所选论文；manifest/frontmatter 无法安全解析时停止。回归
测试证明 3 条源记录、1 条已存在记录和 1 条所选记录时，只保留这 2 条，
不会加入第三条。

最终完整 Zotero 同步复验：

```text
source items:      184
managed notes:     184
canvas nodes:      185
canvas broken:     0
second dry-run:    186 skip
conflict/stale:    0 / 0
human test text:   preserved
```

自动化测试为 `74 passed`。PyMuPDF 仍产生 5 条上游 SWIG
`DeprecationWarning`，不影响测试结果。

## 第二篇 Flash 用量与成本复验

用户再次明确授权发送《Trust region policy optimization》全文。发送前
source-check 与最终结果：

```text
页数:                 9
提取文本字符:         41910
嵌入图片对象:         4
model:                deepseek-v4-flash
quality_score:        8.6/10
key_equations:        6
figure/table assets:  4
```

API usage 已直接从响应写入 `source_evidence.usage`：

```text
prompt tokens:             13072
prompt cache hit tokens:       0
prompt cache miss tokens:  13072
completion tokens:          9525
reasoning tokens:           6319
total tokens:              22597
```

按 2026-08-03 DeepSeek V4 Flash 人民币单价计算：缓存未命中输入
`1 元/百万 token`，缓存命中输入 `0.02 元/百万 token`，输出
`2 元/百万 token`。本次费用为：

```text
input:   13072 / 1,000,000 × 1 元 = 0.013072 元
output:   9525 / 1,000,000 × 2 元 = 0.019050 元
total:                              0.032122 元
```

即约 `0.0321 元`，约 `3.21 分`。这是依据 API usage 与官方单价计算的
单请求成本；账单最终扣费以 DeepSeek 控制台为准。

视觉复验发现模型返回的中文图表标题未携带原始 Figure/Table 编号，旧定位器
因此对双栏 PDF 回退为整页截图。修复后：

- API prompt 要求标题保留原始 `Figure N` / `Table N`；
- caption 候选只接受以 Figure/Table 开头的真实图注 block，不再误把正文
  中的引用当图注；
- 裁剪按图注所在栏位限制 drawing/image 范围；
- 当前缓存依据 PDF 原始图注核对为 Figure 1、Figure 2、Figure 4、Table 1；
- 4 张资源已重新生成并人工目检，不再包含整页正文。

最终普通同步为 `1 update / 185 skip / 0 conflict`，第二次 dry-run 为
`186 skip / 0 conflict / 0 stale`。自动化测试更新为 `75 passed`。
