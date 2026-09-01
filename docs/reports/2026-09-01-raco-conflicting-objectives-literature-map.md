# 系统文献地图：RACO 与冲突目标下的 Reward-free Alignment

**日期**：2026-09-01
**纳入论文**：21 篇（20 篇 arXiv 检索结果 + 1 篇 RACO 锚点）
**范围**：`multi-objective alignment`，`cs.CL`，按 relevance 排序
**引用格式**：APA 7th edition

**日期**：2026-09-01
**纳入文献**：21 篇（1 篇用户提供锚点 + 20 篇 arXiv 检索结果）
**范围**：arXiv `multi-objective alignment`，`cs.CL`，按 relevance 取前 20
**引用格式**：APA 7

## Executive Summary

RACO 的研究位置可以概括为：**不训奖励模型，直接从各目标的成对偏好损失出发，在梯度空间寻找尊重用户权重的 Pareto 改进方向**。现有文献已证明固定加权和会丢失非凸 Pareto front、使弱目标退化，且冲突既可以在数据、奖励协方差、梯度、参数子空间和解码阶段处理。RACO 最近的对手是 GAPO/P-GAPO 和 OrthAlign，而 SIPO、Reward Consistency、CTWA、PAMA 分别代表数据、动态权重和闭式 Pareto 路线。当前最大缺口不是再提一个“更好的加权”，而是验证无奖励模型直接梯度方法在 **3+ 目标、噪声/循环偏好、动态用户权重和真实训练成本** 下是否仍保持 Pareto 优势。

## 核心研究判断

RACO 的新颖性不应表述为笼统的“多目标 DPO”，而应落在三个同时成立的约束上：第一，训练信号直接来自各目标的 pairwise preference loss，而不是先拟合多个标量 reward model；第二，优化器显式处理目标梯度冲突，而不是仅改变数据采样或损失权重；第三，得到的更新方向仍尊重用户指定的 objective weights。只要这三点中任一点被已有工作完整覆盖，RACO 的贡献边界就会明显缩小。

从现有 21 篇材料看，GAPO/P-GAPO 是优化几何上最近的竞争者，SIPO 和 Reward Consistency 是数据层最关键的替代解释，PAMA 与 CTWA 是效率和理论上的强基线，OrthAlign 则代表“隔离冲突”而非“寻找共同方向”的另一种答案。RACO 最值得验证的不是它能否在两个任务上提高平均分，而是：在相同计算和标注预算下，它是否能以更少的 reward-model 假设获得更好的 Pareto front，并且这种优势是否能扩展到 3 个以上目标和带噪偏好。

## 方法谱系

```text
多目标偏好冲突
├── 数据层：SIPO、Reward Consistency
├── 标量化/调权层：PAMA、CTWA、Dynamic Reward Weighting、MINT
├── 梯度层：RACO、GAPO/P-GAPO
├── 参数子空间层：OrthAlign
└── 解码层：MCA、PRM-guided decoding
```

这张谱系比按“DPO / RLHF / decoding”简单分类更适合确定实验基线，因为它直接回答每种方法在训练链路的哪个位置处理冲突。

## Methodology

本综述于 2026-09-01 使用查询 `multi-objective alignment` 检索 arXiv，限定 `cs.CL`，按 relevance 排序并纳入前 20 篇。用户提供的 RACO 在该检索 top-20 中未出现，故作为第 21 篇锚点单独纳入。初次综合时用户没有提供 arXiv ID；写入前的 Zotero 去重复核发现本地库已有两条同元数据记录，二者均指向 arXiv:2602.02495、发布日期 2026-02-09，因此本版据此补齐引用，同时把“两条重复记录”保留为待人工处理的数据质量问题。研究问题、方法、发现和局限由 5 个独立批次抽取，再进行跨论文综合。

**局限**：主检索只覆盖 arXiv 且仅使用一个精确短语；相关性 top-20 会漏掉标题不使用“multi-objective alignment”的多任务梯度文献（如 PCGrad、CAGrad、MGDA 的通用原始论文）。arXiv 预印本不等于已同行评议成果；本轮基于题录与摘要做宽度综合，关键数字和理论条件仍需深读原文复核。

## 优先阅读顺序

### A 级：直接决定 RACO 新颖性

