#!/usr/bin/env python3
"""
论文发现入库脚本 - 去重 + 写入 Obsidian vault
支持两种模式:
  dedup: 读取搜索结果 + 扫描已有笔记 → 输出仅含新论文的 JSON
  write: 读取新论文 JSON → 写入 Obsidian markdown 笔记
"""

import json
import os
import re
import sys
import argparse
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Set, Optional
import yaml

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 领域判定规则（与 paper-analyze/generate_note.py 保持一致）
# ---------------------------------------------------------------------------
DOMAIN_RULES = [
    (["agent", "swarm", "multi-agent", "orchestration", "tool use", "tool-use",
      "function calling", "function-calling"], "智能体"),
    (["vision", "visual", "image", "video", "object detection", "segmentation",
      "multimodal", "vision-language", "image-text", "audio-visual"], "多模态技术"),
    (["reinforcement learning", "RL", "policy gradient", "Q-learning",
      "reward model", "RLHF", "PPO", "DPO"], "强化学习_LLM_Agent"),
    (["language model", "LLM", "MoE", "transformer", "pre-training",
      "foundation model", "fine-tuning", "instruction tuning", " alignment",
      "prompt", "in-context", "chain-of-thought", "reasoning",
      "knowledge distillation", "quantization", "efficient inference",
      "KV cache"], "大模型"),
    (["NLP", "natural language", "text generation", "machine translation",
      "sentiment analysis", "named entity", "text classification",
      "language understanding"], "自然语言处理"),
    (["world model", "world modeling", "predictive world",
      "environment modeling", "video prediction", "physical simulation"], "世界模型"),
    (["AI safety", "alignment", "robustness", "adversarial",
      "jailbreak", "red team", "harmfulness"], "AI安全与对齐"),
    (["reasoning", "planning", "decision making", "search",
      "mathematical", "theorem proving"], "推理与规划"),
    (["scientific", "molecular", "drug discovery", "protein",
      "biology", "chemistry", "physics simulation"], "AI_for_Science"),
]


def title_to_filename(title: str) -> str:
    """将论文标题转换为安全的文件名"""
    return re.sub(r'[ /\\:*?"<>|]+', '_', title).strip('_')


def detect_domain(title: str, abstract: str, categories: List[str]) -> str:
    """根据标题、摘要和分类判定论文所属领域"""
    text = f"{title} {abstract} {' '.join(categories)}".lower()

    for keywords, domain in DOMAIN_RULES:
        for kw in keywords:
            if kw.lower() in text:
                return domain
    return "其他"


def generate_tags(domain: str, title: str, abstract: str) -> List[str]:
    """生成标签列表"""
    tags = ["论文笔记"]

    domain_tags = {
        "大模型": ["大模型", "LLM"],
        "多模态技术": ["多模态", "Vision-Language"],
        "智能体": ["智能体", "Agent"],
        "强化学习_LLM_Agent": ["强化学习", "RL"],
        "自然语言处理": ["NLP"],
        "世界模型": ["世界模型"],
        "AI安全与对齐": ["AI-Safety"],
        "推理与规划": ["推理与规划"],
        "AI_for_Science": ["AI4Science"],
    }

    tags.extend(domain_tags.get(domain, [domain]))

    # 从标题提取技术关键词作为 tag
    text = f"{title} {abstract}".lower()
    tech_keywords = [
        ("mixture of experts", "MoE"),
        ("retrieval augmented", "RAG"),
        ("chain of thought", "Chain-of-Thought"),
        ("reinforcement learning", "RL"),
        ("knowledge distillation", "知识蒸馏"),
        ("quantization", "量化"),
        ("lora", "LoRA"),
        ("sparsity", "稀疏"),
        ("distributed training", "分布式训练"),
        ("contrastive learning", "对比学习"),
        ("diffusion", "扩散模型"),
        ("adversarial", "对抗"),
        ("federated", "联邦学习"),
        ("graph neural", "图神经网络"),
        ("instruction tuning", "指令微调"),
    ]
    for kw, tag in tech_keywords:
        if kw in text:
            tag_safe = tag.replace(" ", "-")
            if tag_safe not in tags:
                tags.append(tag_safe)

    return tags


# ---------------------------------------------------------------------------
# parse_frontmatter: 解析 YAML frontmatter
# ---------------------------------------------------------------------------
def parse_frontmatter(content: str) -> Dict:
    match = re.match(r'^---\s*\n(.*?)^---\s*\n', content, re.MULTILINE | re.DOTALL)
    if not match:
        return {}
    try:
        data = yaml.safe_load(match.group(1))
        return data or {}
    except Exception:
        return {}


