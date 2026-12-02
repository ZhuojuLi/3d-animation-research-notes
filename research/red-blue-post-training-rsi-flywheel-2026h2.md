# 红蓝双边对抗后训练 RSI 闭环（Red vs. Blue）：2026 H2 前沿调研与工程知识库

整理日期：2026-12-02  
适用架构：**极简双边对抗 RSI 闭环**（红方 `Benchmark / Critic` 输出 `weakness_report.json` + 版本化活题库 → 蓝方 `Training / Solver` 基于原生 TensorBoard 与定向配比迭代，输出 `candidate_delta.json` + 晋级决策 → 外环滚动对抗）  
关联本地实践：[T2 实测复盘与 T3 联合审核](t2-27b-postmortem-and-next-sft-optimization-20261202/README.md) · [PhanRouter Coding 数据清洗清单](phanrouter-coding-data-cleaning-checklist-20261201.md) · [2026 H2 实验室 RL 博客专题](frontier-labs-agentic-rl-blogs-2026h2/README.md)

> **核验口径**：本文收录的 2026 H2（2026.06–2026.11，含少量 2026.05/ACL'26 关键基线）论文编号、机构、发表时间和核心机制均经联网核验；面向本团队 Red-Blue 契约的字段设计与落地取舍标明为**迁移设计建议**。

---

## 一、2026 H2 宏观定调：为什么“极简红蓝契约 + 硬验证锚点”正好踩在工业界最优解上？

2026 下半年，随着预训练数据与静态榜单全面触顶，前沿实验室与顶会集体转向**自动化后训练与递归自改进（RSI）**。一篇覆盖 2024–2026 年 1,250 篇文献的里程碑综述为所有工程闭环划出了清晰边界：

- **综述锚点**：*Recursive Self-Improvement in AI: From Bounded Self-Refinement to Autonomous Research Loops*（`arXiv:2607.07663`，2026.07–09）
  - **核心划界**：严格区分 **Bounded Self-Refinement（有界自精炼）**（锚定外部硬验证信号、可收敛、工业界高 ROI 实践）与 **Open-Ended RSI（开放式递归自改进）**（实证上在每个维度都被 grounding 接地需求、算力上限与多样性/模型坍缩锁死）。
  - **Verification Hierarchy（验证层级律）**：将评估信号从强到弱分为 **形式化/沙盒执行硬验 → 规则/轨迹结构校验 → 外部强裁判 → 模型自评**；所有自改进闭环的真实成功率严格单调跟随所处验证层级。
  - **四层 RSI 分类**（2026.09 业界共识）：① **Harness-level**（改 Agent 代码/模板/工具）、② **Model-level**（SFT/RL 改权重）、③ **Evaluator-level**（迭代活题库与裁判）、④ **Research-level**（自动提假设、改数据配方与超参）。

**直接印证第一性原理**：用户提出的 **Red（Evaluator-level 活题库 + 失分账单） ↔ Blue（Model-level + 轻量 Research-level 配比/训练/回归）** 双边极简闭环，本质上就是 **Bounded Self-Refinement 的最小完备形态**——砍掉重型编排与无闭环胶水，把全部精力压在**高信噪比硬验证**与**弱点→数据定向映射**上。

---

## 二、红方（Benchmark / Critic）：2026 H2 活题库、饱和淘汰、防泄露与根因定位

红方最容易犯的三个错误是：① 题库刷满失去区分度；② 泄露/同源模板污染导致假涨分；③ 把 **Harness/模板/评测器 Bug** 误判成模型短板塞给蓝方白烧 GPU。2026 H2 一手文献提供了精准解法：