1. **RACO**：reward-free pairwise losses + clipped conflict-averse direction，锚点方法。
2. **GAPO / P-GAPO** (Li et al., 2025)：同样直接在多梯度方向上寻找 Pareto 解，且纳入用户权重；是最必须解释的差异。
3. **OrthAlign** (Lin et al., 2025)：在参数子空间强制正交，直接对应“梯度冲突怎么解”。
4. **PAMA** (He & Maghsudi, 2025)：闭式凸优化 + Pareto stationary guarantee，是理论/计算效率强基线。
5. **Cross-Objective Interference / CTWA** (Lu & Jiang, 2026)：用奖励—训练信号协方差解释目标退化，可作为 RACO 梯度冲突叙事的竞争解释。
6. **SIPO** (Li et al., 2025)：也是 DPO 族，但通过自生成 Pareto response 修数据，而不是在每步梯度合成时解冲突。
7. **Reward Consistency** (Xu et al., 2025)：从数据选择避免冲突，是“先清理数据还是后修正梯度”的关键对照。

### B 级：用户控制与 Pareto front 建模

- CPO、RiC、UC-MOA、Preference Orchestrator：分别用目标分数、reward-in-context、utility token 和 prompt-aware adapter 表达用户权重。
- Dynamic Reward Weighting：直接针对固定线性加权无法覆盖非凸 front。
- MINT：把加权和换成 worst-objective/min-selection，可作为极简强基线。
- MoPLEx：将用户异质性建模为 ranking model mixture，提醒 RACO 的“用户权重”不应默认所有人共享一个连续向量。

### C 级：应用与系统参照

- MAHALO：将可验证/主观/交互奖励放入同一系统。
- Psychotherapy MODPO：提供真实多准则、临床人工评估案例。
- MetaAligner、MCA、MOSLIM：分别代表 policy-agnostic correction、无梯度解码控制和奖励分类。
- Role-playing MOA、MoBGM：主要证明多目标问题的应用广度，不是 RACO 的最近方法竞争者。

## RACO 与最近邻方法对比

| 方法 | 训练信号 | 冲突处理位置 | 用户权重 | 理论目标 | 对 RACO 的关键区别 |
|---|---|---|---|---|---|
| RACO | 多目标 pairwise preference loss | 梯度合成，clipped conflict-averse | 显式保留 | Pareto-critical；双目标裁剪加速 | 不训显式 RM，是核心主张 |
| GAPO/P-GAPO | 奖励/RLHF 目标梯度 | multiple-gradient descent + rescaling | P-GAPO 显式纳入 | Pareto convergence | 几乎同类梯度问题，但非 reward-free direct alignment |
| OrthAlign | 多偏好更新 | 参数正交子空间 | 摘要未强调 | 谱范数约束下稳定 | 通过隔离而非寻找共同下降方向 |
| PAMA | 多奖励 RLHF | 闭式凸优化 | 可表示 trade-off | Pareto stationary | 极快但依赖 reward formulation/凸化 |
| CTWA | scalarized reward | 动态调权保持正协方差 | 训练中自适应 | PL 条件全局收敛 | 是干扰诊断/调权，不直接修 pairwise gradients |
| SIPO | DPO + self-generated pairs | 数据/候选响应构造 | 通过 Pareto 选择 | 摘要未强调 | 冲突前置解决，但需生成与筛选 |
| Reward Consistency | 多 reward 判定的一致样本 | 数据采样 | 未强调 | 梯度退化约束 | 可与 RACO 组合；一致数据可减少冲突频率 |
| MINT | reward-ranked preference distillation | 候选选择（min objective） | 偏向 max-min 公平 | 广义均值极限 | 极简、强基线，但不尊重任意用户权重 |

## Themes

### Theme 1：固定标量化正在被淘汰

RiC 和 CPO 首先证明单模型可以被条件化到不同偏好组合；UC-MOA 用非线性 utility token 表达更广的效用函数。Dynamic Reward Weighting 更直接指出固定线性加权无法覆盖非凸 Pareto front，PRO 则将权重从用户手工输入改为 prompt-specific 推断。这意味着 RACO 不能只与固定 weighted DPO 比较，必须包含动态权重或条件化 Pareto 基线。

### Theme 2：冲突可以在五个层次处理

SIPO 和 Reward Consistency 在**数据层**处理；PAMA 和动态调权在**标量化层**处理；GAPO/RACO 在**梯度层**处理；OrthAlign 在**参数子空间层**处理；MCA/PRM-guided decoding 在**解码层**处理。这些路线并非互斥：Reward Consistency + RACO 是一个自然组合，可用来区分“冲突样本太多”与“优化器不会处理冲突”。

### Theme 3：“reward-free”是训练契约，不是评估免费

