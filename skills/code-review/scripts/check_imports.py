#!/usr/bin/env python3
"""实验代码审阅：API幻觉、导入错误、硬编码路径、训练循环逻辑检测"""

import ast
import json
import os
import re
import sys
import argparse
import logging
import importlib
from pathlib import Path
from typing import List, Dict, Set, Tuple, Optional

logger = logging.getLogger(__name__)

KNOWN_HALLUCINATIONS = [
    # (pattern, severity, message, fix)
    (r"from transformers import LLamaTokenizer", "error", "LLamaTokenizer 不存在（大小写错误）", "from transformers import LlamaTokenizer"),
    (r"LlamaTokenizer\b", "warning", "LlamaTokenizer 大小写敏感，确认是否为 LlamaTokenizer", None),
    (r"tokenizer\.encode_prompt\(", "error", "tokenizer.encode_prompt() 是幻觉 API", "tokenizer(prompt, return_tensors='pt')"),
    (r"model\.generate_text\(", "error", "model.generate_text() 是幻觉 API", "model.generate(**inputs)"),
    (r"LoraConfig\(rank\s*=", "error", "LoraConfig 使用 r= 而非 rank=", "LoraConfig(r=8, ...)"),
    (r"LoraConfig\(alpha\s*=", "error", "LoraConfig 使用 lora_alpha= 而非 alpha=", "LoraConfig(lora_alpha=16, ...)"),
    (r"trainer\.train\(training_args\s*=", "error", "TrainingArguments 在 Trainer 构造时传入，不在 train()", "trainer.train()"),
    (r"trainer\.train\(args\s*=", "error", "TrainingArguments 在 Trainer 构造时传入，不在 train()", "trainer.train()"),
    (r"torch\.cuda\.amp\.autocast\(", "warning", "torch.cuda.amp.autocast() 已废弃", "torch.amp.autocast('cuda')"),
    (r"from datasets import load_metric", "warning", "datasets.load_metric 已废弃", "import evaluate; evaluate.load(...)"),
    (r"wandb\.init\(project_name\s*=", "error", "wandb.init 使用 project= 而非 project_name=", "wandb.init(project='...')"),
    (r"wandb\.log\(\{.*loss.*\}\)\s*$", "warning", "wandb.log 应在 no_grad 外调用，且确保 loss 已 .item()", None),
    (r"optimizer\.step\(\)\s*\n.*loss\.backward\(\)", "error", "optimizer.step() 应在 loss.backward() 之后", "先 backward 再 step"),
    (r"torch\.load\(.*weights_only\s*=\s*False", "info", "torch.load weights_only=False 有安全风险，仅加载可信 checkpoint", None),
    (r"model\.forward_hidden\(", "error", "model.forward_hidden() 是幻觉 API", "使用 model(..., output_hidden_states=True)"),
    (r"AutoModelForCausalLM\.from_pretrained\(.*device_map\s*=\s*\"auto\"", "info", "device_map='auto' 在多 GPU 训练时可能与 DDP 冲突", None),
]

TRAINING_LOOP_CHECKS = {
    "has_model_train": (r"model\.train\(\)", "model.train() 切换训练模式"),
    "has_model_eval": (r"model\.eval\(\)", "model.eval() 切换评估模式"),
    "has_zero_grad": (r"optimizer\.zero_grad\(\)", "optimizer.zero_grad() 梯度清零"),
    "has_backward": (r"loss\.backward\(\)", "loss.backward() 反向传播"),
    "has_optimizer_step": (r"optimizer\.step\(\)", "optimizer.step() 参数更新"),
    "has_scheduler_step": (r"scheduler\.step\(\)", "scheduler.step() 学习率调度"),
    "has_seed": (r"(random\.seed|np\.random\.seed|torch\.manual_seed|set_seed)\(", "随机种子设置"),
}

HARDCODED_PATH_PATTERNS = [
    (r"[\"']/home/\w+", "Linux 绝对路径"),
    (r"[\"']/Users/\w+", "macOS 绝对路径"),
    (r"[\"']/mnt/", "挂载路径"),
    (r"[\"']/data/", "数据目录硬编码"),
    (r"[\"']C:\\", "Windows 绝对路径"),
]


def extract_imports(filepath: str) -> List[Dict]:
    """用 AST 提取所有 import 语句"""
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        source = f.read()
    tree = ast.parse(source)
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append({
                    "module": alias.name,
                    "alias": alias.asname,
                    "type": "import",
                    "lineno": node.lineno,
                })
        elif isinstance(node, ast.ImportFrom):
            imports.append({
                "module": node.module or "",
                "name": ", ".join(a.name for a in node.names),
                "type": "from_import",
                "lineno": node.lineno,
            })
    return imports