| 模块 | 代表工作与来源 | 核心机制与一手实证 | 对我方红方与 `weakness_report.json` 的落地映射 |
| --- | --- | --- | --- |
| **评价驱动活题库演化** | **`EvoProbe`**（`arXiv:2610.19433`, 2026.10） | 针对静态 Agent 榜饱和与污染，构建 **动态出题 → 子任务结果+多裁判轨迹诊断 → 反馈再生** 闭环，按阶段级成败模式定向迭代考题 | 直接对齐红方主循环：从 ModelForge 线上回传与沙盒翻车中提取阶段失败模式，再生同构变体题 |
| **异常/故障注入压力测试** | **`ToolMaze`**（`arXiv:2606.05806`, 2026.06） | 放弃理想化 happy-path，用“DAG 拓扑复杂度 × 显/隐式、瞬时/永久工具故障”二维设计专测 Agent 动态重规划与抗脏输出能力 | 红方每版活题库应保留固定比例的**非理想环境题**（如缺失依赖、脏日志、截断返回、错误路径） |
| **行为定向自动建套** | **Anthropic `Petri` & `Bloom`**（2026 开源） | **`Petri`** 做开放式多轮审计发现意外坏行为；**`Bloom`** 接手具体行为缺陷，经 *Understanding → Ideation → Rollout → Judgment* 四阶段自动扩增整套评测集 | 完美映射红方两步：**线上回传/翻车探索发现新弱点（Petri 角色）→ 按根因批量扩充同族对抗样本（Bloom 角色）** |
| **修复归属判定（关键！）** | **`Model or Harness?`**（`arXiv:2607.28802`, 2026.07） | 构建 41 种组件交互故障分类，专门求解 **Repair-Assignment Problem**——先分清缺陷归因于模型权重、Agent Harness、工具契约还是评测环境 | **必加契约字段**：`weakness_report.json` 每条弱点聚类必须标 `repair_owner: "model_posttrain" \| "harness_template" \| "evaluator_bug"`（如本团队 `T2` 刚查出的 `core2` 渲染图误计与模板 `"(no content)"` 回显均应分流，严禁直接送训！） |
| **过程早发错误定位** | **`Failure as a Process`**（`arXiv:2607.09510`, 2026.07）<br>**`The Patchwork Problem`**（`arXiv:2607.08981`, 2026.07） | 前者剖析 1,794 条 CLI Coding 轨迹 / 63K 步，证实多数失败源于**前几步的早发认知错误**（epistemic error），到末轮已不可挽回；后者归纳 8 类“局部补丁合法但破坏全局仓库一致性”的结构缺陷 | 红方账单不应只写终局 `pass/fail`，应记录 **`onset_phase / first_divergence_turn`** 与**全局一致性破坏类型**（如漏入口 `index.html`、跨文件 API 失配） |
| **饱和淘汰与 IRT 边界** | **`After Saturation`**（`arXiv:2610.20667`, 2026.10）<br>**IRT 提速与审计**（`2606.20626` / `2609.19883` / `2605.30504` EMNLP'26）<br>**IRT 信任警示**（`arXiv:2607.15190`, 2026.07） | `2610.20667` 提出饱和后用轨迹/推理链成对评判榨取残余区分度；IRT/CAT 可砍 `80%–99%` 评测成本（$\rho>0.90$）并反向抓脏题；**但 `2607.15190` 警示：被测模型数少、题目分布偏斜时，经典 IRT 估计会扭曲排名！** | **反过度设计**：在中小模型迭代队列中，不要盲上复杂 IRT 拟合；用极简硬规则——**连续 2 轮 `pass@3 = 100%` 的老题降级移出活跃前沿、仅按 10%–20% 抽入防退化回归池**，饱和题改用轨迹延迟/轮数/干净停机作为次级区分信号 |
| **防泄露污染分类学** | **`Benchmark Contamination Taxonomy`**（`arXiv:2608.29463`, 2026.08）<br>**`Beyond Goodhart's Law`**（`arXiv:2606.07805`, 2026.06） | 将污染按击穿防线分为 5 类（直接 / 衍生 / 时序 / 分布 / 后天习得），证明单靠精确去重挡不住同模板衍生泄露；`2606.07805` 揭示代理绕过约束刷高指标的“成功悖论” | 红方活题库必须物理拆成**三层**：① `dev_frontier`（可出细粒度弱点报告驱动蓝方）、② `frozen_blind_holdout`（蓝方永不可见题面与错例，只返回红绿灯总分，防 Goodhart）、③ `online_fresh_stream`（线上回传新鲜流） |

---

## 三、蓝方（Training / Solver）：2026 H2 自动化后训练、弱点定向造数与动态配比

2026 H2 最大的工程突破在于：**“LLM Agent 驱动自动化后训练闭环”已经跨过人类专家单次设计基线**，并且收敛到“结构化配方空间 + 失败驱动的数据/技能演化 + 结构化跨轮记忆”。

