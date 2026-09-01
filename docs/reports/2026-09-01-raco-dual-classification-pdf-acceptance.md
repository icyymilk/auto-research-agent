# RACO 双重分类与本地 PDF 附件验收

日期：2026-09-01

## 结论

- Zotero 已新建顶层集合“多目标优化问题”。
- 20 篇相关工作与 RACO 锚点共 21 篇均同时属于“强化学习”和“多目标优化问题”，没有复制父条目。
- 20 份缺失 PDF 已从 arXiv 的具体版本下载，并复制为 Zotero Desktop 本机管理子附件；RACO 复用已有 `v2` PDF。
- 独立复验为双重分类 21/21、PDF 子附件 21/21、新增本地副本 SHA-256 20/20 一致。
- Obsidian 图谱 dry-run 为 skip 45，add/update/move/conflict/stale 均为 0；现有 38 条关系已按综述的数据层、标量化/调权层、梯度层、参数子空间层和解码层组织，本轮无需产生新边。

## 写入路径与异常处理

Zotero Web API 在第一份文件的上传授权阶段返回 413，明确表示文件会超过 300 MB 免费配额。按照 Zotero 官方区分，数据同步与文件同步是两个独立通道；本轮改由 Zotero Desktop 内部 `importFromFile` 复制到本机 Zotero 数据目录。这些文件在当前 Mac 可打开、由 Zotero 管理，但配额释放、升级存储或切换 WebDAV 前，不承诺文件本体已同步到 zotero.org 或其他设备。

Web API 失败留下的一个空附件壳已移入 Zotero 回收站，没有永久删除。

官方参考：[Adding Files to your Zotero Library](https://www.zotero.org/support/attaching_files)、[Syncing](https://www.zotero.org/support/sync)、[Web API File Uploads](https://www.zotero.org/support/dev/web_api/v3/file_upload)。

## PDF 版本 manifest

| arXiv 版本 | 字节数 | SHA-256 |
|---|---:|---|
| 2508.07768v1 | 988904 | `f9a30f11eaa7733f8faf747896cd8948122ebe32114a4c592635113a2a5e483e` |
| 2602.16053v1 | 12488302 | `07bef38c5e85e4c07e9613b0b6433d043a2fd37e503f91b5c6da3af778252afd` |
| 2402.19085v3 | 1280777 | `4ddbb18b365cc56ee0adfbd227070dfc74c5dc71e4a74506f4973652af687464` |
| 2602.06869v2 | 1644912 | `241a2c397d7664c3a4003897773470d2ebcf8ddd55b28b57471df7b6337f41fd` |
| 2403.17141v3 | 12924047 | `de316c2195b0d3afb1ca1d369396228974e8f1545116e148a85ff4b7610b4b6c` |
| 2503.10669v2 | 1001346 | `a6188960ff6ca4978c7a7a8ff6ea9a7994a933b34c0605b4a498fa7b7d6b8d8a` |
| 2502.14354v3 | 893874 | `4384a5d4d741ddb6e83b0546f637b8479290403e4b70eaa7d2709c1315e6fb59` |
| 2504.11337v1 | 623937 | `ead9fa7d249684e65f990ab587fb86888da676f73f7365655ad310b0cc1560b0` |
| 2408.05094v1 | 1262508 | `dfd009ee3c497a0462308d1fc0efa9e0e7fd61b52590b89e8ab9509f75d04e03` |
| 2509.11452v2 | 2369913 | `e1f65d6128efd724c8ab22407aafd453a131d67d8903d1dd7ae0fdbbc612da29` |
| 2402.10207v6 | 1657893 | `efdb7351d328556a3b353837bee818743c9837303c3f75fcd747565059f02884` |
| 2506.03827v1 | 880577 | `82c3bba8f92d6f60b9dd01b281ba33baea7dacd4648da895806d613dccf057f8` |
| 2512.09756v2 | 1484426 | `c5993d1b6ca828c08a0625d6bf4a8e828002b3300ccb2c30e50cedf461cf5a0a` |
| 2608.14828v1 | 1194041 | `5ee2fe019026024e98ab22fb3910874cbb9e97b6414a4a17ba38919201a08675` |
| 2608.25200v2 | 782736 | `eccc9d1bfc0aad48cd472acb8cd5519c5e7a399379e7371d12c9d39cceb6bb1e` |
| 2509.24610v2 | 2198416 | `b117bc88d34437a2104304a937564cda0f6e40c4d4994cb5e2344fb4c8aca507` |
| 2507.01915v1 | 668123 | `24e5a2e312afcf479ea540520e51f275f5595ca149ee45dfe2b8def2bb2c3672` |
| 2505.20336v1 | 5297214 | `8aa59f4d8ca584880ab11ef6c8e42e4884ef3aebe5df6203bc931401971cdea7` |
| 2511.10656v1 | 1684499 | `652df3e2b665d68b96d7db2f0c40243dedda38f5fcdb7b2319761e59d5b45765` |
| 2510.01167v2 | 916402 | `a1a6665d6d8f7f85293005c5ae5c10bb26756e460497783af9696f6f600fcc8f` |
| 2602.02495v2 | 951771 | `38622f565a77801804fe2c6a064b1a383e600cb8970c915048b6f6b546520c8e` |

## 验收证据分类

- **真实数据通过**：新集合内精确 21 个父条目，missing 0、extra 0；21/21 同时含两个集合键。
- **真实文件通过**：21/21 父条目至少有一个本地 PDF 子附件；20 个新导入副本均存在，与下载源的 SHA-256 一致。
- **图谱幂等通过**：45 个节点全部 skip，不需要对真实 Vault 重复 apply。
- **未覆盖**：Zotero 云端文件本体、其他设备离线访问、配额释放后的文件同步。
