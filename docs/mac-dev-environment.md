# Mac 本地开发环境说明

日期: 2026-07-23

## 1. 目标

本项目第一阶段采用本地 CLI pipeline:

```text
YAML/CSV/PDF/DOI 输入
  → 校验
  → 规范化
  → 分类
  → 生成 Zotero-ready export
  → 生成 HTML evidence dashboard
  → 本地测试 / CI 验证
```

开发环境的目标不是追求复杂,而是保证三件事:

1. 本地可重复运行。
2. 测试环境和课堂演示环境一致。
3. 后续接入 LLM、Zotero API、PDF 解析时有清晰的依赖边界。

## 2. 当前机器基础环境

当前 Mac 已确认:

```bash
conda --version
# conda 25.11.0

python3 --version
# Python 3.12.12
```

因此可以基于 Conda 创建独立虚拟环境。推荐环境名:

```text
zotero-lit
```

## 3. 推荐 Conda 环境

创建环境:

```bash
conda create -n zotero-lit python=3.12
```

激活环境:

```bash
conda activate zotero-lit
```

确认 Python 来自该环境:

```bash
which python
python --version
```

退出环境:

```bash
conda deactivate
```

## 4. MVP 必需依赖

第一版 CLI pipeline 建议尽量少依赖。必需依赖如下:

| 依赖 | 用途 | 阶段 |
|---|---|---|
| `pyyaml` | 读取 YAML 输入和 topic map | MVP 必需 |
| `pytest` | 本地测试和 CI 验证 | MVP 必需 |
| `jinja2` | 渲染 HTML review page | MVP 建议 |
| `pyzotero>=1.13,<2` | Zotero 7 Local API 只读 adapter | 阶段 3 必需 |
| `openai>=2,<3` | 调用 DeepSeek OpenAI-compatible 端点 | 阶段 4 必需 |
| `pydantic>=2,<3` | 严格验证 `paper_analysis` JSON | 阶段 4 必需 |
| `python-dotenv>=1,<2` | 从本地 `.env` 加载 API 配置 | 阶段 4 必需 |
| `pypdf>=5,<7` | 提取 PDF 全文与页码证据 | 阶段 4 必需 |
| `pymupdf>=1.25,<2` | 提取图片并渲染关键图表页 | 阶段 4 必需 |

安装:

```bash
conda activate zotero-lit
python -m pip install pyyaml pytest jinja2 "pyzotero>=1.13,<2"
```

如果后续添加 `pyproject.toml`, 可以改成:

```bash
python -m pip install -e ".[dev]"
```

当前项目已经添加 `pyproject.toml`, 因此创建环境后需要安装当前项目包:

```bash
conda activate zotero-lit
python -m pip install -e .
```

这样 `src/` 布局下的 CLI 才能用下面的形式运行。

阶段 4 使用 DeepSeek 的 OpenAI-compatible API。复制模板：

```bash
cp .env.example .env
```

然后只在本机编辑项目根目录 `.env`：

```dotenv
DEEPSEEK_API_KEY=你的真实密钥
OPENAI_BASE_URL=https://api.deepseek.com
OPENAI_MODEL=deepseek-v4-flash
```

`.env` 已被 Git 忽略；不要把真实密钥提交、粘贴到聊天或写进命令历史。

YAML smoke test:

```bash
python -m zotero_lit.build examples/good/minimal.yaml --out dist
```

当前主验收（Zotero key 读入）与归档 CSV 回归:

```bash
python -m pytest
python -m zotero_lit.build --local --out dist_real  # key 读入（需 Zotero 运行）
python -m zotero_lit.build archives/我的文库.csv --out dist_archived_regression  # 归档回归
```

## 5. 可选增强依赖

这些不建议第一版就强依赖,应该等对应功能进入实现阶段再引入。

