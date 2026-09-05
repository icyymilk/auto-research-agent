# 多目标无奖励对齐四 Idea 候选赛

该实验用纯 NumPy 合成任务检验四个候选：行内—跨行冲突交互、bootstrap 稳定触发、分层 batch 调度和交互路由。结果否定了当前 CAM 的新增归因证据，也不能排除 SACR 的循环论证；它不训练语言模型，不构成真实 Pareto front 或 GPU 成本证据。

运行：

```bash
python experiments/moo_idea_tournament/run.py
```

配置保存在 `config.json`，原始结果写入 `results.json`。同一配置与随机种子应得到一致的统计字段；运行时间字段允许变化。
