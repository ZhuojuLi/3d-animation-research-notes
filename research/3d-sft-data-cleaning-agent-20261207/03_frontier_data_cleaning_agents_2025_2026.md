# 03 · 2025–H2 2026 前沿自主数据清理 Agent、多轮代码轨迹清洗与 3D 视觉代码质检体系深度调研

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口、原始提交编号及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **调研日期**：`2026-12-07`
- **负责角色**：Swarm `rl-infra`（外部开源数据清洗 Agent、多轮代码轨迹与 3D 视觉代码管线调研）
- **核验原则**：全部 GitHub 仓库版本/许可证、arXiv 论文编号与提交日期、本地源码逻辑均于 `2026-12-07` 通过一手源码/Atom Feed/arXiv 原文核验；文中严格区分 **H2 2026（2026-07 至 2026-12）最新前沿** 与 **2024–H1 2026 基线体系**。
- **关联文档**：GAIR-NLP 一手事实与协议核查见 [00_gair_factcheck_and_opensource_inventory.md](00_gair_factcheck_and_opensource_inventory.md)；GAIR 内部机制拆解见 [02_gair_nlp_data_agents_deep_dive.md](02_gair_nlp_data_agents_deep_dive.md)；本地 RSI 基线源码见 `data_qa_harness.py`（本地未发布） 与 `ROADMAP.md`（本地未发布）。

---

## 执行摘要（Executive Summary）

我们在 3D SFT 数据上遇到“质量难评定 → 训后效果差”的根因，在 2025–H2 2026 前沿实证中已有清晰答案：**静态单轮堆量、纯文本规则过滤或仅靠终态标量分数（CLIP/单次 Pass），都会把大量“过程噪音、伪视觉修复、截断残尾、未渲染空壳代码”直接喂进 SFT 梯度**。面向我们的 `Qwen3.8-27B` / `Qwen4-35B-A3B` 多模态 3D 代码 Agent 与本地 `ai-employees/rsi/` 管线，本调研横评四大阵营并锁定 **5 项最高杠杆的直接复用 / 洁净室移植决策**：

