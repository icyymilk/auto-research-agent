# 自动科研助手 (Auto Research Agent)

基于 Claude Code Skill 生态的 LLM 科研自动化系统。覆盖论文发现→深度分析→创意生成→实验执行的全研究流程。

## 架构概览

```
┌─────────────────────────────────────────────────────────┐
│              research-orchestrator (主控)                 │
│          "今天有什么新论文？帮我分析？生成idea？"            │
│         协调子技能、追踪研究进度、管理长期记忆               │
└──────────────────────┬──────────────────────────────────┘
                       │
   ┌───────────────────┼───────────────────┐
   ▼                   ▼                   ▼
┌──────────┐    ┌─────────────┐    ┌──────────────┐
│ 发现阶段   │    │  分析阶段     │    │  创意阶段      │
│          │    │             │    │              │
│ paper-   │    │ paper-      │    │ idea-        │
│ discover │    │ analyze     │    │ generate     │
│          │    │             │    │              │
│ arXiv API│    │ 深度阅读     │    │ 局限分析      │
│ Semantic │    │ 图文笔记     │    │ 引言草稿      │
│ Scholar  │    │ 质量评估     │    │ 技术路线      │
│ 去重入库  │    │ 知识图谱     │    │ arXiv查重     │
└────┬─────┘    └──────┬──────┘    └──────┬───────┘
     │                 │                  │
     ▼                 ▼                  ▼
┌──────────────────────────────────────────────────────────┐
│                   Obsidian 知识库                          │
│                                                          │
│  20_Research/Papers/   — 论文笔记 (frontmatter + 全文)     │
│  30_Ideas/             — 创意库 (idea笔记 + 索引)           │
│  10_Daily/             — 每日摘要 (发现/推荐)               │
│  99_System/Config/     — 研究兴趣配置                       │
└──────────────────────────────────────────────────────────┘
```

## 工作流

```
发现 → 分析 → 创意 → 实验
```

| 阶段 | 做什么 | 核心 Skill | 输出 |
|------|--------|-----------|------|
| **发现** | arXiv + Semantic Scholar 搜索新论文 | `paper-discover` | 论文入库 `status: discovered` |
| **分析** | 深度阅读，图文笔记，质量评分 | `paper-analyze` | 论文笔记 `status: analyzed` |
| **创意** | 提取研究空白→生成改进思路→写引言→查重 | `idea-generate` | 创意笔记 `status: draft` |
| **实验** | GPU 检测 → 实验设计 → 代码审阅 → 训练执行 | `experiment-runner` + `code-review` | 实验报告 + 训练日志 |
| **看板** | 可视化研究进度、论文分布、创意管道 | `research-dashboard` | 交互式 HTML 看板 |

## Skill 清单

### 自定义 Skill（本项目创建）

| Skill | 路径 | 功能 |
|-------|------|------|
| `research-orchestrator` | `skills/research-orchestrator/` | 总调度：意图解析、子技能编排、进度追踪、记忆管理 |
| `paper-discover` | `skills/paper-discover/` | 论文发现：arXiv + Semantic Scholar 搜索、去重、入库 |
| `idea-generate` | `skills/idea-generate/` | 创意生成：论文局限分析、改进思路、引言草稿、新奇性查重 |
| `experiment-runner` | `skills/experiment-runner/` | 实验执行：GPU 检测、实验设计、训练脚本生成、结果追踪 |
| `code-review` | `skills/code-review/` | 代码审阅：API 幻觉检测、导入验证、训练循环逻辑检查 |
| `research-dashboard` | `skills/research-dashboard/` | 科研看板：ECharts 可视化论文/创意/实验全貌 |

### 既有 Skill（系统预装或市场安装）

| Skill | 来源 | 功能 |
|-------|------|------|
| `paper-analyze` | 用户安装 | 单篇论文深度分析，图文笔记，知识图谱更新 |
| `paper-search` | 用户安装 | 在已有论文笔记中全文搜索 |
| `extract-paper-images` | 用户安装 | 从 arXiv 源码包提取论文图片 |
| `start-my-day` | 用户安装 | 每日论文推荐 + arXiv 搜索脚本 |
| `claude-api` | 官方市场 | Claude API / Anthropic SDK 开发 |
| `skill-creator` | 官方市场 | Skill 创建和迭代优化 |
| `karpathy-guidelines` | 市场安装 | LLM 编码最佳实践 |

