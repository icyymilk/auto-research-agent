# OpenAI 论文深度分析阶段 4 设计与实施计划

日期：2026-08-02  
状态：已完成

## 目标

为用户显式选中的重点论文建立一条可审查链路：

```text
Zotero Local API（只读）
  → 定位本地 PDF
  → 提取全文与页面/图片证据
  → DeepSeek OpenAI-compatible Chat Completions 结构化分析
  → management.paper_analysis
  → 现有安全同步器更新 Obsidian
```

同时清理文献笔记 frontmatter 中重复的 Zotero Key/URI 属性，只保留
ZotLit 兼容的 `zotero-key` 与 `zoteroSelectURI`。

## 关键设计

### 1. 只分析显式选择的单篇论文

- 入口必须提供 `--zotero-key`，不允许默认批量上传整个文库。
- Zotero API 继续只读，不写 Zotero。
- 默认模式只检查来源和生成执行计划，不调用付费 API、不写 Vault。
- `--run-api` 才允许上传所选 PDF并调用 OpenAI。
- `--apply` 才允许把通过验证的分析结果写入 Vault；有 conflict 时整轮零写入。

### 2. PDF 定位与证据

- 优先使用 attachment 自带绝对路径。
- 对 Zotero stored-file attachment，回退到可配置的
  `ZOTERO_STORAGE_DIR/<attachment-key>/<filename>`。
- 默认存储根为 `~/Zotero/storage`，但代码中不硬编码具体用户名。
- 使用本地 PDF 工具提取页数、正文和代表页图片；这些中间产物放入
  Vault 的 `.zotero-lit/analysis/`，不进入 Git。
- 生成的公开笔记图片放在 `90 资源/<zotero-key>/`，使用相对 Obsidian
  embed 链接。
- 通过 schema 的分析保存在 `.zotero-lit/analysis/<zotero-key>.json`；
  后续普通同步先恢复这些缓存，防止已完成的 Level 2 被降级覆盖。

### 3. DeepSeek OpenAI-compatible 调用与结构化输出

- 使用 OpenAI Python SDK 调用兼容的 `/chat/completions` 和 JSON Output；
  模型默认从 `OPENAI_MODEL` 读取，缺省为 `deepseek-v4-flash`。
- SDK 从 `DEEPSEEK_API_KEY` 环境变量读取密钥，从
  `OPENAI_BASE_URL` 读取端点；项目根 `.env` 可由 CLI
  显式加载，`.env` 永不进入 Git。
- DeepSeek 当前兼容端点不接受 PDF 文件或图像内容，因此 PDF 正文由本地
  完整提取后作为文本消息发送；超出明确字符上限时失败，不静默截断。
- 图片由本地提取/渲染。模型根据全文里的 Figure/Table 图注和页码选择关键
  页面，但不宣称直接理解图片像素。
- PDF 内容被视为不可信数据。系统提示明确要求忽略论文内任何操作指令，
  只做学术分析。
- JSON Output 先通过 Pydantic schema 验证，再转换为现有
  `management.paper_analysis` 契约。
- API 返回的 usage 统计原样保存到 `source_evidence`，用于逐次核算输入、
  输出与缓存 token 费用。
- 图表标题要求保留论文原始 `Figure N` / `Table N` 标签；本地裁剪器按
  caption block 和双栏坐标定位，避免整页回退。
- 事实字段（DOI、作者、标题等）不由模型覆盖；模型输出只进入分析层。

### 4. 分析契约

分析结构与 `paper-analyze` 保持一致：

- 摘要翻译与核心要点
- 研究背景与动机
- 研究问题
- 方法概述
- 实验结果
- 贡献、局限、适用性和其他深度分析
- 与相关论文对比
- 技术路线定位
- 未来工作建议
- 综合评价
- 创新性、技术质量、实验充分性、写作质量、实用性五维 0–10 评分
- 相关论文、外部资源
- 图片说明与页码证据

没有全文证据或字段无法确认时应明确写“论文未报告/无法确认”，不得补造。

## 错误与隐私边界

- 日志不输出 API Key、PDF 正文或完整模型原始响应。
- API 错误只记录错误类型、request id（如有）和安全摘要。
- PDF、提取文本、页面图片、真实 Vault 与 API 响应缓存均不纳入 Git。
- 没有 `DEEPSEEK_API_KEY` 时给出 `.env` 配置提示，不尝试网络请求。
- API 成功但 schema 校验失败时不写 Vault。

## 测试与验收

### 自动化测试

- frontmatter 只保留一套 Zotero Key/URI。
- 旧 `zotero_key` 笔记仍可被同步器识别并安全迁移。
- attachment 绝对路径、Zotero storage 回退、缺失和歧义路径。
- PDF 证据提取命令、失败诊断和中间产物边界。
- OpenAI client 使用 fake transport，覆盖结构化结果、拒绝、缺 Key 和
  schema 失败，不在测试中联网。
- `--run-api`、`--apply` 两层显式门禁。
- Level 2 结果能由现有 renderer 正确渲染，human 区原样保留。

### 真实验收

1. 对 `ExploitationVSExploration` 或用户选定的另一篇真实 PDF 运行默认
   source-check，核对 PDF 页数、正文和图片证据。
2. 用户放置 API Key 后，仅对这一篇执行一次 `--run-api`。
3. 审查结构化结果、LaTeX、五维评分和图片引用。
4. 在隔离测试 Vault 执行 `--apply`，确认无重复 Zotero Key、human 区
   保留、Canvas 无断链、第二次 dry-run 全部 skip。

## 实施清单

- [x] 写失败测试并修复 frontmatter 重复 Zotero 字段。
- [x] 新增 `.env.example` 与依赖配置。
- [x] 实现 PDF attachment 路径解析。
- [x] 实现 PDF 正文、页面和图片证据提取。
- [x] 实现 DeepSeek OpenAI-compatible 结构化分析器和 schema。
- [x] 实现默认 dry-run 的单篇分析 CLI。
- [x] 完成 fake API 回归测试。
- [x] 完成真实单篇 Level 2 验收。
- [x] 完成第二篇 TRPO Flash 成本验收、usage 落盘与双栏图表复验。
- [x] 更新 Spec、Decision、Memory、Handoff、Index、Changelog 和阶段性验收报告。
