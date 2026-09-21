# PaperClean

PaperClean 是本地优先的 Zotero / Obsidian 文献整理工具。它负责保真读取、去重、证据化规范、本地 Zotero 入库和 Obsidian 投影；具体研究课题材料由相邻的 `ResearchTopics` 仓库管理。

## 当前边界

- Zotero 读取：官方 loopback Local API，默认 `users/0`。
- Zotero 写入：唯一入口是 `paperclean-local-ingest`，通过本机 `127.0.0.1:23119/paperclean-bridge` 写用户库。
- PDF：只允许 `linked_file`，必须位于 `/Users/cyx/Documents/ZoteroLinkedPapers`，不上传 Zotero Storage。
- 凭据：Zotero 本地导入不需要 API key，不读取 `ZOTERO_API_KEY` 或 `ZOTERO_LOCAL_API_KEY`。`.env` 只用于可选的 DeepSeek 增强。
- 旧 Web API writer、promotion/authorization/curation 写入栈已退役，不再作为兼容入口。

Zotero 若自身开启了数据同步，本地修改的元数据可能之后由 Zotero 同步；链接 PDF 的文件本体不会被上传。当前 bridge 1.0.1 已在 Zotero 10.0.3 验证，manifest 支持 Zotero 7–10。

## 导入流程

```text
批次 JSON
  → preview：读本地库，按 DOI → arXiv → 去前缀标题+首作者去重
  → policy：校验集合、标题格式、PDF 根目录/魔数/哈希
  → apply：仅调用本地窄权限 bridge
  → verify：按本批 parent/attachment keys 定向核验
```

标题统一为 `【YEAR VENUE】原标题`。未核实会议/期刊时使用 `arXiv`。默认目标集合是 `多目标优化问题`。已有条目只补空字段；只有当 preview 记录了预期旧标题时，apply 才能更新受管理的年份/会议前缀。

### 1. 安装本地 bridge

```bash
conda run -n zotero-lit python -m pip install -e .
conda run -n zotero-lit python scripts/build_zotero_bridge.py \
  --out /tmp/paperclean-local-bridge.xpi
```

在 Zotero 的「工具 → 插件」中从文件安装 XPI，然后重启 Zotero。必须在重启后验证（只验证热安装不够）：

```bash
conda run -n zotero-lit paperclean-local-ingest status
```

### 2. 准备批次

```json
{
  "schema_version": "paperclean.local-ingest-input.v1",
  "collection": "多目标优化问题",
  "linked_root": "/Users/cyx/Documents/ZoteroLinkedPapers",
  "papers": [
    {
      "paper_id": "moon-2024",
      "title": "MOON: ...",
      "year": 2024,
      "venue": "ICML",
      "publication_status": "conference",
      "doi": "10.1234/example",
      "creators": [{"given": "A.", "family": "Author"}],
      "pdf_path": "/Users/cyx/Documents/ZoteroLinkedPapers/moon-2024.pdf"
    }
  ]
}
```

### 3. Preview → Apply → Verify

```bash
conda run -n zotero-lit paperclean-local-ingest preview \
  --input batch.json --out plan.json

conda run -n zotero-lit paperclean-local-ingest apply \
  --plan plan.json \
  --approved-hash <plan.json 中的 artifact_hash> \
  --out receipt.json

conda run -n zotero-lit paperclean-local-ingest verify \
  --plan plan.json --receipt receipt.json --out verify.json
```

apply 会重算当前计划并核对 hash，防止 preview 后文库或输入变化。冲突项保持零写入并标记 `conflict`；批内其他独立安全项可继续。

## 其他主入口

```bash
# 安装与测试
conda env create -f environment.yml
conda run -n zotero-lit python -m pip install -e .
conda run -n zotero-lit python -m pytest

# 读 Zotero 本地库并生成规范产物
conda run -n zotero-lit python -m zotero_lit.build --local --out dist_real

# Obsidian 预览/写入
conda run -n zotero-lit python -m zotero_lit.obsidian_sync \
  dist_real/records.normalized.json --vault "/path/to/Vault"
conda run -n zotero-lit python -m zotero_lit.obsidian_sync \
  dist_real/records.normalized.json --vault "/path/to/Vault" --apply

# 只读能力和健康检查
conda run -n zotero-lit paperclean capabilities
conda run -n zotero-lit paperclean health --vault "/path/to/Vault"
```

## 代码布局

```text
src/zotero_lit/local_ingest.py          # 唯一 Zotero 写入 CLI
zotero-plugin/paperclean-bridge/        # 窄权限 Zotero 本地扩展
scripts/build_zotero_bridge.py           # 可重现 XPI 构建
src/zotero_lit/zotero_local.py           # Zotero Local API 只读 adapter
src/zotero_lit/agent_api/                # 只读 facade：health/library/identity
src/zotero_lit/obsidian/                 # Vault 导出、Diff 和人工区保护
plugins/paperclean-research-workbench/   # Codex 工作流 Skill
tests/                                  # 单元/契约/打包测试
```

具体输入契约、不变量和故障处理见 [research-workbench Skill](plugins/paperclean-research-workbench/skills/research-workbench/SKILL.md)。当前交接见 [HANDOFF.md](HANDOFF.md)，实施决策见 [D059](docs/decisions.jsonl)。

## 不变量

- 缺失保持缺失，不编造 DOI、作者、会议或 PDF。
- 元数据、本地管理信息和 evidence 分层，建议不覆盖已有事实。
- 不直接写 Zotero SQLite，不使用远程 Web API，不提供通用 JavaScript eval 或删除端点。
- 新近相关论文默认归入 `多目标优化问题`；疑似重复或 DOI 冲突不自动合并。