RACO 的突出优势是不需将每个目标拟合成标量奖励模型，可减少 reward misspecification 和额外训练。但要画 Pareto front、比较 safety/helpfulness/summarization，仍需要外部 judge、指标或人工偏好。因此后续实验必须分开报告：训练时 RM 数量、评估时 judge 数量、pairwise label 成本、每个 Pareto 点的训练次数。

### Theme 4：用户权重不一定是单一静态向量

CPO/RiC/UC-MOA 假设权重或效用可显式条件化；PRO 认为权重应随 prompt 变化；MoPLEx 则认为偏好来自不同潜在人群的 mixture。对 RACO 而言，“respect user-specified weights”是个优点，但也是强假设：用户可能无法给出数值、权重可能依 prompt 改变，偏好甚至可能循环不可传递。

### Theme 5：应用从 3H 扩展到真实多准则系统

心理治疗工作展示了六个临床目标与临床医生盲评；MAHALO 混合可验证与不可验证任务；Role-playing MOA 和 MoBGM 展示了对话与产业场景。RACO 如果只在双目标 summarization/safety 上比较，理论可能强，但外部有效性证据仍会弱于这些多准则应用。

## Convergences and Disagreements

**共识**：

- 单一加权奖励/损失往往使容易目标主导，弱目标退化（MINT、CTWA、Dynamic Weighting、SIPO）。
- 应该报告 Pareto front/hypervolume 或最弱目标，不能只报平均奖励。
- 单模型条件化或单次联合训练比每个权重单独训一个模型更实用。
- 用户控制与目标无干扰是两个不同指标：能调权不等于优化路径不伤害其他目标。

**分歧**：

- 权重应由用户指定（RACO/P-GAPO/CPO）、由 prompt 推断（PRO），还是在训练中自适应（CTWA/Dynamic Weighting）？
- 冲突应在数据层消除（SIPO/Reward Consistency），还是保留真实冲突并在梯度层处理（RACO/GAPO）？
- 公平目标应是 max-min（MINT）、用户加权 Pareto 点（RACO），还是整个可控 Pareto front（RiC/UC-MOA）？

## Gaps and Open Questions

1. **3+ 目标的裁剪理论**：RACO 摘要只宣称双目标下严格加速；高维冲突梯度的可行锥、计算复杂度与收敛率是最直接缺口。
2. **成对偏好的噪声与循环**：各目标 preference pairs 可能不一致、标注者异质、甚至违反可传递性；RACO 的 common descent/Pareto 语义在这些情况下需重新检验。
3. **动态与 prompt-dependent 权重**：静态权重不能表示用户随任务切换的偏好；RACO + prompt-aware weight predictor 是很自然的扩展。
4. **真正等成本比较**：需报告每步保留几个 objective gradient、是否需多次 backward、梯度投影/裁剪成本、生成多少 Pareto 点，而非只对比最终 reward。
5. **训练不用 RM，评估却用 RM 的闭环偏差**：需要人工或跨 judge 复验，避免“reward-free”只是把奖励模型移到 evaluation。
6. **组合方法**：Reward Consistency sampling 降低冲突频率 + RACO 处理剩余冲突，可能比单独使用任一者更稳定。

## 建议的研究切入点

### 切口 1：Noisy-RACO（最稳妥）

研究成对偏好翻转、标注者 mixture 和目标间循环冲突下，clipping 是否还能稳定识别 Pareto 改进方向。基线包括 weighted DPO、GAPO、RACO、RACO + uncertainty weighting。

### 切口 2：Prompt-Adaptive RACO（最有应用价值）

使用轻量 adapter 从 prompt 推断权重，但不训多个 reward model；用成对偏好的不确定性限制权重波动。必须与 PRO、CPO、RiC 比较控制精度和额外训练成本。

### 切口 3：Data-consistent RACO（最容易做清晰消融）

按 Reward Consistency 将样本分为一致与冲突子集，只对冲突子集启用昂贵梯度投影/裁剪。这不仅能提高效率，还能直接回答：RACO 的收益来自处理多少真冲突样本？

## 推荐的最小深读路线

不建议先平均阅读全部 21 篇。最省时间的顺序是：

1. **RACO**：把算法、裁剪规则、收敛条件、每步计算图和实验基线全部拆出来。
2. **GAPO/P-GAPO**：核对它与 RACO 在 gradient aggregation、用户权重和 Pareto guarantee 上是否真正不同。
3. **SIPO + Reward Consistency**：判断收益是否可能仅来自减少冲突数据，而不是优化器本身。
4. **PAMA + CTWA**：建立理论效率和动态调权基线。
5. **OrthAlign**：比较共同下降方向与参数隔离两种冲突处理机制。

