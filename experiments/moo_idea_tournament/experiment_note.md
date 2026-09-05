# 实验运行记录

日期：2026-09-05

## 命令

```bash
python -m py_compile experiments/moo_idea_tournament/run.py experiments/moo_idea_tournament/verify.py
python experiments/moo_idea_tournament/run.py
python experiments/moo_idea_tournament/verify.py
```

## 验证

- 统计结果固定 seed 双重运行一致；仅 wall-clock 字段允许变化。
- CAM 在代理相关度 0.8 时准确率为 96.88%，但低于系数余弦基线 100%，未通过强基线门槛。
- CABS 一轮平均梯度相对偏差小于 $10^{-12}$。
- SACR 已修正为原始目标梯度；主配置的风险调整效用仅略高于 always-RACO，最差目标改进反而更低。
- SACR 完成 4 个代理相关度 × 5 个成本惩罚的敏感性网格；零几何相关代理下仍因系数模式泄漏而有约 72% 分类准确率，但效用显著差于 RACO；相关代理也只有成本惩罚足够大时才转正。

## 结果解释

结果否定当前 CAM 的新增归因证据，也不能排除 SACR 的循环论证；同时否定 BS-RACO 作为独立高覆盖触发器，将 CABS 降级为工程基线。所有结果均为 CPU 合成实验，不含真实模型验收。
