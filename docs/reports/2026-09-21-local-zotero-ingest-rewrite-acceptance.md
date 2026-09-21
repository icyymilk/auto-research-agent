# 本地 Zotero 导入重写验收

日期：2026-09-21

## 在验证什么

验证 PaperClean 已把 Zotero 写入收敛为单一本机链路，并满足以下约束：去重后写入用户本地文库；标题采用 `【YEAR VENUE】Title`；新近相关工作默认进入 `多目标优化问题`；PDF 只以 linked file 关联，不上传 Zotero Storage；流程不需要 Zotero API key；preview 后的计划只能按批准哈希 apply，最后按本批精确 keys 核验。

## 怎么做

- 安装并冷重启 Zotero 10.0.3，检查 PaperClean Local Bridge 1.0.1 的 `/ping`。
- 选取文库中已存在的 MOA 条目做复用路径验收，避免制造重复父条目。
- 将原 PDF 的副本放到固定根目录 `/Users/cyx/Documents/ZoteroLinkedPapers/paperclean-e2e-20260921/2512.09756v2.pdf`。
- 依次执行 `status → preview → apply → verify`，随后重启 Zotero，再执行 `status → verify → preview` 检查冷启动和幂等性。
- 运行完整 Python 测试、JavaScript 语法检查、diff 检查和两次确定性 XPI 构建。

## 观察到什么

- bridge 状态为 `ok`，版本 1.0.1，Zotero 版本 10.0.3，`api_key_required=false`。
- 目标集合 key 为 `BGF4D8T9`，复用父条目 key `NU3987TP`，新建 linked attachment key `TF6WQD54`。
- PDF SHA-256 为 `c5993d1b6ca828c08a0625d6bf4a8e828002b3300ccb2c30e50cedf461cf5a0a`；verify 从实际文件重新计算并匹配。
- apply 回执为 reused=1、failed=0；首次及 Zotero 冷重启后的 exact-key verify 均为 1/1。
- 冷重启后的再次 preview 返回 skip=1，并解析到同一附件 key、路径和哈希，没有创建重复附件。
- 两次 XPI 构建字节一致，SHA-256 为 `e20fd8281374f6833d15acc0af8106e0402cba6e857c89686a587bb372622cf8`。

## 能说明什么／不能说明什么

上述证据说明：当前 Zotero 10.0.3 环境中，本地 bridge 能在冷启动后复用已有论文、创建并识别持久目录中的 linked PDF，且重跑幂等；导入器没有使用远程 Web API 或文件上传端点。若用户启用了 Zotero 数据同步，父条目等元数据仍可能由 Zotero 自身同步，但 linked PDF 文件本体不由本流程上传。

该验收只覆盖一个真实复用条目，不代表所有论文元数据来源都已人工核实，也不证明未来 Zotero 大版本无需重新验收。新版本仍需重新执行热安装、冷重启、status、真实 linked-PDF 写入和 exact-key verify。

## 结论

本地导入重写通过当前验收。旧 Web API writer、promotion/authorization/curation 写入栈不再作为入口；遇到 bridge 不可达、集合不唯一、计划陈旧、身份冲突或 PDF 校验失败时必须零写入停止。
