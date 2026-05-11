---
name: code-review
description: 审阅实验代码，检测API幻觉、导入错误、硬编码路径、训练循环逻辑问题。确保实验代码可直接运行，无虚构的函数调用或不存在的库。当用户说"review代码""检查实验代码""审阅PR""代码有没有问题""检查一下这个脚本"时触发。
allowed-tools: Read, Write, Bash
---

# Code Review — 实验代码审阅

扫描实验代码，检测 5 类常见问题：API 幻觉、导入错误、路径问题、训练循环 bug、可复现性缺陷。

## 审阅流程

### Step 1: 确定审阅范围

从用户指令中确定审阅对象：
- 指定文件/目录
- 最近的实验结果目录（`experiments/`）
- 所有 `.py` 文件

```bash
find experiments/ -name "*.py" -type f
```

### Step 2: 五维度检查

对每个 Python 文件进行以下检查：

#### 检查 1: API 幻觉检测

扫描代码中的所有 `import` 语句和函数调用，验证其是否真实存在：

```bash
python3 ~/.claude/skills/code-review/scripts/check_imports.py --file TARGET.py
```

核心检测逻辑：
- 提取所有 `import X` 和 `from X import Y`
- 尝试在环境中导入，标记失败的
- 提取所有 `module.method()` 调用
- 检查 method 是否在 module 中存在
- 常见幻觉模式：`model.forward_hidden()` / `tokenizer.encode_prompt()` / `torch.optimize()`

检查清单：
1. `transformers.Trainer` 的正确参数名（`args=` 不是 `training_args=`）
2. `datasets.load_dataset` 的正确参数
3. `peft.LoraConfig` 的字段名（`r=`, `lora_alpha=` 不是 `rank=`, `alpha=`）
4. `wandb.init` 的参数（`project=` 不是 `project_name=`）
5. `torch.save` / `torch.load` 参数

#### 检查 2: 导入验证

```python
# 错误示例（幻觉）
from transformers import LLamaTokenizer  # 不存在，正确是 LlamaTokenizer

# 错误示例
import torhc  # typo

# 错误示例
from datasets import load_metric  # 已废弃，正确是 evaluate.load
```

#### 检查 3: 路径问题

扫描硬编码路径：
```bash
grep -nE "(/home/|/Users/|/data/|/mnt/|C:\\\\)" TARGET.py
```

标记需要修改为相对路径或配置化路径的硬编码。

#### 检查 4: 训练循环逻辑

检查训练脚本的关键逻辑：

1. **model.train() / model.eval() 切换**：eval 时是否正确切换
2. **optimizer.zero_grad() 位置**：是否正确清零梯度
3. **loss.backward() + optimizer.step() 顺序**
4. **梯度累积逻辑**：多步累积时 loss 是否除以累积步数
5. **学习率调度器 step 时机**：per-batch vs per-epoch
6. **混合精度训练**：`autocast` / `GradScaler` 使用是否正确
7. **DataLoader 设置**：`num_workers`, `pin_memory`, `shuffle`
8. **checkpoint 保存/加载**：`state_dict` 和 `optimizer_state` 是否都保存

#### 检查 5: 可复现性

1. `random.seed()` / `np.random.seed()` / `torch.manual_seed()` 是否设置
2. `torch.backends.cudnn.deterministic` 是否启用
3. 数据集版本/切分是否固定
4. 超参数是否记录（config.yaml / argparse）
5. 依赖版本是否记录（requirements.txt）

### Step 3: 生成审阅报告

报告格式：

```markdown
## 代码审阅报告

**文件**: experiments/kv_dpo/train.py
**审阅时间**: 2026-05-12

### 严重问题 (Must Fix)
- [幻觉] L15: `from transformers import LLamaTokenizer` → 应为 `LlamaTokenizer`
- [逻辑] L87: `optimizer.step()` 在 `loss.backward()` 之前调用

### 警告 (Should Fix)
- [路径] L23: 硬编码路径 `/home/user/data/`
- [导入] L8: `from datasets import load_metric` 已废弃，使用 `evaluate.load`

### 建议 (Nice to Have)
- [复现] 未设置 `torch.manual_seed()`
- [性能] DataLoader `num_workers=0`，建议设为 4

### 总体评分: 6/10
```

### Step 4: 自动修复（可选）

对于确定的幻觉问题（typo、错误 API 名），自动生成 fix diff：

```bash
# 生成修复建议但不自动应用（除非用户要求）
python3 ~/.claude/skills/code-review/scripts/check_imports.py --file TARGET.py --suggest-fix
```

## 常见幻觉模式库

基于 LLM 生成代码的已知幻觉，重点关注：

| 幻觉模式 | 正确写法 | 类别 |
|---------|---------|------|
| `LlamaTokenizer` | `LlamaTokenizer` (注意大小写) | Typo |
| `AutoModelForCausalLM.from_pretrained(..., device_map="auto")` | 正确，但要确认 | OK |
| `trainer.train(training_args=args)` | `trainer.train()` (args 已在构造函数传入) | API |
| `peft_config = LoraConfig(rank=8)` | `LoraConfig(r=8)` | API |
| `tokenizer.encode_prompt(prompt)` | `tokenizer(prompt, return_tensors="pt")` | 幻觉 |
| `model.generate_text(input)` | `model.generate(**input)` | 幻觉 |
| `torch.cuda.amp.autocast()` | `torch.amp.autocast('cuda')` | API |
| `wandb.log({"loss": loss})` 在 no_grad 内 | 需要确保 loss.item() | 逻辑 |
