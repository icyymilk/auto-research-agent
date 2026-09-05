# KCD-RACO CPU 微型实验

验证 pairwise-DPO 梯度的 kernel conflict decomposition：

$$
G=JA,\qquad H=G^\top G=A^\top(J^\top J)A.
$$

实验不训练语言模型，只检查研究 Idea 的代数恒等式、标签冲突代理的失效和低秩 kernel 对 RACO 方向的保真度。

运行：

```bash
/Users/cyx/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 \
  experiments/kcd_raco_micro/run.py \
  --config experiments/kcd_raco_micro/config.yaml \
  --output experiments/kcd_raco_micro/results.json
```

`config.yaml` 使用 JSON-compatible YAML，因此脚本只需要 Python 标准库和 NumPy。

结果不能证明真实 LLM wall-clock 加速。它只回答：分解是否精确、数据标签能否替代模型几何、低秩近似在何种谱结构下值得继续。