## 快速开始

### 前置条件

```bash
# 1. 设置 Obsidian vault 路径
export OBSIDIAN_VAULT_PATH="/Users/cyx/Documents/论文阅读/论文阅读"

# 2. 安装自定义 skill（如首次使用）
cp -r skills/* ~/.claude/skills/

# 3. 确保 Python 依赖
pip install pyyaml requests
```

### 使用方式

在 Claude Code 中，直接与 `research-orchestrator` 对话：

```
"今天有什么新论文？"
"帮我分析最近的大模型论文"
"从这几篇里生成 3 个改进 idea"
"研究进度如何？"
```

也可以直接调用特定 skill：

```
/paper-discover 搜索大模型后训练论文，最近7天
/idea-generate 分析最近分析过的论文，生成3个改进思路
```

## 项目结构

```
自动论文助手/
├── README.md                         # 本文档
└── skills/                           # 自定义 Skill（版本控制源头）
    ├── research-orchestrator/
    │   └── SKILL.md                  # 主控调度逻辑
    ├── paper-discover/
    │   ├── SKILL.md                  # 发现工作流编排
    │   └── scripts/
    │       └── write_discovered.py   # 去重 + Obsidian 写入引擎
    ├── idea-generate/
    │   ├── SKILL.md                  # 创意生成工作流
    │   └── scripts/
    │       ├── scan_papers.py        # 扫描 vault 中可分析论文
    │       └── write_idea.py         # 创意笔记写入 + 索引更新
    ├── experiment-runner/
    │   ├── SKILL.md                  # 实验执行工作流
    │   └── scripts/
    │       └── gpu_check.py          # GPU 资源检测（NVIDIA/MPS）
    ├── code-review/
    │   ├── SKILL.md                  # 代码审阅工作流
    │   └── scripts/
    │       └── check_imports.py      # API 幻觉 + 导入 + 训练循环检查
    └── research-dashboard/
        ├── SKILL.md                  # 研究看板工作流
        └── scripts/
            └── generate_dashboard.py # 从 vault 生成交互式 HTML 看板
```

### Obsidian Vault 结构（知识库）

```
$OBSIDIAN_VAULT_PATH/
├── 10_Daily/                              # 每日摘要
│   └── YYYY-MM-DD论文发现.md
├── 20_Research/
│   ├── Papers/{domain}/                   # 论文笔记
│   │   ├── {Paper_Title}.md               # status: discovered|analyzed
│   │   └── {Paper_Title}/images/          # 提取的论文图片
│   └── PaperGraph/graph_data.json         # 知识图谱
├── 30_Ideas/                              # 创意库
│   ├── 创意索引.md
│   └── {Idea_Title}.md                    # status: draft|validated|in-experiment
├── experiments/                           # 实验目录
│   └── {experiment_name}/
│       ├── config.yaml                    # 超参数
│       ├── train.py                       # 训练脚本
│       ├── eval.py                        # 评估脚本
│       ├── results.json                   # 实验结果
│       └── experiment_note.md             # 实验报告
└── 99_System/Config/
    ├── research_interests.yaml            # 全领域研究兴趣配置
    └── research_interests_llm_post_training.yaml  # LLM后训练专属配置
```

## 配置

### 研究兴趣配置 (`research_interests.yaml`)

```yaml
language: "zh"
research_interests:
  - name: "大模型"
    keywords: ["large language model", "LLM", "transformer", ...]
    categories: ["cs.AI", "cs.LG"]
    priority: 1
  - name: "多模态"
    keywords: ["multimodal", "vision-language", ...]
    categories: ["cs.CV", "cs.MM"]
    priority: 1
  # ... 更多领域
filter_settings:
  exclude_patterns: ["survey", "review", "tutorial", "position paper"]
  recent_days: 30
```

### 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `OBSIDIAN_VAULT_PATH` | Obsidian 知识库路径 | 必须设置 |
| `DEEPSEEK_API_KEY` | DeepSeek API 密钥（部分 skill 使用） | 可选 |