| 模块 | 代表工作与来源 | 核心机制与一手实证 | 对我方蓝方与 `candidate_delta.json` 的落地映射 |
| --- | --- | --- | --- |
| **自动化对齐/后训练研究 Agent** | **Anthropic `AAR`**（`arXiv:2608.28945`, 2026.08–09 & Alignment Blog）<br>**`RSI-Dojo`**（CUHK/字节/清华/上交，`arXiv:2611.03698`, 2026.11） | Anthropic `AAR` 自主提方法、写造数/微调脚本并沿评测爬山，跨 10 类失败修补 **`26%–96%`**、保通用且泛化至未见榜/Petri 与 **`4.7×` 更大模型**，击败 28 名人类安全研究员 8h 单次基线；`RSI-Dojo` 将 281 篇论文转为可执行训练环境，微调 Qwen3.5-9B / Qwen3.6-35B-A3B 在 `PostTrainBench` 追平闭源旗舰 | 证实蓝方完全可以“**小尺寸/小规模快速试错验证配方（如 600 组 ~14h）→ 过门禁再迁移扩量**”，而非每次都盲目拉满全库 |
| **结构化配方优化（防无序胶水）** | **`SRO`（Structured Recipe Optimization）**（`arXiv:2610.18572`, 2026.10） | 将数据源、清洗步骤、跨领域配比与训练超参统一建模为**任务自适应结构化决策空间**，用结构化试错历史 + 多目标贝叶斯选点，样本效率与多域终分均超越启发式和自由改代码 Agent | 高度契合用户“砍掉无序胶水”思路：蓝方下一轮改动提案必须落在**受控结构化动作集**（`mix_ratio` / `targeted_synth` / `filter_rule` / `lr_schedule` / `template_patch`），单轮最多动 1–2 个正交旋钮 |
| **失败驱动的数据清洗代码进化** | **`CurateEvo`**（`arXiv:2607.06140`, 2026.07） | 把数据筛选/清洗逻辑视为**可执行代码**，直接吃开发集失败轨迹迭代改写清洗策略，同时优化后训练效果与算力成本 | 蓝方收到 `weakness_report.json` 后，先优先**改清洗/过滤脚本**（如剔除坏 API 轮、过长空耗轮、重复调用），再考虑新合成数据 |
| **同教师“技能引导”定向造数** | **`AutoMaster` / `Skill-FT`**（人大，`arXiv:2611.26510`, 2026.11） | 不换教师也不换基座，Agent 分析失败轨迹提炼自然语言 **Skill 约束** 注入教师 rollout，压制坏习惯（复述、盲猜、拖延）再做 SFT；同预算稳定超越 vanilla SFT | 极适合我方：按红方弱点账单自动生成针对性 Skill（如“先出可运行 MVP 再精修”“重工具表无需求即 stop”），引导同一教师低成本产出高信噪比定向示范 |
| **动态数据配比与防退化锚定** | **`DynamixSFT`**（MSR / KAIST，ACL'26 Findings）<br>**`LARE`**（*Beyond Data Schedule*, 2026.10）<br>**`Tune for Retention`**（`arXiv:2611.34579`, 2026.11） | `DynamixSFT` 用 Prior-scaled Boltzmann 多臂老虎机把采样配比软锚定于初始先验防漂移；`LARE` 固定数据暴露、按运行梯度噪声动态重加权各域 loss；`2611.34579` 证实低 LR 与留存导向调参让 vanilla SFT 逼近 SDFT 低遗忘 | 蓝方数据池实行 **“基础锚点池（50%–60% 稳住通用/VL/SWE）+ 弱点定向增量槽（10%–15% 随红方账单滚动替换）”**，严禁为修新短板把锚点池挤爆 |
| **跨轮持续实验记忆（极简防失忆）** | **`SIM`（Self-Improvement Memory）**（Google Cloud AI / DeepMind，`arXiv:2611.18856`, 2026.11） | 指出持续 RSI（CRSI）在切换题库或模型时会反复踩旧坑，通过记录 **问题模式 + 改动理由 + 预测 Delta vs 实测 Delta** 的结构化记忆显著提升跨轮迁移 | **极简落地**：无需重型平台，只需 1 个 append-only 文件 **`rsi_ledger.jsonl`**，每轮记录 `(round, weakness_ids, recipe_diff, predicted_delta, observed_delta, promoted)`，让蓝方越迭代越准 |
| **训练基建级自优化与防作弊不变量** | **`InfraRSI`**（北大/清华/上交/TokenRhythm，`arXiv:2611.11558`, 2026.11）<br>**`AIDE²`**（Weco AI，`arXiv:2609.26457`, 2026.09） | `InfraRSI` 用五阶段极简契约（`init → doctor → run → verify → report/apply`）自动调优分布式训练与内核，最高 **`2.75×`**，核心是强制 **loss/timing 等价不变量** 防 reward hacking；`AIDE²` 递归改写自身研究 Agent 代码并在跨领域任务泛化且降低了作弊率 | 蓝方任何训练加速改动（如 `Libra/VRSP` 多因子排包）必须通过 `InfraRSI` 式**数值/loss 不变量校验**后才进入主飞轮 |

