# 自动科研助手 — 系统汇总文档

**生成日期**: 2026-05-12
**Git 仓库**: `/Users/cyx/Downloads/GIT仓库/自动论文助手/`
**版本**: 3 次提交 (7732e9e → 77447ae → 44ef5a2)

---

## 一、系统架构

```
本地 macOS (M4)                          AutoDL 云服务器 (A100/H800)
═══════════════                          ════════════════════════════

Claude Code (REPL)
    │
    ├─ /research-orchestrator  ← 主入口
    │
    ├─ Phase 1: paper-discover   → arXiv + Semantic Scholar 搜索
    ├─ Phase 2: paper-analyze    → 深度分析（既有 skill）
    ├─ Phase 3: idea-generate    → 创意生成 + 引言草稿
    ├─ Phase 4: experiment-runner → GPU 检测 + 实验设计
    │           code-review      → 代码审阅门禁 ──┐
    ├─ Phase 5: paper-write      → 论文写作         │
    └─ Phase 6: research-dashboard → 可视化看板     │
                                                    │
    ┌───────────────────────────────────────────────┘
    │  git push 实验代码到云
    ▼
AutoDL 服务器:
    autodl/init.sh        → 一键初始化环境
    autodl/run_experiment.sh → 带代码审阅的实验执行
```

## 二、Skill 清单（7 个自定义 + 7 个既有 = 14 个）

### 自定义 Skill

| # | Skill | 触发词 | 脚本 | 行数 | 状态 |
|---|-------|--------|------|------|------|
| 1 | `research-orchestrator` | "今天有什么新论文""研究进度" | 无（纯协调） | 168 | 就绪 |
| 2 | `paper-discover` | "搜索新论文""发现论文" | `write_discovered.py` | 428 | 就绪 |
| 3 | `idea-generate` | "生成idea""改进思路""创意" | `scan_papers.py` + `write_idea.py` | 123+218 | 就绪 |
| 4 | `experiment-runner` | "跑实验""检查GPU""训练" | `gpu_check.py` | 198 | 就绪 |
| 5 | `code-review` | "review代码""检查代码""审阅" | `check_imports.py` | 376 | 就绪 |
| 6 | `research-dashboard` | "看板""dashboard""统计" | `generate_dashboard.py` | 356 | 就绪 |
| 7 | `paper-write` | "写论文""LaTeX""论文大纲" | `gather_sources.py` | 147 | 就绪 |

### 既有 Skill（系统预装/市场安装）

`paper-analyze`, `paper-search`, `extract-paper-images`, `start-my-day`, `claude-api`, `skill-creator`, `karpathy-guidelines`

## 三、部署脚本（AutoDL）

| 文件 | 行数 | 功能 |
|------|------|------|
| `autodl/init.sh` | 156 | 一键初始化：系统检测、环境变量、克隆仓库、安装 Skill、Python 依赖、Claude Code |
| `autodl/run_experiment.sh` | 103 | 实验执行：代码审阅门禁 → GPU 设置 → 依赖安装 → 后台训练 → 状态更新 |

### 使用方式

```bash
# 在 AutoDL 服务器上
bash autodl/init.sh --git-url <repo-url>
source ~/.zshrc
bash autodl/run_experiment.sh --exp kv_dpo --gpu 0 --background
```

## 四、代码审阅结果

**审阅工具**: `code-review/check_imports.py`
**审阅范围**: 全部 7 个 Python 脚本
**检测维度**: API 幻觉（15+ 已知模式）、导入验证、硬编码路径、训练循环逻辑、可复现性

| 文件 | 导入数 | 失败 | 评分 | 错误 | 警告 | 建议 |
|------|--------|------|------|------|------|------|
| `code-review/check_imports.py` | 10 | 0 | **10/10** | 0 | 0 | 2 |
| `experiment-runner/gpu_check.py` | 4 | 0 | **10/10** | 0 | 0 | 3 |
| `idea-generate/scan_papers.py` | 9 | 0 | **10/10** | 0 | 0 | 2 |
| `idea-generate/write_idea.py` | 9 | 0 | **10/10** | 0 | 0 | 2 |
| `paper-discover/write_discovered.py` | 10 | 0 | **10/10** | 0 | 0 | 2 |
| `paper-write/gather_sources.py` | 8 | 0 | **10/10** | 0 | 0 | 2 |
| `research-dashboard/generate_dashboard.py` | 11 | 0 | **10/10** | 0 | 0 | 2 |

**结论**: 全部 7 个脚本满分通过。建议项均为"添加随机种子/超参数管理"（非训练脚本无需关注）。

## 五、Obsidian Vault 数据结构

```
$OBSIDIAN_VAULT_PATH/
├── 10_Daily/                          # 每日论文发现摘要
├── 20_Research/Papers/{domain}/       # 12篇论文笔记 (全部 analyzed)
├── 30_Ideas/                          # 3个创意 (KV-DPO, CSFT, IDSI, 全部 draft)
├── experiments/                       # 实验目录（待填充）
├── papers_writing/                    # 论文写作输出（待生成）
└── 99_System/Config/
    ├── research_interests.yaml
    └── research_interests_llm_post_training.yaml
```

## 六、统计总览

| 类别 | 数量 |
|------|------|
| 自定义 Skill | 7 个 |
| Python 脚本 | 7 个 (1846 行) |
| Shell 脚本 | 2 个 (259 行) |
| SKILL.md 文档 | 7 个 (1106 行) |
| 论文（已分析） | 12 篇 (大模型) |
| 研究创意 | 3 条 (draft) |
| 运行中实验 | 0 |
| Git 提交 | 3 次 |
| Code review 评分 | 全部 10/10 |

## 七、完整研究管线

```
发现 → 分析 → 创意 → 审阅 → 实验 → 写作 → 看板
  │      │      │       │      │      │      │
  │      │      │       │      │      │      └─ research-dashboard
  │      │      │       │      │      └─ paper-write
  │      │      │       │      └─ experiment-runner
  │      │      │       └─ code-review (门禁)
  │      │      └─ idea-generate
  │      └─ paper-analyze (既有)
  └─ paper-discover
```

## 八、待办

- [ ] `paper-write` 端到端测试（用现有 3 个创意写一篇论文）
- [ ] AutoDL 服务器实际部署测试
- [ ] CronCreate 每日自动化（论文发现 + 分析 + 创意全流程）
- [ ] Vault 数据与 git 仓库双向同步方案
