#!/usr/bin/env python3
"""
将生成的 idea JSON 写入 Obsidian 创意库
"""

import json
import os
import re
import sys
import argparse
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


def title_to_filename(title: str) -> str:
    return re.sub(r'[ /\\:*?"<>|]+', '_', title).strip('_')


def write_idea(idea: Dict, vault_path: str) -> Optional[str]:
    """写入单条 idea 到创意库"""
    title = idea.get("title", "Untitled Idea")
    source_papers = idea.get("source_papers", [])
    problem_type = idea.get("problem_type", "能力扩展")
    novelty_score = idea.get("novelty_score", "?/10")
    arxiv_overlap = idea.get("arxiv_overlap", "unknown")
    related_arxiv_ids = idea.get("related_arxiv_ids", [])
    status = idea.get("status", "draft")
    tags = idea.get("tags", ["创意库"])
    date = datetime.now().strftime("%Y-%m-%d")

    # 确保 tags 是 list
    if isinstance(tags, str):
        tags = [tags]

    # 添加默认 tag
    if "创意库" not in tags:
        tags.insert(0, "创意库")

    # 构建 source_papers YAML
    source_yaml = "\n".join(f'  - "{p}"' for p in source_papers) if source_papers else "  []"
    related_yaml = "\n".join(f'  - "{p}"' for p in related_arxiv_ids) if related_arxiv_ids else "  []"
    tags_yaml = "\n".join(f"  - {tag}" for tag in tags)

    # 构建正文
    core_idea = idea.get("core_idea", "")
    introduction = idea.get("introduction", "")
    technical_approach = idea.get("technical_approach", "")
    feasibility = idea.get("feasibility", "")
    gap_analysis = idea.get("gap_analysis", "")

    # 可行性
    if isinstance(feasibility, dict):
        feas_lines = []
        for k, v in feasibility.items():
            feas_lines.append(f"- **{k}**：{v}")
        feasibility_str = "\n".join(feas_lines)
    else:
        feasibility_str = str(feasibility)

    safe_title = title_to_filename(title)

    note = f'''---
date: "{date}"
title: "{title}"
source_papers:
{source_yaml}
problem_type: "{problem_type}"
novelty_score: "{novelty_score}"
arxiv_overlap: "{arxiv_overlap}"
related_arxiv_ids:
{related_yaml}
status: "{status}"
tags:
{tags_yaml}
created: "{date}"
updated: "{date}"
---

# {title}

## 改进思路

{core_idea}

## 研究空白分析

{gap_analysis}

## 引言草稿

{introduction}

## 技术路线

{technical_approach}

## 可行性评估

{feasibility_str}

## 来源论文

{', '.join(source_papers) if source_papers else '无'}

## arXiv 查重结果

- **新颖性评估**：{novelty_score}/10
- **重复程度**：{arxiv_overlap}
- **相关已有工作**：{', '.join(related_arxiv_ids) if related_arxiv_ids else '未发现直接竞争的工作'}

---
*此创意由 idea-generate 自动生成于 {date}。状态: {status}。*
'''

    ideas_dir = Path(vault_path) / "30_Ideas"
    ideas_dir.mkdir(parents=True, exist_ok=True)

    note_path = ideas_dir / f"{safe_title}.md"
    if note_path.exists():
        logger.warning("创意已存在，跳过: %s", note_path.name)
        return None

    with open(note_path, 'w', encoding='utf-8') as f:
        f.write(note)

    logger.info("创意入库: %s", note_path.relative_to(vault_path))
    return str(note_path.relative_to(vault_path))


def update_index(new_ideas: List[Dict], vault_path: str):
    """更新创意索引"""
    index_path = Path(vault_path) / "30_Ideas" / "创意索引.md"
    today = datetime.now().strftime("%Y-%m-%d")

    # 按 problem_type 分组
    by_type = {}
    for idea in new_ideas:
        pt = idea.get("problem_type", "其他")
        if pt not in by_type:
            by_type[pt] = []
        by_type[pt].append(idea)

    new_entries = ""
    for pt, ideas in sorted(by_type.items()):
        new_entries += f"\n### {pt}\n\n"
        for idea in ideas:
            title = idea.get("title", "")
            safe_title = title_to_filename(title)
            novelty = idea.get("novelty_score", "")
            new_entries += f"- [[{safe_title}|{title}]] — 新颖性: {novelty}\n"

    header = f'''---
date: "{today}"
type: "idea-index"
tags: ["创意索引"]
created: "{today}"
updated: "{today}"
---

# 创意索引

> 最近更新：{today}

{new_entries}
'''

    if index_path.exists():
        with open(index_path, 'r', encoding='utf-8') as f:
            old_content = f.read()
        # 追加新条目
        updated = old_content.rstrip() + "\n" + new_entries + "\n"
        with open(index_path, 'w', encoding='utf-8') as f:
            f.write(updated)
    else:
        with open(index_path, 'w', encoding='utf-8') as f:
            f.write(header)

    logger.info("创意索引已更新: %s", index_path.relative_to(vault_path))


def main():
    parser = argparse.ArgumentParser(description="写入创意到 Obsidian")
    parser.add_argument("--input", required=True, help="输入 JSON (idea 列表)")
    parser.add_argument("--vault", required=True, help="Obsidian vault 路径")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stderr,
    )

    with open(args.input, 'r', encoding='utf-8') as f:
        data = json.load(f)

    ideas = data.get("ideas", data)
    if isinstance(ideas, dict):
        ideas = [ideas]

    written = []
    for idea in ideas:
        path = write_idea(idea, args.vault)
        if path:
            written.append({"title": idea.get("title"), "path": path})

    update_index(ideas, args.vault)

    output = {"written": written, "total": len(written)}
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