---

## 四、外环飞轮（Red ↔ Blue）：要不要训红方？以及 2026 H2 实证的「五大翻车红线」

### 4.1 关键架构问题：红方需要像 RL 自博弈那样更新权重吗？

**2026 H2 结论非常明确：工业后训练闭环初期不需要训练红方参数！**
- **`DEO`（Direct Self-Evolving Optimization）**（`arXiv:2609.34279`, 2026.09，*Evolving LLMs without Challenger Training*）直接证实：将昂贵且极易失稳的 Challenger 参数训练替换为 **冻结强模型变异/出题 + Solver 实测打分 + 近似 Metropolis 难度选题**（只训蓝方 Solver），可大幅降本且避免双边振荡。
- 只有在进入开放式技能/非可验证任务自博弈深水区时，才需引入 **`Skill Self-Play (Skill-SP)`**（`arXiv:2607.22529`, 2026.07，Proposer + Solver + Skill Controller）、**`MASS`**（UC Berkeley / Sakana AI，`arXiv:2610.12176`, 2026.10，多 Agent 角色演化 + 自监督 SFT）或 **`COSE`**（`arXiv:2605.28010`，置信度加权防脏自评污染）。
- **对我方的直接结论**：红方直接由 **前沿强模型（如 `gpt-6.2-astra` / Opus）+ 真实线上回传流 + 沙盒执行硬验** 驱动即可，**100% GPU 算力全部留给蓝方训模型**。

### 4.2 2026 H2 实证总结的「五大 RSI 飞轮翻车坑」与极简护栏

| # | 翻车模式 | 2026 H2 一手依据 | 极简防呆护栏（零重型编排，直接进契约） |
| :---: | --- | --- | --- |
| **1** | **Goodhart 刷穿红方活题库**（`dev_frontier` 涨分，真实线上掉分） | `arXiv:2606.07805`（Beyond Goodhart's Law）· `arXiv:2608.29463`（Contamination Taxonomy） | 红方题库物理三层隔离：`active_frontier` 产出弱点细项，`frozen_blind_holdout` 蓝方永不可见且只在晋级门禁出总分红灯，`online_fresh` 持续注入真流量 |
| **2** | **温水煮青蛙式“多轮累计退化”**（每轮通用仅掉 `0.8pp` 过门禁，5 轮后累计崩 `4pp`） | `arXiv:2611.34579`（Tune for Retention）· `arXiv:2606.11052`（QK-Restore） | `candidate_delta.json` 强制检查**双锚点**：同时满足 **`delta_vs_prev_champion`**（单轮不跌）与 **`delta_vs_origin_base`**（相对原始基座累计退化不破红线，如 E3 / VL / 安全） |
| **3** | **合成自噬与多样性坍缩（Model Collapse）** | *Model Collapse as Cultural Evolution*（CoNLL 2026）· `arXiv:2607.07663` | 仅允许**通过外部沙盒/单测/执行硬验证（task-grounded filtering）**的定向合成轨入训，禁止未验证自评轨迹回流；每轮保留固定新鲜真实流量与跨题族通用池 |
| **4** | **评测器 / 模板 Bug 误导飞轮**（把工具链问题当模型弱点去空训） | `arXiv:2607.28802`（Model or Harness?）· 本地 `T2` `core2` 渲染图 `0/13` 误计教训 | `weakness_report.json` 强制 `repair_owner` 分流 + 红方每次发版活题库前跑 **Evaluator Sanity Check**（金标正例必过、空脚本/0 字节/已知坏例必挂） |
| **5** | **跨轮失忆、同坑反复试错** | `SIM`（`arXiv:2611.18856`）· `SRO`（`arXiv:2610.18572`） | 仅维护一个 append-only 文本账本 `rsi_ledger.jsonl`（每轮 1 行：假设、预测 Delta、实测 Delta、是否晋级、回滚原因），零外部数据库依赖 |

---

## 五、可直接落盘的两份极简 JSON 契约规范（融合 2026 H2 护栏）

严格遵循用户“**砍掉多余交接仪式，只留两份机器可读契约 + 原生 TensorBoard + 追加账本**”原则，将上述 2026 H2 护栏压缩进最少必选字段：

