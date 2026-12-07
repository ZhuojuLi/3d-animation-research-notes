# 3D SFT 数据质量评估困境根因诊断与可复刻数据清理 Agent（`rsi/data_evolve_3d/`）总纲

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口、原始提交编号及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **研究日期**：`2026-12-07` · **验证状态**：**全套 7 份专题报告（`00`–`06`）+ 本地 48 篇论文全文库（`papers/`）+ 13 个轻量参考仓（`repos/`）均已通过一级源码/arXiv/磁盘独立核验**
- **回应核心痛点**：*“我们 SFT 的 3D 数据难以评定质量，导致 SFT 后效果不好，需要复制现有先进的数据清理 Agent（GAIR-NLP `ProX` / `Data Darwinism` / `DataEvolve` / `LIMI` / `daVinci-*` 及 2025–2026 前沿开源体系）。”*
- **一句话执行裁决**：
  1. **不能直接 `git clone GAIR-NLP/DataEvolve` 就开跑**——一手源码审计证实 `DataEvolve` 仅演化**纯文本预训练改写 Prompt**且根目录缺失 `LICENSE` 文件，若直接让 LLM 重写 3D 多轮代码轨迹会凭空编造未执行代码、破坏 `<image>`/工具协议并失控烧钱；同时 `GAIR-NLP/OpenSWE` 采用 **AGPL-3.0** 协议（`/app` 非商用双协议），严禁直接拷贝源码。
  2. **最高杠杆的复刻路径是“洁净室 4-Agent 演化闭环 × 本地已有 3D 无头遥测 × `3DCodeFactory` 轮级手术”**：以我方现有只读 `data_qa_harness.py`（v3.0）与 `swift_data_gate.py`（39 P0 + 20 P1）为底座，洁净室复刻 `DataEvolve + CurateEvo` 的 **可执行 Python 算子演化闭环（`ai-employees/rsi/data_evolve_3d/`）**，把已建成却 `0%` 接入数据 QA 的本地无头 3D 检查器（`judge_inspect_blender.py` / `judge_inspect_threejs.cjs` / `cad_inspect.py` / `check_2d_v3.mjs`）升级光度学直方图与冻结视觉编码器（`DINOv2 + Depth V2 + SigLIP 2`）作为 **`$0` Stage-2 漏斗**，直接复用本地 Apache-2.0 [`3DCodeFactory`](https://github.com/3DCodeFactory/3DCodeFactory) 的 5 规则轮级 `loss_mask` 手术（注意布尔语义转换！）与 `SWE-Lego` 排错轮保护，以 **Gold-100 人工金标（`FPR ≤ 2%`）+ 20 步 LoRA Micro-Canary + `red.py verify-train-gate` 四方强绑定** 彻底封死“QA 高分但训后崩塌”的死循环。
  3. **与 `Qwen4-35B-A3B` Zero-SFT / 极简种子 RL 路线完全同向**：不再用 35K 良莠不齐数据做重型全参 SFT，而是用该清洗 Agent 产出 **`200–800` 条 `LIMI Golden Seed`**（专攻 CAD/2D 低基线冷启动与 Stage-4 On-Policy RFT）、把 `Tier-B` 中等样本剥离教师代码转为 **Repair-RL 题库**，且同一套 `render_telemetry.py` 引擎一次开发同时服务离线清洗与在线 RL 沙盒！

---

## 导航总览（00–06 全套核验报告与本地离线资料库）

| 文档 / 资产 | 核心职责 | 一级核验亮点 | 入口 |
|---|---|---|---|
| **00 · GAIR 核查与开源盘点** | 核查 GAIR-NLP 16+ 项工作与 19 个 GitHub 仓真实代码/协议 | 4 处精细勘误；揭示 `DataEvolve` 无 `LICENSE`、`OpenSWE` `AGPL-3.0` | [00_gair_factcheck_and_opensource_inventory.md](00_gair_factcheck_and_opensource_inventory.md) |
| **01 · 本地 3D 数据病理取证** | 实测 `data_v4_pbr`（35,614 行 / 4,275 3D / 400 PNG）与 `rsi/` 代码 | 实锤 10 大隐蔽毒药（`P1–P10`）解释 `4.51/5.0` QA → Blender `-43.8%` 崩塌 | [01_local_3d_data_pathology_and_qa_gaps.md](01_local_3d_data_pathology_and_qa_gaps.md) |
| **02 · GAIR 数据 Agent 深拆** | 提取 `DataEvolve`/`ProX`/`DataOrchestra`/`LIMI`/`LIMR`/`daVinci-*`/`MED` 可复刻算法 | 6 原语 3D-ProX DSL、LIMR/MED 精确公式、200–800 黄金选种法 | [02_gair_nlp_data_agents_deep_dive.md](02_gair_nlp_data_agents_deep_dive.md) |
| **03 · 前沿数据清洗体系横评** | 源码审计 `3DCodeFactory`/`Data-Juicer 2.0`/`CurateEvo`/`SWE-Lego`/`RSR`/`TRIM` | 给出“直接复用 / 洁净移植 / 明确跳过”实施矩阵 | [03_frontier_data_cleaning_agents_2025_2026.md](03_frontier_data_cleaning_agents_2025_2026.md) |
| **04 · `3D-Darwin` 评估与手术协议** | 设计四级成本漏斗（`$0` 遥测先行 → 校准 VLM 收口）与四路外科动作 | BT.709 光度直方图 + PBR 熵 + 100 题金标校准 + 原子 `loss_mask` 5 不变量 | [04_3d_trajectory_quality_metric_and_surgical_cleaning.md](04_3d_trajectory_quality_metric_and_surgical_cleaning.md) |
| **05 · `rsi/data_evolve_3d/` 架构规格** | 可直接编码落地的 4-Agent 架构、4 份强 Schema、CLI、预算与 8 天路线 | 完整洗 35.6K 行 `~1.3–1.8h / ~$35–$62 / 4–5 卡时`，`red.py` 四方绑定 | [05_replicable_3d_data_evolve_agent_spec.md](05_replicable_3d_data_evolve_agent_spec.md) |
| **06 · 本地论文与轻量仓归档** | 48 篇 PDF+可 `rg` `.txt` + 13 个浅克隆/软链参考仓 + `archive_manifest.json` | 100% 校验 `%PDF-` 魔数、SHA-256、HEAD SHA 与许可证红线（新增 `311 MB`） | [06_local_papers_and_repos_archive.md](06_local_papers_and_repos_archive.md) |

---

## 一、GAIR-NLP 体系事实核查纠偏与开源可复刻总矩阵（源自 `00`）

经直连 arXiv API/HTML 与 `github.com/GAIR-NLP` 实盘代码树逐一核验，原综述中 **16+ 项核心工作全部真实存在**，核心量化数据高度准确，但存在 **4 处关键勘误与协议边界** 必须在立项复刻前明确：

1. **`Data Darwinism Part I` 与 `daVinci-LLM` 是两篇独立论文与两个独立仓库**：
   - `Data Darwinism Part I`（[`arXiv:2602.07824`](https://arxiv.org/abs/2602.07824)，`2026-02-08`，ACL 2026 关联）：全量 `Darwin-Science` 为 `900B` tokens，HuggingFace 开源子集为 **`496B`**（`82B` L4 + `250B` L5 + `164B` GPT-OSS-120B）；L0→L5 总增益 **`+1.36`**（L4 `+0.38`，L5 **`+0.98`**）；仓 [`GAIR-NLP/Data-Darwinism`](https://github.com/GAIR-NLP/Data-Darwinism) 仅为论文/链接仓（无清洗代码、无 `LICENSE`）。
   - `daVinci-LLM`（[`arXiv:2603.27164`](https://arxiv.org/abs/2603.27164)，`2026-03-28`，Apache-2.0）：从零 8T tokens 训出 **`daVinci-LLM-3B`**，综合 **`51.72`** 持平 `OLMo-3 7B`（`51.65`），MATH **`62.80`** vs `OLMo-3 7B` **`39.60`**（注：`daVinci-origin-3B/7B` 属于 Part I，非本篇）。
2. **`DataEvolve`（`arXiv:2603.14420`，`2026-03-15`）代码与三组 Prompt 确已全开源，但存在“无许可证 + 纯文本范式”双约束**：
   - 顶层实盘结构为 `pipeline.py`、`config.py`、顶层 `observer/`、`prompt_designer/`、`executor/`、`quality_judge/`、`tools/`、`utils/` 与平级 `clean/`（含 `api_clean.py`、`sample_clean.sh`）；使用 `openai-agents` 在 8 类 672B Nemotron-CC 上跑 30 轮/类演化出 `504B` `Darwin-CC`（`+3.96` vs raw）。
   - **硬约束**：根目录 **无 `LICENSE` 文件（HTTP 404）**，且演化对象是纯文本 LLM 重写 Prompt，**必须洁净室仿写其闭环架构、不可直接拷贝或套用到 3D 多轮代码**。
3. **`LIMO / LIMO-v2`（COLM 2025）版本归属精确化**：`AIME25 = 44.6` 实测来自 `2025-02-18` 的 **LIMO-v1（`817` 条）**；`LIMO-v2`（`2025-07-30`）将样本精炼为 `800` 条；仓库仅含 `train/` 与 `eval/`，未开源筛选脚本本身。
4. **`OpenSWE / daVinci-Env`（`arXiv:2603.13023v3`）仓名与 AGPL 红线**：实证从 **`572,114` PR** 合成 `45,320` Docker 环境（`$891K`）→ 难度过滤得 `~9K` 质保环境 / `~13K` 轨迹（`$576K`），`OpenSWE-32B/72B` SWE-bench Verified **`62.4% / 66.0%`**，OOD **`MATH-500 +12.20`**；官方仓为 [`GAIR-NLP/OpenSWE`](https://github.com/GAIR-NLP/OpenSWE)（非 `daVinci-Env`），且采用 **AGPL-3.0**（`/app` 为非商用 AGPL-3.0 / 商用另行授权双协议），**严禁拷贝代码**。另 `KernelGYM` 内嵌在 `GAIR-NLP/daVinci-kernel/kernelgym/` 下，无独立仓库。

### 关键仓库复用分级速查（完整 17 仓见 `00` §3 与 `06` §2）

| 复用级别 | 仓库 / 论文 | 实测协议 | 对我方 3D SFT 清理 Agent 的核心抓手 |
|---|---|---|---|
| **🟢 直接代码/逻辑复用** | [`3DCodeFactory`](https://github.com/3DCodeFactory/3DCodeFactory)（`2611.28783`）、[`GAIR-ProX`](https://github.com/GAIR-NLP/ProX)（`2409.17115`）、[`GAIR-Med`](https://github.com/GAIR-NLP/Med)（`2602.01334`）、[`GAIR-daVinci-Agency`](https://github.com/GAIR-NLP/daVinci-Agency)（`2602.02619`）、[`GAIR-daVinci-Dev`](https://github.com/GAIR-NLP/daVinci-Dev)（`2601.18418`）、[`GAIR-DatasetResearch`](https://github.com/GAIR-NLP/DatasetResearch)（`2508.06960`）、[`data-juicer-agents`](https://github.com/datajuicer/data-juicer-agents)（`v0.0.3`）+ `Data-Juicer v1.6.3` | Apache-2.0 / MIT | 5 规则轮级 `loss_mask` + 5 维难度校准双证准入；确定性沙盒清洗 DSL；`MED` 四项视觉工具归因；`s ≥ 0.8` 语义拒收与多阶段链式拼接；低成本下游 Proxy Canary；原子 `ToolSpec` 与 4 榜 n-gram 去污染 |
| **🟡 仅借鉴算法、洁净室重写** | [`GAIR-DataEvolve`](https://github.com/GAIR-NLP/DataEvolve)（`2603.14420`）、[`GAIR-DataOrchestra`](https://github.com/GAIR-NLP/DataOrchestra)（`2607.24717`）、[`GAIR-LIMR`](https://github.com/GAIR-NLP/LIMR)（`2502.11886`）、`CurateEvo`（`2607.06140`）、`RSR`（`2610.02826`） | 无 `LICENSE` 文件 / 仅论文 | 四智能体闭环 + 双记忆池；`Drop/Untouch/Clean` 逐样本分流；LIM 曲线对齐选种公式 $s_i$；失败驱动演化可执行 Python 算子；抽 Runbook → 沙盒重放净化 |
| **🔴 明确跳过（SKIP）** | `GAIR-NLP/OpenSWE/app`、`evolvent-ai/RSIGym` 仓库、`argilla-io/distilabel`、`NVIDIA-NeMo/Curator`、`DataEvolve/clean/api_clean.py` | AGPL-3.0 / CC-BY-NC-4.0 / 停滞 / 过重 / 无协议 | 强传染或非商用协议风险；原作者离场停滞；面向 TB 级预训练对 30K 轨迹杀鸡用牛刀；纯文本盲改破坏 3D 代码 |

---

## 二、第一手本地取证：为什么 `4.51/5.0` QA 通过的 3D 数据依然把 SFT 训崩？（源自 `01`）

对主力混合盘 `data_v4_pbr`（`35,614` 行 / `178.17M` sup tokens / `4,275` 条 3D 行 / `7,542` 绑定图 / `486` 验证行）与全套 `ai-employees/rsi/` 源码进行逐行实测后，彻底解开了 **“父库 Kimi QA `4.51/5.0`、`0` P0 → `T3-v4pbr-ckpt200` 在 Blender 多轮跌至 `10/16` (`-43.8%` GSB)、`aesthetic_lighting=4.58`、Gate A 通用代理暴跌 `-30 pp` 且 WiSE-FT 无法挽救”** 的谜团：

| 病理编号 | 隐蔽数据毒药（`data_v4_pbr` 实测分母） | 现有 `v2.1` / `v3.0` QA 漏检实况 | 对 SFT 模型的直接致害机理 |
|---|---|---|---|
| **P1** | **缺图后的盲目视觉自评**：`3d_multiturn` 上限 `≤12` 图（均 `10.0` 张），但实际 `Read(*.png)` 均达 `16.1` (BL) / `17.0` (JS) → **`434/747` (`58.1%`) 含省略图占位符，`415/747` (`55.6%`) 触发 `v3.0` `omitted_image_before_supervised_observation`** | `v2.1` 漏检 `0`；`v3.0` 仅只读标 P1，**`loss=True` 仍未屏蔽** | 直接把 `visual.merger`（漂移 `0.6025%`）与 LLM 训成“没像素也能闭眼夸光影”，诱发视觉幻觉与盲目早停 |
| **P2** | **孤儿压缩续尾垄断**：**`744/747` (`99.6%`)** 训集与 **`11/11` (`100%`)** 验证集 `3d_multiturn` 均为半路续尾；全 35.6K 库仅 **`3` 条** Turn-0 从零新建多轮样本（仅 `2` 条 Blender），`35.1%` 零 `Write` | `v2.1` 漏检；`v3.0` 仅 X-Ray 提示，无重构与配比封顶 | 模型几乎没学过“首轮写 250 行精简骨架 → 渲染 → 看图 → 局部 `Edit`”，遇到绿地考题回退为 Turn-1 倾倒 `39.4 KB` 巨石脚本（`5/6` 崩溃 `0` 次看图） |
| **P3** | **Blender 先验“三无”与过时 API 污染**：`786/786` (`100%`) `3d_prior_blender` 含 **`0` 相机、`0` 灯光、`0` `render.render()`、`100%` 空 `<think>`**；仅 `236` 独立资产（`3.33×` 重复）；含 **`39` 处过时 3.x BSDF + `14` 处 `.radius`/lamp** + `2` 退化面 | `v2.1` `0` 检出；`v3.0` 仅抓出 `2` 个退化面 | 直接复现 `bld01` `PointLight.radius` 崩溃、`bld03` API 报错与全场景平光低美学（`aesthetic_lighting=4.58`） |
| **P4** | **3D 先验 `11.88×` 失衡与非交互单体**：Three.js 先验（`40.60M` tok）是 Blender（`3.42M`）的 **`11.88×`**；`d1_scenes`/`fable` 均值 **`38.5–41.0 KB`**、`OrbitControls` 仅 **`0.7%–1.5%`** | 无规模/交互性/单体体积策展规则 | 造成 Three.js 暴涨 `+56.2%` 而 Blender 塌陷 `-43.8%` 的严重劈叉，并强化跨引擎巨石代码习惯 |
| **P5–P6** | **`<think>` 垄断梯度与千次报错工具调用带 `loss=True`**：`3d_multiturn` 中 `<think>` 占 **`73.55%` 字符 / `68.45%` sup tok**；**`1,058 / 54,449` (`1.94%`)** `loss=True` 工具调用紧接报错/Traceback，波及 **`493/747` (`66.0%`)** 行（`64` 行连续 `≥2` 次失败调用） | 现有只屏蔽空 `<think>`（`10%`），**完全不屏蔽报错工具调用轮** | 近 7 成梯度在拟合冗长思考废话，同时交叉熵直接教会模型复刻报错 `bpy`/Bash 命令与长思考截断（MF20 `23,173c` 截断） |
| **P7–P8** | **纯色检测 `0/400` 盲区与 `0%` 执行/几何验证**：在 400 张实测绑定 PNG 上，`v3.0` 的严格 `all(lo==hi)`（且默认 `check_image_files=False`）命中 **`0/400`**，但真实亮度/对比度遥测立抓 **`10/400` (`2.5%`) 漆黑（最低 `mean_lum=2.8`）+ `7/400` (`1.75%`) 灰平废图（最低 `std=3.4`）**（推算全库 `~320` 张废图）；`3,528` 条单轮 3D 行 `0` 张渲染图 | **最大讽刺**：本地 `judge_inspect_blender.py`（BVH 悬浮/灯光清单）与 `judge_inspect_threejs.cjs`（WebGL Hook）**`0%` 接入 SFT 数据 QA** | `tjs04` 相机进墙黑屏、`bld04` 咖啡机埋进台面、`3dcv_boot_geom` `7/14` 几何规格错全部滑过 QA，直到烧完 16×H100 才暴露 |
| **P9–P10** | **验证集空窗 + 只审不洗天花板**：`validation.swift.jsonl` 有 **`11` Blender / `0` Three.js** 多轮行、**`0` `3d_prior_threejs_glb`**；总体 `eval_loss` 掩盖 4 个通用通道齐反弹；Kimi 提出的 **16 条 3D 规则 `0/16` 自动落地**、`1,785` 条 `audit_clean_needed` 悬而未决、`behavior_pair` 仅占 **`0.47%` BFD pack** | `data_qa_harness.py` 是 100% 只读顾问脚本，无自动算子合成、无沙盒单测、无下游 Canary | 每次排雷退化为人工硬编码 `RESIDUAL_15` 打地鼠，无法规模化闭环 |

---

## 三、复刻与融合裁决：最优“五方合体”配方（源自 `02` + `03`）

综合 GAIR-NLP（`02`）与外部 2025–H2 2026 开源前沿（`03`），**没有单一开源工具能直接解决 3D 多模态轨迹清理**——真正可落地的 SOTA 是以下五组经过一级源码/论文验证的原语精准合体：

1. **闭环演化骨架（洁净室仿写 `GAIR DataEvolve 2603.14420` + `CurateEvo 2607.06140` + `2608.14765`）**：
   - 保留 `Observer → StrategyDesigner → CleanerExecutor → QualityJudge` 四角色 + `experience_pool.jsonl` / `strategy_pool.json` 精英父代演化；
   - **关键升级（`CurateEvo` + `2608.14765`）**：演化对象从“模糊自然语言改写 Prompt”升级为 **可执行、可单测、可逆的确定性 Python 清洗算子（`3D-ProX` 6 原语 DSL）**，遵循 `2608.14765` 126 次实证铁律（无参考真值时**确定性剖析检出 F1=`0.561` 完胜最优 LLM 的 `0.421`**），以 `eval_compare` 失败回溯簇驱动演化，并加装 **`DataOrchestra`（`2607.24717`）`Untouch` 旁路** 防止过洗伤及好样本。
2. **轮级 `loss_mask` 手术器（直接复用本地 Apache-2.0 `3DCodeFactory/trajectory.py` + `SWE-Lego 2601.01426` + `CompactionRL 2607.05378` + `VideoPkg 2612.06392`）**：
   - 直接复用 `3DCodeFactory` 的压缩边界切段、5 类正则/压缩率掩码规则、base64 图像 SHA-256 守恒审计与零可训段隔离，叠加 `SWE-Lego`“屏蔽语法/参数错、**保留**有意探查与后续自修轮”和 `CompactionRL`“**绝不屏蔽有效压缩摘要轮**（否则掉 `-7.8 pp`）”铁律。
3. **3D 实渲染取证与多维门禁（复用本地 4 大无头检查器 + `3DCodeFactory/validation.py` + `BlenderFORGE 2611.10768`）**：
   - 将本地 `judge_inspect_blender.py`、`judge_inspect_threejs.cjs`、`cad_inspect.py`（L794–805 已加固 `!common.IsDone()` 体素兜底）、`check_2d_v3.mjs` 前移至清洗阶段，补齐光度直方图、相机射线可见度与 `DINOv2/Depth V2/SigLIP 2`，并在新合成 3D 数据上采纳 `3DCodeFactory` 的 **`5` 维双底线（单维 `≥0.50`/均值 `≥0.60`）+ 几何难度偏移 + `qualifying_required=2/6` 防幸运蒙过** 机制。
4. **视觉因果归因与高杠杆选种（`GAIR MED 2602.01334` + `LIMI 2509.17567` + `LIMR 2502.11886` + `daVinci-Agency 2602.02619` + `RSR 2610.02826`）**：
   - 用 `MED` Eq. 7 严格分离真实视觉纠错（**`Call Gain`**，加权保留）与盲目自夸/越改越差（**`Call Harm`**，强制掩码或拒收）；
   - 对高价值但过程脏乱的难题，效仿同底座 `Qwen3.8-27B` 的 **`RSR`**（TB-2 `57%→74.2%`）：**抽 Runbook → 查防泄露 → 进干净沙盒重放**，而非盲目文本改写；
   - 用 `LIMI + LIMR` 提纯 `200–800` 条黄金种子，同时参考 `Data-Juicer v1.6.3` 补齐四榜 n-gram 去污染与 `DJ-Agents` 原子 `ToolSpec` + 三层上下文防爆。
5. **廉价下游真实验证（`DatasetResearch 2508.06960` + `daVinci-kernel 2606.16497` 实测入库门禁）**：
   - 任何算子进 `strategy_pool` 必过沙盒单测 + **Gold-100 `FPR ≤ 2.0%`（0 误删好样本）**；任何清洗版数据集放行全训前必过 **5 通道 Val NLL + 20 步 LoRA Micro-SFT Canary + 10 题 3D 快测 + `MF20` Gate A `<1 pp` 漂移**。

---

## 四、`3D-Darwin L0–L7` 四级质量漏斗与四路外科清洗协议（源自 `04`）

核心成本原则：**用 `$0` 确定性遥测挡掉 `75%–85%` 缺陷样本，只把 VLM API 预算花在最后 `15%–25%` 真正需要视觉审美裁决的高潜力幸存者上！**

### 4.1 四级成本漏斗（每级职责与拦截门槛）

| 漏斗层级 | 执行引擎与单行耗时 | 核心检测信号与硬阈值 | 预估通过率 / API 费用 |
|---|---|---|---|
| **Stage 1 · `$0` AST 与轨迹拓扑门禁** | 纯 Python 多核流式（`<10 ms/行`），挂接 `row_offsets.bin` | ① `swift_data_gate.py` 39 P0 + 20 P1；② Turn-1 单体风险（Blender `>24–32 KB` 无早期渲染标 `monolith_dump`）；③ 压缩续尾分类（无锚点孤儿尾硬拒，全库续尾封顶 `≤20%`）；④ `<think>` 尾循环/重复率（`PRFT`/`MicroMouse`）；⑤ `Write:Edit` 手术比 + 依赖 DAG 死枝（`2609.18417`） | `~65%` 通过<br>**`$0`** |
| **Stage 2 · `$0` 无头场景图 + 光度学 + 冻结编码器** | CPU 32–64 核无头沙盒 + `1×` A100/H100（`1–5 s/行`） | ① **几何硬检**：BVH 悬浮 `gap_m` + 内部点射线深度穿模分离 + OCCT B-Rep/干涉/`--probe` + 2D 6 帧 `MAD`/重叠；② **相机与可见度**：视锥 2D 占比 `[0.10, 0.92]` + `128` 点 `ray_cast` 可见度 `≥0.35`（抓 `tjs04`/`bld04`）；③ **BT.709 光度直方图 + PBR 熵**：常态 `Y_p95 ≥ 60, Y_p50 ≥ 18, DR ≥ 35, pct_black ≤ 0.55, pct_clip ≤ 0.20` + 局部 Sobel 对比度 + 默认灰泥占比 `pct_default_clay ≤ 0.75`（直击 `aesthetic_lighting=4.58–5.31`！夜景档自动放宽）；④ **冻结视觉底线**：`DINOv2` 多视角一致性 + `Depth Anything V2` 3D 浮雕方差 + `SigLIP 2` 图文相关性 | `~35%–40%` 累计幸存<br>**`$0`** |
| **Stage 3 · 多轮视觉接地与因果编辑审计** | CPU 规则 + 中段关键帧遥测差分 | 对每次 `(Render_t, T_t, Critique_{t+1}, CodeDiff_{t+1}, Render_{t+1})` 计算进展 $\Delta Q_t$：① 捕 **3 类假 `read_image` 幻觉**（缺图/黑屏闭眼吹捧、嘴炮未改对应节点、连改 ≥3 轮零看图）；② 将每轮标定为 5 类因果标签（`Constructive_Scaffold`、`Verified_Visual_Repair`、`Syntax_Error_Recovery`、`NoOp/DeadEnd`、`Regressive_Edit`）并生成原子 `loss_mask` 手术图 | `~15%–25%` 进 Stage 4<br>**`$0`** |
| **Stage 4 · 校准 VLM 评审团 + 100 题人工金标门禁** | 跨家族盲审（非 Kimi 源用 Kimi `62.7%` Cache；Kimi 源切 `astra`/`deepseek`） | ① 离线 **Commit-Before-Inspect** 预期构件锚点（`2607.05904`，FPR `0.719→0.012`）；② 4 维 **`ProRubric`** 合取一票否决（`2609.38847`）+ **`FORK`** 防膨胀（`2610.33512`）；③ 默认最小暴露隐藏源码/自评（需 IPR 时必经 AST 去注释防 `+4.7/+8.5` 注入 `2612.02434`）+ `FineProofEnvs` 围栏；④ 同题多候选仅对 Top-3 跑双向 **`Swap-Pair`**（`2611.38264`）；⑤ **上线硬门禁**：100 题金标（40 良 / 40 毒 / 20 边界对）达 **Spearman $\rho \ge 0.80$、`κ ≥ 0.72`、`FPR_poison ≤ 5%`（硬几何/黑屏毒药 `0%`）、`FNR_good ≤ 10%`** | 产出 `L6` 认证池<br>**`~$25–$45`**（较全量盲评省 **`~80%`**） |

### 4.2 四路外科清洗动作策略（超越粗糙 Keep / Drop）

- **Action A · 硬拒绝 → `Tier-C Quarantine`**：终局破损/黑屏/遮挡/深穿模/无头孤儿尾/终局严重视觉幻觉/触发 `ProRubric` 否决者移出训练集，连同遥测与失败截图归档进隔离库，反哺 `experience_pool.jsonl` 与 RL 开训前 **P2-Plus 暴露度审计**（`2611.29651`）。
- **Action B · 轮次级原子 `loss_mask`（`ms-swift` 记 `"loss": false`）**：**救活稀缺高成本多轮 3D 轨迹的核心手术！**保留报错/倒退/盲夸/巨石首轮作为完整上下文，仅对坏轮整个 `assistant + parallel tool_call` 原子块置 `"loss": false`，集中把梯度留在干净骨架、有效恢复轮与真实视觉修复轮；严守 **5 条 `ms-swift` / `swift_data_gate.py` 不变量**：① 并行 `tool_call` 同掩码；② 手术后剩 `≥2` 个有效可训助手轮（占比 `≥30%`）；③ 可训 `Edit` 前置 `Read` 完整未折叠；④ 可训视觉自评前 `<image>` 完好非黑屏；⑤ **绝不掩码有效的上下文压缩摘要轮（`CompactionRL`）**。
- **Action C · GAIR `L4/L5` 严格保真精炼（代码只读红线）**：`C1` 仅裁剪 `<think>` 答后重复尾循环（守 `2607.09786` CoT 可监控性红线）；`C2` 按 DAG 剪除零副作用死查分支；`C3` 基于客观 `(Render_t, Telemetry_t, CodeDiff_{t+1})` 补全空洞视觉自评——**铁律：严禁未经真实沙盒重跑重验（`L7`）改动任何一行代码或工具参数！**高价值几何优/打光差样本须进沙盒重渲染走 `C4` 并重过 Stage 1–4。
- **Action D · `LIMI` / `LIMR` / `XMAS` 黄金层精选**：按 $S_{\text{gold}} = S_{\text{qual}} \times S_{\text{limr}} \times S_{\text{div}}$ 结合目标基座难度分桶（筛除已饱和简单题与全死题，主抓 `pass@8 ∈ [1/8, 4/8]` 或 `aesthetic_lighting ∈ [4.0, 6.5]` 区间）与 DINOv2+AST 去冗余聚类，产出 **`200–800` 条 `Tier-A Golden Seed`** + `Tier-B` RL Prompt 池。

---

## 五、可直接落地的复刻蓝图：`ai-employees/rsi/data_evolve_3d/`（源自 `05`）

严格遵循 `rsi/config.json` 单写者边界（代码仓 `R/rsi/data_evolve_3d/` 归 `dev`，运行态 `D/rsi/data_evolve/` 归 `rsi-lead`），纯 Python 3.10+ stdlib 洁净室实现，零修改现有 `89` 条 `pytest` 基线：

```mermaid
flowchart LR
  IN["只读 Raw JSONL<br/>+ Gold-100 冻结集<br/>+ failure_brief"] --> P0["Stage 0–2 预热<br/>data_qa_tools prep + 48核无头3D遥测<br/>+ 1-GPU DINOv2/Depth/SigLIP2"]
  P0 --> A1["Agent 1 · ObserverAgent<br/>产出 DefectCluster[]"]
  A1 --> MEM[("双记忆池 (D/rsi/data_evolve/pools/)<br/>experience_pool.jsonl (flock)<br/>strategy_pool.json (版本化 DAG)")]
  MEM --> A2["Agent 2 · StrategyDesignerAgent<br/>优先 prox_python_op (AST白名单)<br/>辅产 l4_l5_prompt (源码SHA256锁定)"]
  A2 --> GATE{"防摆锤三道硬闸门<br/>1) AST安全扫描  2) sandbox.py 单测<br/>3) Gold-100 FPR <= 2.0% & 0误删"}
  GATE -- "FAIL -> 写负向记忆" --> MEM
  GATE -- "PASS" --> A3S["Sample Clean -> Agent 4A QualityJudge<br/>跨家族 Swap-Pair 盲评 (max 3-5轮早停)"]
  A3S --> MEM
  A3S -- "收敛锁最佳策略包" --> A3F["Agent 3 · CleanerExecutor (全量流式)<br/>Untouch旁路 + turn_surgeon + limi_selector<br/>-> cleaned_train.jsonl + limi_golden_seed.jsonl"]
  A3F --> CAN["Agent 4B · ProxyCanary<br/>Val 5通道NLL + 20步LoRA微训<br/>+ 10题3D快测 + MF20 Gate A <1pp"]
  CAN --> RCPT["不可变 data_evolve_receipt.json<br/>-> red.py verify-train-gate 四方强绑定"]
```

### 5.1 精确成本与墙钟预算（以 `data_v4_pbr` `35,614` 行 / `1.2 GB` / `4,275` 条 3D 行为锚点）

| 运行模式 | 核心算力与 API 配置 | 墙钟耗时 | GPU 卡时 | 预估 API 费用 |
|---|---|---|---|---|
| **完整标准版（含全量 4,275 条 3D 无头遥测 + 3 轮演化 + 1,200 幸存 VLM 终审 + 20 步 GPU Canary）** | 本机 48 核闲置 CPU + `1×` GPU 1.5min 编码 + `1×8 H100` 30min Canary + 8 并发 Kimi/Astra | **`~78–109 min`（1.3–1.8h）** | **`~4.0–5.0` 卡时** | **`~$35–$62`** |
| **极速策略复用版（复用已沉淀 `strategy_pool.json` + 仅 NLL Canary）** | 本机 48 核 CPU + `1×` GPU 5min + Kimi 抽检 | **`~18–25 min`** | **`~0.1` 卡时** | **`~$8–$15`** |

*(ROI 对比：避免一次失败的 16×H100 27B/Qwen4 全量训练即省下 `100–300` 卡时与数天排障，单次清洗投入 ROI 超 `20×–50×`！)*

### 5.2 四方强绑定（`<60` 行向后兼容改造）
在 `rsi/audit_rules.py:verify_training_dual_gates()` 与 `rsi/red.py verify-train-gate` 增加 `--require-data-evolve` 选项，将现有三方绑定升级为 **Quad-Binding**：
`data_manifest.data_sha256 == leak_receipt.train_sha256 == data_audit_receipt.input_sha256 == data_evolve_receipt.cleaned_train_sha256`（同步强校验 `status == "pass"`、`gold_good_fpr <= 0.02`、`proxy_canary.verdict == "pass"` 及清卡回执 `gpu_release_receipt_sha256`）。

---

## 六、跨报告显式分歧裁决、与 `Qwen4-35B-A3B` 路线咬合及 8 天实施计划

### 6.1 五处跨报告细节分歧与高危实现陷阱裁决

| # | 潜在分歧 / 陷阱 | 跨报告对比 | 最终工程裁决（以本裁决为准） |
|---|---|---|---|
| **D1** | **⚠️ 轮级掩码布尔语义反转（最高危实现坑！）** | `3DCodeFactory/trajectory.py`（`03`）中 **`loss_mask=True` = 屏蔽不算梯度**；而我方 `ms-swift` / `swift_data_gate.py`（`01`/`04`/`05`）中 **`"loss": false` = 屏蔽不算梯度**！ | 移植 `trajectory.py` 进 `rsi/data_evolve_3d/turn_surgeon.py` 时，**必须在适配器边界做显式取反 `msg["loss"] = (not masked)`**，并在 `test_data_evolve_3d.py` 中写死回归单测，严防把“只训坏轮、全遮好轮”的灾难带入训练！ |
| **D2** | **Gold-100 人工金标集构成与 FPR 门槛** | `04` 建议 `40 良 / 40 毒 / 20 边界对`、`FPR_poison ≤ 5%`（VLM 漏放毒药）& `FNR_good ≤ 10%`；`05` 设 `50 良 / 50 毒`、`gold_good_fpr ≤ 2.0%`（算子误伤好样本）& `0` 好样本误删 | **两者分别约束不同环节，统一合并为 `Gold-100+20` 冻结集**：`50 良 + 50 毒`（测确定性算子 `operator_gate`：**`gold_good_fpr ≤ 2.0%` 且 `0` 好样本被 `drop`**，同时硬毒药漏放 `= 0%`、总毒药漏放 `≤ 5%`）+ `20 边界成对样本`（专测 Stage 4 VLM `Swap-Pair` 方向精度 `≥ 85%`、反转率 `< 20%`）。 |
| **D3** | **Turn-1 单体脚本拦截阈值** | `04` 给 Blender 多轮 `>24 KB`；`05` 给 `>32 KB` | **采用双档分级**：`>32 KB` 且 `0` 早期渲染直接判硬单体（无后续有效修复则 Action A 拒绝，有 `≥2` 轮真实视觉修复则 Action B 掩码首轮）；`24–32 KB` 判软预警，须结合 `fn_count < 4` 或是否触发报错决定是否掩码。 |
| **D4** | **光度学欠曝黑屏阈值** | `01` 实测 `mean_lum < 25`（捕获 `10/400`）；`04` 用 `Y_p95 < 60` / `Y_p50 < 18` / `pct_black(Y<12) > 0.55`；`05` 示例 `lum_p50 < 20` / `black_pixel_pct > 0.85` | **统一采用 `04` 的双档 BT.709 协议**（在 Gold-100 上先做精确阈值标定）：常态档 `Y_p95 < 60 or Y_p50 < 18 or pct_black(Y<12) > 0.55` 触发硬欠曝；若 Prompt 含 `night/dark/neon/cyberpunk/silhouette` 且 `emissive_count > 0`，自动切夜景档（仅拦 `Y_p95 < 45` 或 `std_lum < 8`），杜绝误杀夜景精品！ |
| **D5** | **是否还值得为 3D 做 SFT 数据清洗？（与 `Qwen4` Zero-SFT RL 的关系）** | `Qwen4-35B-A3B` 零 SFT 已 `32/32 (6.93 VLM)`，我们在 [QWEN4_MIGRATION_BLUEPRINT.md](../post-sft-rl-h2-2026-20261205/QWEN4_MIGRATION_BLUEPRINT.md) 已否决 35K 重型 SFT | **不仅不冲突，而且高度互补、一鱼三吃**：① `limi_golden_seed.jsonl`（`200–800` 条）精准服务 `Qwen4` CAD/2D 低基线 `<500` 条 `FEST` 微冷启动与 Stage-4 On-Policy RFT；② `Tier-B` 中等 3D 样本剥离教师答案后成为 **Zero-SFT Repair-RL 零成本题库与初始工作区**；③ `render_telemetry.py` 引擎一次写成，同时充当离线数据漏斗 Stage 2 与在线多轮 RL 沙盒 `L0–L2` 确定性硬门禁！ |

### 6.2 八天三阶段分步落地路线图（Go / No-Go 门禁）

| 阶段 | 工期 | 核心交付 | 可证伪 Go / No-Go 验收标准 |
|---|---|---|---|
| **Phase 1 · MVP 闭环** | **Day 1–2** | 冻结 `Gold-100+20` 人工金标；上线 `rsi/data_evolve_3d/` 主骨架（`cli/schemas/pools/observer/strategy_designer/operator_gate/cleaner_executor` Stage 1 + 首批确定性 `ProX` 内置算子）与 `tests/test_data_evolve_3d.py` | ① 新旧 `pytest` 100% 绿；② 注入越权 `os.system` 与误删好样本算子 100% 拦截；③ 2 分钟内跑完 `data_v4_pbr` Stage 1，`swift_data_gate` 新增 P0=`0` |
| **Phase 2 · 全量 3D 遥测 + 轮次手术 + `LIMI` 选种** | **Day 3–5** | 接入本地 4 大无头检查器（`render_telemetry.py` 48 核并发 `--resume`）+ 1-GPU `DINOv2/Depth V2/SigLIP 2` + `turn_surgeon.py`（移植 `3DCodeFactory` 5 规则并**反转布尔适配 `ms-swift`**）+ 有界 `L4/L5`（源码 SHA-256 锁定）+ `limi_selector.py` + `quality_judge.py` | ① 全量 `4,275` 条 3D 行遥测 `≤15 min`、`infra_error_unresolved=0`；② Gold-100+20 达 **`FPR_good ≤ 2.0%`、`0` 误删好样本、`Recall ≥ 85%`、Spearman $\rho \ge 0.80$**；③ 产出 `cleaned_train.jsonl` 与 `200–800` 条 `limi_golden_seed.jsonl`，抽检 30 条手术行 100% 合法 |
| **Phase 3 · ProxyCanary + `red.py` 全闭环** | **Day 6–8** | 上线 `proxy_canary.py`（5 通道 Val NLL + `1×8 H100` 20 步 LoRA微训 + 10 题 3D 快测 + `MF20` Gate A + `gpu_release_receipt`）+ `red.py verify-train-gate --require-data-evolve` 四方强绑定 + 看板摘要 | ① 篡改哈希/FPR 超标/Canary 失败 100% `exit 2` 阻断；② 对比原始 `data_v4_pbr`，清洗版在 20 步 Canary 上达成 **Blender 零巨石崩溃 + `read_image` 回升 + `MF20` 漂移 `<1.0 pp`**；③ 接入 `Qwen4-35B-A3B` RL/RFT 飞轮 |

---

## 七、本地离线参考资料库索引（`papers/` & `repos/`，源自 `06`）

全部资料已于 `2026-12-07` 通过受控下载通道 + 本地缓存软链完成本地离线归档（按 [整理说明](../../PROVENANCE.md)，离线 PDF/纯文本与仓库浅克隆及 `archive_manifest.json` 仅保留于本地工作区未上传，下表已全部改链至上游公开仓库/arXiv；详细全量表见 [06_local_papers_and_repos_archive.md](06_local_papers_and_repos_archive.md)）：

- **论文库（`papers/`，`48/48` 篇有效 `%PDF-` + 48 份可全文搜索 `.txt`，占用 `183M`）**：
  - **GAIR-NLP 核心系列（18 篇）**：`ProX` (`2409.17115`)、`Data Darwinism I` (`2602.07824`)、`daVinci-LLM` (`2603.27164`)、`DataEvolve` (`2603.14420`)、`DataOrchestra` (`2607.24717`)、`MegaScience` (`2507.16812`)、`DatasetResearch` (`2508.06960`)、`LIMO` (`2502.03387`)、`LIMR` (`2502.11886`)、`LIMI` (`2509.17567`)、`OctoThinker` (`2506.20512`)、`daVinci-Dev` (`2601.18418`)、`daVinci-Agency` (`2602.02619`)、`OpenSWE/daVinci-Env` (`2603.13023`)、`DeepResearcher` (`2504.03160`)、`SR-Scientist` (`2510.11661`)、`daVinci-kernel` (`2606.16497`)、`MED` (`2602.01334`)。
  - **数据清理 Agent 与轨迹手术系列（9 篇）**：`CurateEvo` (`2607.06140`)、`RefFree-Agentic-Cleaning` (`2608.14765`)、`LoRA-CodeAgent-Curation` (`2607.17205`)、`TRIM` (`2607.18161`)、`RSR` (`2610.02826`)、`SWE-Lego` (`2601.01426`)、`Data-Juicer 2.0` (`2501.14755`)、`RSIGym` (`2610.10310`)、`CompactionRL` (`2607.05378`)。
  - **3D 视觉代码、Rubric 防 Hack 与 H2 2026 后训练 RL 蓝图系列（21 篇）**：`3DCodeFactory` (`2611.28783`)、`BlenderFORGE` (`2611.10768`)、`3DCodeVerse` (`2610.22341`)、`SVG-RULER` (`2609.25270`)、`WebLoop` (`2610.11543`)、`CodingDINO` (`2611.40817`)、`RA-GRPO` (`2612.00307`)、`Pictor-27B` (`2612.02434`)、`Swap-Pair` (`2611.38264`)、`ProRubric` (`2609.38847`)、`FORK` (`2610.33512`)、`Rubric-Dropout` (`2608.11669`)、`Which-Loopholes-Get-Found` (`2611.29651`)、`Intruder-Threshold` (`2607.23711`)、`Structure-Over-Scale` (`2611.27148`)、`Score-Centering` (`2609.20807`)、`RDC` (`2610.21682`)、`VideoPkg` (`2612.06392`)、`MicroMouse` (`2611.02710`)、`PRFT` (`2611.37223`)、`StratEdit` (`2612.04220`)。
- **轻量级参考开源仓库（`repos/`，`13` 个可用 + `1` 个合规跳过，占用 `139M`）**：
  - **✅ 可直接复用 / 移植（Apache-2.0 / MIT）**：[3DCodeFactory](https://github.com/3DCodeFactory/3DCodeFactory)（软链，`a4e5013`）、[GAIR-ProX](https://github.com/GAIR-NLP/ProX)（`0a8287c`）、[GAIR-DatasetResearch](https://github.com/GAIR-NLP/DatasetResearch)（`986006f`）、[GAIR-MegaScience](https://github.com/GAIR-NLP/MegaScience)（纯代码稀疏克隆 `0fd6395`，**数据集 NC 勿商用**）、[GAIR-daVinci-Dev](https://github.com/GAIR-NLP/daVinci-Dev)（`81968c8`）、[GAIR-daVinci-Agency](https://github.com/GAIR-NLP/daVinci-Agency)（`8e0b44d`）、[GAIR-Med](https://github.com/GAIR-NLP/Med)（`9812212`）、[data-juicer-agents](https://github.com/datajuicer/data-juicer-agents)（`41dd970`）。
  - **🟡 README 声明 MIT（无独立 LICENSE 文件，谨慎参考）**：[GAIR-LIMO](https://github.com/GAIR-NLP/LIMO)（`2284c6a`）、[GAIR-LIMI](https://github.com/GAIR-NLP/LIMI)（`896c05d`）。
  - **⚠️ 仅作算法参考、须洁净室重写（无 `LICENSE`）**：[GAIR-DataEvolve](https://github.com/GAIR-NLP/DataEvolve)（`1593bae`）、[GAIR-DataOrchestra](https://github.com/GAIR-NLP/DataOrchestra)（`6faa892`）、[GAIR-LIMR](https://github.com/GAIR-NLP/LIMR)（`98ebf1b`）。
  - **⛔ 已跳过仓库**：`evolvent-ai/RSIGym`（`154.67 MB > 80 MB` 且 `CC-BY-NC-4.0`；论文已存档）、`GAIR-NLP/OpenSWE`（`AGPL-3.0`；论文已存档）。

```bash
# 一键毫秒级穿透软链全文检索全部 48 篇论文与 13 个参考仓库源码
rg -L -n -i "ProRubric|Call Gain|loss_mask|Score Centering" ${WORKSPACE}/research/3d-sft-data-cleaning-agent-20261207/papers/*.txt
rg -L -n "apply_turn_loss_masks|PromptDesigner|ToolSpec" ${WORKSPACE}/research/3d-sft-data-cleaning-agent-20261207/repos/
```
