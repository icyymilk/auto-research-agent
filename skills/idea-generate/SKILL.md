---
name: idea-generate
description: 从已读论文中提炼研究创意和改进思路。分析论文的局限性/研究空白，生成改进idea、引言草稿和技术路线，自动搜索arXiv检查新颖性，写入创意库。当你需要"帮我想几个改进思路""有没有什么新idea""提炼研究灵感""从论文中找研究方向""写Introduction草稿"时触发。
allowed-tools: Read, Write, Bash, WebFetch, WebSearch
---

# Idea Generate — 研究创意生成

从你已入库的论文中提取研究空白，生成改进创意，检查新颖性，写入创意库。

## 前置条件

```bash
if [ -z "$OBSIDIAN_VAULT_PATH" ]; then
    echo "错误: OBSIDIAN_VAULT_PATH 未设置"
    exit 1
fi
```

## 工作流程

### Step 1: 确定分析范围

从用户消息中提取意图：

- **"帮我分析最近入库论文的改进空间"** → 扫描所有 `status: discovered` 或 `status: analyzed` 的论文
- **"分析 XXX 这篇论文"** → 只分析指定论文
- **"分析大模型领域的所有论文"** → 限定某领域
- **"生成 5 个 RLHF 相关的 idea"** → 指定主题 + 数量

先用以下命令扫描 vault 中的可分析论文：

```bash
python3 ~/.claude/skills/idea-generate/scripts/scan_papers.py \
    --vault "$OBSIDIAN_VAULT_PATH" \
    --domain "大模型" \
    --status discovered,analyzed \
    --output /tmp/idea_papers.json
```

参数：
- `--domain`：限定领域（可选，默认所有领域）
- `--status`：限定状态（默认 discovered,analyzed）
- `--limit`：最多分析篇数（默认 10）

### Step 2: 深度分析论文

读取每篇论文的笔记内容，用以下框架进行分析：

对每篇论文，识别：

1. **核心贡献**：这篇文章到底做了什么？
2. **方法局限**：
   - 计算效率瓶颈在哪里？
   - 数据假设是否合理（规模/分布/标注）？
   - 泛化性如何（跨领域/跨任务/跨语言）？
   - 理论分析是否充分？
   - 实验验证是否完整（消融/鲁棒性/对抗）？
3. **未解决的问题**：论文明确提出但未解决的问题有哪些？
4. **可扩展方向**：这个方法可以迁移到哪些相邻问题？

### Step 3: 生成改进 Idea

对每个识别出的研究空白，生成结构化的创意笔记：

每个 idea 必须包含：

#### 一、改进思路（一句话核心想法）
- 一句话说清楚你要做什么，为什么有价值
- 格式：通过 [技术手段] 解决 [现有方法] 的 [核心局限]，预期在 [评估维度] 上提升 [量化目标]

#### 二、引言草稿（3-4 段）
按以下结构撰写：
1. **问题背景**（2-3 句）：领域现状 + 重要性
2. **现有方法局限**（2-3 句）：已有方案及其不足，引用具体论文
3. **本文思路**（3-4 句）：核心创新 + 技术路线 + 预期效果
4. **贡献总结**（bullet points，3 条）

#### 三、技术路线
- 核心公式/算法（如有）
- 实验设计：数据集、baseline、评估指标
- 消融实验设计

#### 四、可行性评估
- 计算资源需求
- 实现难度（简单/中等/困难）
- 预期实验周期

### Step 4: arXiv 查重

对每个生成的 idea，用核心关键词搜索 arXiv 检查是否有高度相似的工作：

```bash
python3 ~/.claude/skills/start-my-day/scripts/search_arxiv.py \
    --config "$OBSIDIAN_VAULT_PATH/99_System/Config/research_interests_llm_post_training.yaml" \
    --output /tmp/novelty_check.json \
    --focus "idea_related_keywords" \
    --max-results 20 \
    --top-n 10 \
    --days 730
```

根据搜索结果评估新颖性：
- **high**（高新颖性）：没有直接竞争的工作，角度独特
- **medium**：有相关方向的工作，但切入点明显不同
- **low**：已有高度相似的工作，建议调整方向

### Step 5: 写入创意库

将每个 idea 写入 `$OBSIDIAN_VAULT_PATH/30_Ideas/` 目录。

创意笔记前置元数据格式：

```yaml
---
date: "YYYY-MM-DD"
title: "idea简短标题"
source_papers:
  - "arXiv:XXXX.XXXXX"
  - "arXiv:YYYY.YYYYY"
problem_type: "效率提升"  # 效率提升/能力扩展/理论分析/新范式/安全对齐
novelty_score: "7.5/10"
arxiv_overlap: "low"      # low/medium/high
related_arxiv_ids: []
status: "draft"           # draft/validated/abandoned/in-experiment
tags:
  - 创意库
  - 大模型后训练
  - RLHF
created: "YYYY-MM-DD"
---
```

完整笔记模板见 `templates/idea_note.md`。

使用脚本写入：

```bash
python3 ~/.claude/skills/idea-generate/scripts/write_idea.py \
    --input /tmp/ideas_output.json \
    --vault "$OBSIDIAN_VAULT_PATH"
```

### Step 6: 更新创意索引

在 `30_Ideas/创意索引.md` 中追加新创意条目，按 problem_type 分组。

## 领域配置

创意生成默认使用 `research_interests_llm_post_training.yaml` 配置，聚焦于：
- 指令微调 / RLHF / DPO
- 参数高效微调 (LoRA/QLoRA)
- 量化与高效推理
- 推理增强 (CoT/self-improvement)
- 安全对齐 / 红队防御
- 知识编辑 / 模型融合

如需用到其他领域，用户可以指定配置文件。

## 输出示例

用户说"帮我分析最近的大模型后训练论文，生成 3 个改进 idea"后，skill 应该：

1. 扫描大模型领域的 discovered/analyzed 论文
2. 读取每篇论文的笔记
3. 分析每篇论文的局限
4. 生成 3 个 idea，每个带引文草稿和技术路线
5. arXiv 查重评估新颖性
6. 写入创意库
7. 向用户汇报：生成了哪 3 个 idea、各自的新颖性评估、创意笔记路径
