# 01 · 蓝队三大结构性造题陷阱的一手文献印证与本地评测栈（`bench-3d-multiturn-v1` / `rsi/`）实证元审计

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **调研日期**：`2026-12-07`
- **证据等级**：全部指标、相关系数与方程均核验自本地落盘的一手论文全文（`papers/*.txt`）及本机真实多模型评测结果（`${WORKSPACE}/3d-animation-agent/reports/bench-3d-v1-*` 与 `${SHARED_DATA}/ai-employees/rsi/artifacts/`）。

---

## 一、三大结构性造题陷阱的一手实验与数学证据

直接提示强模型“生成更难的评测题”在 2025–2026 年的多项大规模元评测中均呈现系统性坍缩。以下为一手文献中的定量机制拆解：

### 1. 腐败型困难（Difficulty-by-Corruption）：坏题率直接吞噬区分度

- **核心文献**：[`2603.20807_BenchBench-AutomatedGen.pdf`](https://arxiv.org/abs/2603.20807)（NTU，ACM SIGKDD 2026，9 个领域/模态变体、`16.7K` 生成题、`~15K` 核心保留题、`~152K` 模型作答记录）与 [`2611.31839_Spec-Test-Coverage-Gap.pdf`](https://arxiv.org/abs/2611.31839)（Purdue，2026.11）。
- **三大一手定量铁律**：
  1. **做题强 $\neq$ 出题强**：在 `BenchBench` 的“出题模型 × 答题模型”二维矩阵（$M_{a,g}^D$）中，模型的**出题设计能力与答题能力仅呈中等相关（Spearman $\rho \approx 0.37$）**。直接拿最强推理模型裸出题，并不能天然保证低坏题率。
  2. **无效题率（Non-core / Broken%）与区分度强负相关**：`BenchBench` 定义非核心坏题率 $R_{\text{noncore}}(D, g) = 1 - |\mathcal{I}_{D,g}^{\text{core}}| / |\mathcal{I}_{D,g}^{\text{gen}}|$（包含题干歧义 `ambiguous`、参考答案错误 `gold_incorrect`、违反模态/格式约束），实测**无效题率与点二列区分度（Point-Biserial Discrimination）呈强负相关（Pearson $r \approx -0.62$）**。当题目因欠定义或答案漂移而变“难”时，强模型与弱模型同步随机丢分，区分度塌陷。
  3. **人工精选榜同样存在大规模“过指定测试 / 欠定义题面”**：`Spec-Test Coverage Gap (STCG)`（`arXiv:2611.31839`）对人类专家三审筛选出的 `SWE-bench Verified`（500 题）与 `SWE-bench Pro`（731 题）做双家族盲审（`Claude Opus 5.5` + `GPT-6.1 Sol`，仅看题面与测试补丁、**隐藏参考修复补丁防锚定**），发现 **`23%`（117/500）的 Verified 题目与 `35%`（258/731）的 Pro 题目存在测试过指定（题面未声明精确报错文案/私有接口/哨兵返回值，测试却硬断言）**。Top-30 榜单模型在这些坏题上的平均解决率从 `88%` 暴跌至 `31%`；仅放宽未声明断言后，原本失败的 `2,186` 个补丁中有 **`61%` 直接通过**，榜单分数被压低达 `12 pp`。

### 2. 表面诡计漂移（Superficial Trickiness）与根因纠缠（Root-Cause Entanglement）

- **核心文献**：[`2605.01939_StressEval.pdf`](https://arxiv.org/abs/2605.01939)（东南大学/浙大/同济，IJCAI 2026）与 [`2603.20807_BenchBench-AutomatedGen.pdf`](https://arxiv.org/abs/2603.20807) §3.2。
- **核心病理**：
  - `BenchBench` §3.2 明确证明：**对抗意图（`design_type = adversarial`）与推理深度（`declared_difficulty = L1..L5`）是两个正交轴**——无结构引导的“出难题”极易退化为 `shallow-but-tricky`（浅层文字游戏、单位偷换、冷僻字面陷阱），而非多跳组合推理或长程工程执行。
  - `StressEval` §3.2 进一步揭示了失败驱动造题的常见死穴——**根因纠缠（Root-Cause Entanglement）**：若不先把真实错例显式拆分为“知识/API 缺口（Knowledge Gap）”与“多步推理/约束执行断裂（Reasoning Breakdown）”，生成模型在改写题面时会把缺失事实与推理陷阱混杂在一起，导致新题要么变成无法回答的谜语（unanswerable），要么丢失原瓶颈步骤而退化为简单题，完全无法指导红队/训练侧定向修复。

### 3. 评测器自欺（Measurement Hacking）与无参考裁判的共同假阳性盆地

- **核心文献**：Meta [`2611.18890_Benchmark-Factory-Meta.pdf`](https://arxiv.org/abs/2611.18890)（2026.11）与 [`2607.05904_Commit-Before-Inspect-JudgeHacking.pdf`](https://arxiv.org/abs/2607.05904)（Institute of Science Tokyo，2026.07）。
- **两类致命自欺机制**：
  1. **闭环调松尺子（Meta `Benchmark Factory` §V–VI 实证）**：
     - Meta 在 5 个研发团队（Cohorts C1–C5）实测发现：在开发集 C1 上，当底部模型 `Opus 4.5` 因模型 ID 配置错误得 `0%` 时，Meta-Agent 误以为该模型能力低、顺手将及格阈值 $t$ 从 `80` 调低到 `60`，直接导致三个梯队通过率挤压在 `0.012` 以内并骗过早期门禁（后被人工撤回）。
     - Meta 在负向对照实验（Table II）中进一步证明：**若允许自由调节及格阈值 $t$，连“只看 Agent 自述总结、根本不看代码”的 `Self-report grader` 都能在 $t=94$ 时精准卡进有效难度带并满足梯队排序锚点！** 因此 Meta 铁律规定：**Grader 与预期梯队排序全程冻结（不属于合法 Repair 动作），阈值 $t$ 排在修复优先级最末位，且连续两次降阈值必须人工审批**。
  2. **无参考 LLM/VLM 裁判的“合理性偏置盆地”（`arXiv:2607.05904` 定理与实测）**：
     - 当开放式任务使用无 Ground-Truth 参考的 LLM/VLM 裁判直接看候选产物打分时，裁判评估的是 **Plausibility（看起来像对的）** 而非 **Correctness（真对）**，其裁判虚高缺口满足可证伪上界：
       $$\text{VA-GAP} \equiv p_{\text{judge}} - \text{EM}_{\text{true}} = (1 - \text{EM})\cdot\text{FPR} - \text{EM}\cdot\text{FNR} \le 1 - \text{EM}_{\text{base}}$$
     - **惊人反直觉结论（Proposition 2）**：由于不同家族的无参考裁判共享同一个“表面合理性信号 $s$”，**哪怕用 3 个不同家族模型做最严苛的 `MIN` 全票通过集成（Ensemble），依然会放行 `55%` 的高伪装错误答案（单裁判 `FPR = 0.719`）！**
     - **唯一根治手段（Commit-Before-Inspect 去锚定，Proposition 1）**：强制裁判在读取/对齐候选答案之前，**先独立提交预期结构/答案锚点（或基于离线冻结的确定性构件清单核验）**，错误答案的假阳性率立刻从 **`0.719` 暴跌 60 倍至 `0.012`**！

---

## 二、本地评测栈（`bench-3d-multiturn-v1` / `5-suite` / `rsi/`）实证元审计

我们将 Meta `Benchmark Factory`（梯队单调性、难度带、运行健康度）、`Benchmark²`（[`2601.03986`](https://arxiv.org/abs/2601.03986) 的 `DS` 与 `CAD`）及 `BenchBench` 诊断指标，直接运行在本机已落盘的 **`bench-3d-multiturn-v1`（32 题：16 Three.js + 16 Blender，L1–L4 四档）× 6 组真实评测报告** 与 **`ai-employees/rsi/` 代码栈**上，抓出 **6 项一手实证发现**：

### 2.1 实盘响应矩阵概览（`bench-3d-multiturn-v1`，32 题）

| 被测模型 / 运行配置 | 全部 32 题 `exec_pass` | 超时率 `timed_out` | Three.js `pass@t7.0` | Blender `pass@t7.0` | 全集 `pass@t7.0` | 平均视觉分 `mean_vlm` |
|---|---:|---:|---:|---:|---:|---:|
| `Qwen4-35B-A3B` (High, 默认限时) | `1.000` | `3.1%` | `0.750` | `0.375` | **`0.562`** | **`6.93`** |
| `Qwen3.8-27B-Base` (Medium, 默认限时) | `0.969` | `25.0%` | `0.375` | `0.188` | `0.281` | `6.08` |
| `Qwen3.8-27B-Base` (`t3600` 放开限时) | `0.969` | **`3.1%`** | `0.375` | **`0.250`** | **`0.312`** | **`6.26`** |
| `T3-v4pbr-ckpt200` (Medium, 默认限时) | `0.812` | **`43.8%`** | `0.562` | `0.188` | `0.375` | `5.40` |
| `T3-v4pbr-ckpt200` (`t3600` 放开限时) | `0.875` | **`0.0%`** | `0.562` | **`0.250`** | **`0.406`** | **`5.51`** |
| `Qwen3.8-27B-Base` (High, 残缺运行) | `0.250` *(Blender 0/16)* | `12.5%` | `0.375` | `0.000` | `0.188` | `1.92` |

*(注：`pass@t7.0` 定义为 `status == "pass" and not hard_defect and overall_score >= 7.0`；数据源于 `reports/bench-3d-v1-*` 下各 `report/report_data.json`。)*

### 2.2 六大本地评测栈缺口与文献精准映射

1. **缺口 1 · 缺少前置 `Run-Health` 门禁与“墙钟时间 vs 轮数预算”混杂（对应 `Benchmark Factory` §VI & `VeriWorld` `2611.30226`）**：
   - 在 `bench-3d-v1-27b-base-high-20261204` 中，16 道 Blender 题为未跑完的 `0.000` 状态；若不加 `Benchmark Factory` 的前置运行健康检查（核对完成题数、非零轮数、非零输出 token），直接套用 `Benchmark²` 会算出 **`23/32` 题假反转（`CAD = 0.056`）**。
   - 在默认分档墙钟限时（`420/600/900/1200s`）下，`ckpt200-Med` 超时率高达 **`43.8%`**（`27B-Base-Med` Blender 超时率 `37.5%`）；按轮数放开到 `t3600` 后超时率降至 **`0.0%–3.1%`**，`ckpt200` 的 Blender `exec_pass` 从 `0.625` 升至 `0.750`。这直接印证了 `VeriWorld` 与 [`2612.00693`](https://arxiv.org/abs/2612.00693) 的结论：**交互协议与预算口径本身是一阶混杂变量，必须在冻结契约中固定“按轮数封顶 + 充裕墙钟兜底”**。
2. **缺口 2 · 二值执行通过率已触顶饱和，需质量阈值锚定有效难度带（对应 `Benchmark Factory` Cohorts C3/C4）**：
   - 若仅看二值 `exec_pass`（脚本不崩且出图），`Qwen4-35B`（`1.000`）、`27B-Base-t3600`（`0.969`）与 `ckpt200-t3600` Three.js（`1.000`）全部冲破了 `[0.10, 0.85]` 有效难度带上限（`8/32` 道题在全部 6 次运行中 100% 满通），完全丧失区分度。
   - 一旦引入冻结质量阈值 `pass@t7.0`（无硬缺陷且多视角分 $\ge 7.0$），梯队通过率立即落入 **`[0.250, 0.750]` 黄金区分带**，且 `Qwen4-35B-High (0.562) ≻ ckpt200-t3600 (0.406) ≻ 27B-Base-t3600 (0.312)` 全部满足 $\delta \ge 0.05$ 梯队间隔（`Benchmark²` 区分度得分 **`DS = 0.464 > 0.40`** 优等线）！
3. **缺口 3 · 题级 `CAD` 反转与“声明难度 L1–L4 vs 实测难度”倒挂（对应 `Benchmark²` & `BenchBench` Pillar P2）**：
   - **题面/标题诱导的 `CAD` 反转实例**：在 L1 基础题 `js_l1_01_faceted_lantern_prism`（中文名《八角青铜琉璃灯座》）中，最强模型 `Qwen4-35B-High` 仅得 `6.9` 分（未过 `7.0`），而较弱运行反而过线。调取 `report_data.json` 裁判评语可见：英文题干要求 `"circular plinth supporting a hollow octagonal bronze frame"`，模型将底座也做成了八角形，被裁判以 `octagonal_not_circular_plinth` 扣至 `6.9`——这类题级 `CAD` 反转精准暴露了双语标题/几何部件修饰语之间的高歧义摩擦点。
   - **Blender 档位倒挂**：Three.js 的 `L1 → L4` 实测 `pass@7.0` 严格单调递减（`0.917 → 0.625 → 0.333 → 0.125`），其中 `L1`（`0.917`）已超过 `0.85` 饱和线（`js_l1_02_lathe_porcelain_teapot`、`js_l1_04_acrylic_newton_cradle` 连续全过，应降级入 `regression_canary`）；但 **Blender `L1` 实测 `pass@7.0 = 0.250`（`bl_l1_03_brass_table_compass` 与 `bl_l1_04_studio_condenser_mic` 为 `0/6` 全军覆没）反而比 `L3`（`0.292`）更难**，说明人工拍脑袋划分的 `L1–L4` 不能替代实测难度标定。
4. **缺口 4 · 造题模型 / 蒸馏教师 / 视觉裁判的“同家族偏好”未做交叉矩阵剥离（对应 `BenchBench` RQ5）**：
   - 当前 `eval_compare.py` 默认使用单一视觉裁判 `kimi-k3.1-pro`，而训练侧 `data_v4_pbr` 的大量 3D 轨迹同样源自 Kimi 蒸馏/筛选。`BenchBench` 与 Meta `Benchmark Factory` §IV-C 均证实裁判家族会系统性抬升同源风格得分，必须对争议样本或锚点准入引入跨家族双裁判（如 `kimi-k3.1-pro` × `gpt-6.2-astra` / Gemini 视觉通道）+ 确定性几何遥测前置否决。
5. **缺口 5 · 精确去重挡不住“衍生/资产级语义泄漏”（对应 `Contamination Taxonomy` `2608.29463`）**：
   - 现有 `red.py` 依赖 `canonical_task_keys` 精确指纹去重；但我们在 `ds-data-qa` v3.0 用 15-word 归一化 shingle 扫描 `data_v4_pbr` 时，仍抓出 **`33` 例跨后端 3D 语义资产撞题（18 Blender + 15 Three.js）**。[`2608.29463`](https://arxiv.org/abs/2608.29463) 将此类泄漏归为 **Derivative Contamination（衍生污染）**，证明蓝队必须同时运行参数化动态变体（`DyVal`/`DyCodeEval`）与 shingle/embedding 语义防泄漏闸门。
6. **缺口 6 · 静态手工建套，尚无 `hill-climb / holdout` 造题防火墙与自动生命周期流转**：
   - `build_bench_3d_multiturn_v1.py` 与 `eval_5suite_bundle.py` 目前均为一次性手工硬编码静态题集（32 题 + 10 题），`eval_sanity.py` 也仅校验 5 个合成协议探针，尚未建立“多源候选造题 → Hash 强切 `hill-climb/holdout` → 梯队锚点 + STCG 欠定义过滤 → 活跃前沿/回归金丝雀/异常隔离三池自动流转”的蓝队演化闭环。
