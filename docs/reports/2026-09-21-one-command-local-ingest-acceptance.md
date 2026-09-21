# Zotero 一键本地入库验收

日期：2026-09-21

## 在验证什么

验证日常 Zotero 入库可以由一条命令完成，而不把 plan、artifact hash、apply 和 verify 的底层细节暴露给用户；同时确认内部仍保留写前重读、冲突零写入、linked PDF 和精确 key 核验。

## 怎么做

使用已验收的 MOA 真实条目和 linked PDF 执行：

```bash
paperclean-local-ingest ingest \
  --input /tmp/paperclean-e2e-moa.json \
  --artifacts /tmp/paperclean-one-command-e2e
```

该输入对应父条目 `NU3987TP`、附件 `TF6WQD54` 和集合 `BGF4D8T9`。命令内部生成 plan，apply 阶段重新读取文库并核对同一 artifact hash，随后按返回 keys verify。

## 观察到什么

- 状态 `ok`，transport 为 `LOCAL_BRIDGE`，`api_key_required=false`。
- created=0、reused=0、skipped=1、conflicts=0、failed=0。
- linked PDF=1，verify=1/1，failures 为空。
- 内部 plan/receipt/verify 均写入独立临时证据目录。
- 内部计时 8.569 秒，外部 wall time 8.82 秒；此前四条独立命令的同类只读/skip 基准合计约 11 秒。
- 没有创建新父条目或附件，证明一键路径对已完成批次保持幂等。
- 最终全量自动化回归为 285 passed；Python compileall、JavaScript 语法、Skill 校验和 diff 检查均通过。

## 能说明什么／不能说明什么

该结果证明一键入口能在当前 Zotero 10.0.3 + Bridge 1.0.1 环境中隐藏人工 preview/hash 操作，同时保留完整证据和写后核验。它没有删除底层 preview/apply/verify API；这些接口仍用于冲突、stale、歧义结果和专项审计。

本次真实试运行命中 `skip`，因此验证了真实文库读取、写前重读和精确核验，但没有再次创建一个新的真实父条目。新建、复用、冲突和验证失败分支由自动化测试覆盖。

## 结论

日常入口改为 `paperclean-local-ingest ingest --input <batch.json>`。显式 preview 不再是用户必须执行的步骤，但内部计划与安全检查继续存在。
