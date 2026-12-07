# 00 · GAIR-NLP（2024–2026）数据工程与后训练体系一手事实核查与开源可复刻盘点

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口、原始提交编号及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **核查日期**：`2026-12-07`
- **核查角色**：Swarm `verifier`（独立一级溯源核查）
- **核查方法**：直接抓取 arXiv API / arXiv HTML 全文、GitHub 实盘仓库目录树、`raw.githubusercontent.com` 原生 `README.md` / `LICENSE` / 核心脚本（含 `DataEvolve/pipeline.py`、`config.py` 及三组 Prompt 源码）与顶会收录记录。
- **核心结论预览**：
  1. **整体真实度极高**：用户粘贴的 GAIR-NLP 体系综述中 **16 项主要工作全部真实存在**，绝大多数论文日期、会议收录、数据规模与量化指标均获一手原文印证；仅存在 **4 处口径/合并/归属精细修正**（详见 §1 勘误高亮）。
  2. **`DataEvolve` 源码与 Prompt 已完整开源但需注意两大硬约束**：[`GAIR-NLP/DataEvolve`](https://github.com/GAIR-NLP/DataEvolve) 确实公开了 `pipeline.py`、`config.py`、`observer/prompts/`、`prompt_designer/prompts/`、`quality_judge/prompts/` 与 `clean/api_clean.py`（35 KB），但 **① 仓库根目录下缺失 `LICENSE` 文件（HTTP 404）**，商用/闭源复用需洁净室重写或先获授权；**② 它本质上是用 `openai-agents` 演化“预训练纯文本清洗 Prompt”并调 LLM 重写文本，无法直接处理多模态 3D 代码轨迹、Blender/Three.js 渲染遥测与轮级 `loss_mask`**，必须与 `ProX` 确定性程序算子 + `LIMR/LIMI` 子集筛选 + `OpenSWE` 难度过滤思路做混合改造。
  3. **高危协议提醒**：[`GAIR-NLP/OpenSWE`](https://github.com/GAIR-NLP/OpenSWE) 采用 **AGPL-3.0**（其 `/app` 目录源自 `swe-factory`，采用“非商用 AGPL-3.0 / 商用需另购许可”双协议）；`MegaScience` 数据集采用 **CC-BY-NC-SA-4.0**（非商用），仅训练/处理代码为 Apache-2.0。

---

## 1. 关键核查勘误与重要澄清（Highlights）

| # | 原综述表述 | 一手核查结论 | 精确修正 / 补充细节 |
|---|---|---|---|
| **C1** | 将 **`Data Darwinism Part I`（ACL 2026）** 与 **`daVinci-LLM`** 合并描述 | **Partially Verified（拆分为两篇独立论文与两个独立仓库）** | ① `Data Darwinism Part I`（[`arXiv:2602.07824`](https://arxiv.org/abs/2602.07824)，`2026-02-08`，关联 ACL 2026，仓 [`GAIR-NLP/Data-Darwinism`](https://github.com/GAIR-NLP/Data-Darwinism)）：内部全量语料为 **`900B` tokens（L0–L5）**，HuggingFace **开源子集 `GAIR/Darwin-Science` 为 `496B` tokens**（`82B` L4 + `250B` L5 + `164B` GPT-OSS-120B）；L0→L5 总增益 **`+1.36`**（其中 L4 `+0.38`，L5 单独贡献 **`+0.98`**）；训练基线为 `daVinci-origin-3B/7B`（又名 `daVinci-Science-3B/7B` / `S3B/S7B`）。该 GitHub 仓仅含 PDF/图片/链接，**无开源清洗代码、无 `LICENSE`**。<br>② `daVinci-LLM`（[`arXiv:2603.27164`](https://arxiv.org/abs/2603.27164)，`2026-03-28`，仓 [`GAIR-NLP/daVinci-LLM`](https://github.com/GAIR-NLP/daVinci-LLM)，**Apache-2.0**）：从零在 8T token 上训出 **`daVinci-LLM-3B`**，综合 **`51.72`** 持平 `OLMo-3 7B`（`51.65`），MATH **`62.80`** vs `OLMo-3 7B` **`39.60`**。该仓同样以论文/链接/图表为主，数据与权重托管于 `SII-GAIR-NLP/davinci-llm-data`。 |
| **C2** | `LIMO / LIMO-v2`（COLM 2025，817/800 条，AIME25 44.6） | **Verified（版本归属精确化）** | `LIMO`（[`arXiv:2502.03387`](https://arxiv.org/abs/2502.03387)，COLM 2025 录用 `2025-07-08`）：**`AIME25 = 44.6`** 为 **`2025-02-18` 的 LIMO-v1（`817` 条）** 实测成绩（v3 论文摘要报告 AIME24 `63.3%`、MATH500 `95.6%`）；**`LIMO-v2`（`2025-07-30` 发布）** 将训练集精炼为 **`800` 条**（`GAIR/LIMO-v2`）。仓库 `GAIR-NLP/LIMO` 含 `train/` 与 `eval/`，但**未开源数据筛选脚本本身**。 |
| **C3** | `OpenSWE / daVinci-Env`（45,320 Docker 环境、572k PR、62.4%/66.0%、+12.2 MATH-500） | **Verified（补充精确成本、仓名与 AGPL 协议警示）** | 官方论文题为 *daVinci-Env: Open SWE Environment Synthesis at Scale*（[`arXiv:2603.13023v3`](https://arxiv.org/abs/2603.13023)，`2026-03-13` / v3 `10-23`），但 GitHub 官方仓库名为 **[`GAIR-NLP/OpenSWE`](https://github.com/GAIR-NLP/OpenSWE)**（`GAIR-NLP/daVinci-Env` 返回 404）。论文 HTML 原文确证：处理 **`572,114` 个 GitHub PR** → 合成 **`45,320`** 个可执行 Docker 环境（`12.8k` 仓库，耗资 `$891K`）→ 难度过滤后留存 **`~9,000`** 个质保环境与 **`~13,000`** 条轨迹（采样过滤耗资 `$576K`，总计 `$1.47M`）；`OpenSWE-32B/72B` SWE-bench Verified **`62.4% / 66.0%`**，OOD **`MATH-500 +12.20`**。**法务红线**：仓库主协议为 **AGPL-3.0**，且 `/app` 为非商用 AGPL-3.0 / 商用另行授权双协议。 |
| **C4** | `daVinci-kernel`（`KernelGYM` + TRLOO 三智能体） | **Verified（补充仓内结构）** | `GAIR-NLP/KernelGYM` 独立仓库不存在（HTTP 404）；`kernelgym/` 已完整内嵌于 **[`GAIR-NLP/daVinci-kernel`](https://github.com/GAIR-NLP/daVinci-kernel)** 子目录中（[`arXiv:2606.16497`](https://arxiv.org/abs/2606.16497)，`2026-06-15` / v3 `07-25`），沿用 `Dr.Kernel`（`2602.05885`）的 TRLOO，KernelBench Fast₁ L1/L2/L3 达 **`37.2% / 70.6% / 32.2%`**。 |

---

## 2. 逐项一手事实核查总表（16 项核心工作）

> 判定口径：**Verified**（原表述全部核心事实与数字与一级来源一致）；**Partially Verified**（核心事实成立，但存在拆分/口径/版本/仓名等精确修正）；**Unverified / Contradicted**（未能在一级来源验证或与原文矛盾）。

| # | 项目 / 论文 | arXiv ID 与提交日 | 录用会议 | 核心声称核查结果 | 核查结论 |
|---|---|---|---|---|---|
| 1 | **ProX** (*Programming Every Example*) | [`2409.17115`](https://arxiv.org/abs/2409.17115)<br>`2024-09-25` (v2 `2025-02-14`) | **ICML 2025** (PMLR Vol. 267) | `0.3B` 小模型做逐样本程序化清洗；开源 `>500B` 语料（`gair-prox/DCLM-pro`、`FineWeb-pro`、`RedPajama-pro`）；全基准平均 `>2%`，`DCLM-pro` 在 `50B` token 预算内 **`>1.5%`** 增益。 | **Verified** |
| 2 | **Data Darwinism Part I** (*Unlocking Scientific Data*) | [`2602.07824`](https://arxiv.org/abs/2602.07824)<br>`2026-02-08` | **ACL 2026**（关联收录） | 提出 `L0–L9` 十级演化谱系；全量 `Darwin-Science` 为 `900B` tokens，开源子集为 **`496B`**（`82B` L4 + `250B` L5 + `164B` GPT-OSS-120B）；L0→L5 **`+1.36`**（L4 `+0.38`、L5 **`+0.98`**）；无污染基线 `daVinci-origin-3B/7B` 获 `+2.12/+2.95`（垂域 `+5.60/+8.40`）。 | **Partially Verified**（区分 `900B` 全量 vs `496B` 开源子集；独立于 `daVinci-LLM`） |
| 3 | **daVinci-LLM** (*Towards the Science of Pretraining*) | [`2603.27164`](https://arxiv.org/abs/2603.27164)<br>`2026-03-28` | Preprint (2026) | 应用 Data Darwinism L0–L9 训 3B/8T 从零模型；README 实表核验：**`daVinci-LLM-3B` 总分 `51.72` 持平 `OLMo-3 7B`（`51.65`）**，**MATH `62.80` vs `OLMo-3 7B` `39.60`**（`Qwen-2.5-3B` `37.20`）。 | **Verified**（独立于 Part I 论文） |
| 4 | **DataEvolve** (*Data Darwinism Part II*) | [`2603.14420`](https://arxiv.org/abs/2603.14420)<br>`2026-03-15` | Preprint (2026) | 闭环四角色 `Data Observer → Strategy Designer → Data Cleaner → Quality Judge` + `experience_database.jsonl` & `prompt.jsonl`；8 类 672B Nemotron-CC 经 30 轮/类演化出 **`504B` `Darwin-CC`**（3B@500B：`+3.96` vs raw、`44.13` 18 榜均值超 DCLM/FineWeb-Edu，演化策略胜次优策略 `+2.93`）。**代码与全部 Prompt 已开源**。 | **Verified**（无 `LICENSE` 文件；纯文本 Prompt 演化范式） |
| 5 | **MegaScience** | [`2507.16812`](https://arxiv.org/abs/2507.16812)<br>`2025-07-22` (v2 `08-27`) | **COLM 2026**（`2026-07-08` 录用） | `12k` 大学教材抽取 `650k` `TextbookReasoning` + 系统数据选择消融产出 `1.25M` `MegaScience` 混合集，15 榜评测，训练 Llama3.1/Qwen2.5/Qwen3 基座反超官方 Instruct。 | **Verified**（数据集 CC-BY-NC-SA-4.0 非商用） |
| 6 | **DatasetResearch** | [`2508.06960`](https://arxiv.org/abs/2508.06960)<br>`2025-08-09` | Preprint (2025) | **`208`** 条真实需求基准；检索型 `GPT-4o-search` 在知识型任务达 **`42%`**，合成型 `o3 w/ ref` 在推理型任务达 **`73%`**；`DatasetResearch-pro` 难题集最高仅 `22%`。 | **Verified** |
| 7 | **LIMO / LIMO-v2** | [`2502.03387`](https://arxiv.org/abs/2502.03387)<br>`2025-02-05` (v3 `07-29`) | **COLM 2025**（`2025-07-08` 录用） | LIMO-v1 **`817` 条**（`2025-02-18` AIME25 实测 **`44.6`**；v3 论文 AIME24 `63.3%`、MATH500 `95.6%`）；LIMO-v2（`2025-07-30`）精炼为 **`800` 条**。 | **Verified**（`44.6` 归属 v1-817） |
| 8 | **LIMR** (*Less is More for RL Scaling*) | [`2502.11886`](https://arxiv.org/abs/2502.11886)<br>`2025-02-17` | Preprint (2025) | Learning Impact Measurement (LIM) 从 `8,523` 条精选 **`1,389` 条**（`<1/6` 数据量），零 SFT 冷启动 RL 反超全量；7B 规模 AIME24 超 SFT `+16.7%`，MATH500 超 LIMO/s1 `+13.0% / +22.2%`。 | **Verified** |
| 9 | **LIMI** (*Less is More for Agency*) | [`2509.17567`](https://arxiv.org/abs/2509.17567)<br>`2025-09-22` (v2 `09-25`) | Preprint (2025) | 仅 **`78` 条** 精策多轮轨迹；GLM-4.5 达 `73.5%`（超万条模型 `+53.7%`）；`2025-10-08` 稠密模型消融实表确证：**`Qwen3-32B` AgencyBench `8.4% → 20.5%`**，**OOD `35.2% → 37.1%`**（4B/8B 同步正收益）。 | **Verified** |
| 10 | **OctoThinker** | [`2506.20512`](https://arxiv.org/abs/2506.20512)<br>`2025-06-25` | Preprint (2025) | 开源 **`MegaMath-Web-Pro-Max`（`>70B` tokens）** 与两阶段 `Stable-then-Decay`（200B+20B）中期训练，使 Llama 家族具备可缩放 RL 动力学。 | **Verified** |
| 11 | **daVinci-Dev** | [`2601.18418`](https://arxiv.org/abs/2601.18418)<br>`2026-01-26` (v2 `01-27`) | **ICML 2026 Oral** (`oral/71032`) | Contextually-native（开源宽松协议 **`~4.1M` PR**，占全 PR 集约 60%）+ Environmentally-native 轨迹；仅用 `73.1B` tokens（`<1/2` Kimi-Dev）达 SWE-bench Verified `56.1%` (32B) / `58.5%` (72B)。 | **Verified** |
| 12 | **daVinci-Agency** | [`2602.02619`](https://arxiv.org/abs/2602.02619)<br>`2026-02-02` (v2 `02-04`) | Preprint (2026) | 基于连续演进 PR 链挖掘长程任务，单条轨迹均值 **`85k` tokens / `116` 次工具调用**；仅 **`239` 条**微调 **`GLM-4.6`** 即在 **Toolathlon 获得 `+47%` 相对提升**。 | **Verified** |
| 13 | **OpenSWE / daVinci-Env** | [`2603.13023`](https://arxiv.org/abs/2603.13023)<br>`2026-03-13` (v3 `10-23`) | Preprint (2026) | 从 **`572,114` PR** 合成 **`45,320`** 可执行 Docker 环境（`12.8k` 仓）→ 难度过滤得 `~9k` 质保环境 / `~13k` 轨迹；`OpenSWE-32B/72B` SWE-bench Verified **`62.4% / 66.0%`**，OOD **`MATH-500 +12.20`**。 | **Verified**（仓库名为 `OpenSWE`，**AGPL-3.0**） |
| 14 | **DeepResearcher** | [`2504.03160`](https://arxiv.org/abs/2504.03160)<br>`2025-04-04` (v4 `04-17`) | Preprint (2025) | 真实开放 Web 搜索环境端到端 GRPO RL（基于 `verl`），较 Prompt 工程高 `+28.9`、较 RAG-RL 高 `+7.2`。 | **Verified** |
| 15 | **SR-Scientist** | [`2510.11661`](https://arxiv.org/abs/2510.11661)<br>`2025-10-13` (v2 `2026-02-17`) | **ICLR 2026**（`2026-01` 录用） | 代码解释器工具化自主科学方程发现 + 端到端 RL（`verl`），四学科超基线 `+6%` 至 `+35%`。 | **Verified** |
| 16 | **daVinci-kernel** (`KernelGYM` + TRLOO) | [`2606.16497`](https://arxiv.org/abs/2606.16497)<br>`2026-06-15` (v3 `07-25`) | Preprint (2026) | 单 LLM 共享底座联合 RL 训练三智能体（Skill Selection + Policy + Skill Summary）+ `KernelGYM` 分布式实测校验 + Dr.Kernel TRLOO；14B KernelBench Fast₁ L1/L2/L3 达 `37.2% / 70.6% / 32.2%`。 | **Verified**（`kernelgym/` 在主仓内） |
| 17 | **Vision Tool-Use RL Diagnosis (`MED`)** | [`2602.01334`](https://arxiv.org/abs/2602.01334)<br>`2026-02-01` (v2 `05-21`) | **ICML 2026**（Camera-ready） | GAIR-NLP `MED`（Measure-Explain-Diagnose）归因框架分解 `Call/Schema Gain vs Harm`，证实当前视觉工具 RL 主要靠内在能力提升 + 减少工具误伤，而非真正掌握用工具修正视觉错误。 | **Verified** |

*(补充关联：同团队/SII 生态的 [`GAIR-NLP/DataOrchestra`](https://github.com/GAIR-NLP/DataOrchestra) 与 [`GAIR-NLP/ASI-Evolve`](https://github.com/GAIR-NLP/ASI-Evolve) 亦已验证公开在线，前期精读见 [sii-801-30b-rsi-2026/README.md](../sii-801-30b-rsi-2026/README.md)。)*

---

## 3. GAIR-NLP 开源仓库可复刻性盘点表（Open-Source Cloneability Matrix）

> 以下全部仓库状态、许可证与顶层目录树均于 **`2026-12-07`** 实时核验，重点标注对我们**3D SFT 数据清理 Agent**的直接复用价值与合规边界。

| Repo URL | License（实测核验） | Code Complete? | Prompts Included? | 关键目录 / 源码资产 | 对我方 3D SFT 数据清理 Agent 的直接复用价值 |
|---|---|---|---|---|---|
| [`GAIR-NLP/DataEvolve`](https://github.com/GAIR-NLP/DataEvolve) | **无 `LICENSE` 文件**（根路径 404，需洁净室仿写） | **Yes（策略演化闭环完整）** | **Yes**（`observer/prompts/observer.py`、`prompt_designer/prompts/prompt_designer.py`、`quality_judge/prompts/quality_judge.py` 全公开） | `pipeline.py` (12KB), `config.py`, `observer/`, `prompt_designer/`, `quality_judge/`, `executor/`, `clean/api_clean.py` (35KB), `tools/`, `utils/` | **⭐⭐⭐⭐⭐ 核心架构蓝本（需改造）**：完整复用其四智能体闭环 + `experience_database.jsonl` / `prompt.jsonl` 演化记忆思想；但须把“纯文本 Prompt 重写”升级为 **ProX 确定性 Python/AST/渲染算子 + 轮级 `loss_mask` 手术 + 校准 VLM 裁判**。 |
| [`GAIR-NLP/ProX`](https://github.com/GAIR-NLP/ProX) | **Apache-2.0**（含 `LICENSE`） | **Yes** | **Yes**（含程序化算子 DSL 与 0.3B 精炼器训练/推理脚本） | `data_gen/`, `train/`, `eval/`, `scripts/`, `utils/`, `vocab_files/` | **⭐⭐⭐⭐⭐ 极高（商用友好）**：直接借鉴其“用小模型/规则生成并执行确定性逐样本程序算子”范式，实现 `$0` API 费用的流式 AST/轨迹拓扑清洗与 `<think>` 尾冗余裁剪。 |
| [`GAIR-NLP/Med`](https://github.com/GAIR-NLP/Med) | **MIT**（含 `LICENSE`） | **Yes** | **Yes**（含归因评测与 `reward_server/`） | `recipe/`, `reward_server/`, `scripts/`, `verl/` | **⭐⭐⭐⭐⭐ 极高（视觉工具专属）**：直接移植其 `MED`（Measure-Explain-Diagnose）四项分解思维，把 3D 轨迹中“真看图修 bug（Call Gain）”与“假自夸/看图越改越差（Call/Schema Harm）”定量切分。 |
| [`GAIR-NLP/daVinci-Agency`](https://github.com/GAIR-NLP/daVinci-Agency) | **MIT**（含 `LICENSE`） | **Yes**（现代 `uv` Python 包 + `tests/`） | **Yes**（`config/`, `src/`） | `src/`, `config/`, `data/`, `scripts/`, `tests/`, `pyproject.toml`, `uv.lock` | **⭐⭐⭐⭐ 高**：借鉴其“多阶段因果链保持 + 真实 bug-fix 演进轨迹质检 + 239 条极精炼高信噪长轨迹”的构造与筛选标准，防单轮巨石脚本与断头压缩残尾。 |
| [`GAIR-NLP/daVinci-Dev`](https://github.com/GAIR-NLP/daVinci-Dev) | **Apache-2.0**（含 `LICENSE`） | **Yes** | **Partial**（轨迹清洗/处理工具齐全） | `pipeline/`, `env_traj_utils/`, `daVinci-Dev.pdf` | **⭐⭐⭐⭐ 高**：`env_traj_utils/` 的可执行环境轨迹解析、PR-Issue 对齐过滤与损坏轨迹剪枝逻辑可直接启发我方 3D 多轮轨迹拓扑质检。 |
| [`GAIR-NLP/LIMR`](https://github.com/GAIR-NLP/LIMR) | **未声明**（无 `LICENSE`，README 无协议段落） | **Yes（含 `lim/` 核心算分代码）** | N/A（算法脚本为主） | `lim/`, `openrlhf/`, `data/`, `eval/`, `scripts/` | **⭐⭐⭐⭐ 高**：直接借鉴 `lim/` 中的 Learning Impact Measurement 轨迹贡献度打分逻辑，用于从 30K 粗糙 3D 样本中蒸馏出高边际收益子集。 |
| [`GAIR-NLP/DatasetResearch`](https://github.com/GAIR-NLP/DatasetResearch) | **Apache-2.0**（含 `LICENSE`） | **Yes** | **Yes**（`configs/`, `evaluation/`, `metrics/`） | `datasetresearch_cli/`, `evaluation/`, `metrics/`, `configs/`, `LLaMA-Factory/` | **⭐⭐⭐⭐ 高**：核心借鉴其**低成本下游微调代理评测（Proxy Eval）**闭环思想——任何清洗策略上线全训前必须过微调金丝雀验收。 |
| [`GAIR-NLP/daVinci-kernel`](https://github.com/GAIR-NLP/daVinci-kernel) | **Apache-2.0**（README 声明，无独立 `LICENSE` 文件） | **Yes（含内嵌 `kernelgym/`）** | **Yes** | `davinci-kernel/`, `kernelgym/`, `scripts/` | **⭐⭐⭐ 中高**：借鉴“候选经验/技能必须经沙盒实测复现收益才允许入库（Verified Skill Admission）”机制，防止 `DataEvolve` 策略池退化或假阳性污染。 |
| [`GAIR-NLP/OpenSWE`](https://github.com/GAIR-NLP/OpenSWE) | **⚠️ AGPL-3.0**（`/app` 为非商用 AGPL-3.0 / 商用另行授权） | **Yes** | **Yes** | `app/`, `examples/`, `scripts/`, `asset/paper.pdf` | **⭐⭐⭐ 仅借鉴算法思想，严禁直接拷 `/app` 代码**：学习其“执行级验证 + 难度感知过滤（剔除不可解与过于简单题）”理念，但在我方 `ai-employees` 中必须从零自主编写 Blender/Three.js 沙盒校验器。 |
| [`GAIR-NLP/LIMI`](https://github.com/GAIR-NLP/LIMI) | **MIT**（README 声明，无独立 `LICENSE` 文件） | **Partial**（仅训推脚本 `slime/` + HF 78 条数据，无自动筛选代码） | **No**（数据人工+专家策展，详见论文与 HF 数据） | `slime/`, `scripts/`, `assets/` | **⭐⭐⭐ 中（范式标杆）**：验证“78–800 条极洁净长程多轮样本 > 万条噪声轨迹且不伤 OOD”的黄金子集原则，指导我方 3D `LIMI Golden Tier` 规模定界。 |
| [`GAIR-NLP/MegaScience`](https://github.com/GAIR-NLP/MegaScience) | 代码 **Apache-2.0** / 数据集 **CC-BY-NC-SA-4.0** | **Yes** | **Yes**（`data_process/`） | `data_process/`, `supervised_finetuning/` | **⭐⭐ 中低**：参考其跨数据源最优子集消融（Data Selection Ablation）方法论。 |
| [`GAIR-NLP/LIMO`](https://github.com/GAIR-NLP/LIMO) | **MIT**（README 声明，无独立 `LICENSE` 文件） | **Partial**（仅 `train/` 与 `eval/`，无筛选代码） | **No** | `train/`, `eval/` | **⭐⭐ 中低**：认知模板（Cognitive Template）质量标准参考。 |
| [`GAIR-NLP/OctoThinker`](https://github.com/GAIR-NLP/OctoThinker) | **Apache-2.0**（含 `LICENSE`） | **Yes** | N/A | `midtraining/`, `rl/`, `eval/` | **⭐⭐ 中低**：长 CoT 格式与长度冗余引发 RL 失稳的实证警示与两阶段中训参考。 |
| [`GAIR-NLP/DeepResearcher`](https://github.com/GAIR-NLP/DeepResearcher) | **Apache-2.0**（含 `LICENSE`） | **Yes** | **Yes** | `verl/`, `scrl/`, `docker/`, `evaluate/` | **⭐ 低**（Web 搜索 RL，非 3D SFT 数据清理主线）。 |
| [`GAIR-NLP/SR-Scientist`](https://github.com/GAIR-NLP/SR-Scientist) | **Apache-2.0**（README 声明，无独立 `LICENSE` 文件） | **Yes** | **Yes** | `inference/`, `utils/`, `verl/` | **⭐ 低**（科学方程发现，非数据清理主线）。 |
| [`GAIR-NLP/Data-Darwinism`](https://github.com/GAIR-NLP/Data-Darwinism) | **无 `LICENSE`** | **No（纯论文/链接仓）** | **No** | `README.md`, `report.pdf`, `images/` | **⭐ 仅概念框架**：提供 `L0–L9`（尤以 `L4` 结构精炼不造事实、`L5` 认知补全）分类标准。 |
| [`GAIR-NLP/daVinci-LLM`](https://github.com/GAIR-NLP/daVinci-LLM) | **Apache-2.0**（含 `LICENSE`） | **No（论文/数据链接仓）** | **No** | `README.md`, `paper.pdf`, `fig/`, `LICENSE` | **⭐ 仅方法论参照**：200+ 消融中关于数据加工深度 > 堆量与组合配比防崩溃的结论。 |

---

## 4. 对本轮 3D SFT 数据清理 Agent 复刻的核心前置判词

1. **为什么不能“直接 `git clone GAIR-NLP/DataEvolve` 就开跑”？**
   - 经源码直读（`pipeline.py`、`config.py`、`clean/api_clean.py`），`DataEvolve` 面向的是 **CommonCrawl 纯文本预训练文档**，其演化产物是 `prompt.jsonl`（纯文本改写 Prompt），执行器是 `api_clean.py`（逐篇调 LLM API 重写文本），且缺少 `LICENSE` 文件。
   - 若直接照搬去“重写”3D Blender/Three.js 多轮工具轨迹，会产生灾难性后果：**① 未经沙盒执行就改写的代码会直接破坏可运行性与视觉一致性；② 无法感知渲染黑屏/遮挡/飘浮/`aesthetic_lighting` 欠曝；③ 无法执行轮级 `loss=False` 精准屏蔽，只能整条乱改或整条误杀；④ 对 30K 条 1.1 GB 长轨迹全量调 LLM 重写成本与延迟均不可接受。**
2. **正确复刻路线（经本核查锁定的“组合拳”）**：
   - **骨架（洁净室仿写）**：复刻 `DataEvolve` 的 **四智能体演化闭环（`Observer → StrategyDesigner → Cleaner → QualityJudge`）+ 双池记忆（`experience_pool` + `strategy_pool`）**；
   - **算子执行层（融合 `ProX` + `daVinci-Dev` + `daVinci-kernel`）**：`StrategyDesigner` 主产 **确定性 Python 算子（AST/拓扑检查、Blender/Three.js 渲染与光度遥测、轮级 `loss_mask` 手术、`<think>` 尾冗余裁剪）**，并效仿 `daVinci-kernel` 的实测入库门禁（通过单元测试 + 人工金标 `FPR ≤ 2%` 方可进入 `strategy_pool`），仅对高价值边缘轨迹做受限 `L4/L5` 认知修复（绝不凭空编造未执行代码）；
   - **诊断与选集层（融合 `MED` + `LIMR` + `LIMI` + `DatasetResearch`）**：用 `MED` 思路拆解视觉工具调用真增益 vs 幻觉自夸，用 `LIMR`/`LIMI` 产出 `200–800` 条黄金种子，并在放行全训前用 `DatasetResearch` 式低成本微调金丝雀验证“3D 涨 + 通用门禁不掉”。
