# Zotero 一键本地入库计划

日期：2026-09-21

## 目标

把日常入库从用户可见的 `status → preview → apply → verify` 四条命令收敛为一条 `ingest` 命令，同时保留内部计划、写前重读、证据文件和精确 key 核验。

## 实现

1. 新增一键编排函数和 `paperclean-local-ingest ingest --input <batch.json>`。
2. 内部仍执行 plan → policy → write-time rebuild → apply → exact-key verify；用户不再复制 artifact hash。
3. 默认把 plan、receipt、verify 写入临时证据目录；`--artifacts` 可指定目录。
4. 标准输出只返回计数、冲突/失败和证据目录；保留旧命令作为高级诊断接口。
5. 更新 Research Workbench Skill，使日常收录只调用一键入口，冲突处理或审计时才使用显式 preview/apply/verify。

## 验收

- 一条命令产生 plan/receipt/verify 三份证据并返回紧凑摘要。
- apply 仍重新读取当前 Zotero 文库并拒绝 stale plan；不因隐藏 preview 而减少并发保护。
- conflict/failed/verify failure 返回非零退出码且不被成功计数掩盖。
- 旧 preview/apply/verify 兼容入口继续通过测试。
- 本机对现有 MOA 条目运行一键流程时为 skip、verify 1/1、无新增副作用。
