# 03 · 蓝队无标注准入门禁、欠定义静态审计与“双样本量区制”IRT 饱和题退役机制

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **调研日期**：`2026-12-07`
- **核验范围**：综合 Meta `Benchmark Factory`（`2611.18890`）、`Benchmark²`（`2601.03986`）、`BenchBench`（`2603.20807` & `2407.13696`）、`Spec-Test Coverage Gap`（`2611.31839`）、`ExLabel`（`2610.39417`）、Ai2 `Fluid Benchmarking`（`2509.11106`）、`tinyBenchmarks`（`2402.14992`）、NeurIPS 2026 `Can We Trust IRT?`（`2607.15190`）、EMNLP 2026 `Auditing LLM Benchmarks with IRT`（`2605.30504`）与 `After Benchmark Saturation`（`2610.20667`）。

---

## 一、无标注准入闸门（Label-Free Admission Gates）：精确公式与参数基线

在没有人工逐题标注真值的情况下，候选评测集 $\mathcal{B}_{\text{cand}}$（严禁动用 `holdout`，仅在 `hill-climb` 子集上判定）入库前必须跑过固定参考模型梯队 $\mathcal{M}_{\text{ref}}$（涵盖强 $\mathcal{T}_{\text{top}}$、中 $\mathcal{T}_{\text{mid}}$、弱 $\mathcal{T}_{\text{bot}}$ 清晰梯队），依次通过 **0 号运行健康门 + 4 道无标注定量闸门 + 1 道欠定义静态审计闸门**：

### 0. 前置运行健康门（Run-Health Pre-Gate，源自 `Benchmark Factory` §VI 血泪教训）
- 对任意参考模型 $m \in \mathcal{M}_{\text{ref}}$，在读取任何分数前强制校验：
  $$\text{completed\_rate}(m) = 1.0,\quad \text{empty\_or\_api\_err\_rate}(m) \le 0.05,\quad \text{timeout\_rate}(m) \le 0.15$$
- 若任一参考模型因服务配置、模型 ID、模板或容器故障触发异常，**直接路由至 `infra_fix`，严禁进入后续能力锚点计算或触发阈值调整**（防止复现 Meta C1 队列与我方 `27B-Base-High` 残缺运行导致的 `CAD` 假报警）。

### 1. 梯队单调性与间隔锚点（Tier Ordering + Margin，Meta `Benchmark Factory` §II）
- 对所有跨梯队有序模型对 $(a, b) \in \mathcal{T}_u \times \mathcal{T}_v\ (u > v)$，要求通过率满足：
  $$r_a - r_b \ge \delta \quad (\text{默认基线 } \delta = 0.05\text{；同梯队内模型不强行排序})$$
- **统计功效实证**：Meta 在 96 题规模下做 `20,000` 次模型标签洗牌蒙特卡洛零假设检验（Table II `Interchangeable models`），证实 $\delta = 0.05$ 时随机抽题单次假通过率 **$\le 0.22\%$**、5 轮内假通过率 **$\le 1.4\%$**（若放松至 $\delta = 0.03$，5 轮假通过率升至 `3.3%–4.9%`）。当单轮题量较小（如 $J \approx 30\text{–}50$）时，辅以配对精确 McNemar 检验与平均连续分单调性（5/5 跨梯队均值有序）联合把关。

### 2. 有效难度带锚点（Informative Difficulty Band，Meta `Benchmark Factory` §II）
- 所有参考梯队模型的整体通过率必须落在非退化区间：
  $$\forall m \in \mathcal{M}_{\text{ref}}:\quad r_m \in [r_{\min},\ r_{\max}] = [0.10,\ 0.85]$$
- 直接拦截全员高分的表面简单集（如 `1–5` 行单文件改动 `0.91–0.95`）、全员 `0.00` 的错配参考集、以及无参考/自述裁判导致的分数通胀（`0.90–1.00`）。

### 3. `Benchmark²` 三项核心元指标（[`2601.03986`](https://arxiv.org/abs/2601.03986) §3 Eq. 1–7）
1. **跨基准排序一致性（CBRC）**：与同领域 $n-1$ 个可信锚点基准的平均 Kendall's $\tau$：
   $$\text{CBRC}(B_i) = \frac{1}{n - 1}\sum_{j \neq i} \tau(r_i, r_j) \quad (\text{优等 } > 0.70,\ \text{合格 } 0.40\text{–}0.70,\ \text{异常 } < 0.40)$$