| 依赖 | 用途 | 何时引入 |
|---|---|---|
| `pydantic` | 更严格的数据模型和错误消息 | 输入模型复杂后 |
| `requests` 或 `httpx` | DOI / Crossref / Zotero Web API | 接外部 API 时 |
| `pypdf` 或 `pdfplumber` | PDF 文本抽取 | 需要读取 PDF 正文时 |
| `ruff` | lint / format check | 准备加入 CI 质量闸口时 |
| `mypy` | 类型检查 | 模块边界稳定后 |

推荐后续安装命令:

```bash
python -m pip install pydantic httpx pypdf ruff mypy
```

## 6. 环境文件建议

建议添加 `environment.yml`, 用于课堂和协作复现:

```yaml
name: zotero-lit
channels:
  - conda-forge
dependencies:
  - python=3.12
  - pip
  - pip:
      - pyyaml
      - pytest
      - jinja2
      - pyzotero>=1.13,<2
```

创建环境:

```bash
conda env create -f environment.yml
```

更新环境:

```bash
conda env update -f environment.yml --prune
```

## 7. 本地项目结构约定

推荐结构:

```text
.
├── config/
│   └── topic_map.yaml
├── docs/
│   └── mac-dev-environment.md
├── examples/
│   ├── good/
│   └── bad/
├── src/
│   └── zotero_lit/
├── tests/
├── scripts/
│   └── verify.sh
├── dist/
└── environment.yml
```

其中:

- `src/zotero_lit/`: CLI pipeline 源码。
- `examples/good/`: 可成功构建的样例输入。
- `examples/bad/`: 课堂演示用失败输入。
- `tests/`: 单元测试、集成测试、回归测试。
- `dist/`: 本地生成产物,不应手写维护。
- `scripts/verify.sh`: 本地一键验证脚本。

## 8. 本地运行命令

目标 CLI 命令包括 YAML smoke test 和 Zotero key 主验收。

```bash
python -m zotero_lit.build examples/good/minimal.yaml --out dist
python -m zotero_lit.build --local --out dist_real  # key 读入（需 Zotero 运行）
python -m zotero_lit.build archives/我的文库.csv --out dist_archived_regression  # 归档回归
```

Zotero 7 Local API → Obsidian dry-run：

```bash
python -m zotero_lit.zotero_obsidian_sync \
  --vault "/path/to/Research Vault" \
  --limit 10
```

需要保持 Zotero 7 正在运行，并在“设置 → 高级”中允许本机其他应用通信。首次审查输出计划，不加 `--apply`。

单篇重点论文 PDF source-check（不调用 API、不写 Vault）：

```bash
python -m zotero_lit.paper_analyze \
  --vault "/path/to/Research Vault" \
  --zotero-key "ZOTERO_ITEM_KEY"
```

确认来源无误后，显式调用兼容 API 并写入隔离 Vault：

```bash
python -m zotero_lit.paper_analyze \
  --vault "/path/to/Research Vault" \
  --zotero-key "ZOTERO_ITEM_KEY" \
  --run-api \
  --apply
```

预期输出:

```text
dist/ 或 dist_real/
  records.normalized.json
  zotero.csl.json
  evidence.json
  index.html
  summary.json
```

生成 Zotero Web API 写入计划,默认不写真实文库:

```bash
python -m zotero_lit.zotero_sync dist_real/records.normalized.json \
  --library-id "$ZOTERO_LIBRARY_ID" \
  --out dist_real/zotero.write_plan.json
```

真实写入 Zotero 必须显式确认:

```bash
python -m zotero_lit.zotero_sync dist_real/records.normalized.json \
  --library-id "$ZOTERO_LIBRARY_ID" \
  --api-key "$ZOTERO_API_KEY" \
  --out dist_real/zotero.write_plan.json \
  --sync-zotero \
  --confirm-write
```

注意:

- 不要把 `ZOTERO_API_KEY` 写进仓库文件。
- dry-run plan 可审查 item payload、warnings 和目标 library。
- 当前只创建 Zotero item, 不上传 PDF attachment, 不自动创建 collection。

本地验证命令:

```bash
python -m pytest
python -m zotero_lit.build --local --out dist_real  # key 读入（需 Zotero 运行）
python -m zotero_lit.build archives/我的文库.csv --out dist_archived_regression  # 归档回归
```

如果课堂环境暂时没有 pytest, 可以临时用标准库测试兜底:

```bash
python -m unittest discover
```

但项目正式路线建议使用 pytest, 因为它更适合写红绿测试和参数化负例。

## 9. LLM 接入所需配置

第一版不直接依赖 LLM。LLM 节点只预留 adapter:

```text
LlmAdvisor
  → suggest_topics
  → suggest_tags
  → explain_missing_fields
  → review_diff_or_evidence
```

后续接入真实模型时, 推荐使用环境变量配置:

```bash
export LLM_PROVIDER="openai"
export OPENAI_API_KEY="..."
export LLM_MODEL="..."
```

注意:

- `.env` 不应提交到仓库。
- API key 不应写入 YAML 输入、HTML 输出或 evidence。
- LLM 输出只能进入 `ai_suggestions`, 不得直接覆盖事实字段。

## 10. Zotero 接入所需配置

当前已实现 Zotero Web API dry-run/write CLI。推荐使用环境变量:

```bash
export ZOTERO_API_KEY="..."
export ZOTERO_LIBRARY_ID="..."
export ZOTERO_LIBRARY_TYPE="users"
```

默认只生成写入计划:

```bash
python -m zotero_lit.zotero_sync dist_real/records.normalized.json \
  --out dist_real/zotero.write_plan.json
```

真实写入必须带显式确认参数:

```bash
python -m zotero_lit.zotero_sync dist_real/records.normalized.json \
  --out dist_real/zotero.write_plan.json \
  --sync-zotero \
  --confirm-write
```

禁止默认执行以下动作:

- 覆盖已有 Zotero 条目。
- 删除 collection、tag 或 attachment。
- 自动合并疑似重复论文。
- 自动接受 LLM 分类建议。

## 11. CI / 自动验证建议

本地 CLI pipeline 的 CI 闸口建议包括:

```text
install
  → lint
  → unit tests
  → integration tests
  → build example
  → check generated summary
```

第一版可先用本地脚本:

```bash
scripts/verify.sh
```

后续再迁移到 GitHub Actions:

```yaml
name: verify
on: [pull_request]
jobs:
  test:
    runs-on: macos-latest
    steps:
      - uses: actions/checkout@v4
      - uses: conda-incubator/setup-miniconda@v3
        with:
          environment-file: environment.yml
          activate-environment: zotero-lit
      - run: python -m pytest
      - run: python -m zotero_lit.build examples/good/zotero-export-sample.csv --out dist_csv
      - run: python -m zotero_lit.build archives/我的文库.csv --out dist_archived_regression
```

## 12. 推荐开发顺序

以下是 MVP 阶段的历史开发顺序, 其中 1-8 已完成。当前后续方向以 [HANDOFF.md](../HANDOFF.md) 和 [docs/decisions.jsonl](decisions.jsonl) 为准。

1. 建立 Conda 环境和 `environment.yml`。
2. 实现输入 loader 和 validator。
3. 写第一组红绿测试:无效 DOI、缺 PDF、缺摘要。
4. 实现 normalizer 和 rule classifier。
5. 生成 `records.normalized.json`、`evidence.json`。
6. 生成 `zotero.csl.json`。
7. 生成 `index.html`。
8. 加入 `scripts/verify.sh`。
9. 已实现本地 LLM advisor stub;真实 LLM 和 Zotero API 仍然后置。

## 13. 课堂演示价值

这套环境设计可以直接服务第三周讲义:

- Conda 环境证明“干净环境能跑”。
- pytest / CI 证明“不是 AI 说能跑,而是测试能跑”。
- examples/bad 负责稳定复现错误。
- dist/evidence.json 负责展示字段来源和 warning。
- HTML 页面负责人工审查,不是替代证据。
- LLM adapter 负责展示“AI 只提建议,不直接改事实”。
