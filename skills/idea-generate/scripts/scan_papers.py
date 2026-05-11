#!/usr/bin/env python3
"""
扫描 vault 中的论文笔记，输出可用于 idea 生成的论文列表
"""

import os
import re
import sys
import json
import argparse
import logging
from pathlib import Path
from typing import List, Dict, Optional
import yaml

logger = logging.getLogger(__name__)


def parse_frontmatter(content: str) -> Dict:
    match = re.match(r'^---\s*\n(.*?)^---\s*\n', content, re.MULTILINE | re.DOTALL)
    if not match:
        return {}
    try:
        return yaml.safe_load(match.group(1)) or {}
    except Exception:
        return {}


def extract_body(content: str) -> str:
    """提取 frontmatter 后的正文内容"""
    match = re.match(r'^---\s*\n.*?^---\s*\n', content, re.MULTILINE | re.DOTALL)
    if match:
        return content[match.end():].strip()
    return content


def scan_papers(
    vault_path: str,
    domain: Optional[str] = None,
    status_filter: Optional[List[str]] = None,
    limit: int = 10,
) -> List[Dict]:
    """扫描论文笔记"""
    papers_dir = Path(vault_path) / "20_Research" / "Papers"
    if not papers_dir.exists():
        logger.error("Papers 目录不存在: %s", papers_dir)
        return []

    papers = []
    for md_file in papers_dir.rglob("*.md"):
        if "images" in md_file.parts:
            continue
        try:
            with open(md_file, 'r', encoding='utf-8', errors='replace') as f:
                content = f.read()
        except Exception as e:
            logger.warning("读取失败: %s (%s)", md_file, e)
            continue

        fm = parse_frontmatter(content)
        body = extract_body(content)

        status = fm.get("status", "")
        if status_filter and status not in status_filter:
            continue

        paper_domain = fm.get("domain", "")
        if domain and paper_domain != domain:
            continue

        papers.append({
            "path": str(md_file.relative_to(vault_path)),
            "paper_id": fm.get("paper_id", ""),
            "title": fm.get("title", ""),
            "authors": fm.get("authors", ""),
            "domain": paper_domain,
            "tags": fm.get("tags", []),
            "quality_score": fm.get("quality_score", ""),
            "status": status,
            "summary": body[:3000],
        })

    # 按 quality_score 降序排列
    papers.sort(key=lambda p: float(p["quality_score"].replace("/10", "") or 0), reverse=True)
    papers = papers[:limit]

    logger.info("扫描到 %d 篇可分析论文 (domain=%s, status=%s)", len(papers), domain or "all", status_filter)
    return papers


def main():
    parser = argparse.ArgumentParser(description="扫描论文笔记")
    parser.add_argument("--vault", required=True, help="Obsidian vault 路径")
    parser.add_argument("--domain", help="限定领域")
    parser.add_argument("--status", default="discovered,analyzed", help="状态过滤, 逗号分隔")
    parser.add_argument("--limit", type=int, default=10, help="最多分析论文数")
    parser.add_argument("--output", default="/tmp/idea_papers.json", help="输出 JSON 路径")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stderr,
    )

    status_filter = [s.strip() for s in args.status.split(",") if s.strip()]

    papers = scan_papers(
        vault_path=args.vault,
        domain=args.domain,
        status_filter=status_filter,
        limit=args.limit,
    )

    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump({"papers": papers, "count": len(papers)}, f, ensure_ascii=False, indent=2)

    print(json.dumps({"papers": papers, "count": len(papers)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