2. **区分度得分（Discriminability Score, DS）**：归一化分数离散度 × 跨过最小有意义差值（$\epsilon = 0.02$）的模型对比例平方根：
   $$\text{DS}(B_i) = \frac{\sigma_i}{\bar{s}_i}\cdot\sqrt{\frac{\sum_{j < k}\mathbb{I}[|s_{ij} - s_{ik}| > \epsilon]}{m(m - 1)/2}} \quad (\text{优等 } > 0.40,\ \text{低区分度 } < 0.20)$$
3. **能力对齐偏离度（Capability Alignment Deviation, CAD）**：**仅在同一模型家族内部**（参数量或明确推理档位 $M_1 \succ M_2 \succ \dots \succ M_k$，规避跨家族训练分布差异）统计“强模型错而弱模型对”的题级反转率：
   $$\text{inv\_rate}(B_i) = \frac{\sum_{f=1}^F \sum_{q \in Q_i} \sum_{j < l} \mathbb{I}[\neg c_{jq}^{(f)} \land c_{lq}^{(f)}]}{\sum_{f=1}^F |Q_i|\binom{k_f}{2}}, \qquad \text{CAD}(B_i) = \exp\!\big(-\lambda \cdot \text{inv\_rate}(B_i)\big)\ \ (\lambda = 12)$$
   - **解读阈值**：`CAD > 0.60`（即家族内反转率 `< 4.25%`）为高质量；`< 0.40`（反转率 `> 7.6%`）提示存在题干歧义、测试脚本漏洞或评分噪声。
   - **精选降本实证**：基于题级区分度与零反转筛出前 **`35%`** 高质题目，即可保留与全量基准 $\tau \approx 0.93$ 的排序一致性与高 Bootstrap `Stability Score`（Eq. 7, $K=100$）。
   - **⚠️ Meta `Benchmark Factory` §VI 的重要纠偏（防过度清洗偏差）**：在*审计已有基准*时高反转题多为坏题，但在*构建新基准*时，若强行删掉每一道弱胜强单题，会把基准人为裁剪成只迎合新模型特长的有偏子集！正确做法是：**聚合层看总 `CAD > 0.60`，单题层对发生反转的题目只触发坏题核查，仅在确认为题面/评分缺陷时才剔除并沉淀为筛选规则**。

### 4. `BenchBench` 设计者–答题者–裁判矩阵审计（[`2603.20807`](https://arxiv.org/abs/2603.20807)）
- 强制将 **坏题率 `Broken%`（$R_{\text{noncore}}$）** 与区分度并列报告（上线门槛：`Broken% <= 5%`）；
- 对涉及 LLM/VLM 合成题面或 Rubric 裁判的套件，用至少 **2 个异构模型家族**（如 `Kimi` × `GPT-Astra`）交叉核验，剥离 `Self/Family Preference Bias`。

---

## 二、攻克无标注锚点的最大盲区：欠定义题与过严测试静态审计（STCG + ExLabel）

Meta `Benchmark Factory` §IV-A 诚实指出了无标注能力梯队锚点的**唯一结构性盲区**：
> 如果一道题因为**题面欠定义（Under-specified）**或**测试脚本过严（Overspecified Tests）**把强、中、弱所有模型的通过率等比例拉低（例如全部掉 `30 pp`），梯队排序差值 $r_a - r_b \ge \delta$ 与难度带 $[0.10, 0.85]$ **依然会顺利通过**！（Meta 人工抽检中 `100%` 的错误 FAIL 判例全部源于此！）

2026 年 10–11 月的两项开源工作完美补齐了这一前置静态过滤器：

