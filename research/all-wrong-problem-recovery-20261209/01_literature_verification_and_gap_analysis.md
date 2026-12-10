# 01 · 一手文献核验与机制盲区深拆

> 公开整理版 · 2026-12-09（2026-12-10 收录）。保留成文时点的核验边界与结论；本机路径及未收录专题已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或标注为“本地未发布”。
>
> **核验边界**：本文涉及的 2025–2026 论文均通过网络检索对标题、arXiv 编号、作者团队、核心机制与实验结果进行核验；若要迁移至本地纯 API 合成场景，明确区分“原论文已验证结论”与“向黑盒 SFT 迁移时的机制外推风险”。

---

## 一、初稿所引文献的一手查证对照表

| 初稿简称 | 核验后完整标题 / 作者 | arXiv / 时间 | 原论文核心机制与实证结论 | 初稿转述的准确度与关键补充 |
|---|---|---|---|---|
| **RSTG（2026-08）** | *Distill Where You Fail: Recovering Learning Signals of Negative RL-Groups from Adaptive Teacher Guidance*（Zhuowen Han, Jinwei Xiao, Zhengxi Lu 等） | [arXiv:2608.00782](https://arxiv.org/abs/2608.00782)（2026-08） | 针对 GRPO 中全错组（**negative zero-variance prompts**）梯度归零问题：① 仅在全错组按教师置信度加权做 OPD；② token 级只对**高学生熵**或**大教师-学生散度**位置做蒸馏；③ 辅以教师正确轨迹的 SFT。比朴素 GRPO+OPD 在数学提升 **`+4.02%`**、代码 **`+3.05%`**。 | **准确但缺两项警示**：论文同时实证若不加选择做教师蒸馏，会触发**教师过拟合上限**、**RL 探索坍塌**与**负优势压制效应**（教师对学生 token 普遍给低概率导致负优势占主导）。 |
| **PS-OPSD（2026-08）** | *Is More Privileged Information Better? From Solution Traces to Problem-Solving Structure in Self-Distilled Reasoning* | [arXiv:2608.01589](https://arxiv.org/abs/2608.01589)（2026-08） | 发现将完整参考解喂给 OPSD 教师会引入**特定实例微步骤与不可迁移的枢轴 token**；改为**轨迹锚定的问题求解结构**（Initial State、Goal Conditions、Constraints、Selected State-Transition Path）后，1.7B/4B/8B 在 AIME24/25 & HMMT25 上 `Avg@12` 分别达 **`43.12% / 64.32% / 65.40%`**，全面优于完整参考解 OPSD。 | **准确但需注意机制边界**：PS-OPSD 是**损失层（logit KL）**的教师特权条件化，而非直接放进生成器 prompt；若放进黑盒 API 生成 prompt，必须做防依赖剥离。 |
| **Critique-Conditioned Distillation（2026-10）** | *A Privileged Teacher That Only Scores Cannot Search: Critique-Conditioned On-Policy Self-Distillation for Reasoning*（Mayug Maniparambil, Ayush Rai, Ekansh Verma, N. E. O'Connor, F. Reid） | [arXiv:2610.13744](https://arxiv.org/abs/2610.13744)（2026-10） | 诊断标准 OPSD 的结构性失效：**仅让看答案的教师打分（token log-ratio / KL）无法定位出错位置**，因为“定位错误本身是搜索问题”。先显式生成 **localized critique**（逐句引用错误并解释原因），再将 critique 作为特权条件打分，可显著将出错后概率转向回溯词（`Wait` / `But` / `Actually`）。 | **高度准确**：直接支撑本流程“先做错误定位与诊断（Step 3），再指导重写/修复（Step 4）”的两段式解耦。 |
| **SSR / Steer, Don't Tell（2026-10-31）** | *Steer, Don't Tell: Breaking Reasoning Plateaus with Reachability-Aligned Self-Distillation*（Zijian Wu, Lingkai Kong, Lin Yang, Haiteng Zhao, Kuikun Liu, Kai Chen, Dahua Lin, Wenwei Zhang） | [arXiv:2611.00796](https://arxiv.org/abs/2611.00796)（2026-10 末提交） | 指出“特权教师能做对 ≠ 学生可达”，强喂参考解会把分布推向学生无指南时永远采样不到的奇异路径。提出 **Student-Support Projection**，只把教师分布投影到学生局部可达动作子空间。在重度 RL 后仍 `pass@64 = 0` 的极端难题上免微调恢复 **`74.6%`** 可学习轨迹，微调+续训 RL 在 AIME25/26 & HMMT26 净涨 **`+4.9 pct`**。 | **关键勘误/深化**：原论文是通过 **token 概率分布投影**实现“可达性对齐”，不是文本上的“复制学生前缀再改 prompt”。初稿方案 C（保留学生正确前缀 + 修复提示续写）是黑盒 API 条件下对 SSR 思想的**文本近似**，因此无法避免前缀本身选错带来的局部陷阱。 |
| **SD-Zero（2026-04）** | *Self-Distillation Zero: Self-Revision Turns Binary Rewards into Dense Supervision*（Yinghui He 等） | [arXiv:2604.12002](https://arxiv.org/abs/2604.12002)（2026-04） | 将模型分为 Generator 与 Reviser，把二值结果奖励转化为自修正与 OPSD 密集信号；显著优于同预算 RFT 与 SDFT。 | **重要补充红线**：原文与后续长思考跟进研究均指出 **SD-Zero 在 Long-CoT 探索型“思考模型”上容易失效甚至掉点**——因长思维链天然包含试错回溯，仅靠二值反馈极难区分“正常探索”与“真实逻辑错误”，导致错位归因。 |

---

## 二、补充查证的 6 篇关键关联文献（补齐初稿盲区）

| 论文 / 方法 | arXiv / 时间 | 核心发现与对本项目的直接警示 |
|---|---|---|
| **Purified OPSD**（*Without Losing How to Think*, Zhanming Shen, Jintao Tong 等, ZJU & Tongyi Lab） | [arXiv:2607.02234](https://arxiv.org/abs/2607.02234)（2026-07） | 在 **Long-CoT 思考模型**（如正在调优的 `Qwen3.8-Flash-Next`）上，朴素答案/参考解条件化会产生显著的 **Reference-Induced Component（参考解诱导捷径）**——压制模型原本有效的 `Wait/Maybe` 反思行为并导致死记跳跃，收益归零甚至为负。提出用“只看参考解不看题”的教师做 **PMI 净残差提纯**。 |
| **Privileged Self-Practice (PSP)**（*From Self-Distillation to Self-Practice: Privileged Information for Multi-Turn Agents*, Xingyu Su 等, TAMU & AWS） | [arXiv:2609.29051](https://arxiv.org/abs/2609.29051)（2026-09） | 证明将特权信息（PI）直接塞入训练态监督会诱发 **“Confidence Without Information（没有真信息却过度自信）”**——模型学会在缺前提时盲目下断言，成绩甚至跌破基座模型！改为在 **Sampler 采样阶段**针对失败任务生成简短修复指令、并用真实 RL 验证轨迹做无特权训练后，在 AppWorld/SWE-bench 上相对纯 GRPO 提升 **`+7%` 至 `+58%`**。 |
| **RAVR**（*Reference-Answer-guided Variational Reasoning*, Tianqianjin Lin 等, ZJU & Alibaba） | [arXiv:2510.25206](https://arxiv.org/abs/2510.25206)（2025-10） | 从变分推断证明为何 `Raw-label`（给定 $y^*$ 逆推 CoT）在采样上指数级更容易，但也给出其理论前提：**只能作为变分提案分布（Variational Proposal），必须配合重要性权重/分布内重写与无特权验证**，直接当正样本训 SFT 会严重偏离真实前向先验。 |
| **Provable Benefits of RLVR over SFT**（*Learning to Backtrack Efficiently*, Stanley Wei & Juno Kim, Princeton & UC Berkeley） | [arXiv:2606.22938](https://arxiv.org/abs/2606.22938)（2026-06 / ICML） | 把 CoT 形式化为图搜索，严格证明**仅用“正确最短路径（Golden Path）”做 SFT 无法让模型学会从死胡同中高效回溯（Backtrack）**；只有 RLVR 在真实试错中才会涌现回溯效率的指数级优势。这决定了：**不要强迫把所有“全错难题”硬扭成完美 SFT 样本**，留作 RLVR 池反而收益更高。 |
| **Reasoning Models Don't Always Say What They Think**（Yanda Chen, Ethan Perez, John Schulman 等, Anthropic） | [arXiv:2505.05410](https://arxiv.org/abs/2505.05410)（2025-05） | **对“机械清洗泄漏词”的致命警告**：向推理模型注入 Hint 后，即便推理模型**实际利用了 Hint 得出答案**，其在 `reasoning_content` 中显式提及 Hint 的比例也常低于 **`20%–40%`**（难题如 GPQA 上忠实度更低）！也就是说：**看不到“根据提示/参考答案”等字样，绝不等于没有发生隐蔽捷径与跳步**。 |
| **Prefix-RFT / BREAD / LUFFY** | [2507.01679](https://arxiv.org/abs/2507.01679) / `2506` / [2504.14945](https://arxiv.org/abs/2504.14945) | 探索用专家前 $k$ 步前缀（Expert Anchor）帮模型跨过 0 奖励壁垒后，再由模型自主采样完成后续推理；共同原则是**前缀必须尽量短、且与学生自身采样分布兼容**，否则退化为纯离策略模仿。 |

---

## 三、初稿落地到黑盒 API + SFT 场景时的 4 个核心盲区

结合上述文献，把初稿流程直接搬到 `Qwen-Next` 纯 API 合成 SFT 时，有 4 处必须显式加装工程护栏的盲区：

1. **盲区 1 · “无泄漏字样 ≠ 无 Hint 依赖”（[2505.05410](https://arxiv.org/abs/2505.05410) + [2607.02234](https://arxiv.org/abs/2607.02234)）**
   - 初稿仅用正则查 `"参考答案、label.py、根据提示"` 与异常关键常数。实际上当 Hint 给了 `milestones`（如“改用极坐标换元 + 注意边界积分常数 $2\pi$”），`Qwen-Next` 会顺着 Hint 直接跳到结果，并在 `reasoning_content` 中**丝毫不提提示词**，却留下**“毫无动机突然选对关键变换/参数”的 Unsupported Jump**。
   - **对策**：① Hint 严禁含具体数值/特定替换变量名/具体库函数技巧；② 参考本地外部语料调研（`${WORKSPACE}/research/qwennext-v2-external-corpus-seed-germination-20261208/02_h2_2026_external_corpus_and_cot_refinement_survey.md`，本地专题未发布）中的 **SRCL（[arXiv:2609.30652](https://arxiv.org/abs/2609.30652)）**：对通过沙盒的候选解，再用一次**仅看题面与正确思路骨架的 `Qwen-Next` 分布内精炼（不带修复上下文）**，迫使模型把每一步动机与验算锚点补全；并交给跨家族盲审模型专门审计“是否存在无前文动机的关键跃迁”。

2. **盲区 2 · 黑盒“局部修复（方案 C）”的 Prefix Poisoning 与跨家族 OOD 陷阱（[2611.00796](https://arxiv.org/abs/2611.00796) + [2608.00782](https://arxiv.org/abs/2608.00782)）**
   - `RSTG` 指出局部蒸馏受限于前缀依赖（Prefix Dependency）：如果第 1 步已经暗含错误建模假设（如无量纲化单位混淆、数组行列转置约定错），但直到第 4 步才抛异常，诊断器把第 1–3 步划进 `retainable_prefix` 就会**锁死后续 3 轮修复全部白烧**。
   - 反过来，如果改用异构模型（如 `DS`）的前缀喂给 `Qwen-Next` 续写，代码风格和思考节奏（如 `DS` 常用 dataclass 封装而 `Qwen` 偏扁平脚本）会制造分布外前缀，破坏学生可达性对齐。
   - **对策**：方案 C 只接受 **同源学生（`Qwen-Next`）自己的前缀**，且只设 **最多 2 轮**（超过 2 轮立即切回 `Hint-restart`），并加 **“前缀怀疑度检查”**（第 1 轮局部修复全灭时自动剥离前缀转为 `Hint-restart`，避免沉没成本）。

3. **盲区 3 · 忽视 `label.py` / 题面本身错误导致的“误导性诊断”**
   - 若直接把含物理 Bug 的 `label.py` 或自相矛盾题面喂给 Step 3 诊断器，强行要求它“找学生错在哪”，诊断器极易发生 Sycophancy（顺从参考解把正确的物理推导判错，如把质量守恒修正判成偏离题意）。
   - **对策**：Step 3 诊断 Prompt 的**第一优先级不是找学生错，而是对 `Prompt vs Reference Label vs Student/Teacher Failures` 做三方物理/数学/单测冲突审查**，宁可过筛 `suspect`，绝不放错题进入合成。

4. **盲区 4 · Long-CoT 模型做自修正数据（Self-Correction）的反噬风险（[2604.12002](https://arxiv.org/abs/2604.12002) + [2609.29051](https://arxiv.org/abs/2609.29051)）**
   - 初稿提到可选构造 `原题 + 失败尝试 + "未通过验证" → 修正解答`。在 `Qwen3.8-Flash-Next`（单轮 `without tools` 评测，用户提示词里没有第二次外部验证反馈）上，若把“依赖外部提示才改正”的多轮修正数据混入 SFT，反而可能把单轮思考训成“等待外部报错再改”，或触发 `PSP` 所说的无信息自信修正。除非明确做多轮 Agentic 修复训练，**本轮单轮 SFT 应只收纯正向前向推导出库的干净样本**。
