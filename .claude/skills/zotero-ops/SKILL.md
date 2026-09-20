---
name: zotero-ops
description: 维护 zotero-lit 的构建、配置、面板和单篇全文分析。批量收录、PDF 挂接或 Zotero/Obsidian 整理统一交给 research-workbench。
---

# zotero-ops（兼容入口）

本 Skill 只处理 PaperClean 的开发与运维。用户要求批量收录、查重、附件挂接或知识库整理时，转到 `research-workbench`；不要在这里复制其流程、授权规则或报告格式。

## 常用命令

```bash
# 测试
conda run -n zotero-lit python -m pytest

# Zotero Local API → 规范化产物
conda run -n zotero-lit python -m zotero_lit.build --local --out <out>

# 全库 Obsidian 同步；默认 preview，--apply 才写
conda run -n zotero-lit python -m zotero_lit.zotero_obsidian_sync --vault <vault> [--apply]

# 单篇全文分析；--run-api 才调用模型，--apply 才写 Vault
conda run -n zotero-lit python -m zotero_lit.paper_analyze --vault <vault> --zotero-key <KEY> [--run-api] [--apply]

# 本地面板
conda run -n zotero-lit python -m zotero_lit.panel --host 127.0.0.1 --port 8787
```

## 不变量

- `fact` 是 Zotero 事实；`management` 是本地管理字段；推断只进 evidence/suggestions。
- 默认 build 不联网。用户明确要求收录论文时，开放 PDF 获取由 `research-workbench` 的授权边界处理。
- Zotero/Vault 写入必须有显式用户意图和工具层 apply 参数；无需再追加一轮对话确认，但非空事实、人工区、永久删除和未决身份仍受保护。
- 不修改 `archives/我的文库.csv`；stale 不删除；conflict 时对应 Vault apply 零写入。
