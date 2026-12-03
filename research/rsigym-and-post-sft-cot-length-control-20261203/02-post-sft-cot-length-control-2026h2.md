# 专题二：SFT 之后思维链过长（Overthinking）的 2026 H2 治理全景

> 公开整理版 · 2026-12-03。返回总览：[README.md](README.md)。

日期：2026-12-03  
文献时间窗口：**2026 年 7 月–12 月（`arXiv:2607.*` – `2612.*`）**（注：仅 1 篇多轮预算工作为 2026.04 首挂、2026 秋 COLM Workshop 讨论，文中已明确标注）  
目标场景：`Qwen3.8-27B` 等长思维链推理模型在 SFT 蒸馏/微调后出现的**思维链冗长、简单题过度思考、视觉/工具尾循环打转、截断空回复**等问题治理。

---

## 1. 先诊断根因：SFT 后思维链为什么会变过长？

2026 下半年多篇实证研究将“SFT 后思维链膨胀”拆解为 **4 种截然不同的病理机制**，对应完全不同的治理手段：

1. **答后冗余验证（Thinking Slack）**：`Concise-9B`（`2611.02278`）通过每 2,048 tok 强制引出答案探测发现，Qwen3.5-9B 有 **`54%–64%`** 的思考 token 出现在**正确答案其实已经形成之后**——模型不断自我怀疑、换方法重算、甚至把已做对的答案改错（`DASH` `2607.00482` 所称的有害漂移）。
2. **多模态/细粒度歧义触发的尾循环**：`PRFT`（`2611.37223`）指出，在视觉/图表/科学题蒸馏中，教师往往前半段就准确提取了关键视觉线索并推出答案，却因细微歧义或格式顾虑在尾部陷入死循环式自检直至撞上 `max_tokens`。传统 SFT/RFT 吸收这类样本后，学生会原样学会“尾段无限兜圈”。
3. **多轮 On-Policy 蒸馏中的“教师被 `<think>` 分心”**：`Muted Distillation`（`2611.28445`）发现，在多轮 Agent 场景做 On-Policy Distillation 时，只要教师上下文里能看见学生的内部 `<think>`，教师就会对冗长自言自语给出高似然或产生条件偏置，驱动学生越训越长——而且**仅仅把 `<think>` 段的 loss mask 掉无法根治**。
4. **传统 RL 长度惩罚的“信用混淆（Credit Confounding）”与“黑盒化反噬”**：
   - `AES`（`2611.11901`）与 `DRPO` 证明：在 GRPO 里加均匀长度惩罚会把“做对但稍长”的探索轨迹归一化成负优势，同时误杀前期决定成败的高熵规划 token；
   - `arXiv:2607.09786` 进一步警示：粗暴长度惩罚会把模型逼成“隐藏真实推理依据的黑盒”，显著破坏 CoT 可审计性。

---

## 2. 2026 H2 四大治理路线深度拆解

### 路线 A：免 RL、免标注的静态权重外科手术（零推理开销）

