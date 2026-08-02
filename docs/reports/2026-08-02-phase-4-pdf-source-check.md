# 阶段 4 PDF 与 DeepSeek 分析验收报告

日期：2026-08-02  
状态：本地 source-check 通过；真实 API 验收等待用户明确外传授权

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

## 尚未完成

真实 API 调用会把该论文约 11 万字符的全文发送到用户配置的 DeepSeek
端点，并在成功后更新隔离测试 Vault。执行环境的安全门禁要求用户在知悉
这一外传事实后再次明确授权，因此本轮没有绕过门禁，也没有产生付费请求。

获得明确授权后只执行这一篇，并继续验收：

- JSON/schema 是否一次通过；
- Level 2 章节、LaTeX 和五维评分；
- 关键图表页与图片 embed；
- human 区保留；
- 第二次同步全部 skip。