def verify_import(module_name: str) -> Tuple[bool, str]:
    """尝试导入模块，返回(成功, 错误信息)"""
    try:
        importlib.import_module(module_name)
        return True, ""
    except ImportError as e:
        return False, str(e)
    except Exception as e:
        return False, str(e)


def check_known_hallucinations(filepath: str) -> List[Dict]:
    """检测已知幻觉模式"""
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        content = f.read()
    lines = content.split("\n")
    findings = []
    for pattern, severity, message, fix in KNOWN_HALLUCINATIONS:
        for match in re.finditer(pattern, content, re.MULTILINE):
            lineno = content[:match.start()].count("\n") + 1
            matched_line = lines[lineno - 1].strip() if lineno <= len(lines) else ""
            # 跳过模式定义行本身（自匹配防护）
            if re.match(r'^\s*\(r["\']', matched_line):
                continue
            findings.append({
                "type": "hallucination",
                "severity": severity,
                "line": lineno,
                "message": message,
                "code": matched_line[:80],
                "fix": fix,
            })
    return findings


def check_hardcoded_paths(filepath: str) -> List[Dict]:
    """检测硬编码路径"""
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        content = f.read()
    lines = content.split("\n")
    findings = []
    for pattern, desc in HARDCODED_PATH_PATTERNS:
        for match in re.finditer(pattern, content):
            lineno = content[:match.start()].count("\n") + 1
            findings.append({
                "type": "hardcoded_path",
                "severity": "warning",
                "line": lineno,
                "message": f"硬编码路径 ({desc}): {match.group().strip('\"')[:60]}",
                "code": lines[lineno - 1].strip()[:80] if lineno <= len(lines) else "",
                "fix": "使用配置文件或环境变量替代硬编码路径",
            })
    return findings


def _is_training_script(content: str) -> bool:
    """判断是否为训练脚本，避免对非训练文件误报"""
    indicators = [
        r"torch\.utils\.data\.DataLoader",
        r"transformers\.(Trainer|TrainingArguments)",
        r"for\s+\w+\s+in\s+(range\(.*epoch|tqdm\(.*train|train_loader)",
        r"def\s+train\b",
        r"@dataclass\nclass\s+\w+Config",
    ]
    code_lines = [
        l for l in content.split("\n")
        if not re.match(r'^\s*\(r["\']', l.strip())
        and not re.match(r'^\s*"has_', l.strip())
        and not re.match(r'^\s*\(r', l.strip())
        and not re.match(r'^\s*#', l.strip())
        and not re.match(r'^\s*r["\']', l.strip())
    ]
    filtered = "\n".join(code_lines)
    score = sum(1 for p in indicators if re.search(p, filtered))
    for p in [r"model\.train\(\)", r"model\.eval\(\)", r"optimizer\.zero_grad\(\)",
              r"GradScaler\b", r"torch\.cuda\.amp\b", r"autocast\b"]:
        for line in code_lines:
            if re.search(p, line) and not re.match(r'^\s*["\'\(\)]', line.strip()):
                score += 1
                break
    return score >= 2


def check_training_loop(filepath: str) -> List[Dict]:
    """检查训练循环逻辑"""
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        content = f.read()

    if not _is_training_script(content):
        return []

    findings = []
    for check_name, (pattern, desc) in TRAINING_LOOP_CHECKS.items():
        if not re.search(pattern, content):
            severity = "warning" if check_name in ("has_scheduler_step", "has_seed") else "error"
            findings.append({
                "type": "training_loop",
                "severity": severity,
                "line": 0,
                "message": f"缺少: {desc}",
                "code": "",
                "fix": f"添加 {desc}" if severity == "error" else f"建议添加 {desc}",
            })

    # 检查 backward/step 顺序
    backward_matches = list(re.finditer(r"loss\.backward\(\)", content))
    step_matches = list(re.finditer(r"optimizer\.step\(\)", content))
    if backward_matches and step_matches:
        for sm in step_matches:
            for bm in backward_matches:
                if sm.start() < bm.start():
                    lineno = content[:sm.start()].count("\n") + 1
                    findings.append({
                        "type": "training_loop",
                        "severity": "error",
                        "line": lineno,
                        "message": "optimizer.step() 在 loss.backward() 之前",
                        "code": "optimizer.step() before loss.backward()",
                        "fix": "将 optimizer.step() 移到 loss.backward() 之后",
                    })

    # 检查梯度累积时 loss 是否除以累积步数
    if re.search(r"gradient_accumulation_steps", content):
        if not re.search(r"loss\s*/\s*gradient_accumulation_steps", content) and \
           not re.search(r"loss\s*/=\s*.*accumulation", content):
            findings.append({
                "type": "training_loop",
                "severity": "warning",
                "line": 0,
                "message": "使用梯度累积但未将 loss 除以累积步数",
                "code": "",
                "fix": "loss = loss / gradient_accumulation_steps",
            })

    return findings


