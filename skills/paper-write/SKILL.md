---
name: paper-write
description: 论文写作助手。从vault中的论文和创意素材生成LaTeX论文框架，逐章节撰写学术论文。支持大纲生成、逐节写作、LaTeX编译、迭代修改。当用户说"写论文""生成论文""paper writing""LaTeX""写引言""写摘要""论文大纲"时触发。
allowed-tools: Read, Write, Bash
---

# Paper Write — 论文写作助手

从 vault 中的论文笔记和创意库收集素材，生成符合学术规范的 LaTeX 论文。

## 前置条件

```bash
if [ -z "$OBSIDIAN_VAULT_PATH" ]; then
    echo "错误: OBSIDIAN_VAULT_PATH 未设置"
    exit 1
fi
```

## 工作流程

### Step 1: 收集素材

运行素材收集脚本：

```bash
python3 ~/.claude/skills/paper-write/scripts/gather_sources.py \
    --vault "$OBSIDIAN_VAULT_PATH" \
    [--idea "创意标题"] \
    [--outline-only]
```

返回：
- 已分析论文列表（含摘要）
- 创意列表（含技术路线和引言草稿）
- 可选：自动生成的论文大纲

### Step 2: 确认论文大纲

基于素材，与用户确认以下内容：

1. **论文标题** — 从创意标题演化
2. **目标会议/期刊** — 影响格式和篇幅（默认：arXiv preprint）
3. **核心贡献** — 3-4 条 bullet points
4. **章节结构**：
   - Abstract
   - Introduction
   - Related Work
   - Method
   - Experiments
   - Conclusion

### Step 3: 逐节撰写

按顺序撰写每个章节，每写完一节就写入 `.tex` 文件。

#### 写作规范

- **语言**: 学术英语，避免口语化
- **引用**: 使用 vault 中论文的 arXiv ID 作为 BibTeX key（如 `\cite{2605.xxxxx}`）
- **公式**: 使用 `\begin{equation}...\end{equation}`
- **表格**: 使用 `\begin{table}...\end{table}` + `booktabs`
- **图片**: 占位符 `\includegraphics{figs/...}`（图片后续从 vault 提取）

#### 各章节写作指南

**Abstract (150-250 words)**
- 1-2 句问题背景
- 1-2 句现有方法局限
- 2-3 句本文方法核心思想
- 1-2 句主要实验结果
- 结尾：前景或开源承诺

**Introduction (3-4 段)**
段落 1：领域背景 + 问题重要性
段落 2：现有方法及局限性分析（cite 具体论文）
段落 3：本文提出的方法 + 核心创新
段落 4：贡献总结（3-4 条 bullet points）

**Related Work (3-4 段)**
按主题分组，每组包含：
- 主题概述
- 代表性方法（cite 3-5 篇）
- 与本文的区别

**Method (3-5 小节的详细技术描述)**
- Problem Formulation
- 核心算法/框架
- 实现细节
- 与现有方法的关系

**Experiments**
- 实验设置（数据集、baseline、评估指标）
- 主实验结果（表格 + 分析）
- 消融实验
- 分析与讨论

**Conclusion**
- 总结贡献
- 局限性
- 未来工作

### Step 4: 生成 BibTeX

从 vault 论文中提取引用信息，生成 `refs.bib`：

```bash
python3 ~/.claude/skills/paper-write/scripts/gather_sources.py \
    --vault "$OBSIDIAN_VAULT_PATH" | python3 -c "
import json, sys
data = json.load(sys.stdin)
for p in data['analyzed_papers']:
    pid = p.get('paper_id', '').replace('arXiv:', '')
    authors = p.get('authors', 'Unknown')
    title = p.get('title', '')
    print(f'''@article{{{pid},
  title={{{title}}},
  author={{{authors}}},
  year={{2026}},
  eprint={{{pid}}},
  archivePrefix={{arXiv}},
}}''')
"
```

### Step 5: LaTeX 编译

```bash
# 需要 texlive 或 tectonic 已安装
cd "$OBSIDIAN_VAULT_PATH/papers_writing/{paper_name}/"
pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex
# 或使用 latexmk
latexmk -pdf main.tex
```

可用编译器（按优先级）：
- `latexmk`（推荐，自动处理 bib/biber）
- `tectonic`（Rust 实现，自动下载依赖）
- `pdflatex` + `bibtex`

### Step 6: 迭代修改

- 用户反馈 → 修改特定段落 → 重新编译
- 追踪版本：建议在 git 仓库中管理 `.tex` 源文件

## LaTeX 模板

使用 ACL/arXiv 风格模板。完整的 preamble 参考 `templates/acl_template.tex`。

核心 preamble：
```latex
\documentclass[11pt]{article}
\usepackage[utf8]{inputenc}
\usepackage{microtype}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{amsmath}
\usepackage{amssymb}
\usepackage{hyperref}
\usepackage[capitalize,noabbrev]{cleveref}
\usepackage{natbib}

\title{论文标题}
\author{作者列表}
\date{\today}

\begin{document}
\maketitle
...
\end{document}
```

## 输出结构

```
$OBSIDIAN_VAULT_PATH/papers_writing/
└── {paper_name}/
    ├── main.tex          # 主文件
    ├── sections/         # 各章节 .tex（按需拆分）
    │   ├── abstract.tex
    │   ├── intro.tex
    │   ├── related_work.tex
    │   ├── method.tex
    │   ├── experiments.tex
    │   └── conclusion.tex
    ├── refs.bib          # 引用
    ├── figs/             # 图片
    └── main.pdf          # 编译结果
```

## 与其他 Skill 的关系

```
idea-generate（生成创意）
    ↓
paper-write（撰写论文）  ← 本 Skill
    ↓
code-review（检查实验代码）
```

## 注意事项

- 写论文前确保有 analyzed 论文和 validated 创意
- 首次写作建议用 `tectonic` 编译器，自动下载依赖
- 每写完一个章节就写盘，避免中断丢失
- `\cite{}` key 用 arXiv ID（数字部分），如 `\cite{2605.xxxxx}`