# ---------------------------------------------------------------------------
# scan_existing_paper_ids: 扫描 vault 中已有的论文 ID
# ---------------------------------------------------------------------------
def scan_existing_paper_ids(vault_path: str) -> Set[str]:
    """扫描 20_Research/Papers/ 下所有 .md 文件，提取已入库的 paper_id"""
    papers_dir = Path(vault_path) / "20_Research" / "Papers"
    existing_ids = set()

    if not papers_dir.exists():
        logger.warning("Papers 目录不存在: %s", papers_dir)
        return existing_ids

    for md_file in papers_dir.rglob("*.md"):
        # 跳过 images/ 下的 index.md
        if "images" in md_file.parts:
            continue
        try:
            with open(md_file, 'r', encoding='utf-8', errors='replace') as f:
                content = f.read()
            fm = parse_frontmatter(content)
            paper_id = fm.get("paper_id", "")
            if paper_id:
                existing_ids.add(paper_id)
        except Exception as e:
            logger.warning("读取 %s 出错: %s", md_file, e)
            continue

    logger.info("扫描到 %d 篇已有论文", len(existing_ids))
    return existing_ids


# ---------------------------------------------------------------------------
# dedup_papers: 去重
# ---------------------------------------------------------------------------
def dedup_papers(papers: List[Dict], existing_ids: Set[str]) -> List[Dict]:
    """排除已在 vault 中的论文"""
    new_papers = []
    skipped = 0

    for paper in papers:
        arxiv_id = paper.get("arxiv_id", "")
        arxiv_id_full = f"arXiv:{arxiv_id}" if arxiv_id and not arxiv_id.startswith("arXiv:") else arxiv_id

        if arxiv_id_full and arxiv_id_full in existing_ids:
            skipped += 1
            continue
        if arxiv_id and arxiv_id in existing_ids:
            skipped += 1
            continue

        new_papers.append(paper)

    logger.info("去重: %d 篇跳过(已存在), %d 篇新论文", skipped, len(new_papers))
    return new_papers


# ---------------------------------------------------------------------------
# write_note: 写单篇论文笔记
# ---------------------------------------------------------------------------
def write_note(paper: Dict, vault_path: str) -> Optional[str]:
    """将单篇论文写入 Obsidian vault，返回写入的文件路径"""
    title = paper.get("title", "Untitled")
    arxiv_id = paper.get("arxiv_id", "")
    authors_list = paper.get("authors", [])
    if isinstance(authors_list, list):
        authors = ", ".join(authors_list[:8])
    else:
        authors = str(authors_list) if authors_list else "Unknown"

    summary = paper.get("summary", "") or paper.get("abstract", "")
    categories = paper.get("categories", [])
    published = paper.get("published", datetime.now().strftime("%Y-%m-%d"))
    if isinstance(published, str):
        published_date = published[:10]  # YYYY-MM-DD
    else:
        published_date = datetime.now().strftime("%Y-%m-%d")

    today = datetime.now().strftime("%Y-%m-%d")

    # 判定领域
    domain = detect_domain(title, summary, categories)
    matched_domain = paper.get("matched_domain")
    if matched_domain and matched_domain != "搜索结果":
        domain = matched_domain

    # 生成标签
    tags = generate_tags(domain, title, summary)
    tags_yaml = "\n".join(f"  - {tag}" for tag in tags)

    # 安全的文件名
    safe_title = title_to_filename(title)
    paper_id_full = f"arXiv:{arxiv_id}" if arxiv_id and not arxiv_id.startswith("arXiv:") else arxiv_id

    # 评分
    scores = paper.get("scores", {})
    recommendation = scores.get("recommendation", 0)

    # 已有文章的作者提取
    note_content = f'''---
date: "{published_date}"
paper_id: "{paper_id_full}"
title: "{title}"
authors: "{authors}"
domain: "{domain}"
tags:
{tags_yaml}
quality_score: "0/10"
recommendation_score: {recommendation}
related_papers: []
source: "{paper.get('source', 'arxiv')}"
created: "{today}"
updated: "{today}"
status: discovered
---

# {title}

## 基本信息
- **论文ID**：{paper_id_full}
- **作者**：{authors}
- **发布时间**：{published_date}
- **链接**：[arXiv](https://arxiv.org/abs/{arxiv_id}) | [PDF](https://arxiv.org/pdf/{arxiv_id})
- **来源**：{paper.get('source', 'arxiv')}
- **推荐评分**：{recommendation}/10

## 摘要

{summary}

## 分类

{', '.join(categories) if categories else '未分类'}

---
*此笔记由 paper-discover 自动生成，状态: discovered。使用 paper-analyze 进行深度分析。*
'''

    # 确保目录存在
    domain_dir = Path(vault_path) / "20_Research" / "Papers" / domain
    domain_dir.mkdir(parents=True, exist_ok=True)

    note_path = domain_dir / f"{safe_title}.md"

    # 文件已存在则跳过
    if note_path.exists():
        logger.info("文件已存在，跳过: %s", note_path.name)
        return None

    with open(note_path, 'w', encoding='utf-8') as f:
        f.write(note_content)

    logger.info("写入: %s", note_path.relative_to(vault_path))
    return str(note_path.relative_to(vault_path))


