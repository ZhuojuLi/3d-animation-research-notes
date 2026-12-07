# 02 · 蓝队造数据四条核心范式的一级源码与算法深拆（含 3D / CAD / Agent 落地映射）

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **调研日期**：`2026-12-07`
- **核验范围**：逐行拆解 `StressEval`、`EvoProbe`、Anthropic `Bloom/Petri`、Meta `Benchmark Factory`、`SWE-bench-Live`、`SWE-Bench++`、GAIR `AgencyBench-V2`、`DyVal/DyVal 2`、`DyCodeEval`、`VeriWorld`、`SEBGen`、`AutoBencher` 与 `Embodied-BenchForge` 的论文算法与本地克隆源码（`repos/`）。

---

## 范式一：失败驱动的定向造题（Failure-Driven Synthesis）

### 1.1 `StressEval`（IJCAI 2026，[`2605.01939`](https://arxiv.org/abs/2605.01939)）：难度卡 + 双视角解耦繁殖

- **形式化输入输出**：给定种子评测集 $\Omega = \{(Q_i, S_i, A_i)\}_{i=1}^N$ 与被测模型 $M$ 的真实错例集 $E = \{(Q_i, S_i, A_i, Y_i)\}_{i=1}^M$，目标是合成既保持原失败根因、又阻断死记硬背且答案唯一可验的新题集 $\Omega^*$。
- **三阶段核心机制**：
  1. **Stage 1 · 结构化错误归因与难度卡（Difficulty Card $\Psi_i$）**：
     $$(\gamma_i, \Psi_i) \sim p_{f_{\text{ana}}}\big(\cdot \mid P_{\text{ana}}(Q_i, S_i, A_i, Y_i)\big)$$
     其中 $\gamma_i \in \Gamma$ 为精确根因标签，难度卡 $\Psi_i$ 强制包含两个固定槽位：
     - **`Bottleneck Step`（瓶颈步骤）**：推理/执行链条断裂的具体环节（例如“表字段单位时间归一化缺失”“Blender 4.2 Principled BSDF Socket 映射错误”“多部件刚体接触面 Z 轴基准对齐缺失”）；
     - **`Trigger`（触发条件）**：诱发该断裂的输入特征（例如“月付与年付混排”“多光源低粗糙度金属反射场景”）。
  2. **Stage 2 · 双视角解耦实例合成（彻底消除根因纠缠）**：
     - **知识/API 压力分支（Knowledge Stress）**：冻结真实知识/API 规范源，将模型缺失的原子事实封装为 **Atomic Knowledge Black Box**，合成必须依赖该原子事实才能求解的依赖感知新题；
     - **推理/执行压力分支（Reasoning Stress）**：严禁一步直接改写原题！先用虚构实体构造自洽的 **虚拟知识源（Virtual Knowledge Source）** 彻底阻断预训练参数记忆，再按 **先生成推理骨架（Reasoning Skeleton：必需证据字段 + 最小操作链 + 瓶颈触发干扰项）→ 再渲染题面** 的两步法生成 $(Q_k^*, S_k^*, A_k^*)$。
  3. **Stage 3 · 双审门禁（Multi-Criteria Gating）**：独立校验 ① 答案对上下文的唯一接地性（Unambiguously Grounded）与 ② 新题是否忠实复现难度卡 $\Psi_i$ 的瓶颈与触发器。

### 1.2 `EvoProbe`（[`2610.19433`](https://arxiv.org/abs/2610.19433) & 本地源码 [`EvoProbe/core/`](https://github.com/Qhovo1/EvoProbe/blob/main/core/generate_question_feedback.py)）：阶段级瓶颈诊断驱动的可执行题演化

