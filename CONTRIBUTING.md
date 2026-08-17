# 开发与 Git 工作流

## 分支职责

- `main`：稳定、可发布分支，只接受通过完整测试的变更。
- `feat/<scope>`：新功能和新阶段开发。
- `fix/<scope>`：普通缺陷修复。
- `hotfix/<scope>`：从稳定版本紧急修复，完成后回合并 `main`。

不要直接在 `main` 上开发新阶段。开始功能前从最新 `main` 创建 `feat/*` 分支。

## 提交要求

- 一次提交只表达一个可审查目的。
- 推荐使用 `feat:`、`fix:`、`docs:`、`test:`、`refactor:`、`chore:` 前缀。
- 不提交 `archives/`（含冻结的 `我的文库.csv` 回归基线）、API key、真实 Vault、`.env` 或 `dist_*`。
- 不通过修改测试断言来掩盖实现错误。

## 合并门槛

合并到 `main` 前必须运行：

```bash
conda run -n zotero-lit python -m pytest
conda run -n zotero-lit python -m compileall -q src
git diff --check
```

涉及 Obsidian 同步时还必须验证：

- dry-run 不写入；
- 人工区域得到保留；
- conflict 时整轮零写入；
- stale 文件不被删除；
- Canvas 文件引用有效。

## 发布

1. 更新 `CHANGELOG.md`。
2. 更新 `pyproject.toml` 版本。
3. 在 `main` 运行完整验证。
4. 创建版本提交。
5. 创建 annotated tag，例如 `v1.0.0`。
6. 从该稳定点创建下一阶段 `feat/*` 分支。