def check_reproducibility(filepath: str) -> List[Dict]:
    """检查可复现性"""
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        content = f.read()

    findings = []
    checks = [
        (r"random\.seed\(|np\.random\.seed\(|torch\.manual_seed\(|set_seed\(", "随机种子"),
        (r"torch\.backends\.cudnn\.deterministic", "cudnn deterministic 设置"),
        (r"(argparse|ArgumentParser|click\.|omegaconf|hydra)", "超参数管理"),
    ]
    for pattern, desc in checks:
        if not re.search(pattern, content):
            findings.append({
                "type": "reproducibility",
                "severity": "suggestion",
                "line": 0,
                "message": f"建议添加: {desc}",
                "code": "",
                "fix": f"添加 {desc} 以确保可复现",
            })

    return findings


def review_file(filepath: str, verify_modules: bool = False) -> Dict:
    """对单个文件执行全面审阅"""
    findings = []
    stats = {"error": 0, "warning": 0, "suggestion": 0, "info": 0}

    # 1. 幻觉检测
    findings.extend(check_known_hallucinations(filepath))

    # 2. 导入验证
    imports = extract_imports(filepath)
    import_issues = []
    for imp in imports:
        mod = imp.get("module", "")
        if not mod or mod.startswith("."):
            continue
        base_module = mod.split(".")[0]
        if verify_modules:
            ok, err = verify_import(base_module)
            if not ok:
                import_issues.append({
                    "type": "import",
                    "severity": "error",
                    "line": imp["lineno"],
                    "message": f"无法导入 {base_module}: {err[:80]}",
                    "code": f"import {mod}" if imp["type"] == "import" else f"from {mod} import {imp['name']}",
                    "fix": f"安装: pip install {base_module}",
                })
    findings.extend(import_issues)

    # 3. 硬编码路径
    findings.extend(check_hardcoded_paths(filepath))

    # 4. 训练循环
    findings.extend(check_training_loop(filepath))

    # 5. 可复现性
    findings.extend(check_reproducibility(filepath))

    # 统计
    for f in findings:
        stats[f["severity"]] = stats.get(f["severity"], 0) + 1

    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    max_score = 10
    score = max(0, max_score - errors * 3 - warnings)
    score = min(max_score, max(1, score))

    return {
        "file": filepath,
        "findings": findings,
        "stats": stats,
        "score": score,
        "imports_found": len(imports),
        "imports_broken": len(import_issues),
    }


def format_report(results: List[Dict]) -> str:
    """生成 Markdown 审阅报告"""
    lines = []
    lines.append("## 代码审阅报告")
    lines.append("")

    total_errors = 0
    total_warnings = 0
    total_suggestions = 0

    for r in results:
        filepath = r["file"]
        filename = Path(filepath).name
        lines.append(f"### {filename}")
        lines.append(f"**评分**: {r['score']}/10 | 导入: {r['imports_found']} 个 ({r['imports_broken']} 失败)")
        lines.append("")

        severity_order = {"error": "严重问题 (Must Fix)", "warning": "警告 (Should Fix)",
                          "suggestion": "建议 (Nice to Have)", "info": "提示"}
        by_severity = {}
        for f in r["findings"]:
            by_severity.setdefault(f["severity"], []).append(f)

        for sev in ["error", "warning", "suggestion", "info"]:
            items = by_severity.get(sev, [])
            if not items:
                continue
            lines.append(f"**{severity_order[sev]}** ({len(items)} 项)")
            for item in items:
                loc = f"L{item['line']}" if item["line"] > 0 else ""
                lines.append(f"- [{item['type']}] {loc}: {item['message']}")
                if item.get("fix"):
                    lines.append(f"  → 修复: {item['fix']}")
            lines.append("")

        total_errors += r["stats"].get("error", 0)
        total_warnings += r["stats"].get("warning", 0)
        total_suggestions += r["stats"].get("suggestion", 0)

    lines.append("---")
    lines.append(f"**总计**: {total_errors} 错误 · {total_warnings} 警告 · {total_suggestions} 建议")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="实验代码审阅")
    parser.add_argument("--file", required=True, help="目标 Python 文件")
    parser.add_argument("--verify", action="store_true", help="尝试验证导入模块是否存在")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式")
    parser.add_argument("--suggest-fix", action="store_true", help="输出修复建议")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    if not os.path.isfile(args.file):
        logger.error("文件不存在: %s", args.file)
        sys.exit(1)

    result = review_file(args.file, verify_modules=args.verify)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        report = format_report([result])
        print(report)

    if args.suggest_fix:
        print("\n## 自动修复建议")
        for f in result["findings"]:
            if f.get("fix") and f["severity"] in ("error", "warning"):
                print(f"- L{f['line']}: {f['fix']}")


if __name__ == "__main__":
    main()