深读时统一记录六个字段：目标数量、偏好/奖励来源、每步 backward 次数、需保存的 objective gradients、Pareto 指标、生成一个 Pareto 点的总训练成本。只有这六项齐全，后续“reward-free 更简单/更便宜”的结论才可比较。

## 对当前选题的结论

这个方向值得继续，但不宜把“提出一个新的梯度组合公式”作为唯一贡献。更稳妥的研究问题是：**什么时候确实需要昂贵的冲突规避更新，以及在偏好噪声、动态权重和多目标扩展下，reward-free 的训练契约能否带来可量化的成本或稳健性优势？**

就小规模、可证伪研究而言，优先级建议为：Data-consistent RACO > Noisy-RACO > Prompt-Adaptive RACO。第一条最容易形成干净消融和成本曲线；第二条理论问题明确；第三条应用价值最大，但会引入权重预测器和额外混杂因素。

## Per-Paper Annotations

### Guo et al. (2024) — CPO
**问题**：用显式目标分数控制 3H 权衡。
**方法/发现**：将各目标分数作为生成条件，报告匹配用户偏好并减少 alignment tax。
**局限**：数值如何校准、用户是否会给分、未见组合泛化不明。

### Yang et al. (2024) — RiC
**问题**：低成本单模型如何支持动态偏好调节。
**方法/发现**：把多奖励放入 prompt 并 SFT，报告约为 MORL 10% 的 GPU 时间。
**局限**：凸情形启发对真实非凸 front 的外推有限。

### Yang et al. (2024) — MetaAligner
**问题**：如何实现 policy-agnostic 且可泛化到未见目标的对齐。
**方法/发现**：动态重组数据 + 弱到强 correction + 文本目标描述，10 个 policy 上报告最高 93.63% GPU-hour 节省。
**局限**：弱/强模型选择与目标文本敏感性未在摘要中说明。

### Fu et al. (2024) — MCA
**问题**：能否在解码时无梯度控制多目标。
**方法/发现**：每目标构造 expert/adversarial prompt 并合并对比信号，获得分布良好的 Pareto front。
**局限**：prompt 构造敏感性、解码开销与多目标扩展性未明。

### Li et al. (2025) — SIPO
**问题**：DPO 数据中目标偏好相反时怎么办。
**方法/发现**：自生成与筛选 Pareto-optimal responses，再自监督对齐；两数据集上 front 优于基线。
**局限**：自筛选会继承模型/RM 偏差，且增加生成成本。

### Cheng et al. (2025) — UC-MOA
**问题**：如何用单模型表达分布化、非线性用户效用。
**方法/发现**：将单调非线性 utility 编成符号 token，报告更优 Pareto front 与数值稳健性。
**局限**：依赖单调 utility，未见 utility 与高维目标扩展仍待验证。

### Xu et al. (2025) — Reward Consistency
**问题**：能否从数据端选出同时对多目标有利的样本。
**方法/发现**：定义 reward-consistent samples 并采样，报告 helpfulness/harmlessness 平均 +13.37%。
**局限**：奖励噪声、更多目标和真强冲突下是否还有足够一致样本不明。

### Zhang et al. (2025) — MOSLIM
**问题**：单 reward classifier + 单 policy 能否支持 prompt 级多偏好。
**方法/发现**：多头奖励分类后映射标量奖励，无需偏好专属 SFT，报告较少 GPU 成本。
**局限**：混合/未见偏好的分类错误会直接传到 policy。

### Liu et al. (2025) — MoBGM
**问题**：电商竞价词如何同时优化相关性、真实性、收入。
**方法/发现**：判别器 + 生成器 + 偏好对齐，线上部署报告商业收益。
**局限**：产业任务特化，且摘要未给出线上试验范围/统计。

### Li et al. (2025) — GAPO/P-GAPO
**问题**：如何在冲突梯度下自适应寻找尊重用户偏好的 Pareto 方向。
**方法/发现**：multiple-gradient descent + gradient rescaling；P-GAPO 加用户权重，Mistral-7B 上优于基线。
**局限**：仅摘要可见的证据为 7B/双目标，具体成本与增益未报。

