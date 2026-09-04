# 多目标优化 Obsidian 专题目录迁移验收

日期：2026-09-04

## 结果

真实 Vault 已新增 `10_专题/多目标优化/`，包含专题首页、两篇综述、六篇论文精读、研究想法索引和实验设计索引。旧的多目标精读目录以及 `40 知识图谱/00 来源`中的两篇综述已消失，后续同步不会在旧位置重建。

## 真实迁移 Diff

- 图谱 apply：`move 2 / update 26 / skip 28 / conflict 0 / stale 0`。26 个 update 只是图谱实体中的综述来源 Wikilink 改指新路径。
- 六篇精读从 `20_Research/Papers/多目标优化问题/` 移到 `10_专题/多目标优化/20 论文精读/`。
- 新增 3 个版本化导航文档：专题首页、研究想法索引、实验设计索引。

## 内容保真与回退表

| 文件 | 旧相对路径 | 新相对路径 | SHA-256 |
|---|---|---|---|
| RACO | `20_Research/Papers/多目标优化问题/RACO.md` | `10_专题/多目标优化/20 论文精读/RACO.md` | `2a10311f996cc2a3c7964e763ed4f139ec6835829c7030926cc2684cde249812` |
| GAPO | `20_Research/Papers/多目标优化问题/GAPO.md` | `10_专题/多目标优化/20 论文精读/GAPO.md` | `1acd7056fa01927dc870dfce80dcd80aedec9443ff14b223fc3ef3e94581e0e7` |
| SIPO | `20_Research/Papers/多目标优化问题/SIPO.md` | `10_专题/多目标优化/20 论文精读/SIPO.md` | `790ba97607ba8e884ba016bd9448118ed0081189941d40338fef6695d8a4133e` |
| Reward Consistency | `20_Research/Papers/多目标优化问题/Reward Consistency.md` | `10_专题/多目标优化/20 论文精读/Reward Consistency.md` | `0e03752d4f9ad099379df7da0897b418cbb0f65835676da984eb363e40d7a3fc` |
| PAMA | `20_Research/Papers/多目标优化问题/PAMA.md` | `10_专题/多目标优化/20 论文精读/PAMA.md` | `e5d8381965b9d37fe600734927daee14b17d7a0f7f64de8a535f0d7dc3c25da9` |
| OrthAlign | `20_Research/Papers/多目标优化问题/OrthAlign.md` | `10_专题/多目标优化/20 论文精读/OrthAlign.md` | `3a74c9975b781616b131689189af7d8a98dc1e29e8efd54a9ff97d5d57693cc0` |

需要回退时，将上表六个文件逆向移动，移除三个导航文档，并撤销图谱配置中两个 `vault_path`，再执行 graph-only preview/apply/verify。

## 验证

- 六篇精读迁移前后 SHA-256 全部一致。
- 5 份图片 embed 对应的 `90 资源` 文件全部存在。
- 论文长标题 Wikilink 由精读笔记的 aliases 解析；专题首页的路径链接全部命中。
- graph-only 二次 dry-run：`skip 56`，其余动作全 0。
- 专题内 Markdown 路径链接、aliases 链接和图片 embed 扫描为 unresolved 0。
- 自动化全量回归：`341 passed, 5 warnings in 1.63s`；warning 均为已知 SWIG `DeprecationWarning`。

## 明确未处理

- Vault 根下的旧嵌套 `论文阅读/`目录体量大且包含大量旧图片与个人笔记，本轮按用户确认的范围保持不动。
- Zotero 本轮仅作为已有文献/PDF 来源，未修改任何条目、集合或附件。
