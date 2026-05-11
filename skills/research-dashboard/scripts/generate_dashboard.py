#!/usr/bin/env python3
"""从 Obsidian vault 生成研究看板 HTML"""

import json
import os
import re
import sys
import argparse
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict
from collections import Counter, defaultdict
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


def scan_papers(vault_path: str) -> Dict:
    """扫描论文库"""
    papers_dir = Path(vault_path) / "20_Research" / "Papers"
    papers = []

    if papers_dir.exists():
        for md_file in papers_dir.rglob("*.md"):
            if "images" in md_file.parts:
                continue
            try:
                with open(md_file, 'r', encoding='utf-8', errors='replace') as f:
                    content = f.read()
                fm = parse_frontmatter(content)
                papers.append({
                    "title": fm.get("title", md_file.stem),
                    "domain": fm.get("domain", "其他"),
                    "status": fm.get("status", "unknown"),
                    "quality_score": fm.get("quality_score", "0/10"),
                    "date": fm.get("date", ""),
                    "created": fm.get("created", ""),
                    "tags": fm.get("tags", []),
                    "path": str(md_file.relative_to(vault_path)),
                })
            except Exception:
                continue

    domains = Counter(p["domain"] for p in papers)
    statuses = Counter(p["status"] for p in papers)

    # 时间分布
    today = datetime.now()
    last_7 = sum(1 for p in papers if p.get("created", "") >= (today - timedelta(days=7)).strftime("%Y-%m-%d"))
    last_30 = sum(1 for p in papers if p.get("created", "") >= (today - timedelta(days=30)).strftime("%Y-%m-%d"))

    # 质量分布
    quality_scores = []
    for p in papers:
        try:
            quality_scores.append(float(p["quality_score"].replace("/10", "")))
        except (ValueError, AttributeError):
            quality_scores.append(0)

    return {
        "total": len(papers),
        "analyzed": statuses.get("analyzed", 0),
        "discovered": statuses.get("discovered", 0),
        "domains": dict(domains),
        "statuses": dict(statuses),
        "last_7_days": last_7,
        "last_30_days": last_30,
        "avg_quality": round(sum(quality_scores) / len(quality_scores), 1) if quality_scores else 0,
        "papers": papers,
    }


def scan_ideas(vault_path: str) -> Dict:
    """扫描创意库"""
    ideas_dir = Path(vault_path) / "30_Ideas"
    ideas = []

    if ideas_dir.exists():
        for md_file in ideas_dir.rglob("*.md"):
            if "索引" in md_file.name:
                continue
            try:
                with open(md_file, 'r', encoding='utf-8', errors='replace') as f:
                    content = f.read()
                fm = parse_frontmatter(content)
                ideas.append({
                    "title": fm.get("title", md_file.stem),
                    "problem_type": fm.get("problem_type", "其他"),
                    "novelty_score": fm.get("novelty_score", "?/10"),
                    "arxiv_overlap": fm.get("arxiv_overlap", "unknown"),
                    "status": fm.get("status", "draft"),
                    "created": fm.get("created", ""),
                    "source_papers": fm.get("source_papers", []),
                    "path": str(md_file.relative_to(vault_path)),
                })
            except Exception:
                continue

    problem_types = Counter(i["problem_type"] for i in ideas)
    statuses = Counter(i["status"] for i in ideas)

    return {
        "total": len(ideas),
        "draft": statuses.get("draft", 0),
        "validated": statuses.get("validated", 0),
        "in_experiment": statuses.get("in-experiment", 0),
        "problem_types": dict(problem_types),
        "statuses": dict(statuses),
        "ideas": ideas,
    }


def scan_experiments(vault_path: str) -> Dict:
    """扫描实验"""
    exp_dir = Path(vault_path) / "experiments"
    experiments = []

    if exp_dir.exists():
        for md_file in exp_dir.rglob("*.md"):
            try:
                with open(md_file, 'r', encoding='utf-8', errors='replace') as f:
                    content = f.read()
                fm = parse_frontmatter(content)
                experiments.append({
                    "experiment_id": fm.get("experiment_id", ""),
                    "source_idea": fm.get("source_idea", ""),
                    "gpu": fm.get("gpu", ""),
                    "status": fm.get("status", "unknown"),
                    "started": fm.get("started", ""),
                    "metrics": fm.get("metrics", {}),
                })
            except Exception:
                continue

    statuses = Counter(e["status"] for e in experiments)

    return {
        "total": len(experiments),
        "running": statuses.get("running", 0),
        "completed": statuses.get("completed", 0),
        "failed": statuses.get("failed", 0),
    }


