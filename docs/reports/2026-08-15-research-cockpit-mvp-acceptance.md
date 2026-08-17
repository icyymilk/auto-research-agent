# Research Cockpit MVP 验收报告

日期：2026-08-15  
分支：`codex/langgraph-research-cockpit-mvp`  
结论：MVP 纵向切片通过；真实 discovery、screening 和 Zotero/Vault 写入尚未接入

## 1. 验收范围

```text
自然语言 ResearchRequest
→ query plan interrupt
→ deterministic demo discovery
→ canonical Candidate Pool
→ screening interrupt
→ PaperClean promotion simulation preview
→ promotion interrupt
→ verified simulation receipt
```

MVP 目标是验证 LangGraph 总运行时、SQLite checkpoint、人工审批、artifact hash、安全恢复和 Research Cockpit 产品形态，不验证 SLR-Engine、ASReview 或真实 PaperClean 写入。

## 2. 自动化测试

执行：

```bash
conda run -n zotero-lit python -m pytest -q
```

结果：

```text
214 passed, 5 warnings in 1.75s
```

5 个 warning 均为既有 PyMuPDF/SWIG `__module__` DeprecationWarning。Research Cockpit 新增 11 个测试，覆盖严格 Pydantic 契约、候选/产物哈希、三个 interrupt、拒绝路径、SQLite graph 重建恢复、Flask API、stale approval 409 和前端 smoke。

## 3. 本地端到端与重启恢复

启动：

```bash
conda run -n zotero-lit python -m zotero_lit.research_app \
  --state-dir /tmp/paperclean-research-cockpit --port 8790
```

实际步骤：

1. 创建“Agent Evaluation、人工审批与长任务恢复”任务；停在 `query_approval`。
2. 批准检索范围；生成 4 篇 deterministic demo candidates，停在 `screening_approval`。
3. 关闭 Flask 进程；使用相同 state dir 重启。
4. 原 thread `research-b5797f5e77b3`、Candidate Pool、messages、artifact 与 interrupt 完整恢复。
5. 取消第 4 篇，确认 3/4；生成 3 add / 0 update / 0 conflict 的 simulation Diff。
6. 批准最终 promotion；得到 verified receipt：`simulated: 3`、`real_writes: 0`。

## 4. 视觉验收

在 1440×900 桌面视口检查三栏 Research Cockpit：任务侧栏、主研究流、Candidate Pool、运行轨迹、artifact hash 和 receipt 均可见；无水平溢出。首次验收发现进入 Candidate Pool 后显示 0/4，原因是前端选择集合未在审批响应后从 API state 重建；修复 `syncSelection()` 后复验为 4/4，并可取消单篇得到 3/4。

本地截图：

- `/tmp/paperclean-research-cockpit-candidate-pool.png`
- `/tmp/paperclean-research-cockpit-completed-top.png`

## 5. 安全结论

- demo discovery 不访问互联网；候选论文为明确的演示数据。
- promotion adapter 只生成 preview artifact，不导入 PaperClean 写模块。
- receipt 强制包含 `mode: simulation` 与 `real_writes: 0`。
- 审批绑定 `approval_id + artifact_hash`；stale hash 返回 HTTP 409。
- `.research-cockpit/` 已加入 `.gitignore`；SQLite thread 数据不进入 Git。

## 6. 尚未覆盖

- Agent Chat UI/AG-UI 协议兼容；当前是为快速验证产品形态而实现的独立 Flask/vanilla Cockpit。
- SLR-Engine、ASReview、OpenAlex/OpenReview/arXiv 的真实 adapter。
- PaperClean `preview/apply/rollback` 的真实 adapter 和隔离 Zotero collection/Vault 验收。
- 多进程并发、任务队列、后台 worker、流式 token/event transport。
