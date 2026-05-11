---
name: research-dashboard
description: 科研看板，可视化展示研究进度、论文分布、创意管道和实验状态。从Obsidian vault扫描数据，生成包含图表和统计的交互式HTML看板。当用户说"研究看板""dashboard""查看进度""科研概览""统计一下"时触发。
allowed-tools: Read, Write, Bash
---

# Research Dashboard — 科研看板

从 vault 扫描数据，生成可视化 HTML 看板，一屏掌握研究全貌。

## 前置条件

```bash
if [ -z "$OBSIDIAN_VAULT_PATH" ]; then
    echo "错误: OBSIDIAN_VAULT_PATH 未设置"
    exit 1
fi
```

## 工作流程

### Step 1: 数据采集

```bash
python3 ~/.claude/skills/research-dashboard/scripts/generate_dashboard.py \
    --vault "$OBSIDIAN_VAULT_PATH" \
    --output /tmp/dashboard_data.json
```

采集以下数据：

1. **论文库统计**
   - 各领域论文数量（大模型/多模态/智能体/推理与规划/...）
   - 按 status 分布（discovered/analyzed）
   - 按时间分布（最近 7 天/30 天/全部）
   - 质量评分分布

2. **创意管道**
   - 各 problem_type 数量
   - 按 status 分布（draft/validated/in-experiment/abandoned）
   - 新颖性评分分布
   - 最近生成的创意

3. **实验追踪**（如有）
   - 运行中/已完成/失败的实验数量
   - GPU 资源使用情况

4. **活跃度趋势**
   - 最近 7 天新增论文
   - 最近 7 天分析论文
   - 最近 7 天生成创意

### Step 2: 生成 HTML 看板

```bash
python3 ~/.claude/skills/research-dashboard/scripts/generate_dashboard.py \
    --vault "$OBSIDIAN_VAULT_PATH" \
    --output "$OBSIDIAN_VAULT_PATH/研究看板.html"
```

生成的 HTML 看板包含以下面板：

#### 面板 1: 概览卡片（顶部）
- 论文总数
- 已分析数
- 创意总数
- 实验中

每个数字带环比变化（vs 上周）

#### 面板 2: 论文领域分布（柱状图）
- X 轴：领域
- Y 轴：论文数
- 颜色区分 status

#### 面板 3: 论文状态饼图
- discovered 占比
- analyzed 占比

#### 面板 4: 创意管道看板（Kanban）
- 按 status 分列：Draft → Validated → In Experiment → Done
- 每个创意卡片显示：标题、新颖性评分、来源论文数

#### 面板 5: 最近活动时间线
- 最近 10 项活动（发现/分析/创意生成/实验）

#### 面板 6: 每周活跃度趋势（折线图）
- 蓝色线：论文入库数
- 绿色线：分析数
- 橙色线：创意数

### Step 3: 打开看板

```bash
open "$OBSIDIAN_VAULT_PATH/研究看板.html"
```

### Step 4: 汇报摘要

看板生成后，向用户汇报关键数字和趋势：

```
## 研究看板概览 (2026-05-12)

| 指标 | 当前 | 较上周 |
|------|------|--------|
| 论文总数 | 12 | - |
| 已分析 | 12 | - |
| 创意 | 3 | +3 |
| 验证中 | 0 | - |

**领域 Top 3**: 大模型(10)、推理与规划(1)、世界模型(1)
**下一步建议**: 有 3 个创意待验证，可以在 M4 上先跑小规模消融实验
```

## 技术栈

- ECharts（CDN 加载，用于图表渲染）
- 纯静态 HTML + CSS + JS（无服务端依赖）
- 数据内嵌在 HTML 中（单文件可离线查看）

## 刷新机制

每次运行覆盖生成最新的 HTML 文件。用户可以随时 `open 研究看板.html` 查看。