1. **`Spec-Test Coverage Gap (STCG)` 双家族去锚定静态审计**（[`2611.31839`](https://arxiv.org/abs/2611.31839)，本地源码 [`repos/Spec-Test-Coverage-Gap/stcg/`](https://github.com/ObviAvi/Spec-Test-Coverage-Gap/blob/main/stcg/prompts.py)）：
   - **输入隔离铁律**：只给审计模型看 **`(Agent 可见的题面规格 SPEC, 评测测试脚本/Rubric TEST_PATCH)`**，**严禁传入参考答案 `GOLD_PATCH`**（避免裁判被参考实现锚定而把未声明细节合理化！）。
   - **1–4 级量表与双家族合取门禁**：由两个不同厂商的强模型独立枚举测试断言中的每一项要求，标注其属于“题面直述（1）”“常规隐含约定（2）”“锁定了多种合法实现之一（3，轻度过指定）”或“锁定私有命名/内部状态/未声明数值（4，重度过指定）”；当 **`min(Score_A, Score_B) >= 3`** 时拦截该题（验证集实测召回率 **`89%`**，好题误伤率仅 **`4%`**！）。
2. **`ExLabel` 自演化判例经验库**（[`2610.39417`](https://arxiv.org/abs/2610.39417)，本地源码 [`repos/ExLabel-SWE-Audit/core/`](https://github.com/ZJU-CTAG/ExLabel/blob/main/core/agent/agent.py)）：
   - 将每次人工抽检（Human Checkpoint，如每批抽 `5%` 或 `10` 题）确认的欠定义/弱测试判例抽象为结构化规则存入 `experience_bank`（支持 `BM25 + Dense` 检索与 `insert/modify/delete` 收敛防膨胀），将任务清晰度误报率压至 **`3.3%`**，过滤后数据训出的 9B 模型在 SWE-bench Verified 上反超未过滤基线 **`+21.7 pp`**。

---

## 三、IRT 动态选测、小样本失真红线与“双区制”题库生命周期状态机

### 3.1 Ai2 `Fluid Benchmarking` 的 2PL + Fisher 信息自适应选测（[`2509.11106`](https://arxiv.org/abs/2509.11106) & [`fluid_benchmarking/engine.py`](https://github.com/allenai/fluid-benchmarking/blob/main/fluid_benchmarking/engine.py)）

- **Apache-2.0 源码核心方程**（[`irt_utils.py`](https://github.com/allenai/fluid-benchmarking/blob/main/fluid_benchmarking/irt_utils.py#L10-L18) & [`engine.py`](https://github.com/allenai/fluid-benchmarking/blob/main/fluid_benchmarking/engine.py#L8-L45)）：
  - 2PL 正确响应概率：$P_{ij} = \sigma\big(D \cdot a_j (\theta_i - b_j)\big)$，其中 $\theta_i$ 为模型潜能力，$a_j > 0$ 为区分度，$b_j$ 为难度（默认 $D=1.0$）；
  - 单题在当前能力估计 $\hat{\theta}_i$ 处的 **Fisher 信息量**：
    $$I(\hat{\theta}_i, a_j, b_j) = D^2 a_j^2 P_{ij}(1 - P_{ij})$$
    当且仅当题目难度精准对齐当前模型能力（$b_j = \hat{\theta}_i$，此时 $P_{ij} = 0.5$）且区分度 $a_j$ 越高时，Fisher 信息达到峰值 $\frac{1}{4}D^2 a_j^2$；一旦模型进化使 $\hat{\theta}_i \gg b_j$（$P_{ij} \to 1$），$I(\hat{\theta}_i, a_j, b_j) \to 0$，继续每轮重跑该题纯属浪费 GPU！
  - `run_fluid_benchmarking` 每步贪心选取未测题中 $\arg\max_j I(\hat{\theta}^{(t)}, a_j, b_j)$ 并用带正态先验的 MAP 更新 $\hat{\theta}^{(t+1)}$，在 MMLU 等基准上仅用 **`1/50`（2%）题量**即取得比全量静态准确率更高的外部效度与更低的跨步方差。

### 3.2 ⚠️ 关键工程护栏：什么时候**不能**盲信 2PL IRT？（NeurIPS 2026 [`2607.15190`](https://arxiv.org/abs/2607.15190) 18,000 次仿真铁证）

这是把学术论文落地到内部 RSI 飞轮时**最容易踩爆的统计陷阱**：
- Ai2 `Fluid Benchmarking` 与 `tinyBenchmarks` 的前提是拥有 OpenLLM Leaderboard 上 **$N > 100\text{–}5,000$ 个历史模型**的作答矩阵来离线拟合 $(a_j, b_j)$。
- 但 [`arXiv:2607.15190`](https://arxiv.org/abs/2607.15190) §5.3 & §6 在 90 组条件、18,000 次蒙特卡洛仿真中严格证明：
  1. **当已测模型数 $N \le 30$ 时，所有四种 IRT 估计器（`MML-EM`、`MCMC`、`py-irt VI`、`PSN`）均无法可靠恢复 2PL 题目参数**（难度恢复相关系数跌破 `0.50`、区分度恢复跌破 `0.60`；`MML-EM` 总体崩溃/不收敛率高达 `69.45%`，`VI` 在 $N \le 180$ 时部分基准难度恢复仍 `< 0.50`）；只有当 **$N \ge 100$** 时 2PL 题级参数才跨过可靠门槛！
  2. **影响排名恢复的第一杀手是“目标能力附近缺题”（Insufficient Difficulty Coverage）**：当被测模型真值 $\theta_i$ 附近 $\pm 0.2$ 区间内不足 5 道题时，换任何 IRT 估计器或加样本都救不回排名（回归解释度 $R^2$ 从 `0.039` 暴涨至 `0.760`）——这从统计根源上证明了**蓝队持续在 ZPD 造新题比单纯在老题上拟合复杂 IRT 更重要**！

### 3.3 面向实战的“双样本量区制”题库生命周期状态机

结合 `Fluid Benchmarking`（`2509.11106`）、`Can We Trust IRT?`（`2607.15190`）与 `After Benchmark Saturation`（`2610.20667`），蓝队题库采用**随历史模型矩阵规模 $N$ 自动平滑升级的三池流转机制**：

| 状态池 | Small-$N$ 区制判定准则（$N < 100$，日常 RSI 内环主力） | Large-$N$ 区制判定准则（$N \ge 100$，累计矩阵达标且过 ADEMP 自恢复检验 $r \ge 0.80$） | 评测调度与回传动作 |
|---|---|---|---|
| **🟢 `active_frontier`<br>（活跃前沿池）** | 梯队通过率 $\bar{p}_j \in [0.10, 0.85]$，强弱梯队差 $\Delta_{\text{tier}}(j) > 0$ 或点二列相关 $r_{\text{pb}}(j) \ge 0.15$，家族内无持续反转，跨种子方差可控 | 区分度 $\hat{a}_j \ge 0.50$ 且在当前主力模型 $\hat{\theta}$ 处 Fisher 信息 $I(\hat{\theta}, \hat{a}_j, \hat{b}_j)$ 位列前位（$\hat{b}_j \in [\hat{\theta}-0.5, \hat{\theta}+1.5]$） | **每轮必测**；失败样本经 `repair_owner` 分流后，仅将脱敏失败模式聚类（不含 `holdout` 原题！）回传红队/训练侧，并触发下一轮 ZPD 造题 |
| **🟡 `regression_canary`<br>（饱和退役 / 防遗忘金丝雀池）** | 当前前沿梯队（Top-3 Checkpoint/参考强模）**连续 2 轮 `pass@3 = 100%`**（或质量分稳定 $\ge t_{\text{sat}}$） | $\hat{b}_j < \hat{\theta} - 2.0$ 且 $I(\hat{\theta}, \hat{a}_j, \hat{b}_j) \to 0$ | **移出主榜计分母，绝不销毁**；每轮按 **10%–15% 分层抽样**做防遗忘金丝雀监控；若需榨取残余区分度，启用 `2610.20667` **正确轨迹成对比较 / 轮数与 Token 效率** 次级指标（预测误差降 `5.27×`） |
| **🔴 `quarantined`<br>（异常隔离池）** | ① 同家族强弱反转 `inv(j) = 1` 且跨 $\ge 2$ 次运行复现；② 点二列相关 $r_{\text{pb}}(j) \le 0$；③ 跨同配置重复运行翻转率 `> 1/3`；④ STCG 双审 $\ge 3$ | $\hat{a}_j \le 0$ 或 IRT 残差拟合显著异常（EMNLP'26 `2605.30504` dirty-item flag） | **立即移出计分**；仅允许在 `hill-climb` 池触发坏题诊断（修题面或淘汰），`holdout` 池异常题只冻结标记、绝不反哺造题提示词 |