1. **直接复用 `3DCodeFactory`（Apache-2.0，[`arXiv:2611.28783`](https://arxiv.org/abs/2611.28783)，H2 2026，本地已有完整仓 [3DCodeFactory-repo](https://github.com/3DCodeFactory/3DCodeFactory)）的轮级 `loss_mask` 手术与 5 维难度校准门禁**：其已用同系列 `Qwen3.8-27B` 实证，仅 **5,045 条执行验证多轮轨迹** 即以 **`+8.0` 均分（`66.78` vs `58.78`）** 碾压 `2.03M` 单轮的 `3DCodeVerse`，并反超 2.4T `Qwen3.8-Max`。其 [trajectory.py](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/src/code3dfactory/trajectory.py)（5 类规则轮级 `loss_mask` + 压缩边界切段 + base64 图像 SHA-256 守恒审计）与 [validation.py](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/src/code3dfactory/validation.py)（5 维双底线 `≥0.5` / 均值 `≥0.6` + 几何难度偏移补偿 + **6 次采样需 ≥2 次合格的防“幸运蒙过”双证准入**）可直接复用进我们的 3D 清洗流水线。
2. **用 `CurateEvo`（[`arXiv:2607.06140`](https://arxiv.org/abs/2607.06140)，H2 2026）+ `GAIR DataEvolve`（[`arXiv:2603.14420`](https://arxiv.org/abs/2603.14420)，H1 2026）的“可执行代码策略演化”闭环改造本地只读 `data_qa_harness.py`**：**切勿直接 `git clone GAIR-NLP/DataEvolve` 跑文本改写**（该仓缺 `LICENSE` 且只演化预训练纯文本改写 Prompt）；而应将其 `Observer → StrategyDesigner → Cleaner → QualityJudge` + 双记忆池架构与 `CurateEvo` 融合——演化对象改为**确定性 Python/AST/渲染算子脚本**，并严格加装 [`arXiv:2608.14765`](https://arxiv.org/abs/2608.14765)（H2 2026）验证的“确定性剖析优先 + 保守可逆脚本 + 人工金标 `FPR ≤ 2%` 门禁”。
3. **择优吸收 `Data-Juicer 2.0`（`v1.6.3`，`2026-11-24`，Apache-2.0）与 `DJ-Agents`（`v0.0.3`，`2026-04-20`）的原子化 `ToolSpec` 架构与去污染/去重/Agent 坏例算子**：阿里巴巴在 `2026-03-11` 重构中明确**废弃了专用单场景清理 Agent**，转向“运行时无关的原子 `ToolSpec` + 硬编排 CLI（`djx`）+ 软编排 Skills + 3 层上下文压缩”，并在 `v1.6.3` 上线 `benchmark_contamination_filter` 与 `demos/agent/` 坏例分析算子套件。我们直接复用其去重/去污染与 `ToolSpec` 契约，但**不依赖它做 3D 渲染验证或轨迹 `loss_mask` 手术**。
4. **移植多轮代码 Agent 的四大黄金手术法则**：① **`SWE-Lego`（[`arXiv:2601.01426`](https://arxiv.org/abs/2601.01426)）选择性错误掩码**（屏蔽语法/无效工具参数错误轮，但**保留**正常渲染探查与排错诊断轮，且完整保留上下文让后续自修轮参与梯度）；② **`DeepSWE` Compact Filtering + `3DCodeFactory` 压缩边界切段**（屏蔽超时/超步/截断残尾，零可训轮段自动隔离）；③ **`R2E-Gym` 混合验证器 + `SWE-rebench V2` 不可靠实例过滤 + `RSR`（[`arXiv:2610.02826`](https://arxiv.org/abs/2610.02826)，H2 2026，基于 `Qwen-3.8-27B`）防答案/裁判泄露审查**；④ **`TRIM`（[`arXiv:2607.18161`](https://arxiv.org/abs/2607.18161)，H2 2026）轨迹最小化除 CodeSlop** 与 **`arXiv:2607.17205`（H2 2026）错误重试率主因子排序**。
5. **把已验证的本地 3D 渲染与 Kimi 多视角盲审能力前移至“训前清洗闭环”**：我方 `eval_runner.py`（本地未发布）（Three.js 6 视角+HUD 点击、Blender 4 视角）与 `eval_compare.py`（本地未发布）（Kimi K3.1 Pro 8 并发盲审）目前仅跑在训后评测阶段；只需借鉴 `ArtifactsBench`（`94.4%` 人类排序一致性）、`SVG-RULER`（6 项实例级 Rubric 防标量 Hack）与 `BlenderFORGE`（确定性场景图状态导出），将其接入 `data_qa_harness.py` 下游即可零重复造轮子地补齐 **Execution-Grounded 3D 清洗执行器**。

---

## 一、自主 / Agentic 数据清理框架深度横评（2025–H2 2026）

### 1.1 开源框架全景对比（2026-12-07 实盘核验）

| 框架 / 仓库 | 最新版本与发布日 | License | 核心定位与架构特征 | 多模态 / Agent 轨迹支持 | 3D SFT 轨迹清理短板 | 复用结论 |
|---|---|---|---|---|---|---|
| **Data-Juicer 2.0** [`datajuicer/data-juicer`](https://github.com/datajuicer/data-juicer) (`arXiv:2501.14755`, NeurIPS'25 Spotlight) | **`v1.6.3`** (`2026-11-24`)<br>`v1.6.2` (`11-04`), `v1.6.1` (`10-19`), `v1.6.0` (`09-09`) | Apache-2.0 | 200+ 算子（text/image/video/audio/multimodal）、Ray 分布式与自适应 GPU Microbatching、LiteLLM 后端、v1.6.3 新增 `benchmark_contamination_filter` 与低内存 MinHash/SimHash | **高（原生含 Agent 质检套件）**：`demos/agent/`（`agent_dialog_normalize_mapper`、`agent_bad_case_signal_mapper`、`agent_insight_llm_mapper`、`dialog_clarification_quality_mapper`）、`vlm_ray_vllm_engine_pipeline`、`image_aesthetics_filter`、`image_text_matching_filter` | 无 headless Blender/Three.js 实渲染执行器、无 3D 场景图几何校验、无多轮 `loss_mask` 轮级手术 | **择优复用**：去污染、去重、图像基础滤网与 `Agent Bad-Case` 信号表 |
| **Data-Juicer Agents & Sandbox** [`datajuicer/data-juicer-agents`](https://github.com/datajuicer/data-juicer-agents) / [`data-juicer-sandbox`](https://github.com/datajuicer/data-juicer-sandbox) (`arXiv:2407.11784`, ICML'25 Spotlight) | **`v0.0.3`** (`2026-04-20`)<br>大重构 `2026-03-11` | Apache-2.0 | 4 层解耦（`djx` CLI / `dj-agents` AgentScope 会话 / `skills` → `capabilities/` → 25 个 `ToolSpec` 原子工具 → `adapters/`）；支持 `djx dev` 脚手架生成自定义算子 + `--custom-operator-paths`；Sandbox 提供 Probe-Analyze-Refine 数据-模型协同闭环 | 通过 `ToolRegistry` 统一编排 DJ 多模态配方；具备 3 层上下文防爆策略（工具输出压缩 + 记忆摘要 + Formatter 硬预算） | `djx dev` 偏向生成单样本 DJ 算子模板，缺乏面向失败轨迹的自动化演化评估与 Gold-Set FPR 门禁 | **借鉴架构**：学习其“原子 `ToolSpec` + 3 层上下文管理 + Sandbox 小规模试训反馈”设计 |
| **NVIDIA NeMo Curator** [`NVIDIA-NeMo/Curator`](https://github.com/NVIDIA-NeMo/Curator) | **`1.4.0`** (`2026-10-09`)<br>`1.3.0` (`10-09`), `1.2.0` (`05-15`) | Apache-2.0 | GPU/Ray/SLURM（`SlurmRayClient`）分布式管线，支持语义去重（暴露 `vllm_init_kwargs`）、Nemotron-CLIMB 配方、内置 OpenAI 兼容推理服务 | 强于 TB 级文本、图像、视频、音频预训练清洗与分类 | 面向大规模预训练/视频过滤；对 30K 级复杂多轮 3D 工具轨迹的细粒度交互诊断过重且缺轨迹手术器 | **不引入主链路**：仅在大规模百万级图片/视频语义去重时参考 |
| **Hugging Face DataTrove & FineVision / SmolVLM / FineWeb** [`huggingface/datatrove`](https://github.com/huggingface/datatrove) (`2510.17269` / `2504.05299` / `2406.17557`) | **`v0.10.1`** (`2026-09-30`)<br>`FineVision` v2 (`2026-05-20`) | Apache-2.0 | `DataTrove` 提供流式低内存 `Local/Slurm/Ray` 执行块与 `fsspec` 存储抽象；`FineVision`（24M 样本，200+ 源→185 子集）确立“自动入库+人工抽审 Schema+跨源去重+**66 基准去污染**”标杆 | `FineVision` 覆盖多模态与 GUI/Agent 统一动作空间，人工抽查轨迹可执行保真度 | `DataTrove` 以纯文本流过滤/去重为主，无交互式 Agentic 闭环或视觉代码执行验证 | **借鉴去污染与 Schema 抽审规范**（如 66 榜去污染思想） |
| **Bespoke Curator** [`bespokelabsai/curator`](https://github.com/bespokelabsai/curator) | **`v0.1.31`** (`2026-10-25`) | Apache-2.0 | 面向后训练的大批量结构化 LLM 推理与缓存引擎（自动限流、断点续跑、Structured Output、`Nimble` 数据于 `2026-10-12` 由其清洗） | 支持多模态/结构化 JSON 裁判批调用与 Fireworks/vLLM 后端 | 定位是“批推理/打标执行器”而非自主发现问题并演化策略的 Agent | **备选批量裁判引擎**（我方已有更贴合 内部路由网关/Kimi 缓存的 `data_qa_harness.py`） |
| **Distilabel** [`argilla-io/distilabel`](https://github.com/argilla-io/distilabel) | **`1.5.3`** (`2025-01-28`，2026 全年停滞) | Apache-2.0 | 早期合成数据与 AI Feedback DAG 框架 | 基础文本/LLM 裁判流水线 | **原作者团队已全部离场**（README 顶部明确声明原作者转做他项，2026 全年无正式发版） | **直接 SKIP（禁止引入）** |

### 1.2 深度拆解：`Data-Juicer 2.0` + `DJ-Agents` 的关键工程演进（2026 实盘经验）

直接核查 `datajuicer/data-juicer`（`v1.6.3`）与 `datajuicer/data-juicer-agents`（`v0.0.3`）源码文档，有 **4 项极具工程含金量的演进** 值得我们直接吸收：

1. **架构范式大转向（`2026-03-11` 重构教训）**：`DJ-Agents` README Roadmap 明确划掉了早期的专用智能体 `DJ Process Agent` 和 `DJ Dev Agent`，并坦承：**“停止构建单场景专用数据处理 Agent，转而为通用 Agent 构建运行时无关的原子 `tools`”**。其 4 层结构固定为：
   - **Surface 层**：工程师显式 CLI `djx`（`plan` / `apply` / `retrieve` / `dev` / `tool`）、AgentScope 对话式 `dj-agents`、`skills`；
   - **Capabilities 层**：`capabilities/` 编排端到端用例；
   - **Core Tool 层**：`core/tool/{contracts,registry,catalog}.py` 定义与框架完全解耦的 `ToolSpec / ToolContext / ToolResult / ToolRegistry`，暴露 **25 个显式入参/出参原子工具**（涵盖 `context` 数据集探测、`retrieve` BM25/Regex/LLM 算子检索、`plan` 规范拼装与校验、`apply_recipe`、`develop_operator` 非侵入自定义算子脚手架、`files` 与 `process` Shell/Python 执行）；
   - **Adapters 层**：仅负责把 `ToolSpec` 映射为 AgentScope 或 MCP Schema，不承载任何领域语义。
   - **对我方启示**：我们扩展 `data_qa_tools.py` 时应严格坚持“工具契约与编排器解耦”，让同一组原子工具（`fetch` / `query` / `inspect-images` / `render-verify` / `apply-loss-mask` / `gold-fpr-check`）既可被 CLI 确定性批跑，也可被 Kimi/Claude 清洗 Agent 自主编排。
2. **三层上下文防爆机制（`DJ-Agents` Context Management）**：针对 ReAct 清理 Agent 在大语料检查中工具输出撑爆上下文的痛点，默认启用三层限流：① **Tool-result compaction**（规则压缩入记忆的大回执，全量仅写事件日志）；② **Memory compression**（达到 `DJA_CONTEXT_TRIGGER_RATIO=0.65` 时摘要旧轮、保留最近 `DJA_CONTEXT_KEEP_RECENT=10` 轮）；③ **Formatter hard budget**（`0.85` 硬截断保障不 OOM）。
3. **Agent 交互质量与坏例算子套件（`Data-Juicer v1.6.x` 新增）**：`demos/agent/`（配置文件 `agent_interaction_quality_analysis.yaml` 与零 API 冒烟 `09_bad_case_smoke.yaml`）提供了面向 `messages` 日志的 `agent_dialog_normalize_mapper`、`agent_bad_case_signal_mapper`、`agent_insight_llm_mapper` 及基于 OpenJudge 的 `dialog_clarification_quality_mapper`，并输出结构化 HTML 归因报告。
4. **H2 2026 核心性能与去污染更新（`v1.6.0`–`v1.6.3`）**：
   - `v1.6.3`（`2026-11-24`）：新增 **`benchmark_contamination_filter`**（支持字符/词 n-gram 检测 JSONL/JSON/TXT/gzip 评测语料污染）+ MinHash/选择器低内存优化；
   - `v1.6.2`（`2026-11-04`）：哈希列直读去重（`document_deduplicator`、`image_deduplicator` 避免解码整行）与 10,000 行分批读取；
   - `v1.6.1`（`2026-10-19`）：Ray 吞吐感知 GPU 规划与自适应微批（Adaptive Microbatching）；
   - `v1.6.0`（`2026-09-09`）：LiteLLM 统一后端与配置 Schema 校验。
   - 配套 **`data-juicer-sandbox`**（[`arXiv:2407.11784`](https://arxiv.org/abs/2407.11784)，ICML'25 Spotlight）的 **Probe → Analyze → Refine** 范式：先在小模型/子集上快速探针评估配方收益，再放量至全库，避免盲目清洗伤模型。

### 1.3 H2 2026（2026-07 至 2026-12）自主数据清理与轨迹手术前沿论文精要

2026 下半年，自主数据清理领域发生了决定性范式跃迁：**从“演进纯文本改写 Prompt（DataEvolve, 2026-03）”升级为“基于验证集失败反推可执行清洗代码 + 过程级因果归因 + 保守可逆手术”**：

| 论文 / 方法 | arXiv ID 与提交日 | 时间区间 | 核心机制与关键实证结果 | 对我方 3D 清洗 Agent 的直接启发 |
|---|---|---|---|---|
| **CurateEvo** (*Data-Curation Evolving for Agentic Post-Training*) | [`arXiv:2607.06140`](https://arxiv.org/abs/2607.06140)<br>`2026-07-07` | **H2 2026** | **失败驱动的可执行代码演化**：把清洗策略直接表示为**可执行代码**（而非模糊自然语言 Prompt），每轮用 held-out 开发集上的**失败轨迹**驱动重写策略代码，从固定原始语料动态产出 SFT 数据、RL 数据与推理期记忆库；两阶段优化先提效（诊断高频失败模式→定向过滤/精修/增广），再在成本约束下**裁剪冗余/低效训练轮次**。在 ACEBench-Agent、BFCL-V4、$\tau^2$-Bench 上有标注/野生数据均分分别提升 **`+3.2` / `+2.7`**。 | **直接补齐 `DataEvolve` 短板**：把演化产物定为“可单测 Python 清洗算子代码”，且以我方 `eval_compare` 失败回溯簇作为每轮演化驱动输入！ |
| **Systematic Evaluation of Trajectory Data Curation for LoRA Code Agents** | [`arXiv:2607.17205`](https://arxiv.org/abs/2607.17205)<br>`2026-07-19` | **H2 2026** | 在 `67,074` 条 SWE 轨迹（`32,161` 条解决）上开展 16 组受控 LoRA SFT 实验，提出 **Efficiency（效率）+ Style（风格）** 双轴打分。发现**尺度依赖的质量-数量拐点**：小规模（`500→1,000`）翻倍数据降 CE-loss `~12.7%` 而 TopQ vs Random 差异 `<1%`（`p>0.10`）；到 `2,000` 条以上高质量过滤显著胜出 `3.6%`（`p=0.016`）。消融证实 **Error-Retry Rate（错误重试率）是绝对主导子维度**（单维与全综合打分差异 `<0.2%`）。 | 证明对多轮轨迹做质量排序时，**重复报错/无效重试密度**是最强且几乎零成本的代理指标，同时给出小样本量下先保规模、过 2K 后严抓质量的分层准则。 |
| **TRIM** (*Reducing AI-Generated CodeSlop via Agent Trajectory Minimization*) | [`arXiv:2607.18161`](https://arxiv.org/abs/2607.18161)<br>`2026-07-20` | **H2 2026** | 正式定义 **CodeSlop**（多轮搜索中遗留的试探性编辑、废弃假设与冗余代码残渣）；提出通过**最小化 Agent 轨迹**而非直接删改最终 Patch 来除噪，跨脚手架削减 CodeSlop **`17.9%–32.9%`** 且性能几乎零退化，验证成本仅 Delta Debugging 的一半。 | 直击我方 3D 代码“多轮试错残留冗余 mesh/未使用材质/死代码块”痛点，启发轨迹精简而非粗暴截断。 |
| **DataOrchestra** (*Learning to Orchestrate Per-Example Curation*) | [`arXiv:2607.24717`](https://arxiv.org/abs/2607.24717)<br>`2026-07-27` | **H2 2026** | 打破“全库/全分片一套固定清洗策略”的僵化假设，学习**逐样本编排器**：对每条样本先三分类路由 **`Drop` / `Untouch` / `Clean`**，仅对 `Clean` 样本动态挑选下游算子组合。 | 防止“过度清洗把原本极佳的 3D 黄金轨迹改坏”——必须引入 **`Untouch` 旁路保护通道**！ |
| **Reference-Free Agentic Data Cleaning** (*An Experimental Study of Capabilities and Trade-offs*) | [`arXiv:2608.14765`](https://arxiv.org/abs/2608.14765)<br>`2026-08-14` | **H2 2026** | 7 种 Agent 配置 × 3 领域共 **126 次受控实验**研究“无干净参考真值”下的数据清洗权衡。惊人实证：**纯确定性统计剖析基线的异常检出 F1（`0.561`）高于所有 LLM 配置（最优保守 LLM 配置 F1=`0.421`）**；而加入来源排序、引用对齐、保守修复、可逆脚本与溯源日志后，虽然降低了自动直修激进度，却将不安全/不必要修改压至 **`0`**。 | **强力防幻觉铁律**：无参考真值时严禁让 LLM 盲目全量直改原数据；必须坚持 **“确定性剖析/执行检查先行 + 可逆脚本 + 溯源日志 + 保守修复”**。 |
| **SOPD** (*Step-Level On-Policy Distillation*) | [`arXiv:2608.16333`](https://arxiv.org/abs/2608.16333)<br>`2026-08-17` | **H2 2026** | 在学生自生成轨迹上执行**步骤级在线教师纠偏**，兼得 SFT 长程完整修复路径与 OPD 贴近学生访问状态的优点（ALFWorld 较原生 OPD 暴涨 **`+13.4`**）。 | 为 3D SFT→RL 衔接指路：用当前 27B/35B 学生的真实渲染失败状态，让强教师给出单步纠偏轨迹反哺清洗库。 |
| **FLARE** (*Full-Lifecycle Dense Supervision via Generative Reward Model*) | [`arXiv:2609.23808`](https://arxiv.org/abs/2609.23808)<br>`2026-09-20` | **H2 2026** | 离线因果链回溯框架 **RADAR** 从失败/长程轨迹中提取无后见之明的步骤级风险监督，蒸馏轻量生成式奖励模型（GRM）；在 SFT 阶段用于**过程感知轨迹重排筛选（带来 `+19.13%` 相对 SFT 增益）**，推理阶段拦截高风险步断点重跑（N=1 胜全局采样 N=5 且省 5× token）。 | 解决 3D 多轮轨迹“只看终态渲染过不过、看不清哪一步把场景改崩”的信用分配盲区。 |
| **RSR** (*Scaling Trajectories for Complex Tasks through Recursive Self-Rewrite*) | [`arXiv:2610.02826`](https://arxiv.org/abs/2610.02826)<br>`2026-10-02` | **H2 2026** | **直接以 `Qwen-3.8-27B` 为底座！** 多脚手架发现解（`3K` 题解出 `759` 题，超最强单脚手架 `+34.3%`）→ Planner 抽取程序化 Runbook → **Critic 严格筛查 Verifier 泄露与答案泄露并递归修订** → Executor 在全新沙盒下按通用脚手架重放执行，将 `2,001` 条源轨迹扩增并净化为 **`11,094` 条高质量重写轨迹**；SFT 后 `Qwen-3.8-27B` 在 Terminal-Bench 2 pass@3 **`57.0% → 74.2%`**、TB-4 **`1.5% → 9.1%`**、过程奖励 `0.21 → 0.29`。 | **与我方底座同型号的最高价值范式**：遇到带脏探索/异构脚手架/截断噪音但终态思路正确的 3D 轨迹，不直接文本改写，而是**抽 Runbook → 查防泄露 → 进干净 Blender/Three.js 沙盒重放拿洁净多轮轨迹**！ |
| **Curation-Bench** (*Can Generalist Agents Automate Data Curation?*) | [`arXiv:2606.04261`](https://arxiv.org/abs/2606.04261)<br>`2026-06-02` | H1 2026 末 | 在 VLM 指令微调数据策展基准上，揭示通用编码 Agent 存在 **“执行-研究鸿沟（Execution-Research Gap）”**：自由提示下 Agent 只会做局部阈值微调；但加入**强制“引用-实例化-改造既有方法家族”的脚手架**后，Agent 无人工干预即组合出在 **1/10 数据预算下击败强发布基线** 的策展策略。 | 警示我们给清洗演化 Agent 必须内置“方法家族知识库与结构化假设卡片”，不能只靠开放式 Prompt 碰运气。 |

---

## 二、多轮代码 Agent 轨迹清洗系统拆解（2025–H2 2026）

多轮软件工程（SWE）与终端 Agent 在轨迹清理上比 3D 领域早演进 12–18 个月，其踩过的坑（死循环、截断、蒙混过关、学坏报错习惯）与我们 3D Blender/Three.js 多轮轨迹高度同构。

### 2.1 主流多轮代码轨迹清洗系统横向对比

| 系统 / 模型 | 一手论文 / 仓库与日期 | 轨迹规模与环境 | 死循环 / 冗余裁剪策略 | 上下文压缩 / 截断处理 | 防“未验证 / 幸运蒙过”与防污染 | 轮级 `loss_mask` vs 恢复轮保留 |
|---|---|---|---|---|---|---|
| **SWE-Gym** | [`arXiv:2412.21139`](https://arxiv.org/abs/2412.21139) (`2024-12-30`, ICML'25)<br>[`SWE-Gym/SWE-Gym`](https://github.com/SWE-Gym/SWE-Gym) | `2,438` 真实 Python 仓可执行环境 | 基础 Rejection Sampling SFT（仅保留单测通过轨迹） | 截断长轨迹（后期研究指出单纯按长度丢弃会损失复杂问题样本） | 强依赖仓库原生单测 + Git 历史清理防读取未来 commit + 结果验证器 TTS | 标准角色掩码（仅 Assistant 算 loss），未做细粒度失败轮屏蔽 |
| **SWE-smith** | [`arXiv:2504.21798`](https://arxiv.org/abs/2504.21798) (`2025-04-30`, NeurIPS'25 Spotlight)<br>[`SWE-bench/SWE-smith`](https://github.com/SWE-bench/SWE-smith) (`v0.0.6`, MIT) | `50K` 合成故障实例（`128` 仓），共享单仓 Docker 降存储 | 仅保留打破 `≥1` 单测且修复后全绿的轨迹；基于步数与轨迹完整性筛滤 | 控制最大交互步数，丢弃未收尾截断轨迹 | 合成 Bug 必须触发 Fail-to-Pass 测试反转，从源头杜绝“无测试空过” | 依赖结果通过过滤 + 标准工具输出屏蔽；未显式保留失败轨迹内子段 |
| **R2E-Gym** | [`arXiv:2504.07164`](https://arxiv.org/abs/2504.07164) (`2025-04-09`)<br>[`R2E-Gym/R2E-Gym`](https://github.com/R2E-Gym/R2E-Gym) | `8.7K+` 程序化合成环境（SYNGEN 逆向 commit+单测生成） | 过滤无效工具调用与冗余探索轨迹 | 固定最大回合窗口过滤 | **核心贡献：混合验证器（Hybrid Verifier）**——证明纯执行单测（低区分度）与纯非执行裁判（风格偏置）各自在 `42–43%` 触顶，二者互补合体推至 **`51%`** | 轨迹级过滤 + 混合验证重排选优（Best-of-N） |
| **SWE-rebench & V2** | [`arXiv:2505.20411`](https://arxiv.org/abs/2505.20411) (`2025-05-26`) & [`arXiv:2602.23866`](https://arxiv.org/abs/2602.23866) (`2026-02-27`, ICML'26) | V1 `21K` Python；V2 **`32,079`** 容器化任务（20 语言 / `3,617` 仓）+ `120K+` RL 任务 | 配合 OpenHands 采集 `67K+` 轨迹，按结果与工具链有效性做 RFT 筛滤 | 记录超限/超时元数据标签 | **多 LLM 裁判集成过滤不可靠/脆弱实例（unsound/flaky）** + 标注“过严单测/欠规范描述”混杂因子 + 严格时间切分与断网/Git 防作弊锁死 | 发布结构化轨迹元信息，供下游按效率/风格与混杂因子二次过滤 |
| **OpenHands** | [`OpenHands/OpenHands`](https://github.com/OpenHands/OpenHands) (`v1.49.0`, `2026-12-05`) + `nebius/SWE-rebench-openhands-trajectories` | 行业事实标准多轮脚手架，支撑 `67K+` 公开轨迹 | 日志含大量终端报错循环，需外挂轨迹过滤（如 `2607.17205` 重试率排序或 `TRIM` 剪枝） | 工程实践暴露“**Compaction Death Loop**”（按朴素 token 阈值反复触发摘要锁死），需结构化里程碑压缩 | 环境容器隔离 + 配合 `SWE-rebench` 防 `git log`/外部 `curl` 泄露 | 产出原生事件流 `output.jsonl`，由下游训练器映射 `-100` 掩码 |
| **DeepSWE** | `agentica-org/DeepSWE-Preview` (`rLLM`, 2025) | 基于 `R2E-Gym` 纯 RL 训练 Qwen-32B 思维模型 | 纯 RL 稀疏结局奖励 + 步数/长度归一化（Dr.GRPO） | **核心贡献：Compact Filtering**——显式将触发 **Max Context / Timeout / Max Steps** 的截断轨迹从损失计算中**完全掩码排除**，不误判为 0 分负样本 | 沙盒单测执行结果 + TTS 混合验证 | 轨迹级截断掩码（防截断噪音扭曲梯度） |
| **Kimi-Dev** | [`arXiv:2509.23045`](https://arxiv.org/abs/2509.23045) (`2025-09-27`) | Agentless 技能先验 + 仅 **`5K`** 公开多轮轨迹 SFT 适配（SWE-bench `60.4%` workflow / `48.6%` agent） | 先用单轮可验证定位/编辑/反思洗净技能先验，避开直接硬啃海量脏多轮轨迹 | 单轮结构化阶段切分避免长程上下文漂移 | 每步单测可验证（BugFixer + TestWriter 双验证） | 先洁净单步先验、再少量精挑多轮微调 |
| **SWE-Lego** | [`arXiv:2601.01426`](https://arxiv.org/abs/2601.01426) (`2026-01-04`, H1 2026) | `32K` 实例 / `18K` 验证轨迹；**纯 SFT** 将 Qwen3-8B/32B 推至 `42.2% / 52.6%`（TTS@16 `49.6% / 58.8%`） | 按难度由短到长做课程学习（Difficulty Curriculum） | 保留完整错误上下文避免分布漂移 | 真实仓 + 合成实例互补验证 + 验证器 TTS | **核心贡献：选择性步骤级错误掩码（Selective Error Masking）**——正则区分工具语法/参数报错（**屏蔽 loss**）与有价值的 Bug 复现/测试失败（**不屏蔽**），同时保留后续修正轮参与训练！ |
| **CLEANER** | [`arXiv:2601.15141`](https://arxiv.org/abs/2601.15141) (`2026-01-21`, H1 2026) | 面向 4B–7B 参数受限工具调用 Agent | **核心贡献：SAAR（相似度感知自适应回滚）**——利用模型自身纠错结果在采集期回溯替换失败段，直接构造自净化轨迹，训练步数降为 **1/3** | 缩短无意义报错上下文膨胀 | 仅当自纠错产生有效进展时触发语义相似度分级替换 | 用“轨迹级自净化重写”替代被动留脏，避免结果奖励误强化错误试探步 |
| **Qwen3-Coder-Next & GLM-5** | [`arXiv:2603.00729`](https://arxiv.org/abs/2603.00729) (`2026-02-28`) & [`arXiv:2602.15763`](https://arxiv.org/abs/2602.15763) (`2026-02-17`) | Qwen3-Coder-Next (80B-A3B) 大规模可验证环境合成；GLM-5 异步 `slime` RL + DSA 长上下文 | 过滤死循环、未落地幻觉推理与隐藏答案泄露；仅留可验证执行链 | 长上下文打包（sequence packing）严格配合 `flash_attn_varlen` 与样本边界 `-100` 掩码防跨轨迹梯度泄漏 | 可验证沙盒环境 + 异步离线/在线环境反馈闭环 | 严格屏蔽 system/user/tool observation（`-100`），仅训练有效助手推理与工具调用 |

### 2.2 四大核心轨迹手术难题的 2025–H2 2026 工业共识

1. **死循环与重复报错（Dead-End Bash/Edit Loops）如何清理？**
   - **共识**：既不能原样喂给 SFT（[`arXiv:2607.17205`](https://arxiv.org/abs/2607.17205) 实证错误重试率是摧毁 LoRA 代码 Agent 的头号杀手），也不能一刀切删除所有长轨迹（会抹掉复杂任务的排错先验）。
   - **最佳实践三件套**：① **低成本机械检测**：`3DCodeFactory` 的 `zlib` 压缩比 `<0.10` + 重复行频次 + 滑动窗口空洞意图填充词检测；② **冗余编辑剪枝**：`TRIM`（`2607.18161`）剔除最终产物未引用的废弃试探编辑；③ **回溯净化 / 沙盒重放**：`CLEANER`（SAAR）或 `RSR`（抽 Runbook 进干净沙盒重放）。
2. **上下文压缩截断（Context Compaction Cuts）如何处理？**
   - **致命坑**：我方本地 `data_qa_harness.py` 盲审已实锤发现 `compaction_summary_only_target`（摘要后残尾只有一句空洞结束语）与 `split_empty_think_externalization`；OpenHands 社区也反复踩中“压缩死循环”。
   - **最佳实践**：参考 **`3DCodeFactory/trajectory.py`** 的 `segment_at_compaction()` + **`DeepSWE`** Compact Filtering——在 `compact_boundary` 或 Token 窗上限处硬切为独立训练段，摘要注入为 `role="user", loss_mask=True` 的前缀条件；若切出的尾段中可训助手轮数 `trainable_assistant_turns == 0` 或以 `finish_reason=="length"` / 超时 / 超步截断结束，**必须整段隔离（`quarantined=True`）或屏蔽该异常终结轮**。
3. **如何揪出“未验证 / 幸运蒙过（Lucky Pass）”与作弊泄露？**
   - **共识**：单一终态二值信号（单次渲染不报错 / 单次单测通过）存在严重假阳性。
   - **最佳实践三道防线**：① **执行验证 × 语义裁判混合（`R2E-Gym`）**，防止执行器低区分度与纯 VLM 风格偏置；② **多次独立采样双证准入（`3DCodeFactory` `qualifying_required=2 / max_rollouts=6`）**，淘汰靠随机运气撞过一次的脆弱任务与侥幸轨迹；③ **裁判集成除脏题 + 防泄露审计（`SWE-rebench V2` + `RSR` Critic + `Data-Juicer v1.6.3 benchmark_contamination_filter`）**，同步锁死只读产物哈希校验（防验证脚本偷改交付文件）。
4. **轮级 `loss_mask`：屏蔽失败工具调用 vs 保留纠错恢复轮（最关键设计！）**
   - **核心法则（`SWE-Lego` + `3DCodeFactory` + `GAIR-NLP/Med` 合流共识）**：
     - **必须 `loss_mask=True`（不算梯度，但保留在输入上下文中！）的助手轮**：① 协议标签/伪 JSON 调用泄露；② 触发语法错误、参数缺失、未知工具或运行时 `Traceback` 的失败工具调用轮；③ 陷入重复推理循环的轮次；④ 跨段重复 `tool_call_id`；⑤ `max_tokens` 异常截断或空回复。
     - **绝对不能屏蔽（必须 `loss_mask=False` 正常算梯度！）的助手轮**：① **紧接在报错/黑屏/视觉缺陷反馈之后的“有效修复轮（Self-Correction / Recovery Turn）”**——模型必须看到前文错误上下文，并学会输出正确修复动作！② **`SWE-Lego` 强调的“有意探查性失败”**（如首次渲染试拍发现遮挡、主动运行校验脚本发现穿模），前提是下一轮确有 `MED`（[`arXiv:2602.01334`](https://arxiv.org/abs/2602.01334)）定义的正向 **Call Gain**（确实根据视觉证据把渲染修好了，而非对着黑屏/省略图胡编自夸）。

---

## 三、3D 与视觉代码 SFT 数据质量管线深度解析（2025–H2 2026）

### 3.1 标杆源码级拆解：`3DCodeFactory`（[`arXiv:2611.28783`](https://arxiv.org/abs/2611.28783)，`2026-11-21`，Apache-2.0）

本地已完整克隆 [3DCodeFactory-repo](https://github.com/3DCodeFactory/3DCodeFactory)，经逐行核读 [workflow.py](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/src/code3dfactory/workflow.py)、[validation.py](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/src/code3dfactory/validation.py)、[trajectory.py](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/src/code3dfactory/trajectory.py) 与裁判提示词 [P09.txt](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/assets/prompts/P09.txt) / [P10.txt](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/assets/prompts/P10.txt) / [P11.txt](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/assets/prompts/P11.txt)，这是目前**与我方技术栈（Blender + Three.js + `Qwen3.8-27B`）匹配度 100% 的公开最优参考实现**：

1. **实证威力（质量彻底击败数量）**：全库仅 **`5,045` 条验证轨迹**（`2,920` Blender + `2,125` Three.js，总计 `5.52B` tokens，中位代码 `4,270` LOC，均值 `413.6` 次工具调用），在相同测试套件（BlenderWorld / P3D-Bench / 3DCodeBench）上：
   - 训 `Qwen3.5-9B`：均分超 `2.03M` 单轮 `3DCodeVerse` **`+21.8`**（BlenderWorld 暴涨 **`+50.75`**）；
   - 训 **`Qwen3.8-27B`**：均分达 **`66.78`** vs `3DCodeVerse-2M` **`58.78`**（**`+8.0`**），且综合反超 2.4T 旗舰 `Qwen3.8-Max`！
2. **13 节点 LangGraph 确定性验证流水线（[workflow.py](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/src/code3dfactory/workflow.py#L258-L276)）**：
   - **任务与 Rubric 生成端（`P01–P07` + `decontaminate`）**：原始文本路由分类 (`P01`) → 视觉方案与参考图生成/质检 (`P02–P03`，最多 3 张候选) → 以参考图为视觉锚点生成结构化建模规范与交互需求 (`P04`) → 同步生成三组顺序编号 Rubric (`P05`：`R_vis` 3–6 项、`R_spec` 2–5 项、`R_func` 0–3 项，静态 Blender 强制禁用 `R_func`，每项必带 `{0,1}` 或 `{0,0.5,1}` 文字锚点) → 包自审修订 (`P07`，最多 2 轮) → 1–5 级内容/几何难度评级 (`P06`) → **四榜强制去污染**（`decontaminate` 强制同时筛查 `BlenderWorld`、`P3D-Bench`、`3DCodeBench`、`BlenderGym` 并做 Few-shot 参考图 SHA-256 排重）。
   - **执行取证与不可变防篡改端（`P08–P11`）**：
     - **`P09`（[P09.txt](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/assets/prompts/P09.txt)）实机渲染取证 Agent**：强制从交付 `.blend` 或 headless Chromium 实跑 Three.js 渲染（**严禁复用提交目录里自带的静态截图**！）；强制采集 **4 组互补视角**（`reference_*` 1 张参考对齐视角 + `overall_*` 3 张多角度全局 + `local_*` 3 张局部构件特写 + `task_*` 按 `R_vis` 补拍视角）；通过旋转/俯仰/缩放实测 **Display Stability 5 档（`s_stab ∈ [0.2, 1.0]`）** 查穿模、Z-fighting 闪烁、黑屏与裁剪面失效；代码层 `checked_files()` 校验产物哈希，**若取证器修改任何原始提交文件直接抛异常失败**。
     - **`P10`（[P10.txt](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/assets/prompts/P10.txt)）多模态视觉裁判**：逐条按 `{0, 0.5, 1}` 锚点打分 `s_vis`，每条必须引用真实渲染路径 `evidence_files`；**严禁把参考图内容误当成生成物内容**；明确区分“视角清晰但构件缺失（判 0/0.5）”与“视角被遮挡未拍到（标记 `insufficient_evidence` 并触发 `recapture_requests`，流程 **Fail-Closed** 挂起为 `needs_evidence` 绝不放行）”；同步给出 4 子维（空间合理性 / 细节完整度 / 材质光照 / 整体表现）5 档美学分 `s_aes`。
     - **`P11`（[P11.txt](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/assets/prompts/P11.txt)）规格与交互实测验证器**：在沙盒内执行 `bpy` / DOM + Three.js 场景图实测脚本，量测真实 3D 包围盒尺寸、对象数、独立网格层级与材质分配（**“Verify Live Scene State Over Source Declarations”——绝不因源码里有变量名或注释就给分**）；对 Three.js 逐项用 Playwright 真实点击按钮/拖拽滑块并对比动作前后截图（`func_init.png` vs `func_F01_after.png`）与场景图状态计算 `s_func`。
3. **几何难度补偿 + 双底线 + Best-of-2 配对准入（[validation.py](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/src/code3dfactory/validation.py#L58-L93) & [workflow.py](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/src/code3dfactory/workflow.py#L232-L256)）**：
   - `adjusted["vis"] = min(1.0, raw["vis"] + geometry_offsets[geo_score - 1])`，默认偏移 `[0.0, 0.006, 0.022, 0.052, 0.060]`，避免高难度复杂几何被视觉分系统性误杀；
   - **单条合格门禁**：全部适用维度（`vis, spec, [func], stab, aes`）均 **`≥ 0.50`** 且均值 **`≥ 0.60`**；
   - **任务准入门禁**：同一任务最多采样 `max_rollouts=6` 次，必须至少产出 **`qualifying_required=2` 条独立合格轨迹** 才允许入库（取均值最高、平手取更早索引），否则标 `discarded_unpaired` 整题淘汰——从根本上消除“仅靠 1/6 运气蒙过”的噪声样本！
4. **轮级 `loss_mask` 手术导出器（[trajectory.py](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/src/code3dfactory/trajectory.py#L116-L276)）**：
   - `segment_at_compaction()`：在 `compact_boundary`/`compaction`/`summary` 边界或 `393,216` token 窗口处切段，摘要作为 `loss_mask=True` 的 user 前缀；
   - `apply_turn_loss_masks()`：非助手轮全部 `loss_mask=True`；助手轮默认可训（`loss_mask=False`），命中以下 **5 条精确规则** 中任意一条即标 `loss_mask=True`（写入 `_turn_mask_rules` 溯源，**仍保留在上下文中，后续自修轮照常训练**）：
     1. `protocol_leakage`：正文或工具参数含 `<invoke>/<tool_call>/DSML/<|im_end|>/</?think>` 或无正式 `tool_calls` 却输出伪 JSON 调用块；
     2. `repetitive_reasoning_loop`：`≥4000B` 且 `zlib` 压缩率 `<0.10`；或 `len≥4` 同一行重复 `≥8` 次且累计 `≥120` 字符；或 8 句滑窗内 `≥6` 句短于 40 字的空洞意图词（`let me / i will / ok / wait`）；
     3. `tool_execution_error`：配对 `tool` / `tool_result` 返回 `is_error=True`、`exit_code!=0` 或匹配 `Traceback / SyntaxError / ReferenceError / TypeError / NameError / IndentationError / InputValidationError / unknown tool`；
     4. `duplicate_tool_target`：跨段重复的 `tool_call_id`；
     5. `abnormal_ending`：`finish_reason=="length"` / `stop_reason=="max_tokens"` 或空内容+空思考+无工具调用。
   - 若某段 `trainable_assistant_turns == 0` 自动标记 `quarantined=True`；同时对每张 base64 图像做 SHA-256 哈希提取，确保多模态载荷清洗前后零静默丢失。

### 3.2 其他 2025–H2 2026 3D 与视觉代码 SFT 质检管线全景对比

| 系统 / 论文 | arXiv ID 与日期 | 领域与引擎 | 核心自动化质量门禁（渲染 / 几何 / 视觉裁判 / 轨迹手术） | 关键实证与可借鉴组件 |
|---|---|---|---|---|
| **3DCodeVerse** | [`arXiv:2610.22341`](https://arxiv.org/abs/2610.22341)<br>`2026-10-15` (**H2 2026**) | Blender / 通用 3D 代码（`3DCodeVerse-2M`） | 每个独立程序打包源码+依赖资产+验证记录；多智能体 DAG Harness 结合 **代码执行检查 + 空间尺寸测量 + 视觉反馈** 自动迭代修订（在 Claude Opus 5.5 上对 Claude Design 达成 `90%` 人工胜率） | 借鉴其“程序+资产+验证回执一体化打包”与空间量测节点；但 `3DCodeFactory` 已证明 2M 单轮仍远不如 5K 验证多轮轨迹 |
| **BlenderFORGE** | [`arXiv:2611.10768`](https://arxiv.org/abs/2611.10768)<br>`2026-11-07` (**H2 2026**) | Blender `bpy` 响应式场景编辑（Qwen3-VL-8B / Qwen3.5-9B） | 覆盖 4 类**状态可确定性验证**的编辑家族（物体摆放、形态键 Shape-Key、光照、材质）：扰动构造数据 → 隔离 Blender Sandbox **确定性执行并导出结构化场景状态**计算闭环奖励 → 离线教师轨迹冷启动 SFT + `AgentLoop-RL` | **极佳补位**：解决纯 VLM 对精细坐标偏移、灯光明暗、材质属性判断漂移的问题——引入**确定性 `bpy` 场景图状态 Diff** 作为零幻觉硬指标 |
| **BlenderGym** | [`arXiv:2504.01786`](https://arxiv.org/abs/2504.01786)<br>`2025-04-02` (CVPR'25) | Blender 闭环 3D 图形编辑评测 | 闭环代码重建/编辑评测（几何、光照、材质），实证**验证器本身也能通过推理期缩放变强**，且算力应在生成与验证间非均匀最优分配 | 印证“在清洗裁判端多花验证算力（如多视角+多票盲审）比盲目堆低质生成算力更划算” |
| **SceneCraft** | [`arXiv:2403.01248`](https://arxiv.org/abs/2403.01248)<br>`2024-03-02` (基线) | Blender 复杂多资产场景（达百资产） | 场景图蓝图 → 数值空间约束脚本 → VLM 渲染图迭代精修 → 复用函数库学习（Library Learning） | 借鉴“场景图约束校验”思路检查物体悬空、穿模与相对朝向 |
| **CAD-Coder** | [`arXiv:2505.14646`](https://arxiv.org/abs/2505.14646) (`2025-05-20`) & [`arXiv:2505.19713`](https://arxiv.org/abs/2505.19713) (`2025-05-26`) | CadQuery 参数化 3D CAD | `GenCAD-Code` (`163K` 图-码对) & `110K` 文-码-3D 三元组 + `1.5K` CoT；**100% 语法/内核执行通过过滤** + 3D 实体相似度 / **Chamfer Distance 几何奖励**（SFT + GRPO） | CadQuery 样本清洗硬门槛：零语法错 + 有效 B-Rep 实体导出 + 点云/实体几何一致性 |
| **Ortho2CAD** | [`arXiv:2607.08891`](https://arxiv.org/abs/2607.08891)<br>`2026-07-09` (**H2 2026**) | 三视图正交工程图 → CadQuery | `pythonOCC` 生成 `1M+` 带隐藏虚线与包围盒尺寸的正交图；无代码标注集用 **生成实体 3D IoU** 做 RL 奖励；推理期“报错修复 + 生成体正交投影回投比对输入图”闭环实现 `100%` 有效代码与 `+11%` 均 IoU | 极佳的 **“渲染投影闭环比对”** 清洗思想：对 CAD/精确几何数据，直接用正交投影像素/IoU 验真 |
| **SVG-RULER** | [`arXiv:2609.25270`](https://arxiv.org/abs/2609.25270)<br>`2026-09-21` (**H2 2026**) | 程序化矢量图形 SVG | **重要反证**：证明 `CLIP` / `Aesthetic` 等自然图像标量指标在程序化图形上失效且诱发 Reward Hacking；提出每条指令自动拆解为 **6 项实例级多轴 Rubric**（语义/视觉/风格），由 VLM 逐项打分加权（`0.432/0.395 → 0.693/0.683`） | **直接决定我方 3D VLM 清洗裁判架构**：彻底放弃单一整体打分，强制改用**实例级 Rubric 清单逐项举证打分** |
| **WebLoop** | [`arXiv:2610.11543`](https://arxiv.org/abs/2610.11543)<br>`2026-10-08` (**H2 2026**) | 交互式 Web 代码（`Qwen3.5-9B` & `27B`） | 在同一策略内联合训练 **Generator + 非执行 Critic（需求级区分度 + 下游修复后果信用）+ Refiner**；WebRise `+11.3`、WebGen-Bench `+15.4` 且增益迁移至首轮一次生成 | 揭示为什么多轮 3D SFT 不能只训“写代码”：必须筛选/保留 **Critic 诊断精准且 Refiner 真正修好视觉 Bug** 的“有效闭环段” |
| **ArtifactsBench** | [`arXiv:2507.04952`](https://arxiv.org/abs/2507.04952)<br>`2025-07-07` | 交互式视觉代码（1,825 任务） | 程序化执行渲染 + **时序动态截图** + 源码 → **按题精细 Checklist 引导的 MLLM-as-Judge**，与 WebDev Arena 人类偏好排名一致性达 **`94.4%`**，专家成对一致率 **`>90%`** | 验证了“动态交互截图 + 源码 + Per-Task Checklist”范式已足够可靠地替代人工做大规模视觉代码质检 |

---

## 四、核心方案横评与“直接克隆 vs 洁净移植 vs 跳过”复用矩阵

### 4.1 五大体系正面硬刚对照表

| 对比维度 | **GAIR DataEvolve** (`arXiv:2603.14420`) | **Data-Juicer 2.0 + DJ-Agents** (`v1.6.3` / `v0.0.3`) | **3DCodeFactory** (`arXiv:2611.28783`, 本地仓) | **SWE-smith / R2E-Gym / SWE-Lego** | **我方本地 `ai-employees/rsi/data_qa_harness.py` (v3.0)** |
|---|---|---|---|---|---|
| **原生对象** | CommonCrawl 纯文本预训练文档 | 多模态（文/图/音/视）+ 通用 Agent 日志 | **Blender + Three.js 多轮多模态 3D 轨迹** | Python/多语言 GitHub SWE 多轮轨迹 | **我方 3D/混合多轮 SFT JSONL（`27,882` 条 / `1.1GB` 实测）** |
| **核心范式** | 四角色 Prompt 演化闭环 + 双记忆池 | 200+ 算子底座 + 25 原子 `ToolSpec` + Sandbox 探针 | 13 节点 LangGraph 实渲染取证 + 5 维 Rubric + 轮级 `loss_mask` | 沙盒单测 + 混合验证器 + 选择性错误掩码 | 3 阶段只读深度侦探（0-token 索引+X-Ray → 9 并发 Kimi 抽审 → 确定性归约） |
| **是否带 3D 渲染/执行验证** | ❌ 无（纯文本 LLM 改写） | ❌ 无（仅有静态图美学/图文匹配算子） | ✅ **完整原生**（Blender `.blend` 4 组视角 + Chromium Playwright 交互 + 场景图量测） | ⚠️ 仅代码单测沙盒（无视觉渲染） | ⚠️ **断层**：渲染器仅在训后 Stage 4–5（`eval_runner` / `eval_compare`），未接入训前清洗 |
| **是否支持轮级 `loss_mask` 手术** | ❌ 无（仅整篇文本重写） | ❌ 无（仅有样本级过滤与坏例信号打标） | ✅ **完整原生**（`trajectory.py` 5 规则 + 压缩切段 + 零可训段隔离） | ✅ **SWE-Lego 原生**（区分语法错误 vs 有效排错轮） | ⚠️ **仅出建议**：输出 `mask_loss_spans` 建议 JSON，**未执行自动写回与手术导出** |
| **是否有闭环策略演化 / 防退化门禁** | ✅ 有（30 轮精英父代演化），但无 FPR 金标门禁且易过清洗 | ⚠️ `data-juicer-sandbox` 支持小试训反馈；`DJ-Agents` 无自动演化环 | ❌ 固定高标准流水线，无自动新规则发现/演化 | ⚠️ `SWE-rebench V2` 有多裁判滤脏题，无自动清洗代码演化 | ⚠️ 有负向记忆 `ruled_out_hypotheses` + `clean_ctrl` 对照，但**新规则需人工沉淀进 `swift_data_gate.py`** |
| **成本与吞吐** | 全量调 LLM 重写极贵（不适合 1.1GB 长轨迹） | 高吞吐（Ray/低内存去重去污染极快） | 单题 6 采样+多轮验证重，但仅 5K 条即击败 2M | 依赖 Docker 集群，单测秒级 | **极优**：`1.1GB` 0-token 建索引 `36s`，9 并发 Kimi 抽审 **`3.66 min / $6.92`**（缓存命中 `62.7%`） |
| **许可证与合规状态** | ⚠️ **无 `LICENSE` 文件**（须洁净室重写） | ✅ **Apache-2.0** | ✅ **Apache-2.0**（已在本地） | `SWE-smith` **MIT**；注意 `GAIR/OpenSWE` 为 **AGPL-3.0** | ✅ 自研内部代码仓 |

### 4.2 精准“直接复用 / 洁净移植 / 明确跳过”实施矩阵

| 目标能力模块 | 来源组件（精确路径 / 论文） | 决策分类 | 为什么这样选 & 精确落地方式（接入我方 `ai-employees/rsi/`） |
|---|---|---|---|
| **1. 3D 轨迹压缩切段 + 5 规则轮级 `loss_mask` 手术器** | [`3DCodeFactory/trajectory.py`](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/src/code3dfactory/trajectory.py) + `SWE-Lego`（[`2601.01426`](https://arxiv.org/abs/2601.01426)） | **🟢 直接复用 + 增强** | **Apache-2.0 且就在本地**！直接抽离为 `ai-employees/rsi/trajectory_surgeon.py`：保留 `segment_at_compaction`、`apply_turn_loss_masks` 5 条正则/压缩率规则、base64 图像 SHA-256 守恒审计与 `quarantined` 隔离；叠加 `SWE-Lego` 白名单（对“首次试拍/主动检查”非语法错误轮不误掩）以及我方 `swift_data_gate.py` 已沉淀规则（`split_empty_think_externalization`、`compaction_summary_only_target`、`Blender 3.x API`）。 |
| **2. 3D 5 维难度校准门禁 + 不可变防篡改 + 双证准入** | [`3DCodeFactory/validation.py`](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/src/code3dfactory/validation.py) + [P09](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/assets/prompts/P09.txt)/[P10](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/assets/prompts/P10.txt)/[P11](https://github.com/3DCodeFactory/3DCodeFactory/blob/main/assets/prompts/P11.txt) + `BlenderFORGE`（[`2611.10768`](https://arxiv.org/abs/2611.10768)） | **🟢 直接复用逻辑** | 复用到我方已有 `eval_runner.py`（本地未发布）（Three.js 6 视角+HUD、Blender 4 视角）与 `eval_compare.py`（本地未发布）（Kimi 8 并发盲审）中，封装成训前可调用的 `render_verify_gate.py`：强制实跑渲染（禁信自带截图）、哈希锁死只读交付物、补齐 `bpy`/Three.js 场景图实测指标、采用实例级 Rubric（`SVG-RULER` / `ArtifactsBench`）与 `geometry_offsets` 双底线（单维 `≥0.50` / 均值 `≥0.60`），新造数据实行 `qualifying_required=2` 防幸运蒙过。 |
| **3. 失败驱动的自主策略演化闭环（可执行算子版）** | `GAIR DataEvolve`（[`2603.14420`](https://arxiv.org/abs/2603.14420)）+ `CurateEvo`（[`2607.06140`](https://arxiv.org/abs/2607.06140)）+ `DataOrchestra`（[`2607.24717`](https://arxiv.org/abs/2607.24717)）+ [`2608.14765`](https://arxiv.org/abs/2608.14765) | **🟡 洁净室移植（Python）** | `DataEvolve` 无 `LICENSE` 且只演化纯文本 Prompt，**不可直接克隆跑**。以我方现有 `data_qa_harness.py` 为 **Observer**，洁净室编写 `rsi/data_cleaner_evolve.py`（约 400–600 行）：消费 `eval_compare` 失败回溯簇 + `data_qa` 确认缺陷 → `StrategyDesigner` 产出 **确定性可逆 Python 算子/过滤规则**（含 `Drop / Untouch / Clean` 三路由）→ 沙盒试跑 + **人工金标集 `FPR ≤ 2%` 硬门禁** + 20–50 步 LoRA 金丝雀复验 → 通过后写入 `experience_pool.jsonl` / `strategy_pool.jsonl` 并自动注册进 `swift_data_gate.py`。 |
| **4. 基准去污染 + 多模态去重 + 原子 `ToolSpec` 契约** | `Data-Juicer v1.6.3`（`benchmark_contamination_filter`、`document_minhash_deduplicator`、`image_deduplicator`、`demos/agent/`）+ `DJ-Agents` `ToolSpec` | **🟢 局部依赖 / 🟡 轻量移植** | 去污染与 MinHash/图像精确去重可直接 `pip install py-data-juicer` 跑独立前置批处理（或在 `red.py check-leak` 中移植其字符/词 n-gram 算法补强我方 15-word Benchleaking，覆盖 `BlenderWorld`、`P3D-Bench`、`3DCodeBench`、`BlenderGym` 与内部盲测集）；`data_qa_tools.py` 参照 `DJ-Agents` 抽象显式 JSON `ToolSpec` + 3 层上下文压缩。 |
| **5. 高价值坏轨迹“沙盒重放重写”与 CodeSlop 减冗** | `RSR`（[`2610.02826`](https://arxiv.org/abs/2610.02826)，同底座 `Qwen-3.8-27B`）+ `TRIM`（[`2607.18161`](https://arxiv.org/abs/2607.18161)）+ `2607.17205` 重试率排序 | **🟡 洁净室移植（P1 阶段）** | 对终态渲染尚可但过程充斥死循环/异构脚手架/CodeSlop 的高难度 3D 轨迹，不采用纯文本 LLM 改写，而是移植 `RSR` 管线：**抽 Runbook → 查防泄露 → 进干净 Blender/Three.js 沙盒重放**生成全新洁净多轮轨迹；结合 `error_retry_rate` 做高信噪子集分层选优。 |
| **6. 批推理/重型框架** | `argilla-io/distilabel`、`NVIDIA-NeMo/Curator`、`GAIR-NLP/DataEvolve` 原生 `api_clean.py`、`GAIR-NLP/OpenSWE/app` | **🔴 明确跳过（SKIP）** | `distilabel` 已停滞且原作者离场；`NeMo Curator` 面向 TB 级预训练视频/文本集群，对 30K 级 3D 轨迹杀鸡用牛刀；`DataEvolve` 原生 `api_clean.py` 无 `LICENSE` 且未经执行盲改 3D 代码会破坏可运行性；`OpenSWE` 为 **AGPL-3.0** 存在强传染法务风险。 |

### 4.3 补齐我方 `ai-employees/rsi/` 缺口的端到端落地视图

```mermaid
flowchart LR
    A["原始 3D 混合 SFT 语料 (Blender + Three.js JSONL)"] --> B["Stage 1: 0-Token 硬门禁与去污染 (red.py + swift_data_gate + DJ n-gram 4榜去污 + 重试率排序)"]
    B --> C["Stage 2: 并发侦探剖析 Observer (data_qa_harness.py Kimi 9并发 $6.92 + eval_compare 失败回溯)"]
    C --> D["Stage 3: DataOrchestra 三路由与可执行手术"]
    D -->|高质量黄金样本| E["Untouch 保护直通"]
    D -->|过程含错但终态可救| F["trajectory_surgeon.py (3DCodeFactory 5规则 loss_mask + 压缩切段 + SWE-Lego 保留排错/自修轮)"]
    D -->|高价值脏长轨迹| G["RSR 沙盒重放 / render_verify_gate.py (6视角Three.js + 4视角Blender + bpy场景图 + 5维Rubric)"]
    D -->|黑屏/空壳/零可训段/幸运孤例| H["Drop / Quarantine 隔离库"]
    C -.->|新发缺陷簇| I["CurateEvo / DataEvolve 策略演化器 (可逆 Python 算子 + 金标 FPR <= 2% + LoRA 金丝雀)"]
    I -.->|验收通过自动晋升| B
    E & F & G --> J["洁净 3D SFT 训练集 + 不可变四方回执"]
```

---

## 五、一手核验来源与仓库 / arXiv 清单（2026-12-07 实测有效）

### 5.1 开源代码仓库清单

| 仓库 | URL | 实测最新发版 / 状态 | License | 核心可复用资产 |
|---|---|---|---|---|
| **3DCodeFactory**（本地已克隆） | [3DCodeFactory-repo](https://github.com/3DCodeFactory/3DCodeFactory) | 本地快照 `2026-11-26` | Apache-2.0 | `validation.py`、`trajectory.py`、`workflow.py`、`configs/paper.toml`、`assets/prompts/P01–P11.txt` |
| **Data-Juicer 2.0** | https://github.com/datajuicer/data-juicer | **`v1.6.3`** (`2026-11-24`) | Apache-2.0 | `benchmark_contamination_filter`、MinHash/图像去重、`demos/agent/` 坏例算子套件 |
| **Data-Juicer Agents** | https://github.com/datajuicer/data-juicer-agents | **`v0.0.3`** (`2026-04-20`，重构 `03-11`) | Apache-2.0 | `core/tool/` `ToolSpec/ToolRegistry`、`djx` CLI、3 层上下文防爆、自定义算子 `develop_operator` |
| **Data-Juicer Sandbox** | https://github.com/datajuicer/data-juicer-sandbox | 开源（ICML'25 Spotlight） | Apache-2.0 | Probe-Analyze-Refine 多模态数据-模型协同闭环 |
| **NVIDIA NeMo Curator** | https://github.com/NVIDIA-NeMo/Curator | **`1.4.0`** (`2026-10-09`) | Apache-2.0 | `SlurmRayClient`、Nemotron-CLIMB、GPU 语义去重 |
| **Hugging Face DataTrove** | https://github.com/huggingface/datatrove | **`v0.10.1`** (`2026-09-30`) | Apache-2.0 | 流式低内存 `Local/Slurm/Ray` 文本过滤与去重块 |
| **Bespoke Curator** | https://github.com/bespokelabsai/curator | **`v0.1.31`** (`2026-10-25`) | Apache-2.0 | 高并发结构化批量 LLM/VLM 推理与缓存 |
| **Argilla Distilabel** | https://github.com/argilla-io/distilabel | **`1.5.3`** (`2025-01-28`，停滞) | Apache-2.0 | 仅历史参考（原作者已移交/离开） |
| **GAIR-NLP DataEvolve** | https://github.com/GAIR-NLP/DataEvolve | 无 Tag（代码与 Prompt 已开源） | **无 `LICENSE`** | `pipeline.py` 四角色演化与双池架构蓝本（须洁净室重写） |
| **GAIR-NLP ProX / Med / daVinci-Agency** | https://github.com/GAIR-NLP/ProX / `Med` / `daVinci-Agency` | 开源可用 | Apache-2.0 / MIT | 程序化清洗 DSL、视觉工具 Call Gain/Harm 归因、长程因果链质检 |
| **SWE-smith** | https://github.com/SWE-bench/SWE-smith | **`v0.0.6`** (`2025-07-22`) | MIT | 大规模可执行故障任务合成与 Fail-to-Pass 验证 |
| **R2E-Gym** | https://github.com/R2E-Gym/R2E-Gym | 开源（含 `DeepSWE` 复现指南） | 开源 | SYNGEN 合成环境 + Hybrid Verifier + DeepSWE 复现脚本 |
| **OpenHands** | https://github.com/OpenHands/OpenHands | **`v1.49.0`** (`2026-12-05`) | MIT | 事实标准多轮编码 Agent 脚手架与轨迹格式 |

### 5.2 核心 arXiv 论文总索引（严格区分 H2 2026 vs 2024–H1 2026 基线）

| 分组 | 论文简称 | arXiv 链接 | 提交日期 | 核心贡献一句话定位 |
|---|---|---|---|---|
| **H2 2026 前沿** | **3DCodeFactory** | https://arxiv.org/abs/2611.28783 | `2026-11-21` | `5,045` 验证多轮 3D 轨迹（5 维 Rubric+几何偏移+双证准入+5 规则 `loss_mask`）让 `Qwen3.8-27B` 暴涨 `+8.0` 超 2M 单轮与 2.4T 旗舰 |
| **H2 2026 前沿** | **BlenderFORGE** | https://arxiv.org/abs/2611.10768 | `2026-11-07` | 4 类确定性状态可验 `bpy` 场景编辑沙盒 + 离线 SFT 与 `AgentLoop-RL` |
| **H2 2026 前沿** | **3DCodeVerse** | https://arxiv.org/abs/2610.22341 | `2026-10-15` | `3DCodeVerse-2M` 独立可执行 3D 代码库与执行+空间+视觉多智能体 DAG Harness |
| **H2 2026 前沿** | **WebLoop** | https://arxiv.org/abs/2610.11543 | `2026-10-08` | 共享策略联合训练 Generator + 诊断 Critic + Refiner，证明“学好闭环诊断修复”反哺首轮生成 |
| **H2 2026 前沿** | **RSR (Recursive Self-Rewrite)** | https://arxiv.org/abs/2610.02826 | `2026-10-02` | 同底座 `Qwen-3.8-27B` 抽 Runbook→防泄露 Critic→干净沙盒重放，将 2K 轨迹净化扩至 11K，TB-2 `57%→74.2%` |
| **H2 2026 前沿** | **SVG-RULER** | https://arxiv.org/abs/2609.25270 | `2026-09-21` | 证伪 CLIP/美学标量奖，用 6 项实例级 Rubric 逐项 VLM 评分防视觉代码 Reward Hacking |
| **H2 2026 前沿** | **FLARE** | https://arxiv.org/abs/2609.23808 | `2026-09-20` | RADAR 因果回溯蒸馏步骤级 GRM，过程感知 SFT 重排提效 `+19.13%` |
| **H2 2026 前沿** | **SOPD** | https://arxiv.org/abs/2608.16333 | `2026-08-17` | 步骤级在线教师纠偏蒸馏（ALFWorld `+13.4` vs OPD） |
| **H2 2026 前沿** | **Reference-Free Agentic Cleaning** | https://arxiv.org/abs/2608.14765 | `2026-08-14` | 126 组实证：确定性剖析检出 F1 (`0.561`) > LLM (`0.421`)；可逆脚本+保守策略实现 0 误损修改 |
| **H2 2026 前沿** | **DataOrchestra** | https://arxiv.org/abs/2607.24717 | `2026-07-27` | 逐样本 `Drop / Untouch / Clean` 编排器，避免统一清洗误伤优质样本 |
| **H2 2026 前沿** | **TRIM** | https://arxiv.org/abs/2607.18161 | `2026-07-20` | 轨迹最小化削减 AI 遗留 CodeSlop `17.9%–32.9%`，半价于 Delta Debugging |
| **H2 2026 前沿** | **LoRA Code Agent Trajectory Curation** | https://arxiv.org/abs/2607.17205 | `2026-07-19` | `67K` 轨迹 16 组消融：错误重试率是压倒性主导质量维，规模过 `2K` 后质量过滤显著胜出 |
| **H2 2026 前沿** | **Ortho2CAD** | https://arxiv.org/abs/2607.08891 | `2026-07-09` | `1M+` 正交工程图→CadQuery SFT + 3D 实体 IoU RL + 投影回投自修达 `100%` 有效代码 |
| **H2 2026 前沿** | **CurateEvo** | https://arxiv.org/abs/2607.06140 | `2026-07-07` | 失败驱动演化**可执行清洗代码** + 成本感知冗余轮裁剪，统一产出 SFT/RL/记忆库 |
| **2024–H1 2026 基线** | **Curation-Bench** | https://arxiv.org/abs/2606.04261 | `2026-06-02` | 揭示通用 Agent 数据策展“执行-研究鸿沟”，方法脚手架以 1/10 预算击败基线 |
| **2024–H1 2026 基线** | **DataEvolve (Data Darwinism II)** | https://arxiv.org/abs/2603.14420 | `2026-03-15` | 四角色双记忆池自主演化预训练文本清洗 Prompt，产出 `504B` `Darwin-CC` |
| **2024–H1 2026 基线** | **Qwen3-Coder-Next** | https://arxiv.org/abs/2603.00729 | `2026-02-28` | 80B-A3B 编码 Agent：大规模可验证环境合成与轨迹过滤训练 |
| **2024–H1 2026 基线** | **SWE-rebench V2** | https://arxiv.org/abs/2602.23866 | `2026-02-27` | 20 语言 `32K` 容器化任务，多 LLM 裁判集成过滤不可靠实例与混杂因子标注 |
| **2024–H1 2026 基线** | **GLM-5** | https://arxiv.org/abs/2602.15763 | `2026-02-17` | DSA 长上下文 + 异步 `slime` RL 迈向 Agentic Engineering |
| **2024–H1 2026 基线** | **CLEANER (SAAR)** | https://arxiv.org/abs/2601.15141 | `2026-01-21` | 相似度感知自适应回滚构造自净化轨迹，Agent RL 训练步数缩减至 1/3 |
| **2024–H1 2026 基线** | **SWE-Lego** | https://arxiv.org/abs/2601.01426 | `2026-01-04` | **选择性步骤级错误掩码** + 难度课程让纯 SFT Qwen3-32B 达 SWE-bench `52.6%` |
| **2024–H1 2026 基线** | **FineVision** | https://arxiv.org/abs/2510.17269 | `2025-10-20` | `24M` 多模态语料：人工抽审 Schema + 跨源去重 + 66 基准去污染 |
| **2024–H1 2026 基线** | **Kimi-Dev** | https://arxiv.org/abs/2509.23045 | `2025-09-27` | Agentless 可验证技能先验 + 仅 `5K` 多轮轨迹适配 SWE-Agent (`48.6%`) |
| **2024–H1 2026 基线** | **ArtifactsBench** | https://arxiv.org/abs/2507.04952 | `2025-07-07` | 渲染+时序截图+源码+逐题 Checklist MLLM 裁判，`94.4%` 对齐 WebDev Arena |
| **2024–H1 2026 基线** | **SWE-rebench V1** | https://arxiv.org/abs/2505.20411 | `2025-05-26` | 持续无污染真实 GitHub 交互任务采集管线（`21K` Python） |
| **2024–H1 2026 基线** | **CAD-Coder (Image / Text)** | https://arxiv.org/abs/2505.14646 / https://arxiv.org/abs/2505.19713 | `2025-05-20` / `05-26` | `163K` 图-码对与 `110K` 文-码三元组，`100%` 语法有效率 + Chamfer Distance 奖励 |
| **2024–H1 2026 基线** | **SWE-smith** | https://arxiv.org/abs/2504.21798 | `2025-04-30` | 单仓 Docker 自动合成 `50K` 破坏单测故障任务，SFT 训 32B 达 `40.2%` |
| **2024–H1 2026 基线** | **R2E-Gym** | https://arxiv.org/abs/2504.07164 | `2025-04-09` | `8.7K` 程序化环境 + 执行/非执行混合验证器突破 `42%` 上限至 `51%` |
| **2024–H1 2026 基线** | **SmolVLM** | https://arxiv.org/abs/2504.05299 | `2025-04-07` | 面向小参数紧凑 VLM 的图像 Tokenization 与数据配比策展研究 |
| **2024–H1 2026 基线** | **BlenderGym** | https://arxiv.org/abs/2504.01786 | `2025-04-02` | Blender 图形编辑闭环基准，实证验证器推理缩放与生成-验证算力分配 |
| **2024–H1 2026 基线** | **Data-Juicer 2.0** | https://arxiv.org/abs/2501.14755 | `2024-12-23` | 云原生自适应多模态数据处理系统（10k+ CPU 核 TB 级吞吐） |
| **2024–H1 2026 基线** | **SWE-Gym** | https://arxiv.org/abs/2412.21139 | `2024-12-30` | 首个真实 Python SWE 交互训练环境（`2,438` 任务）与 RFT 线性扩展实证 |
| **2024–H1 2026 基线** | **Data-Juicer Sandbox** | https://arxiv.org/abs/2407.11784 | `2024-07-16` | 反馈驱动的多模态数据-模型协同开发闭环套件（ICML'25 Spotlight） |
| **2024–H1 2026 基线** | **FineWeb** | https://arxiv.org/abs/2406.17557 | `2024-06-25` | `15T` Token 开放预训练语料清洗与逐项过滤消融实证（基于 `DataTrove`） |
| **2024–H1 2026 基线** | **SceneCraft** | https://arxiv.org/abs/2403.01248 | `2024-03-02` | 场景图蓝图 → Blender 数值约束脚本 → VLM 渲染精修与库学习 |
