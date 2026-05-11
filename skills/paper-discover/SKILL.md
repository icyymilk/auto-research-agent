---
name: paper-discover
description: 从 arXiv + Semantic Scholar 发现最新论文，去重后写入 Obsidian vault。当你需要搜寻新论文、发现最新研究、批量拉取论文、补充文献库时触发。也适用于"帮我找最新的LLM论文""最近有什么新文章""搜索XX领域的论文"等请求。
allowed-tools: Read, Write, Bash, WebFetch
---

# Paper Discover — 论文发现入库

从 arXiv API 和 Semantic Scholar 爬取最新论文，根据研究兴趣配置过滤，去重后写入 Obsidian vault，生成兼容 paper-analyze 的笔记。

## 工作流程

### Step 1: 解析搜索参数

从用户消息中提取搜索意图：

- **默认模式**：最近 7 天，所有配置的研究领域
- **指定领域**："帮我找多模态的论文" → 只搜索多模态领域
- **指定天数**："找最近 3 天的大模型论文" → 3 天窗口
- **关键词搜索**："搜索 MoE 相关的论文" → 以特定关键词搜索
- **指定数量**："找 20 篇最新的" → 调整 max_results

### Step 2: 确认环境

```bash
# 检查 vault 路径
if [ -z "$OBSIDIAN_VAULT_PATH" ]; then
    echo "错误: OBSIDIAN_VAULT_PATH 未设置"
    exit 1
fi

CONFIG_PATH="$OBSIDIAN_VAULT_PATH/99_System/Config/research_interests.yaml"
if [ ! -f "$CONFIG_PATH" ]; then
    echo "错误: 配置文件不存在: $CONFIG_PATH"
    exit 1
fi
```

### Step 3: 运行搜索

调用 start-my-day 的 `search_arxiv.py` 获取论文：

```bash
python3 ~/.claude/skills/start-my-day/scripts/search_arxiv.py \
    --config "$CONFIG_PATH" \
    --output /tmp/paper_discover_results.json \
    --max-results MAX_RESULTS \
    --top-n TOP_N \
    --days DAYS \
    [--categories "cs.AI,cs.LG,cs.CL" | --focus "keyword1,keyword2"]
```

参数说明：
- `--max-results`：arXiv API 每次请求的最大返回数（默认 200）
- `--top-n`：最终保留的论文数（默认 50）
- `--days`：搜索天数窗口（默认 7）
- `--categories`：限制 arXiv 分类（默认从 config 中读取所有）
- `--focus`：用户指定的关键词，进入 focus 模式

### Step 4: 去重

```bash
python3 ~/.claude/skills/paper-discover/scripts/write_discovered.py \
    --input /tmp/paper_discover_results.json \
    --vault "$OBSIDIAN_VAULT_PATH" \
    --mode dedup \
    --output /tmp/paper_new_only.json
```

去重逻辑：
- 扫描 `20_Research/Papers/` 下所有 `.md` 文件的 frontmatter
- 提取已有论文的 `paper_id`
- 排除已存在的论文
- 输出仅包含新论文的 JSON

### Step 5: 写入新论文

```bash
python3 ~/.claude/skills/paper-discover/scripts/write_discovered.py \
    --input /tmp/paper_new_only.json \
    --vault "$OBSIDIAN_VAULT_PATH" \
    --mode write
```

每篇论文生成一个 Markdown 笔记，写入 `20_Research/Papers/{domain}/{safe_title}.md`。

前置元数据格式：
```yaml
---
date: "2026-05-11"
paper_id: "arXiv:2605.xxxxx"
title: "论文标题"
authors: "Author 1, Author 2"
domain: "大模型"
tags:
  - 论文笔记
  - 大模型
quality_score: "0/10"
related_papers: []
created: "2026-05-11"
updated: "2026-05-11"
status: discovered
---
```

### Step 6: 生成每日发现摘要

在 `10_Daily/` 下创建摘要笔记，记录本次发现了多少篇论文、各领域分布、top 论文列表。

### Step 7: 报告结果

向用户报告：
- 搜索了多少篇论文
- 去重后剩余多少篇新论文
- 各领域分布
- 新论文列表（标题 + arXiv ID + 领域 + 相关性评分）

## 配置来源

配置文件位于 `$OBSIDIAN_VAULT_PATH/99_System/Config/research_interests.yaml`。

搜索使用的字段：
- `research_interests[].categories`：arXiv 分类
- `research_interests[].keywords`：关键词匹配
- `research_interests[].priority`：优先级（当前仅用于排序参考）
- `filter_settings.exclude_patterns`：排除词（survey、review 等）
- `filter_settings.recent_days`：搜索窗口（用户可覆盖）
