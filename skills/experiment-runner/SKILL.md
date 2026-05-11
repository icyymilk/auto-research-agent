---
name: experiment-runner
description: GPU资源检测、实验设计、训练执行和结果追踪。检查本地GPU/云GPU资源，从创意库读取实验方案，生成训练脚本，执行实验并追踪结果。当用户说"跑实验""做实验""验证这个idea""训练模型""租GPU""检查GPU"时触发。
allowed-tools: Read, Write, Bash, TaskCreate, TaskUpdate, CronCreate
---

# Experiment Runner — GPU 检测 + 实验执行

从创意库读取实验方案，检查可用 GPU 资源，执行训练，追踪结果。

## 前置条件

```bash
if [ -z "$OBSIDIAN_VAULT_PATH" ]; then
    echo "错误: OBSIDIAN_VAULT_PATH 未设置"
    exit 1
fi
```

## 工作流程

### Phase 1: 硬件检测

运行 GPU 检测脚本：

```bash
python3 ~/.claude/skills/experiment-runner/scripts/gpu_check.py
```

输出：GPU 类型、显存、CUDA/MPS/无、是否满足实验需求。

返回格式：
```json
{
  "has_gpu": true/false,
  "gpu_type": "NVIDIA A100 / Apple M4 MPS / None",
  "vram_gb": 24,
  "cuda_available": true/false,
  "mps_available": true/false,
  "recommendation": "local" / "cloud" / "unavailable",
  "cloud_options": ["AutoDL", "恒源云", "Lambda Labs"]
}
```

### Phase 2: 读取实验方案

从 `30_Ideas/` 中读取待实验的创意：

```bash
python3 ~/.claude/skills/idea-generate/scripts/scan_papers.py \
    --vault "$OBSIDIAN_VAULT_PATH" \
    --output /tmp/ideas_for_experiment.json
```

用户也可以指定具体的 idea 名称。

从 idea 笔记中提取：
- 技术路线（算法、模型、数据集）
- 可行性评估（GPU 需求、实现难度、预期周期）
- 实验设计（baseline、评估指标、消融实验）

### Phase 3: 实验设计

根据硬件检测 + idea 方案，设计可执行的实验：

1. **确定实验规模**
   - 有本地 GPU（MPS）→ 小规模验证实验（LoRA 微调 1B 以下模型）
   - 无本地 GPU → 生成云 GPU 完整实验脚本
   - 用户指定云 GPU → 生成对应配置的脚本

2. **生成实验文件**
   ```
   experiments/{experiment_name}/
   ├── config.yaml       # 超参数配置
   ├── train.py          # 训练脚本
   ├── eval.py           # 评估脚本
   ├── requirements.txt  # 依赖
   └── README.md         # 实验说明
   ```

3. **训练脚本模板要求**
   - 使用 HuggingFace transformers / PEFT 库
   - 支持 MPS / CUDA 自动检测
   - WandB 日志记录
   - 断点续训支持
   - 显式 import 所有依赖（避免幻觉）

### Phase 4: 代码审阅

在运行实验前，自动触发代码审阅：

```bash
# 调用 code-review skill 检查实验代码
```

检查项：
- 所有 import 是否真实存在
- API 调用是否正确（无幻觉方法名）
- 路径是否可写（无硬编码绝对路径）
- 训练循环逻辑是否完整
- 评估指标计算是否正确

### Phase 5: 执行实验

**本地执行**（MPS / 小规模 CUDA）：
```bash
cd experiments/{experiment_name}/
pip install -r requirements.txt
python train.py --config config.yaml 2>&1 | tee train.log
```

**云 GPU 执行**（生成提交脚本）：
- AutoDL：生成 `autodl_run.sh`
- 用户手动上传并执行

### Phase 6: 结果追踪

实验完成后，将结果写入 vault：

```
experiments/{experiment_name}/
├── results.json        # 评估指标
├── train.log           # 训练日志
└── experiment_note.md  # 自动生成的实验报告
```

实验报告模板：
```markdown
---
date: "YYYY-MM-DD"
experiment_id: "exp-XXX"
source_idea: "idea标题"
gpu: "Apple M4 MPS"
status: "running/completed/failed"
started: "YYYY-MM-DD"
completed: "YYYY-MM-DD"
metrics: {"accuracy": ..., "loss": ...}
---

# 实验: {experiment_name}

## 配置
- 模型: ...
- 数据集: ...
- ...
```

更新创意状态：
- idea `status: draft` → `status: in-experiment`
- 实验完成后 → `status: validated` 或根据结果调整

更新 memory：
```
研究进度: 实验追踪
- {experiment_name}: [completed, GPU: M4, 耗时: 2h, accuracy: 0.85]
```

## 对小规模实验的对策

M4 芯片上可以做的有价值实验：

| 实验类型 | 可行性 | 示例 |
|----------|--------|------|
| LoRA 微调 1B 以下模型 | 可行 | Qwen2-0.5B / SmolLM2 |
| 推理评测 | 可行 | GSM8K / MMLU 子集 |
| 消融实验 | 可行 | 小模型 + 小数据集 |
| 对比分析 | 可行 | 多个 7B 模型推理（量化后） |
| 预训练 | 不可行 | 需云 GPU |
| 全量微调 7B+ | 不可行 | 需云 GPU |

对于需要云 GPU 的实验，生成完整的提交脚本和运行说明，用户一键上云。