# ---------------------------------------------------------------------------
# write_daily_summary: 生成每日发现摘要
# ---------------------------------------------------------------------------
def write_daily_summary(
    new_papers: List[Dict],
    total_searched: int,
    vault_path: str,
) -> str:
    """在 10_Daily/ 下生成每日发现摘要笔记"""
    today = datetime.now()
    today_str = today.strftime("%Y-%m-%d")

    daily_dir = Path(vault_path) / "10_Daily"
    daily_dir.mkdir(parents=True, exist_ok=True)

    # 按领域统计
    domain_counts = {}
    for paper in new_papers:
        domain = paper.get("matched_domain", "其他")
        domain_counts[domain] = domain_counts.get(domain, 0) + 1

    # 构建论文列表
    paper_list = ""
    for i, paper in enumerate(new_papers[:20], 1):
        title = paper.get("title", "Untitled")
        arxiv_id = paper.get("arxiv_id", "")
        domain = paper.get("matched_domain", "其他")
        recommendation = paper.get("scores", {}).get("recommendation", 0)
        safe_title = title_to_filename(title)

        if arxiv_id:
            paper_list += f"{i}. **{title}**\n"
            paper_list += f"   - arXiv: {arxiv_id} | 领域: {domain} | 评分: {recommendation}\n"
            paper_list += f"   - 笔记: [[20_Research/Papers/{domain}/{safe_title}|{title}]]\n\n"

    domain_stats = "\n".join(f"- **{d}**: {c} 篇" for d, c in sorted(domain_counts.items()))

    summary = f'''---
date: "{today_str}"
type: "paper-discovery"
tags: ["论文发现", "每日汇总"]
created: "{today_str}"
---

# {today_str} 论文发现汇总

## 统计

- **搜索论文**: {total_searched} 篇
- **新发现**: {len(new_papers)} 篇
- **已存在**: {total_searched - len(new_papers)} 篇

## 领域分布

{domain_stats}

## 论文列表

{paper_list}

---
*由 paper-discover 自动生成于 {today_str}*
'''

    summary_path = daily_dir / f"{today_str}论文发现.md"
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write(summary)

    logger.info("每日摘要: %s", summary_path.relative_to(vault_path))
    return str(summary_path)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="论文发现入库脚本")
    parser.add_argument("--input", required=True, help="输入 JSON 文件（搜索结果）")
    parser.add_argument("--vault", required=True, help="Obsidian vault 路径")
    parser.add_argument("--mode", choices=["dedup", "write"], default="dedup",
                        help="模式: dedup(去重输出JSON) 或 write(写入笔记)")
    parser.add_argument("--output", help="去重后的 JSON 输出路径（dedup 模式）")
    parser.add_argument("--generate-summary", action="store_true",
                        help="生成每日摘要（write 模式）")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stderr,
    )

    if not os.path.exists(args.input):
        logger.error("输入文件不存在: %s", args.input)
        sys.exit(1)

    with open(args.input, 'r', encoding='utf-8') as f:
        data = json.load(f)

    papers = data.get("new_papers", data.get("top_papers", data.get("papers", [])))
    total_searched = data.get("total_unique", len(papers))

    if not papers:
        logger.warning("输入 JSON 中没有论文数据")
        if args.mode == "dedup" and args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump({"new_papers": [], "total_searched": total_searched}, f, ensure_ascii=False)
        sys.exit(0)

    if args.mode == "dedup":
        existing_ids = scan_existing_paper_ids(args.vault)
        new_papers = dedup_papers(papers, existing_ids)

        output_data = {
            "new_papers": new_papers,
            "total_searched": total_searched,
            "total_existing": total_searched - len(new_papers),
        }
        output_path = args.output or "/tmp/paper_new_only.json"
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
        logger.info("去重结果写入: %s", output_path)
        print(json.dumps(output_data, ensure_ascii=False, indent=2, default=str))

    elif args.mode == "write":
        written = []
        for paper in papers:
            path = write_note(paper, args.vault)
            if path:
                written.append({"title": paper.get("title"), "path": path})

        logger.info("写入完成: %d/%d 篇", len(written), len(papers))

        output_data = {
            "written": written,
            "skipped": len(papers) - len(written),
        }
        print(json.dumps(output_data, ensure_ascii=False, indent=2, default=str))

        if args.generate_summary and written:
            summary_path = write_daily_summary(papers, total_searched, args.vault)
            logger.info("摘要路径: %s", summary_path)


if __name__ == "__main__":
    main()