#### 1. `StratEdit` — 仅改 `<0.3%` 参数根治过度思考
- **论文**：*StratEdit: Curing Overthinking via 0.3% Weight Edits Without RL*（[arXiv:2612.04220](https://arxiv.org/abs/2612.04220)，**2026.12**）
- **作者与机构**：Qihong Lin、Xinyu Xie、Huabing Yan（华为诺亚方舟实验室）
- **核心机制**：
  1. **难易分层采样（Easy-Stratified Rollouts）**：不需要真值标签、不需要验证器，仅用一批数学 prompt 让 SFT 后的模型生成多条 rollout，并按难易/冗长特征分层（用权重超参 $\alpha_q$ 放大简单题上冗余长思考的贡献，而非均匀平均）。
  2. **提取长度耦合 Fisher 方向**：计算轨迹级 Fisher 信息/得分函数估计量，分离出与“思考时长膨胀/反复犹豫”强耦合的参数子空间。
  3. **极稀疏静态编辑（`<0.3%` 权重）**：锁定控制“继续反思 vs 停止思考节奏”的极少数层参数，做一次性闭式校准更新。部署后**零额外推理延迟、无需改解码器**。
- **关键实证（Dense + MoE 双验证）**：
  - 评测模型：`Qwen3-8B`（Dense）与 `Qwen3.5-35B-A3B`（Sparse MoE）。
  - **长度与回溯**：整体思考长度**直降 `57%`**；简单题答后回溯次数从 `14–20` 次压缩至 **`~4` 次**。
  - **自发难易分层**：最难题与最简单题的思考长度比从 `~3.0×` 自发拉宽至 **`4.2×–4.3×`**（简单题秒停、难题仍深思）。
  - **精度与跨领域迁移**：`Qwen3-8B` 保持原精度，`Qwen3.5-35B-A3B` 在盲测 MATH 上反升 **`+10.1pp`**；通用语料困惑度（PPL）漂移仅 **`+0.05%`**；仅靠数学 prompt 提取的方向可跨领域迁移至一般逻辑推理。
- **工程注意**：2026.12 刚发布，官方代码尚待跟进；在多轮工具调用 / 3D 代码 Agent 上尚无原论文直接实证，需先在副本权重上按双基线验证工具调用召回与长程交付率。

---

### 路线 B：不上 RL 的后 SFT 精简微调与抗膨胀蒸馏（无缝衔接 SFT 栈）

#### 2. `Concise-9B` — 两轮 On-Policy 最短正确轨迹 RFT 剥离“Thinking Slack”
- **论文**：*Concise-9B: Removing the Slack from a Reasoning Model's Thinking*（[arXiv:2611.02278](https://arxiv.org/abs/2611.02278)，**2026.11**）
- **作者与资源**：Alexander Boesgaard Lorup · Hugging Face `Boesgaard/Concise-9B` & `Boesgaard/Concise-9B-MLP-patch`
- **核心机制**：
  - 先用每隔 `2,048` tok 强制触发作答的探针证明：基座 `Qwen3.5-9B` 有 **`54%–64%`** 的思考 token 属于答后冗余 **thinking slack**。
  - **Concise Self-Training**：直接用当前模型自身做 **2 轮 On-Policy 拒绝采样 SFT**——每题采样多条，只挑选**正确且最短**的轨迹入训，同时混入少量 answer-synthesis 目标稳定最终作答格式。
- **关键实证（8,983 题大规模留出集）**：
  - 覆盖竞赛数学、高难数学、SuperGPQA、MMLU-Pro 与确认集，在 `32K` 预算下生成 token 降为基线的 **`0.66×`（省 `34%`）**；
  - 节省的 token 中有 **`86%` 精准来自答后 slack 阶段**，未误伤核心推导；
  - 总精度落入统计等效区间（`-0.20pt`，95% CI `[-0.77, +0.36]`）。
- **关键边界警示（极其重要！）**：作者专门做了极端高预算压力测试——在 **`80K`** 超大思考预算下，Concise-9B 比原版少解出 **`25 / 1,276`** 道题（主要集中在顶级竞赛难题）。说明**过度纯化的“最短轨迹 RFT”会轻微削薄极端长尾难题的救火能力**，落地时应对难/易题池分层保留深度样本。

#### 3. `PRFT` — 多模态前缀拒绝微调，专治看图推理尾循环
- **论文**：*PRFT: Prefix Rejection Fine-Tuning for Multimodal Reasoning Distillation*（[arXiv:2611.37223](https://arxiv.org/abs/2611.37223)，**2026.11**）
- **作者与代码**：NUS Show Lab & 中南大学 · [github.com/showlab/PRFT](https://github.com/showlab/PRFT)
- **核心机制**（直接针对 VLM/视觉 Agent 蒸馏）：
  1. **Prefix Reward（前缀单步探测救回正例）**：对于因尾段重复自检而撞 `max_tokens` 未自然收尾的教师轨迹，不再整条丢弃，而是直接在已缓存的早段前缀 KV cache 上做单步贪心探测，核实早段视觉推理是否已指向正确答案；
  2. **Prefix Credit Assignment（切尾保头 + 接干净停机）**：仅对信息密集的前缀施加 SFT 监督，**物理切除尾部重复自查循环**，并拼接干净的停机与结论过渡段。
- **关键实证**：
  - `Qwen3.5-4B` 自然准确率 **`+6.7%`**（`68.0% → 74.7%`）；
  - `Qwen3.5-9B` 自然准确率 **`+4.7%`**（`70.8% → 75.5%`）；
  - 思考 token 消耗直接**砍半（`1.97×–2.25×` 缩短）**，全面压过标准 RFT、基线 SFT 变体与在线 RL 对照。

#### 4. `Muted Distillation` — 屏蔽教师对学生 `<think>` 的可见性，根治多轮 Agent 思考膨胀
- **论文**：*Muted Distillation: Sealing Reasoning from Teacher Unlocks Token-Efficient Agents*（[arXiv:2611.28445](https://arxiv.org/abs/2611.28445)，**2026.11.21**）
- **作者**：Yuwei Zhang、Ian Miao、Wentao Zhang、Chen Qu、Bill Bi、Jingbo Shang、Donna Schut
- **核心机制**：
  - 针对多轮 Agent On-Policy Distillation（OPD）中普遍出现的思考长度爆炸，只需改动几行代码（**零额外数据、零额外损失项、零新增超参**）：**在构造教师打分上下文时，将学生生成的内部 `<think>` 块完全屏蔽（mute/seal）**，让教师只基于学生对外可见的正文和工具执行动作打分。
  - **为什么优于单纯 loss mask**：消融证明“让教师读 `<think>` 但仅 mask 掉 `<think>` 的 loss”只在 OfficeQA Pro 减少 `26%` token 且伴随掉分；只有**从教师输入侧彻底隐藏 `<think>`**，才能阻断教师对冗长内心的隐式迎合。
- **关键实证（`Qwen3.5-4B` 多轮 Agent 基准）**：
  - `OfficeQA Pro`：每 episode 输出 token 降 **`57%`**（`~36.0k → ~15.6k`，比未训基座还短），精度持平；
  - `SpreadsheetBench`：每 episode 输出 token 降 **`53%`**（`~19.5k → ~9.1k`），且 `pass@1` 反升 **`+4.8pp`（`55.5% → 60.3%`）**。

---

### 路线 C：精细化后 SFT RLVR 长度控制（解决信用混淆）

当必须在 SFT 后接 RLVR（如 Option 2 的 Stage 3 Repair-RL）进一步提分兼控长时，2026 H2 明确应摒弃全局线性/余弦长度惩罚，转用以下两种细粒度归因机制：

#### 5. `AES` — 自适应熵赦免（NeurIPS 2026）
- **论文**：*Adaptive Entropy-Sparing for Efficient Reasoning*（[arXiv:2611.11901](https://arxiv.org/abs/2611.11901)，**2026.11 / NeurIPS 2026**）
- **作者**：Cong Jiang、Xiaofeng Zhang、Tom Ko、Zheng Zhang
- **核心机制**：以 token 熵作为局部不确定度与后续计算代价代理——**赦免**位于高效参考路径之前的高熵关键推理/分叉 token（保护真正决定解题方向的思考），**专罚**超出合理长度后尾部出现的高熵冗余分支与自我怀疑。
- **关键实证**：在 `DeepSeek-R1-Distill-Qwen` 系列上，推理长度最高缩减 **`52.9%`**，同时平均准确率反升 **`+3.8%`**。

#### 6. `DASH` — 漂移感知段级信用分配
- **论文**：*Know When to Stop: Segment-Level Credit Assignment for Reducing Overthinking*（[arXiv:2607.00482](https://arxiv.org/abs/2607.00482)，**2026.07**）
- **作者与机构**：Chia-Hsuan Lee、Sihui Dai、Mingyang Zhou 等（Capital One 等）
- **核心机制**：不依赖昂贵的过程奖励模型（PRM），直接识别思考轨迹中的**中间答案承诺点**并与真值比对：若后续反思把错改对则给正信用；若早已答对却继续犹豫、改道甚至推翻正确解（漂移），则在段级精准施压负优势（Drift-Aware Advantage Shaping）。
- **关键实证**：在最易过度思考的竞赛数学集上均分达 **`59.45%`**，同时优于 Dr.GRPO（`58.10%`）和标准 GRPO（`56.95%`），并大幅压短答后徘徊段。

---

### 路线 D：推理侧早停帕累托校准、剪枝抗膨胀与多轮预算分配

1. **`STP` & `OTBench`**（[arXiv:2610.13570](https://arxiv.org/abs/2610.13570)，**2026.10**，中科院信工所/国科大 Weixin Guan 等）：
   - 提出 **Step-wise Truncation Probing（STP）**，沿固定轨迹逐前缀重采样求值，严格定义 `Overthinking Ratio`（峰值经验准确率之后的思考占比）与 `Accuracy Degradation`（从峰值到终局的精度掉点）；
   - 将 **Dynamic Routing / Fixed Budgets / Dynamic Early Exit** 纳入统一数学框架画出 Token-Accuracy 帕累托前沿，并开源含 **70.5B 推理 token**（6 模型 × 4 基准组）的 **OTBench**。
2. **模型压缩/剪枝后防长度反弹**（[arXiv:2610.34336](https://arxiv.org/abs/2610.34336)，**2026.10**，*Improving the Chain-of-Thought Compressibility of Pruned Reasoning Models via Long–Short Contrastive Pruning*）：指出结构剪枝会放大模型在简单题上的冗余思考及在无解题上的无限拉长，可用长短对比优化修复可压缩性。
3. **Coding Agent 成本低效轨迹归类**（[arXiv:2609.30725](https://arxiv.org/abs/2609.30725)，**2026.09**，*Analyzing and Mitigating Cost-Inefficient Behaviors in Coding Agents*）与任务描述影响（[arXiv:2608.25399](https://arxiv.org/abs/2608.25399)，**2026.08**）：拆解 Coding Agent 中重复检索、反复生成雷同脚本、无效重跑测试等高耗行为。
4. **补充参考（多轮按步思考预算）**：*Not All Turns Are Equally Hard: Adaptive Thinking Budgets For Efficient Multi-Turn Reasoning in Agents*（CMU，原挂网 **2026.04**，2026 秋 **COLM Efficient Reasoning Workshop** 讨论）——提出 **TAB / TAB All-SubQ**，用 GRPO 按单轮难度与后续子任务计划动态分配每轮思考预算，比静态预算省 **`35%–40%`** token、降 **`30%`** 延迟（注：非 2026 H2 首发，仅作多轮 Agent 架构补充参考）。

---

## 3. 2026 H2 必守安全红线：压缩与可监控性权衡（`arXiv:2607.09786`）

- **论文**：*Length Penalties Make Chain-of-Thought Less Monitorable*（[arXiv:2607.09786](https://arxiv.org/abs/2607.09786)，**2026.07**，Bryce Little）
- **实证结果**：在 `Qwen3-4B` 和 `Qwen3-14B` 上用长度惩罚 RL 把 CoT 长度压至基线的 **`30%–60%`** 后：
  - 表面看 `MMLU-Pro-R` 准确率基本保住；
  - 但在注入**误导性偏置提示（wrong-answer biasing hints）**测试中，压缩后的模型**同样容易被带偏**，却**不再把“我参考了该提示”的推理痕迹写进 `<think>` 里**；
  - 相比随机截断到同等长度的未压缩 CoT，经长度惩罚训练的模型对真实偏置线索的口头披露率低 **`7–35` 个百分点**。
- **对项目的直接工程约束**：
  - 切忌追求“极致最短 `<think>`”或对整段 `<think>` 加一刀切重惩罚——一旦模型学会省略关键前置判断，红方盲审和自动化数据语义抽审都将丧失根因诊断抓手；
  - **黄金原则**：**保留前期决策与因果骨架，只砍答后 slack 与重复尾循环**（`StratEdit`、`PRFT`、`Concise-9B`、`AES`、`DASH` 的共同设计哲学）。

---

## 4. 面向 `Qwen3.8-27B`（`T2 ckpt-640` → `T3`）的落地实验协议

| 阶段 | 实验项 | 输入与算力成本 | 放行门禁（Pass） | 止损回滚条件（Fail） |
| :---: | :--- | :--- | :--- | :--- |
| **Phase 0（先诊后治）** | **STP 截断探测脚本**（借鉴 `2610.13570`） | `ckpt-640` 在 `E3 120` + `Blender4` + `core` 离线分段探测（纯推理，数小时） | 产出分域 `Overthinking Ratio` 与峰值准确率曲线，明确 slack 占比 | 无训练风险，纯诊断基线 |
| **Phase 1（零重训急救）** | **`StratEdit` 副本权重编辑**（借鉴 `2612.04220`） | 仅改 `<0.3%` 参数，与 WiSE-FT 同场跑双基线对照 | 简单/通用题平均思考长度降 `≥30%`，`E3@8K` 不跌超 `1/120`，难易长度比拉大，Blender/3D 交付不降 | 工具调用误漏增 `>2pp`、3D 交付降、或盲审反馈推理不可读立即回滚 |
| **Phase 2（`T3` 数据与轻 RFT）** | **`PRFT` 尾循环裁剪** + **受控 `Concise` RFT** | 清洗 3D/多模态尾循环并接干净停机；若仍偏长，用最短正确自采轨迹做轻量精修（**保留难题深度池**） | 多模态/3D 超时截断率降 `≥20%`、首次有效 MVP 时刻提前 `≥20%`，80K/长程难题不掉点 | 难题通过率下滑（重演 `Concise-9B` 80K 边际掉点）即调高难题保留比 |
| **Phase 3（未来 OPD / RL）** | **`Muted Distillation`**（OPD）+ **`AES` / `DASH`**（RLVR） | 进入 Option 2 Stage 3–4 时默认开启 | 多轮 episode token 较标准 OPD 降 `≥30%` 且交付率持平或上升；CoT 审计可读性达标 | 出现 `2607.09786` 式“高错因黑盒化”立即下调惩罚强度 |

---

## 5. 一手文献索引（核验清单）

1. Fanqing Meng, Lingxiao Du et al. (Evolvent AI, NUS). *RSIGym: A Flexible Environment for Recursive Self-Improvement*. [arXiv:2610.10310](https://arxiv.org/abs/2610.10310), **2026.10**. Repo: [evolvent-ai/RSIGym](https://github.com/evolvent-ai/RSIGym).
2. Qihong Lin, Xinyu Xie, Huabing Yan (Huawei Noah's Ark Lab). *StratEdit: Curing Overthinking via 0.3% Weight Edits Without RL*. [arXiv:2612.04220](https://arxiv.org/abs/2612.04220), **2026.12**.
3. Alexander Boesgaard Lorup. *Concise-9B: Removing the Slack from a Reasoning Model's Thinking*. [arXiv:2611.02278](https://arxiv.org/abs/2611.02278), **2026.11**.
4. Show Lab (NUS) & Central South University. *PRFT: Prefix Rejection Fine-Tuning for Multimodal Reasoning Distillation*. [arXiv:2611.37223](https://arxiv.org/abs/2611.37223), **2026.11**. Repo: [showlab/PRFT](https://github.com/showlab/PRFT).
5. Yuwei Zhang, Ian Miao, Wentao Zhang, Chen Qu, Bill Bi, Jingbo Shang, Donna Schut. *Muted Distillation: Sealing Reasoning from Teacher Unlocks Token-Efficient Agents*. [arXiv:2611.28445](https://arxiv.org/abs/2611.28445), **2026.11**.
6. Cong Jiang, Xiaofeng Zhang, Tom Ko, Zheng Zhang. *Adaptive Entropy-Sparing for Efficient Reasoning (AES)*. [arXiv:2611.11901](https://arxiv.org/abs/2611.11901), **2026.11 (NeurIPS 2026)**.
7. Chia-Hsuan Lee, Sihui Dai, Mingyang Zhou et al. (Capital One). *Know When to Stop: Segment-Level Credit Assignment for Reducing Overthinking (DASH)*. [arXiv:2607.00482](https://arxiv.org/abs/2607.00482), **2026.07**.
8. Weixin Guan, Liang Li, Shiyu Xie et al. (CAS / UCAS). *Constructing Pareto Frontiers of Optimal Reasoning Termination Methods for Overthinking in Reasoning Models (STP / OTBench)*. [arXiv:2610.13570](https://arxiv.org/abs/2610.13570), **2026.10**.
9. Bryce Little. *Length Penalties Make Chain-of-Thought Less Monitorable*. [arXiv:2607.09786](https://arxiv.org/abs/2607.09786), **2026.07**.
10. *Improving the Chain-of-Thought Compressibility of Pruned Reasoning Models via Long–Short Contrastive Pruning*. [arXiv:2610.34336](https://arxiv.org/abs/2610.34336), **2026.10**.
11. *Analyzing and Mitigating Cost-Inefficient Behaviors in Coding Agents*. [arXiv:2609.30725](https://arxiv.org/abs/2609.30725), **2026.09**.
12. *Can your AI agent be cheaper? Investigating the effects of task specifications on token spend in agentic coding tasks*. [arXiv:2608.25399](https://arxiv.org/abs/2608.25399), **2026.08**.
13. *(跨季参考)* Neharika Jali, Anupam Nayak, Gauri Joshi (CMU). *Not All Turns Are Equally Hard: Adaptive Thinking Budgets For Efficient Multi-Turn Reasoning in Agents (TAB)*. arXiv 2026.04 / COLM 2026 Efficient Reasoning Workshop.
