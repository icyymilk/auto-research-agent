# 多目标四 Idea 探索、独立评审与 Obsidian 验收

日期：2026-09-05  
结论：通过；通过的是否定性探索与边界收敛，不是算法有效性

## 产物

- 4 张 Idea 卡：CAM-DPO、BS-RACO、CABS-DPO、SACR-DPO。
- 统一纯 NumPy 实验：配置、脚本、原始 JSON、验证器和运行记录。
- 综合实验报告与独立评审/修订回执。
- Obsidian 专题索引与 YAML 语义图谱关系更新。

## 复现与自动化

- `python -m py_compile` 通过。
- 固定 seed 两次运行的非计时统计逐值一致。
- 验证器同时核对仓库 `results.json` 未过期、CAM 不超过强系数基线、BS 高不确定率、CABS 误差改善/整轮无偏，以及 SACR 零成本惩罚下不胜 RACO。
- 项目全量测试：341 passed，5 个既有 SWIG DeprecationWarning。

## 独立评审

- 首轮：Major Revision，发现 CAM 强基线缺失/不变性失败、SACR 循环论证与非原始梯度基线。
- 二轮：Minor Revision，要求统一标题、评分、入口措辞和验证断言。
- 最终：Pass；仅认可否定性合成实验结论，不认可算法有效或确认性训练资格。

## Obsidian

- graph-only preview：add 11 / update 7 / skip 66 / conflict 0 / stale 0。
- apply 与 preview 一致；新增 4 个专题 Idea、2 个专题实验/评审文档及对应图谱来源/实体节点。
- 独立复审后修正三条过强因果措辞，第二次 apply 为 update 4 / skip 80 / conflict 0。
- 两个版本化专题索引已同步。
- 二次 dry-run：skip 84 / add 0 / update 0 / conflict 0 / stale 0。
- 当前图谱：19 documents / 65 entities / 85 relations / 84 notes。
- 本轮未修改 Zotero。

## 研究结论

- CAM 当前被 coefficient-only 100% 基线击败，且行内/跨行分解不满足样本拆分不变性。
- SACR 使用原始梯度后，只有手工成本惩罚足够大时略优于 always-RACO；生成器—策略循环论证未解。
- BS-RACO 的稳定门误报很低，但 90%–92% case 不确定，淘汰为独立训练触发器。
- CABS 将 batch 梯度方差降低 20%，但使用 oracle strata 且最近邻重叠高，只作工程基线。

## 下一步门槛

只允许进行不训练或极短的一步真实 autograd instrumentation smoke test：重做正交 2×2 干预、验证复制/拆分/重排不变性、加入 label-only/proxy-only/shuffled-proxy，并用正式 DPOC 与官方 RACO raw-gradient 实现比较。未过这些门槛前不启动确认性训练。