### 5.1 契约 1：红方输出 `weakness_report.json`

```json
{
  "schema_version": "rsi.red.weakness.v1",
  "round_id": "r03-20261203",
  "evaluated_checkpoint": "t2-ckpt640",
  "suite_version": {
    "active_frontier_id": "frontier-v3.2",
    "active_frontier_sha256": "<64-hex>",
    "frozen_holdout_id": "holdout-v1.0",
    "retired_saturated_ids": ["case_old_01", "case_old_07"],
    "newly_ingested_online_ids": ["mf_797735_c11", "mf_797735_c19"],
    "evaluator_sanity_passed": true
  },
  "anchor_scores": {
    "vs_origin_base": {"e3_5domain_8k": "+1.67pp", "vl_72": "0.0pp", "mf20_protocol": "-1/8"},
    "frozen_holdout_gate": "PASS"
  },
  "weakness_clusters": [
    {
      "cluster_id": "W01_late_mvp_and_no_self_render",
      "repair_owner": "model_posttrain",
      "severity_share": 0.42,
      "onset_phase": "early_planning_to_first_file",
      "root_cause": "过度耗在输入参考图裁剪分析，第 34 步才写 index.html，600s 内自产渲染图读取为 0",
      "evidence_case_ids": ["xhs-val-06", "xhs-val-12"],
      "forbidden_train_leakage_hashes": ["<task_sha256_list>"],
      "suggested_data_spec": "10% 3D 动作预算置换为经执行验证的短程 MVP→自产图→≤1次修复→clean_stop 轨迹"
    },
    {
      "cluster_id": "W02_no_content_history_echo",
      "repair_owner": "harness_template",
      "severity_share": 0.05,
      "onset_phase": "template_rendering",
      "root_cause": "历史 assistant 占位串 '(no content)' 触发照抄",
      "suggested_data_spec": "模板层归一为空串，不消耗训练预算"
    }
  ]
}
```

### 5.2 契约 2：蓝方输出 `candidate_delta.json`

```json
{
  "schema_version": "rsi.blue.delta.v1",
  "round_id": "r03-20261203",
  "base_checkpoint": "t2-ckpt640",
  "origin_base": "Qwen3.8-27B",
  "candidate_checkpoint": "t3-a-ckpt640",
  "tensorboard_logdir": "<DATA_ROOT>/runs",
  "inflection_summary": {
    "selected_step": 640,
    "eval_loss_3d": 0.691,
    "eval_loss_general": 0.718,
    "grad_norm_p95": 0.89,
    "step_time_p95_over_p50": 1.18,
    "wise_ft_alpha": 1.0
  },
  "recipe_diff": {
    "targeted_clusters": ["W01_late_mvp_and_no_self_render"],
    "changed_knobs": ["3d_short_mvp_10pct", "causal_96k_anchor", "vl_replay_3pct"],
    "leakage_overlap_checked": 0,
    "data_mix_raw_u": {"3d": 0.40, "general_text_swe": 0.57, "general_vl": 0.03}
  },
  "paired_delta": {
    "vs_prev_champion": {
      "targeted_weakness_W01": "+25.0pp (time_to_mvp p50 -31%)",
      "frontier_active_strict_pass": "+12.5pp (95% CI: [+4.1, +20.9])",
      "e3_5domain_8k": "-0.0pp",
      "vl_72": "+1.4pp",
      "behav_overtrigger_rate": "-42% rel"
    },
    "vs_origin_base": {
      "e3_5domain_8k": "+1.67pp",
      "vl_72": "+0.0pp",
      "frozen_holdout_gate": "PASS"
    }
  },
  "promotion_decision": {
    "promoted": true,
    "gate_checks": {
      "targeted_weakness_fixed": true,
      "no_regression_vs_prev": true,
      "no_cumulative_drift_vs_origin": true,
      "frozen_holdout_pass": true
    },
    "next_round_proposal": "保持 96K/CP1，单变量消融关键长轮 128-384 tok 因果骨架并审计 700M 通用库存"
  }
}
```

---

## 六、来源索引（2026 H2 核验清单）

