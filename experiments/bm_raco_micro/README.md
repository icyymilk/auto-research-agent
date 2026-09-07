# BM-RACO CPU 微型实验

本实验检验三件事：RACO 先裁后归一化是否造成修正比例泄漏；欧氏 CAGrad/RACO 方向交给固定 SPD 预条件器后是否仍保证实际加权下降；固定预算 BM-RACO 会付出多少代价，以及 PC-RACO 为消除 50%/90% metric-CAGrad dual optimality gap 至少需要多少系数预算。

它只使用 NumPy/CPU，不训练语言模型，也不把对角矩阵等同于完整 AdamW 动力学。它是机制与证伪实验，不主张 adaptive budget 已改善最终 LLM 效用。

```bash
uv run --no-project --with 'numpy==2.3.5' python experiments/bm_raco_micro/run.py
uv run --no-project --with 'numpy==2.3.5' python experiments/bm_raco_micro/verify.py
```

校验器比较固定 seed 下的数值载荷，并继续核对 NumPy 版本；Python 补丁版本、操作系统版本和耗时只作为环境记录，不作为数值结果是否过期的判据。