def generate_html(papers_data: Dict, ideas_data: Dict, exp_data: Dict, output_path: str):
    """生成交互式 HTML 看板"""
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>研究看板</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js"></script>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #0d1117; color: #c9d1d9; padding: 20px; }}
.header {{ text-align: center; padding: 20px 0 30px; }}
.header h1 {{ font-size: 24px; color: #58a6ff; }}
.header p {{ color: #8b949e; margin-top: 5px; font-size: 14px; }}
.cards {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 24px; }}
.card {{ background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 20px; text-align: center; }}
.card .value {{ font-size: 32px; font-weight: bold; color: #58a6ff; }}
.card .label {{ font-size: 13px; color: #8b949e; margin-top: 4px; }}
.card .delta {{ font-size: 12px; margin-top: 4px; }}
.delta-up {{ color: #3fb950; }}
.delta-down {{ color: #f85149; }}
.grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }}
.panel {{ background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 16px; }}
.panel h3 {{ font-size: 15px; color: #58a6ff; margin-bottom: 12px; }}
.chart {{ width: 100%; height: 300px; }}
.chart-tall {{ width: 100%; height: 400px; }}
.kanban {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }}
.kanban-col {{ background: #0d1117; border: 1px solid #21262d; border-radius: 6px; padding: 10px; }}
.kanban-col h4 {{ font-size: 13px; color: #8b949e; margin-bottom: 8px; text-align: center; }}
.idea-card {{ background: #1c2129; border: 1px solid #30363d; border-radius: 4px; padding: 8px; margin-bottom: 6px; font-size: 12px; }}
.idea-card .title {{ color: #c9d1d9; margin-bottom: 4px; }}
.idea-card .meta {{ color: #8b949e; font-size: 11px; }}
.timeline {{ font-size: 13px; }}
.timeline-item {{ padding: 8px 0; border-bottom: 1px solid #21262d; }}
.timeline-item .time {{ color: #58a6ff; font-size: 12px; }}
.timeline-item .desc {{ color: #c9d1d9; }}
footer {{ text-align: center; color: #484f58; font-size: 12px; padding: 20px 0; }}
</style>
</head>
<body>

<div class="header">
    <h1>自动科研助手 研究看板</h1>
    <p>更新于 {datetime.now().strftime('%Y-%m-%d %H:%M')} · Obsidian Vault</p>
</div>

<div class="cards">
    <div class="card">
        <div class="value">{papers_data['total']}</div>
        <div class="label">论文总数</div>
        <div class="delta"><span class="delta-up">+{papers_data['last_7_days']}</span> 近7天</div>
    </div>
    <div class="card">
        <div class="value">{papers_data['analyzed']}</div>
        <div class="label">已分析</div>
        <div class="delta">{papers_data['total'] - papers_data['analyzed']} 篇待分析</div>
    </div>
    <div class="card">
        <div class="value">{ideas_data['total']}</div>
        <div class="label">创意总数</div>
        <div class="delta">{ideas_data['draft']} draft · {ideas_data['in_experiment']} 实验中</div>
    </div>
    <div class="card">
        <div class="value">{exp_data['running']}</div>
        <div class="label">运行中实验</div>
        <div class="delta">{exp_data['completed']} 已完成</div>
    </div>
</div>

<div class="grid">
    <div class="panel">
        <h3>论文领域分布</h3>
        <div class="chart" id="chart-domain"></div>
    </div>
    <div class="panel">
        <h3>论文状态</h3>
        <div class="chart" id="chart-status"></div>
    </div>
</div>

<div class="grid">
    <div class="panel">
        <h3>创意管道</h3>
        <div class="kanban">
            <div class="kanban-col"><h4>Draft</h4>
                {_idea_cards(ideas_data['ideas'], 'draft')}
            </div>
            <div class="kanban-col"><h4>Validated</h4>
                {_idea_cards(ideas_data['ideas'], 'validated')}
            </div>
            <div class="kanban-col"><h4>In Experiment</h4>
                {_idea_cards(ideas_data['ideas'], 'in-experiment')}
            </div>
            <div class="kanban-col"><h4>Done</h4>
                {_idea_cards(ideas_data['ideas'], 'abandoned')}
            </div>
        </div>
    </div>
    <div class="panel">
        <h3>创意类型分布</h3>
        <div class="chart" id="chart-idea-types"></div>
    </div>
</div>

<footer>自动科研助手 · powered by Claude Code Skill Ecosystem</footer>

<script>
// 论文领域分布
(function() {{
    var chart = echarts.init(document.getElementById('chart-domain'));
    chart.setOption({{
        tooltip: {{ trigger: 'axis' }},
        grid: {{ left: '3%', right: '8%', bottom: '3%', containLabel: true }},
        xAxis: {{ type: 'category', data: {json.dumps(list(papers_data['domains'].keys()), ensure_ascii=False)}, axisLabel: {{ color: '#8b949e', fontSize: 11 }} }},
        yAxis: {{ type: 'value', axisLabel: {{ color: '#8b949e' }} }},
        series: [{{
            name: '论文数', type: 'bar',
            data: {json.dumps(list(papers_data['domains'].values()))},
            itemStyle: {{ color: '#58a6ff', borderRadius: [4,4,0,0] }}
        }}]
    }});
}})();

// 论文状态饼图
(function() {{
    var chart = echarts.init(document.getElementById('chart-status'));
    chart.setOption({{
        tooltip: {{ trigger: 'item' }},
        series: [{{
            type: 'pie', radius: ['40%', '70%'],
            data: [
                {{ value: {papers_data['discovered']}, name: 'Discovered', itemStyle: {{ color: '#f0883e' }} }},
                {{ value: {papers_data['analyzed']}, name: 'Analyzed', itemStyle: {{ color: '#3fb950' }} }}
            ],
            label: {{ color: '#8b949e' }}
        }}]
    }});
}})();

// 创意类型分布
(function() {{
    var chart = echarts.init(document.getElementById('chart-idea-types'));
    chart.setOption({{
        tooltip: {{ trigger: 'item' }},
        series: [{{
            type: 'pie', radius: '65%',
            data: {json.dumps([{"name": k, "value": v} for k, v in ideas_data['problem_types'].items()], ensure_ascii=False)},
            label: {{ color: '#8b949e', fontSize: 11 }},
            itemStyle: {{ borderColor: '#0d1117', borderWidth: 2 }}
        }}]
    }});
}})();
</script>
</body>
</html>'''

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    logger.info("看板已生成: %s", output_path)


def _idea_cards(ideas: list, status: str) -> str:
    """生成创意卡片 HTML"""
    filtered = [i for i in ideas if i.get("status") == status]
    if not filtered:
        return '<div style="color:#484f58;font-size:11px;text-align:center;padding:10px;">空</div>'
    cards = ""
    for idea in filtered[:10]:
        title = idea["title"][:30]
        novelty = idea.get("novelty_score", "?")
        cards += f'<div class="idea-card"><div class="title">{title}</div><div class="meta">新颖性: {novelty}</div></div>'
    return cards


def main():
    parser = argparse.ArgumentParser(description="研究看板生成")
    parser.add_argument("--vault", required=True, help="Obsidian vault 路径")
    parser.add_argument("--output", help="输出 HTML 路径")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    papers_data = scan_papers(args.vault)
    ideas_data = scan_ideas(args.vault)
    exp_data = scan_experiments(args.vault)

    output = args.output or os.path.join(args.vault, "研究看板.html")
    generate_html(papers_data, ideas_data, exp_data, output)

    # 同时输出 JSON 数据
    summary = {
        "papers": {k: v for k, v in papers_data.items() if k != "papers"},
        "ideas": {k: v for k, v in ideas_data.items() if k != "ideas"},
        "experiments": exp_data,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