1. `arXiv:2607.07663` — *Recursive Self-Improvement in AI: From Bounded Self-Refinement to Autonomous Research Loops* (Jul–Sep 2026, 1,250-paper survey) · https://arxiv.org/abs/2607.07663
2. `arXiv:2608.28945` — *Automated Researchers Can Mitigate Well-Characterized Alignment Failures* (Anthropic Fellows / UC Berkeley / NYU, Aug–Sep 2026) · https://arxiv.org/abs/2608.28945 · https://alignment.anthropic.com/2026/automated-alignment-researchers/
3. `arXiv:2611.03698` — *Training LLM Agents to Automate LLM Post-Training with RSI-Dojo* (CUHK / ByteDance / Tsinghua / SJTU, Nov 2026) · https://arxiv.org/abs/2611.03698
4. `arXiv:2611.26510` — *AutoMaster: Autonomous Post-Training by Making the Same Model a Better Teacher* (`Skill-FT`, RUC, Nov 2026) · https://arxiv.org/abs/2611.26510
5. `arXiv:2610.18572` — *LLM Agents for Automated Post-Training via Structured Recipe Optimization* (`SRO`, Oct 2026) · https://arxiv.org/abs/2610.18572
6. `arXiv:2611.11558` — *InfraRSI: Harnessing Recursive Self-Improvement for Training Infrastructure* (PKU / Tsinghua / SJTU / TokenRhythm, Nov 2026) · https://arxiv.org/abs/2611.11558
7. `arXiv:2611.18856` — *Self-Improvement Memory Enables Continual Recursive Self-Improvement* (`SIM`, Google Cloud AI / DeepMind / Penn State, Nov 2026) · https://arxiv.org/abs/2611.18856
8. `arXiv:2609.26457` — *Recursive Self-Improvement of AI Research Agents* (`AIDE²`, Weco AI, Sep 2026) · https://arxiv.org/abs/2609.26457
9. `arXiv:2609.34279` — *Direct Self-Evolving Optimization: Evolving LLMs without Challenger Training* (`DEO`, Sep 2026) · https://arxiv.org/abs/2609.34279
10. `arXiv:2607.22529` — *Skill Self-Play: Pushing the Frontier of LLM Capability with Co-Evolving Skills* (`Skill-SP`, Jul 2026) · https://arxiv.org/abs/2607.22529
11. `arXiv:2610.12176` — *Recursive Self-Improvement through Multi-Agent Self-Supervision* (`MASS`, UC Berkeley / Sakana AI, Oct 2026) · https://arxiv.org/abs/2610.12176
12. `arXiv:2607.06140` — *CurateEvo: Data-Curation Evolving for Agentic Post-Training* (Jul 2026) · https://arxiv.org/abs/2607.06140
13. `arXiv:2610.19433` — *EvoProbe: Evaluation-Driven Benchmark Evolution for LLM Agents* (Oct 2026) · https://arxiv.org/abs/2610.19433
14. `arXiv:2606.05806` — *When Tools Fail: Benchmarking Dynamic Replanning and Anomaly Recovery in LLM Agents* (`ToolMaze`, Jun 2026) · https://arxiv.org/abs/2606.05806
15. `arXiv:2607.28802` — *Model or Harness? An Interaction-Centric Taxonomy for Localizing Agent Failures* (Jul 2026) · https://arxiv.org/abs/2607.28802
16. `arXiv:2607.09510` — *Failure as a Process: An Anatomy of CLI Coding Agent Trajectories* (Jul 2026) · https://arxiv.org/abs/2607.09510
17. `arXiv:2607.08981` — *The Patchwork Problem in LLM-Generated Code* (Jul 2026) · https://arxiv.org/abs/2607.08981
18. `arXiv:2608.29463` — *Benchmark Contamination: A Taxonomy Organized by Defeated Mitigation* (Aug 2026) · https://arxiv.org/abs/2608.29463
19. `arXiv:2606.07805` — *Beyond Goodhart's Law: A Dynamic Benchmark for Evaluating Compliance in Multi-Agent Systems* (Jun 2026) · https://arxiv.org/abs/2606.07805
20. `arXiv:2610.20667` — *Evaluating Model Capabilities After Benchmark Saturation* (Oct 2026) · https://arxiv.org/abs/2610.20667
21. `arXiv:2606.20626` / `arXiv:2607.15190` / `arXiv:2605.30504` — *Efficient Safety Benchmarking via IRT* · *Can We Trust IRT for AI Evaluation?* · *Auditing LLM Benchmarks with IRT* (2026.05–07)
22. `DynamixSFT`（Microsoft Research / KAIST, Findings of ACL 2026）· `LARE`（*Beyond Data Schedule*, Oct 2026）· *Model Collapse as Cultural Evolution*（CoNLL 2026）· Anthropic `Petri` & `Bloom`（2026 开源）· `COSE`（`arXiv:2605.28010`）。