## 论文笔记格式

每篇论文入库时生成符合 Obsidian 规范的 Markdown 笔记：

```yaml
---
date: "2026-05-12"
paper_id: "arXiv:2605.xxxxx"
title: "论文标题"
authors: "作者列表"
domain: "大模型"
tags:
  - 论文笔记
  - 大模型
quality_score: "0/10"
status: discovered  # discovered → analyzed
---
```

## 创意笔记格式

```yaml
---
date: "2026-05-12"
title: "创意标题"
source_papers: ["arXiv:2605.xxxxx"]
problem_type: "效率提升"  # 效率提升|能力扩展|理论分析|新范式|安全对齐
novelty_score: "7.5/10"
arxiv_overlap: "low"      # low|medium|high
status: "draft"           # draft|validated|abandoned|in-experiment
tags: [创意库, 大模型后训练]
---
```

## AutoDL 云 GPU 部署

### 服务器初始化

```bash
# 1. SSH 登录 AutoDL 实例后，克隆仓库
git clone <repo-url> ~/自动论文助手
cd ~/自动论文助手

# 2. 安装 Skill
cp -r skills/* ~/.claude/skills/

# 3. 配置环境变量
echo 'export OBSIDIAN_VAULT_PATH="$HOME/论文阅读"' >> ~/.zshrc
source ~/.zshrc

# 4. 初始化 vault（或从本地 rsync）
mkdir -p "$OBSIDIAN_VAULT_PATH"/{10_Daily,20_Research/Papers,30_Ideas,99_System/Config}

# 5. 安装 Python 依赖
pip install pyyaml requests torch transformers peft wandb
```

### 实验执行流程

```
本地 macOS (M4)                    AutoDL 云服务器 (A100/H800)
─────────────────                  ──────────────────────────
1. 发现论文 + 生成创意               
2. 实验设计 + 生成脚本              
3. 代码审阅（check_imports.py）     
   ╲
    └─ git push → 4. git pull 拉取实验脚本
                    5. 云端运行训练
                    6. 结果写回 vault
                    7. git push 结果回传
8. git pull 同步结果 ←───────────────┘
9. 看板更新 + 进度追踪
```

### GPU 选择参考

| 实验规模 | 推荐 GPU | 参考价格 | 适用场景 |
|---------|---------|---------|---------|
| 小规模验证 | 本地 M4 MPS | 免费 | LoRA 微调 1B 以下模型 |
| 中等实验 | RTX 4090 / A4000 | ¥3-8/时 | LoRA 微调 7B，全量微调 1B |
| 大规模实验 | A100 / H800 | ¥5-15/时 | 全量微调 7B+，预训练 |

## 设计原则

1. **Skill 优先**：所有功能以 Skill 形式实现，Claude Code 原生调用，无需独立服务
2. **知识库为中心**：Obsidian vault 是唯一的真实数据源，所有 skill 共享同一套数据
3. **幂等安全**：重复运行不产生重复数据，去重基于 arXiv ID
4. **渐进式自动化**：日常任务（论文爬取）可定时自动，深度推理（分析、创意）保持人机协作
5. **复用优先**：搜索脚本复用 start-my-day 的成熟实现，避免重复开发
6. **长记忆分离**：Claude Code memory 系统负责短期上下文和进度追踪，Obsidian 负责知识沉淀

## 路线图

- [x] `paper-discover` — arXiv + Semantic Scholar 论文发现
- [x] `idea-generate` — 研究创意生成 + arXiv 查重
- [x] `research-orchestrator` — 统一调度 + 进度追踪
- [x] `experiment-runner` — GPU 检测 + 实验设计 + 训练执行
- [x] `code-review` — 实验代码审阅（API 幻觉检测 + 逻辑检查）
- [x] `research-dashboard` — 交互式研究看板（ECharts 可视化）
- [ ] `paper-write` — 论文协作写作 + LaTeX 管理
- [ ] AutoDL 一键部署 — 云 GPU 环境自动配置脚本
- [ ] 定时自动化（CronCreate 每日发现 + 分析 + 创意全流程）

## 许可证

个人研究用途。