### He and Maghsudi (2025) — PAMA
**问题**：如何使大模型多目标 RLHF 的 Pareto 优化计算可行。
**方法/发现**：凸化并求闭式解，宣称从 O(n²d) 降至 O(n)，125M–7B 上验证。
**局限**：凸化与真实非凸训练的接口、实际运行时需原文复核。

### Liu et al. (2025) — Preference Orchestrator
**问题**：权重能否随 prompt 自动改变。
**方法/发现**：从多 RM 归一化分数训轻量 adapter，训练/部署都推断 prompt-specific 权重。
**局限**：依赖多个 RM 及其校准，与 RACO 的 reward-free 动机相反。

### Shen et al. (2025) — MAHALO
**问题**：可验证、主观与交互奖励如何同时对齐。
**方法/发现**：统一 PRM、Multi-Action-Head DPO 和 PRM-guided decoding，多任务上报告有限干扰。
**局限**：多 PRM 训练、解码开销与不同奖励的校准负担较大。

### Lin et al. (2025) — OrthAlign
**问题**：能否在参数层阻断多目标干扰。
**方法/发现**：将各偏好更新放入正交子空间，给出谱范数约束下稳定性与总奖励 +13.96%。
**局限**：子空间分解成本、正交约束对共享表示的损失需深读。

### Lu et al. (2025) — Dynamic Reward Weighting
**问题**：如何在线 RL 中覆盖非凸 Pareto front。
**方法/发现**：hypervolume-guided 与 gradient-based 权重更新，报告更少训练步达到 Pareto-dominant 解。
**局限**：高维 hypervolume、奖励噪声和调权开销未在摘要量化。

### Liao et al. (2025) — Role-playing MOA
**问题**：角色扮演中的指令、人格和风格如何联合优化。
**方法/发现**：细粒度 rubric RL + thought-augmented rollout + off-policy guidance，8B 接近强闭源模型。
**局限**：长对话泛化、安全与各组件贡献未明。

### Beikzadeh et al. (2026) — Psychotherapy MODPO
**问题**：如何在真实临床准则中平衡同理与安全等六目标。
**方法/发现**：335 人调查 + 6 RM + MODPO；同理/安全 77.6/62.6，单目标为 93.6/47.8，临床医生更偏好 MODPO。
**局限**：不代表长期治疗效果，危机安全与人群代表性仍是重大边界。

### Lu and Jiang (2026) — CTWA
**问题**：标量化为什么只改善一部分目标。
**方法/发现**：推导奖励—scalarized score 的局部协方差定律，CTWA 调权保持正协方差，并在 PL 条件下分析。
**局限**：PL 假设和 reward 协方差估计在真实 LLM 中的稳健性需复核。

### Tu et al. (2026) — MINT
**问题**：加性奖励为什么牺牲弱目标，极简替代是什么。
**方法/发现**：按最弱目标选候选并用原 DPO 蒸馏，情感支持弱轴 0.37→0.64。
**局限**：max-min 不等于任意用户权重，多于两目标的效率仍不明。

### Li et al. (2026) — MoPLEx
**问题**：如何从异质多路排序中识别多个潜在偏好群体。
**方法/发现**：排序扩充 + 梯度近似 + EM 拟合 PL mixture；UltraFeedback/PERSONA 聚类 +43.7%、排序 +15.2%。
**局限**：k 的选择、排序扩充偏差与实时用户权重转换尚不明。

### Chen et al. (2026) — RACO
**问题**：无显式 RM 时如何从多组 pairwise preferences 中求尊重用户权重的无冲突方向。
**方法/发现**：clipped conflict-averse gradient descent；收敛到 Pareto-critical，双目标下裁剪严格加速，Qwen 3/Llama 3/Gemma 3 上报告更优 front。
**局限**：现有摘要未提供完整基线数值、3+ 目标理论、训练成本和噪声偏好鲁棒性；arXiv 身份由本地 Zotero 记录补齐，仍应在正式深读时核对论文版本。

## References

Beikzadeh, M., Salmanpour, Y. A., Suvarna, A., Sankararaman, S., Malgaroli, M., Sarrafzadeh, M., & Gabriel, S. (2026). Multi-objective alignment of language models for personalized psychotherapy. arXiv. https://arxiv.org/abs/2602.16053

Chen, P. L., Li, X., Chen, X., & Lin, T. (2026). Reward-free alignment for conflicting objectives. arXiv. https://arxiv.org/abs/2602.02495

Cheng, Z., Cai, X.-Q., Tang, Y., Zhang, P., Yang, B., Sugiyama, M., & Xing, X. (2025). UC-MOA: Utility-conditioned multi-objective alignment for distributional Pareto-optimality. arXiv. https://arxiv.org/abs/2503.10669

