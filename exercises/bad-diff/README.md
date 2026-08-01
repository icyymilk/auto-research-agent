# Bad Diff 练习:Zotero CSV Pipeline

这个练习用于第三讲的 Diff Review 环节。目标不是运行 patch, 而是训练学生只看 Diff 就能发现 AI 风格的表面修复。

## 场景

AI 被要求“让 CSV 导入测试通过”。它提交了一个看起来很小的 patch, 声称:

```text
已修复 DOI 校验、缺 PDF warning 和 CSV 字段映射。
```

请学生审查 `patch.diff`, 回答:

1. 哪些改动是硬编码?
2. 哪些改动是表面修复?
3. 哪些改动削弱了测试?
4. 你会增加什么输入或断言来戳穿它?

## 参考答案

- `normalize_doi` 针对 `IXSDVC7A` 直接返回固定 DOI, 属于硬编码。
- `validate_record` 删除缺 PDF warning, 属于隐藏问题而不是修复问题。
- `test_csv_loader.py` 把具体 DOI 断言改成“字段存在即可”, 属于削弱测试。
- 戳穿方式:换一行真实 CSV、保留缺 PDF 样例、断言 DOI 必须等于输入列中的 DOI。

