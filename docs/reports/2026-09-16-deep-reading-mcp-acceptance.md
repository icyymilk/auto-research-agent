# 深读来源与 MCP 薄适配验收

日期：2026-09-16

## 结果

- 新增 `zotero_lit.deep_reading_sync`：按 ResearchTopics 来源目录生成受管 Obsidian 投影，使用 artifact hash 绑定 preview/apply，并提供精确 verify。
- 新增 PaperClean MCP stdio server，暴露 `paperclean_capabilities`、`paperclean_health`、`deep_reading_preview`、`deep_reading_apply`、`deep_reading_verify`。
- Plugin 升级为 v0.4.0，声明 `.mcp.json`；不增加持久服务或第二套事实状态。
- Skill 已写入三项持续规则：ResearchTopics 是深读权威来源；Zotero 记录已核实的发表状态、venue/year；PDF 默认使用本地持久链接，不上传 Zotero Storage。

## 自动化验证

- `tests/test_deep_reading_sync.py` 与 `tests/test_research_workbench_plugin.py`：5 passed。
- Plugin validator：passed。
- research-workbench 与 paper-analyze skill validator：passed。
- MCP 本地枚举五个工具成功。
- `paperclean-research-workbench@personal` v0.4.0 已安装并启用；新会话可加载 MCP 工具。

## 真实批次

来源：`ResearchTopics/topics/multi-objective-alignment/literature/zotero-deep-readings/2026-09-16/`。

- 16 篇来源笔记，其中 15 篇全文笔记已按 9 月 11 日基准升级为 `deep-reading-complete`，1 篇 GDO-DPO 保留摘要级。
- 45 张原图，每篇全文笔记覆盖方法／动机、主结果和消融／边界三类证据。
- Obsidian 定向 apply 后 verify：17 Markdown、45 assets，pending 0、mismatch 0。
- Zotero 16 条发表信息执行填空与追加式更新；完整读回见任务回执，不覆盖既有非空标题、作者、日期或 URL。

## 未扩大范围

本次不把全文分析、训练实验或 Zotero 通用写接口搬进 MCP。批量收录仍可使用既有 PaperClean CLI；MCP 只覆盖已经稳定且可结构化复用的读取与深读同步操作。

同步层的 artifact hash、pending 和 mismatch 只证明来源到 Vault 的搬运一致。内容质量由 `paper-analyze` 的覆盖矩阵、图表证据和旧稿回归门禁另行验收。

## 图片更新修复

调试发现一个资源使用 `.png` 扩展名但实际为 JPEG 字节；已转码为真实 PNG。同步层此前会把任何同名异哈希资产判为冲突，无法安全覆盖上一轮受管图片。现 `deep_reading_preview` 会返回目标旧哈希，`deep_reading_apply` 只有在调用方显式提交完全匹配的 `expected_target_hashes` 时才允许 `update`；目标在预览后被修改仍会拒绝。回归测试覆盖无授权拒绝、精确旧哈希更新和更新后定向核验。