Fu, T., Hou, Y., McAuley, J., & Yan, R. (2024). Unlocking decoding-time controllability: Gradient-free multi-objective alignment with contrastive prompts. arXiv. https://arxiv.org/abs/2408.05094

Guo, Y., Cui, G., Yuan, L., Ding, N., Sun, Z., Sun, B., Chen, H., Xie, R., Zhou, J., Lin, Y., Liu, Z., & Sun, M. (2024). Controllable preference optimization: Toward controllable multi-objective alignment. arXiv. https://arxiv.org/abs/2402.19085

He, Q., & Maghsudi, S. (2025). Pareto multi-objective alignment for language models. arXiv. https://arxiv.org/abs/2508.07768

Li, C., Zhang, H., Xu, Y., Xue, H., Ao, X., & He, Q. (2025). Gradient-adaptive policy optimization: Towards multi-objective alignment of large language models. arXiv. https://arxiv.org/abs/2507.01915

Li, D., Zhang, Z., Wang, L., & Zhang, H. R. (2026). MoPLEx: Estimating Plackett-Luce mixture models for multi-objective alignment. arXiv. https://arxiv.org/abs/2608.25200

Li, M., Zhang, Y., Wang, W., Shi, W., Liu, Z., Feng, F., & Chua, T.-S. (2025). Self-improvement towards Pareto optimality: Mitigating preference conflicts in multi-objective alignment. arXiv. https://arxiv.org/abs/2502.14354

Liao, C., Wang, K., Wu, Y., Li, R., Huang, F., & Li, Y. (2025). MOA: Multi-objective alignment for role-playing agents. arXiv. https://arxiv.org/abs/2512.09756

Lin, L., Xu, Z., Dong, J., Zhao, J., Yuan, Y., Zhang, G., Yu, M., Zhang, Y., Yao, Z., Yi, H., Liu, D., Li, X., & Wang, K. (2025). OrthAlign: Orthogonal subspace decomposition for non-interfering multi-objective alignment. arXiv. https://arxiv.org/abs/2509.24610

Liu, B., Xu, N., Yang, J., & Geng, X. (2025). Preference Orchestrator: Prompt-aware multi-objective alignment for large language models. arXiv. https://arxiv.org/abs/2511.10656

Liu, Z., Yuan, C., Pang, M., Fang, Z., Yuan, L., Jiang, X., Peng, C., Lin, Z., Luo, Z., & Shao, J. (2025). Multi-objective aligned bidword generation model for e-commerce search advertising. arXiv. https://arxiv.org/abs/2506.03827

Lu, Y., & Jiang, M. (2026). Uncovering cross-objective interference in multi-objective alignment. arXiv. https://arxiv.org/abs/2602.06869

Lu, Y., Wang, Z., Li, S., Liu, X., Yu, C., Yin, Q., Shi, Z., Zhang, Z., & Jiang, M. (2025). Learning to optimize multi-objective alignment through dynamic reward weighting. arXiv. https://arxiv.org/abs/2509.11452

Shen, Y., Xia, Y., Chang, J., & Ammanabrolu, P. (2025). Simultaneous multi-objective alignment across verifiable and non-verifiable rewards. arXiv. https://arxiv.org/abs/2510.01167

Tu, T., Chakraborty, S., Xu, R., Qin, T., & Tian, A. (2026). MINT: Min-selection preference distillation for balanced multi-objective alignment. arXiv. https://arxiv.org/abs/2608.14828

Xu, Z., Tong, Y., Zhang, X., Zhou, J., & Wang, X. (2025). Reward consistency: Improving multi-objective alignment from a data-centric perspective. arXiv. https://arxiv.org/abs/2504.11337

Yang, K., Liu, Z., Xie, Q., Huang, J., Zhang, T., & Ananiadou, S. (2024). MetaAligner: Towards generalizable multi-objective alignment of language models. arXiv. https://arxiv.org/abs/2403.17141

Yang, R., Pan, X., Luo, F., Qiu, S., Zhong, H., Yu, D., & Chen, J. (2024). Rewards-in-context: Multi-objective alignment of foundation models with dynamic preference adjustment. arXiv. https://arxiv.org/abs/2402.10207

Zhang, Y., Jiang, W., & Yang, Z. (2025). MOSLIM: Align with diverse preferences in prompts through reward classification. arXiv. https://arxiv.org/abs/2505.20336
