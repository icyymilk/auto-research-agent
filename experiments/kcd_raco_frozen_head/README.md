# KCD-RACO 冻结特征头微型实验

用冻结的非线性特征提取器和可训练线性偏好头模拟 LoRA/last-layer DPO，回答两个问题：

1. $G=JA$ 在一个非线性输入、线性可训练头上是否由有限差分独立验证；
2. 直接计算目标梯度 Gram、显式 response-pair kernel、随机 sketch 和 oracle SVD 截断，谁更快、谁更准。

这是 CPU 算子级 pilot。所有方法都从已经物化的冻结特征 $F$ 与 DPO 系数 $A$ 开始，因此没有测量“省掉多个 Transformer backward”的核心收益，也不代表 GPU 显存或端到端训练速度。v2 使用 3 个数据 seed × 3 个嵌套 sketch seed，随机交错算子计时顺序，并保存累计冲突计数与运行环境。

运行：

```bash
/Users/cyx/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 \
  experiments/kcd_raco_frozen_head/run.py \
  --config experiments/kcd_raco_frozen_head/config.json \
  --output experiments/kcd_raco_frozen_head/results.json
```