- **一级源码审计亮点**（[`generate_question_feedback.py`](https://github.com/Qhovo1/EvoProbe/blob/main/core/generate_question_feedback.py#L28-L160)）：
  - 将每道复杂 Agent 任务拆为 $S_1 \dots S_K$ 阶段子任务，统计 **`phase_reach_rate`（阶段到达率）** 与 **`phase_completion_rate_given_reach`（到达后条件完成率）**，定位全队集中折戟的 Bottleneck Phase；
  - 由多裁判 + Extractor 从轨迹提炼 `success_patterns`（要求新题**不能**被单一廉价捷径绕过）与 `failure_patterns`（要求新题精准诱导弱模型复现 `wrong_hypothesis` / `insufficient_exploration` / `wrong_path_selection`）；
  - **10 条可验证出题硬纪律（直接可迁移至我方蓝队 Prompt）**：① `instruction.md` **只写 WHAT（目标状态与交付约束），严禁写 HOW（步骤提示/函数名/公式）**；② 每个新题必须附带沙盒自证脚本 `solve.sh` + 精确断言 `test.sh`（严禁仅做正则格式或长度校验）；③ 固定 Examiner 与 Solver 配置跨轮对比，实测第 2 轮演化题将 8 个模型的平均 `Pass^3` 从 `10.42%` 压至 `6.25%`（相对降幅 `40.0%`），精准刺穿表面高分。

### 1.3 Anthropic `Petri` & `Bloom`（本地源码 [`anthropic-bloom`](https://github.com/safety-research/bloom/blob/main/README.md) / [`anthropic-petri`](https://github.com/safety-research/petri)）

- **MIT 协议开源双剑合璧**：`Petri` 负责开放式多轮探针发现未知异常行为；一旦锁定某一具体失败模式（如“工具报错后假装成功交卷”“缺图闭眼自夸”），`Bloom` 通过 `seed.yaml` 经 **`step1_understanding → step2_ideation → rollout → judgment`** 四步及正交扰动轴 `variation_dimensions`（如环境噪声、工具超时、上下文压力）一键扩增出可复现的专项压力测试集。

---

## 范式二：真实增量挖掘 + 可执行环境封装（Live Mining & Executable Harness）

### 2.1 Meta `Benchmark Factory`（[`2611.18890`](https://arxiv.org/abs/2611.18890)）：无状态单步 `"Ralph" Loop`

- **架构精髓（反重型多智能体胶水）**：
  - 外部极简 Driver 每轮在**全新干净上下文（Fresh Context）**中唤醒一次 Meta-Agent，只执行 `RESEARCH → LAUNCH → ANALYZE → HILL-CLIMB` 中的**单一步骤**，并将全部状态落盘到结构化文件（称为 `"Ralph" loop`），彻底杜绝长程多轮 Agent 上下文腐烂。
  - 在 `C2` 队列中，初始查询筛出的任务让 `Opus 4.7`（`70%`）与 `Sonnet 4.6`（`68%`）无法拉开差距（$p=0.66$）；Meta-Agent **没有去改评分器**，而是重写 Sourcing Query（将筛选条件收紧为“跨 3–6 个文件且改动 $\ge 50$ 行”），一次性替换了 `81/96` 道题，立刻将两梯队拉开至 `67% vs 59%`，并在全新未见的 `GPT-5.5 vs GPT-5.4`（`65.8% vs 60.5%`, $p=0.004$）与 `Opus 4.7 High vs Low effort`（`60.6% vs 54.4%`, $p=0.002$）上显著迁移成立！

### 2.2 `SWE-bench-Live`（[`2505.23419`](https://arxiv.org/abs/2505.23419) & [`repos/SWE-bench-Live`](https://github.com/microsoft/SWE-bench-Live)）与 `SWE-Bench++`（[`2512.17419`](https://arxiv.org/abs/2512.17419)）

- **`RepoLaunch` + 四类坏题前置过滤**（[`SWE-bench-Live/curation/llm_filter/verify.py`](https://github.com/microsoft/SWE-bench-Live/blob/main/curation/llm_filter/verify.py#L22-L40)）：自动抓取最新 Issue-PR → 识别 CI/README 选基础镜像 → ReAct 交互跑通容器内测试集 → LLM 过滤器剔除 ① 题干过模糊、② 测试含未声明要求、③ 题面直接泄漏解法代码（`SWE-bench+` 曾发现静态榜 `32.67%` 成功案例存在题面解法泄漏！）。
- **`SWE-Bench++` 的两项关键工程突破**：
  1. **模板约束环境合成（Constrained Dockerfile Synthesis）**：用安全加固参数化 Dockerfile 模板约束 LLM 只推断缺失依赖版本，环境构建良率比纯自由命令提取的 `SetUpAgent` **提升 `137%`**（覆盖 11 种语言、3,971 仓、11,133 实例）；
  2. **三态差分测试预言机（State-Differential Oracle）**：对比 `Base`、`Before (仅打 test_patch)`、`After (打完整 PR)` 三态——将 `Before` 态因缺少新符号导致的编译失败识别为 **Feature Request（新功能开发题）** 而非环境错误，使新功能类考题占比大幅突破传统 `SWE-bench`（仅 `9%`）的天花板。

### 2.3 GAIR `AgencyBench-V2`（ACL 2026，[`2601.11044`](https://arxiv.org/abs/2601.11044) & [`repos/GAIR-AgencyBench`](https://github.com/GAIR-NLP/AgencyBench)）：开放式 3D / 前端交付物的可验证化范本

- **一级源码实证**（直接检视 [`AgencyBench-v2/Frontend/scenario3/description.json`](https://github.com/GAIR-NLP/AgencyBench/blob/main/AgencyBench-v2/Frontend/scenario3/description.json) 与 [`eval_task.py`](https://github.com/GAIR-NLP/AgencyBench/blob/main/AgencyBench-v2/Frontend/scenario3/eval_task.py)——**交互式 3D 太阳系场景**）：
  - **怎么把主观开放的 3D Web 场景变成确定性可验任务？** `AgencyBench-V2` 不让模型自由发挥不可测的 HTML，而是在 `description.json` 中把任务拆为 **5 个渐进式多轮子任务（Subtask 1–5）**，并要求交付代码暴露标准化只读遥测钩子（如 `window.app.initializeScene()`, `describeLayout()`, `debugState()`, `telemetry()`, `exportKeyframes()`, `getDiagnostics()`）。
  - Docker 沙盒内的 Playwright 脚本先做**确定性交互回放与状态断言**（例如：调两次 `initializeScene()` 节点数幂等不翻倍、点击 `#play-tour` 1.5s 后 `frameCount >= 3` 且 `exportKeyframes()` 轨道角真实推进、DOM 视口尺寸与内存上限达标），并同步录制截图与 `.webm` 视频送交原子化 Rubric（`yes/no` 逐项核对，未过项由 User Simulation Agent 转成自然语言反馈驱动下一轮自修）。
  - **对我方 3D / CAD / 2D 评测的直接启发**：我方线上 ModelForge 回流题 + XHS 真实需求完全可以按 `AgencyBench-V2` 封装为“首轮建场景 + 第 2/3 轮局部编辑/动画交互修改”的带遥测契约多轮题，精准评测模型在已有代码上做 `Edit` 手术而非全量重写的能力！

---

## 范式三：结构与表层解耦的程序化动态生成（Programmatic / Structural Synthesis）

### 3.1 `DyVal` / `DyVal 2`（MSR，[`2309.17167`](https://arxiv.org/abs/2309.17167) & [`promptbench/dyval/DAG/`](https://github.com/microsoft/promptbench/blob/main/promptbench/dyval/DAG/code_dag.py)）

- **源码级机制**：`GeneralDAG` / `CodeDAG` 按可控节点数 `num_nodes`、分支度 `[min_links, max_links]` 与合法算子约束动态采样有向无环图，**由程序精确算出唯一真值 `answer` 与标准推理链 `inference_steps`**，再交给 `Describer` 映射为不同自然语言表层描述。复杂度完全由图拓扑参数控制，撞题概率趋近于 0。

### 3.2 `DyCodeEval`（Columbia，ICML 2025，[`2503.04149`](https://arxiv.org/abs/2503.04149) & [`repos/DyCodeEval`](https://github.com/SeekingDream/DyCodeEval/blob/main/gen_problem.py)）

- **蜕变测试关系（Metamorphic Testing Relation）**：将任意代码题解耦为 **决定复杂度的算法抽象内核（Algorithmic Abstraction）** 与 **不改变复杂度的场景语境（Context Description）**。
- **四角色流水线**：`Scenario Proposer`（从医疗/金融/交通等场景池采样）→ `Context Generator`（为输入输出变量赋予新物理含义与类型保持映射）→ `Prompt Rewriter`（重写题面）→ `Validator`（用原题 `Canonical Solution` + 隐藏单测做概率预言机校验，确保语义严格等价且难度零漂移）。在 18 个 Code LLM 上直接戳破了静态 HumanEval/MBPP 因污染导致的虚高排名。

### 3.3 `VeriWorld`（NeurIPS 2026 D&B，[`2611.30226`](https://arxiv.org/abs/2611.30226)）：3D 空间参数化生成与三通道受控诊断

- *(注：[`repos/VeriWorld-3D-SWE`](https://github.com/VITA-Group/VeriWorld/blob/main/LICENSE) 为 PolyForm Noncommercial 1.0.0 协议，仅借鉴论文实验设计，严禁拷贝源码。)*
- **核心设计**：用 Python `generate_params.py` 从随机种子采样 3D 几何/布局/物理约束并同步生成确定性 `verify.py`；对同一 3D 实例同时测 **Visual（仅看渲染图）、Structured（给结构化坐标/状态）、Combined（图文同给）** 三通道，一步分离模型到底是死在 **Visual-to-Structure 视觉读图缺口** 还是 **空间几何代码推理缺口**！
- **直接映射到我方 3D / CAD / 2D 蓝队动态造题器**：
  - **CAD（CadQuery / Build123d）**：程序化采样机械零件参数树（法兰孔距 $R$、孔数 $N$、壁厚 $t$、倒角 $c$、布尔槽位角 $\theta$）→ 标准内核直接算出精确 Ground-Truth（体积 $V^*$、表面积 $A^*$、质心 $\mathbf{c}^*$、包围盒 $\text{BBox}^*$、连通体数 $C^*=1$）→ 变换工业零件语境包装成题面 → 评测时 `cad_inspect.py` 做 `<1%` 容差硬断言，**零 LLM 裁判噪声、零泄露可能**！
  - **Blender / Three.js 组合场景**：将底层“空间拓扑骨架 DAG”（如 $K$ 个刚体支撑接触关系、对称轴阶数 $N$、耦合齿轮传动比 $\omega_1/\omega_2$、相机视锥覆盖率与主辅光比）与表层主题（古典亭台 / 蒸汽机械 / 深海潜器 / 实验室仪器）彻底解耦，`judge_inspect_blender.py`（BVH `gap_m` + 射线可见度 + 光度直方图）与 `judge_inspect_threejs.cjs`（WebGL + 帧间运动差分）自动对照参数真值硬验！

---

## 范式四：ZPD 难度自适应与多维探索演化（Self-Evolving Loop with ZPD）

### 4.1 `SEBGen`（2026.09，DOI `10.20944/preprints202609.1250.v1`）+ `AutoBencher`（ICLR 2025，[`2407.08351`](https://arxiv.org/abs/2407.08351)）+ `Embodied-BenchForge`（[`2609.13082`](https://arxiv.org/abs/2609.13082)）

1. **最近发展区（ZPD）闭环控制器（`SEBGen`）**：
   - 实时追踪当前主力模型在各子域的能力估计 $\theta_d$（或滑动窗口通过率 $\bar{p}_d$），将下轮造题目标难度锁定在：
     $$\text{ZPD}_d = [\theta_d,\ \theta_d + w_d] \quad (\text{对应目标通过率窗 } p^* \in [0.25, 0.65])$$
   - 当子域通过率 $>0.80$ 时自动升档（增加组合约束深度 DAG depth、多轮局部编辑复杂度或工具异常注入 `ToolMaze` [`2606.05806`](https://arxiv.org/abs/2606.05806)）；当通过率 $<0.15$ 时先运行欠定义审计，确认题面完备后再适度收窄单步跨度，确保考题始终提供最大梯度/诊断信息量。
2. **五维显式探索价值函数（Replacing Implicit LLM Self-Praise）**：
   - 对每条造题策略 $s$ 按 5 个可量化指标打分：
     $$V(s) = w_1 Q_{\text{valid}}(s) + w_2 \text{Novelty}(s) + w_3 \text{ZPD\_Cov}(s) + w_4 \text{Skill\_Div}(s) + w_5 \text{Evo\_Pot}(s)$$
     其中 **演化潜力 `Evo_Pot(s)`** 对“暴露出清晰、可归因、强弱分化显著的新失败簇”赋高分（如 `0.80`），对“全员满通”或“全员因环境报错挂掉”的策略赋低分（如 `0.20`），配合 Sigmoid 缩放父代选择与变异，跨代维持 `0.91–0.92` 的题库质量稳定性。
3. **四重索引经验档案 + 产物依赖图局部回滚（`SEBGen` + `Embodied-BenchForge`）**：
   - 历史题目按 **语义向量相似度、生成策略谱系、实测难度档、能力子域** 四重索引归档去重；
   - 借鉴 `Embodied-BenchForge`（`2609.13082` §3）的 **Typed Artifact Dependency Graph**，造题流水线中的 `骨架 → 题面 → 参考解/环境 → 验证器` 逐级绑定契约：若验证器发现某题欠定义，仅局部回滚重写题面或剔除该题，不销毁已验证的沙盒环境资产。
