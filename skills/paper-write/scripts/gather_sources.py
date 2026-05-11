#!/usr/bin/env python3
"""从 vault 收集论文写作上下文"""
import json
import os
import sys
import argparse
from pathlib import Path
from typing import List, Dict
import yaml
import re


def parse_frontmatter(content: str) -> Dict:
    match = re.match(r'^---\s*\n(.*?)^---\s*\n', content, re.MULTILINE | re.DOTALL)
    if not match:
        return {}
    try:
        return yaml.safe_load(match.group(1)) or {}
    except Exception:
        return {}


def scan_sources(vault_path: str, idea_title: str = None) -> Dict:
    """收集写作素材"""
    vault = Path(vault_path)

    # 收集已分析论文
    papers = []
    papers_dir = vault / "20_Research" / "Papers"
    if papers_dir.exists():
        for md_file in papers_dir.rglob("*.md"):
            if "images" in md_file.parts:
                continue
            try:
                with open(md_file, 'r', encoding='utf-8', errors='replace') as f:
                    content = f.read()
                fm = parse_frontmatter(content)
                body = content.split("---\n", 2)[-1].strip() if content.count("---\n") >= 2 else content
                papers.append({
                    "title": fm.get("title", md_file.stem),
                    "paper_id": fm.get("paper_id", ""),
                    "domain": fm.get("domain", "其他"),
                    "status": fm.get("status", "unknown"),
                    "quality_score": fm.get("quality_score", "0/10"),
                    "date": fm.get("date", ""),
                    "authors": fm.get("authors", ""),
                    "summary": body[:2000],
                    "path": str(md_file.relative_to(vault)),
                })
            except Exception:
                continue

    # 收集创意
    ideas = []
    ideas_dir = vault / "30_Ideas"
    if ideas_dir.exists():
        for md_file in ideas_dir.rglob("*.md"):
            if "索引" in md_file.name:
                continue
            try:
                with open(md_file, 'r', encoding='utf-8', errors='replace') as f:
                    content = f.read()
                fm = parse_frontmatter(content)
                body = content.split("---\n", 2)[-1].strip() if content.count("---\n") >= 2 else content
                ideas.append({
                    "title": fm.get("title", md_file.stem),
                    "problem_type": fm.get("problem_type", "其他"),
                    "novelty_score": fm.get("novelty_score", "?/10"),
                    "arxiv_overlap": fm.get("arxiv_overlap", "unknown"),
                    "status": fm.get("status", "draft"),
                    "source_papers": fm.get("source_papers", []),
                    "content": body[:3000],
                    "path": str(md_file.relative_to(vault)),
                })
            except Exception:
                continue

    # 筛选目标 idea
    target_ideas = ideas
    if idea_title:
        target_ideas = [i for i in ideas if idea_title.lower() in i["title"].lower()]
        if not target_ideas:
            target_ideas = ideas  # fallback to all

    return {
        "papers": papers,
        "ideas": target_ideas,
        "analyzed_papers": [p for p in papers if p["status"] == "analyzed"],
        "stats": {
            "total_papers": len(papers),
            "analyzed_papers": len([p for p in papers if p["status"] == "analyzed"]),
            "total_ideas": len(ideas),
        }
    }


def generate_outline(sources: Dict, idea_index: int = 0) -> Dict:
    """基于素材生成论文大纲"""
    ideas = sources.get("ideas", [])
    papers = sources.get("analyzed_papers", [])

    if not ideas:
        return {"error": "没有可用的创意，请先运行 idea-generate"}

    idea = ideas[min(idea_index, len(ideas) - 1)]
    related_papers = [
        p for p in papers
        if any(sp in p.get("paper_id", "") or sp in p.get("title", "")
               for sp in idea.get("source_papers", []))
    ]

    outline = {
        "title": idea["title"],
        "idea": idea,
        "sections": [
            {"name": "abstract", "title": "Abstract", "word_count": "150-250"},
            {"name": "introduction", "title": "Introduction", "word_count": "800-1200"},
            {"name": "related_work", "title": "Related Work", "word_count": "600-1000"},
            {"name": "method", "title": "Method", "word_count": "1500-2500"},
            {"name": "experiments", "title": "Experiments", "word_count": "1500-2500"},
            {"name": "conclusion", "title": "Conclusion", "word_count": "300-500"},
        ],
        "source_papers": [p["title"] for p in related_papers],
        "all_papers": [p["title"] for p in papers],
    }
    return outline


def main():
    parser = argparse.ArgumentParser(description="论文写作素材收集")
    parser.add_argument("--vault", required=True, help="Obsidian vault 路径")
    parser.add_argument("--idea", help="指定创意标题（模糊匹配）")
    parser.add_argument("--outline-only", action="store_true", help="仅输出大纲")
    parser.add_argument("--idea-index", type=int, default=0, help="创意索引（默认第一个）")
    args = parser.parse_args()

    sources = scan_sources(args.vault, args.idea)

    if args.outline_only:
        outline = generate_outline(sources, args.idea_index)
        print(json.dumps(outline, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(sources, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
