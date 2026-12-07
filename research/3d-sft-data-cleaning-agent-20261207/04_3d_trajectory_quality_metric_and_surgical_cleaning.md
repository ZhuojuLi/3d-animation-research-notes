# 04 · `3D-Darwin L0–L7`：3D 视觉代码 SFT 轨迹客观评估漏斗与外科手术式清洗协议

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口、原始提交编号及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **调研日期**：`2026-12-07`
- **调研角色**：`rubric-rl`（3D/视觉代码质量度量与外科清洗协议设计）
- **核心问题**：直面团队核心痛点——**“我们 SFT 的 3D 数据难以评定质量，导致 SFT 后效果不好（甚至 Blender 多轮倒退、通用能力塌陷），需要复制并升级现有先进的数据清理 Agent”**。本报告给出可直接落地的 **`3D-Darwin L0–L7` 质量评估漏斗与四路外科清洗协议**，彻底终结“靠文本静态正则 + 单遍切片肉眼审计放行有毒 3D 轨迹”的历史盲区。
- **工程锚定**：全部设计直接对接我方现有生产工具链与约束——`ai-employees/rsi/swift_data_gate.py`（本地未发布）、`data_qa_harness.py`（本地未发布）、`data_qa_tools.py`（本地未发布）、`3d-animation-agent/scripts/judge_inspect_blender.py`（本地未发布）、`judge_inspect_threejs.cjs`（本地未发布）、`cad_inspect.py`（本地未发布）、`check_2d_v3.mjs`（本地未发布），同时适配 `Qwen3.8-27B` SFT/RFT 与 `Qwen4-35B-A3B` 极简种子/Zero-SFT RL 双轨需求。所有引用文献均经 arXiv / 官方发布页一级核验（**0 捏造文献、0 凭据泄露**）。

---

## 执行摘要（Executive Takeaways）

1. **为什么我方现有 QA 挡不住有毒 3D 轨迹？** 一级源码审计证实：我方 `swift_data_gate.py`（本地未发布）（v3.0，39 条 P0 + 20 条 P1）与 `data_qa_harness.py`（本地未发布） 虽已极强，但仍停留在**零执行、零渲染的静态文本/单帧抽查层**——例如其图像矛盾检测 `_check_solid_image_contradiction`（`L690-L720`，本地未发布） 仅在 `all(lo == hi for lo, hi in extrema)`（**100% 绝对单像素纯色**）时触发，只要 Cycles 渲染出 1 个噪点或一片 `RGB(0..5)` 漆黑废图就全部放行！与此同时，团队已在评测侧建成了极强的无头场景图检查器（`judge_inspect_blender.py`（本地未发布） 的 `BVHTree` 表面接触/悬浮图与光源/节点清单、`judge_inspect_threejs.cjs`（本地未发布） 的内存 WebGL Hook、`cad_inspect.py`（本地未发布） 的 OCCT B-Rep 干涉与 `--probe`），却**从未接入 SFT 数据清洗闭环**，且仍缺少**光度学直方图 / PBR 粗糙度熵 / 相机射线可见度 / 深穿模判定 / $0 冻结视觉编码器** 5 项低成本硬遥测。
2. **用 `3D-Darwin L0–L7` 四级成本漏斗，把 80%+ 3D 与 `aesthetic_lighting` 缺陷拦截在 `$0` API 成本层**：
   - **Stage 1（`$0` AST + 轨迹拓扑门禁，`<10 ms/行`）**：拦截单轮巨型单体脚本（防 `39.4 KB` Blender 塌陷）、孤立无头压缩续尾（`99.6%` 续尾偏斜）、`<think>` 答后冗余/尾循环（`PRFT 2611.37223` / `Concise-9B 2611.02278` / `MicroMouse 2611.02710`）与 `Write:Edit` 暴力覆写；
   - **Stage 2（`$0` 无头场景图 + 光度学直方图 + 冻结视觉编码器，`1–5 s/行`）**：复用并补全本地 4 大检查器，以 `$0` 捕获悬浮/埋地/深穿模、相机视锥占比与射线遮挡可见度、Luminance `p5/p50/p95` 与欠曝/过曝像素比、PBR 粗糙度/金属度熵（直击灰泥平光 `aesthetic_lighting ≤ 5.0`），并叠加批处理 **`DINOv2`（多视角一致性）+ `Depth Anything V2`（3D 浮雕深度方差）+ `SigLIP 2`（文图语义底线）**；
   - **Stage 3（多轮视觉接地与因果编辑审计）**：对每次 `(Render_t, Critique_{t+1}, CodeDiff_{t+1}, Render_{t+1})` 转移算客观进展 $\Delta Q_t$，精准抓出“面对黑屏/悬浮闭眼夸完美”的假 `read_image` 幻觉（`MED 2602.01334` / `GCA 2610.23148`）、`29.6%` 倒退编辑（`LEGO-Anything 2609.36380`）与依赖 DAG 冗余死循环（`arXiv:2609.18417`）；
   - **Stage 4（仅对幸存的 `~15–25%` 样本启用校准后 VLM 评审团）**：`Commit-Before-Inspect` 预期构件锚点（`2607.05904`，FPR `0.719→0.012`）+ 4 维 `ProRubric` 合取否决（`2609.38847`）+ `FORK` 防膨胀（`2610.33512`）+ 多候选 `Swap-Pair` 优选（`2611.38264`），且上线前必须通过 **100 题人工金标集** 校准（Spearman $\rho \ge 0.80$、有毒样本误放行率 `FPR_poison ≤ 5%`）。
3. **超越粗糙二元“留/删”：四路外科动作策略（4-Way Action Policy）**：
   - **Action A（硬拒绝）**：终局破损/遮挡/深穿模/无头孤儿尾/不可恢复幻觉直接进负向记忆隔离库；
   - **Action B（轮次级外科 `loss_mask`，`loss=False`）**：针对稀缺多轮 3D 数据，借鉴 `VideoPkg`（`2612.06392`）与 `MicroMouse`（`2611.02710`），**保留报错/倒退轮作上下文并对其整个 `assistant + parallel tool_call` 原子块置 `loss=False`**（严守 `swift_data_gate.py` 原子一致性且按 `CompactionRL 2607.05378` **绝不 mask 有效摘要轮**），只把梯度集中在高质量 `read_image → 精准 Edit` 修复轮；
   - **Action C（GAIR `L4/L5` 严格保真认知精炼）**：只裁剪 `<think>` 尾循环（守 `2607.09786` 可监控红线）、按 DAG 剔除零副作用死查轮、或基于客观 `(Render_t, Telemetry_t, CodeDiff_{t+1})` 重写空洞模板化视觉自评，**铁律：严禁未经沙盒重跑重验（`L7`）修改任何已执行代码！**；
   - **Action D（`LIMI`/`LIMR`/`XMAS` 黄金层精选）**：从 30,000 条原始多模态混排中通过 $S_{\text{qual}} \times S_{\text{limr}} \times S_{\text{div}}$ 提纯出 **`200–800` 条 `Tier-A Golden Seed`**（供极简冷启动 / On-Policy RFT / `Qwen4` 缺口种子），同时将次优样本降级为 Zero-SFT Repair-RL 题库，避免低边际价值样本冲淡通用能力。

---

## 一、形式化剖析：让 3D 视觉代码 SFT 数据“难以评分”的四大结构盲区

相比纯数学/纯文本 SFT，3D 视觉代码轨迹（Three.js / Blender `bpy` / CadQuery / 2D 动画）跨越 **符号程序 → 3D 几何内核 → 物理光照渲染 → 多轮视觉推理 → 下游 SFT 分布漂移** 五重映射，单靠任何单一层级检查都会产生海量假阳性（有毒数据蒙混过关）或假阴性（误杀稀缺好轨）。

### 1.1 四大盲区与本地实证对照表

| 盲区 | 形式化不等式 | 真实有毒病理（本地实证 + 文献） | 现有静态 QA 漏检原因（本地源码定位） |
|---|---|---|---|
| **盲区 ①** | $\text{Syntax/Exec OK} \neq \text{Valid 3D Geometry}$ | 脚本零异常跑完（`exec_ok=True`），但产物存在**悬浮散件、模型埋入地面下（`bld04`）、网格深度互穿、退化零面积面、空场景或微米级噪点块**（[`SceneEval 2503.14756`](https://arxiv.org/abs/2503.14756)、[`3DCodeVerse 2610.22341`](https://arxiv.org/abs/2610.22341)、[`ConCAD 2609.34494`](https://arxiv.org/abs/2609.34494)）。 | `swift_data_gate.py`（本地未发布） 只做静态 AST 启发式（如 `blender_degenerate_mesh_faces` 查 `from_pydata` 列表推导重复索引），不执行 `bpy`/Playwright/OCCT；`judge_inspect_blender.py`（`L255`，本地未发布） 的 `bvh_a.overlap(bvh_b)` 把正常接触和深度穿模统统记为 `gap_m = 0.0`。 |
| **盲区 ②** | $\text{Valid Geometry} \neq \text{Visual Readability \& Aesthetic Lighting}$ | 几何与光源对象俱全，但渲染出**漆黑 Cycles 室内图、曝光溢出白块、相机嵌在墙体/障碍物内全遮挡（`tjs04`）、主体只占画面 `<5%` 或被画框腰斩、全场景默认灰泥材质（`roughness=0.5, metallic=0.0`）**——这正是我方 `Qwen3.8-27B` 与 `Qwen4-35B-A3B` 均卡死在 `aesthetic_lighting = 5.31–6.03` 的根源！ | `swift_data_gate.py:L690-L720`（本地未发布） 仅拦 **100% 绝对单色**（`lo == hi`）；`render_blender_multiview_v2.py:L196-L203`（本地未发布） 仅判 `center_std >= 3.5`；现有检查器无亮度分位直方图、无相机射线可见度、无 PBR 粗糙度/金属度分布熵。 |
| **盲区 ③** | $\text{Good Final Frame} \neq \text{Healthy Multi-Turn Trajectory}$ | 终局图看似达标，但轨迹内部暗藏 5 类 SFT 毒药：① Turn-1 倾倒 **`39.4 KB / 972 LOC` 巨型单体脚本**（直接把 `T3-v4pbr-ckpt200` 的 Blender 多轮胜率打崩至 `10/16`，`read_image` 从 `7.7→2.9`）；② **`99.6%` (`749/752`) 孤立压缩续尾**丢失首轮任务与文件契约；③ 面对缺陷图闭眼夸赞的**假 `read_image` 幻觉**（[`MED 2602.01334`](https://arxiv.org/abs/2602.01334)、[`GCA 2610.23148`](https://arxiv.org/abs/2610.23148)）；④ 中间大量试错/倒退编辑（[`LEGO-Anything 2609.36380`](https://arxiv.org/abs/2609.36380) 实测 `29.6%` 倒退率）被无差别 `loss=True` 监督；⑤ **`33.5%–55.2%` 脉冲 `<think>` 尾循环**主导梯度（[`PRFT 2611.37223`](https://arxiv.org/abs/2611.37223)、[`MicroMouse 2611.02710`](https://arxiv.org/abs/2611.02710)）。 | 现有 1 遍切片审计（`data_qa_harness.py`）只按局部窗口抽样，无法对每条轨迹的每一轮 `(Render_t → Critique → CodeDiff → Render_{t+1})` 计算客观质量增量 $\Delta Q_t$，也没有自动化轮次级 `loss_mask` 手术器。 |
| **盲区 ④** | $\text{Individual Sample Quality} \neq \text{Positive SFT Marginal Impact}$ | 单条样本看似无错，却对当前基座（如已 32/32 通过基础 3D 的 `Qwen4-35B-A3B` 或易遗忘的 `Qwen3.8-27B`）产生**负边际收益**：大量简单/单轮样本（[`3DCodeFactory 2611.28783`](https://arxiv.org/abs/2611.28783) 实证 `4.66B` 单轮 token 在 27B 上仅换 `+0.12`、P3D-Bench 反跌 `-0.63`）与高冗余视觉梯度样本只会放大 `rel_L2` 权重漂移、冲淡通用工具纪律（[`LIMI 2509.17567`](https://arxiv.org/abs/2509.17567)、[`XMAS 2510.01454`](https://arxiv.org/abs/2510.01454)）。 | 当前配比只做粗粒度通道占比（如 `55:45`）与精确行去重（`exact_duplicate_row`），缺乏基座难度分桶、学习影响力（`LIMR`）与跨模态梯度聚类去冗余（`XMAS`）。 |

### 1.2 从 GAIR `Data Darwinism L0–L9` 到 `3D-Darwin L0–L7` 成熟度阶梯

GAIR-NLP 在 *Data Darwinism Part I*（[`arXiv:2602.07824`](https://arxiv.org/abs/2602.07824)，`2026-02-08`）与 *Part II: DataEvolve*（[`arXiv:2603.14420`](https://arxiv.org/abs/2603.14420)，`2026-03-15`）中证明：**数据质量分级必须与模型能力协同演化**——其中 `L4`（生成式结构精炼，不引入外部虚构事实）与 `L5`（补全隐含认知步骤）在无污染 3B/7B 基座上分别解锁 `+1.36` 至 `+8.40` 分增益，且 `DataEvolve` 自动演化出的策略在 500B token 上击败原始语料 **`+3.96` 分**。将其精确映射至 3D 多模态编码轨迹，定义 **`3D-Darwin L0–L7`**：

| `3D-Darwin` 等级 | 定义与准入标准 | 对应 GAIR 层级映射 | 典型放行用途 |
|---|---|---|---|
| **`L0` Raw Capture** | 原始教师/Agent/开源抓取轨迹或脚本（未清洗、含报错/泄露/残缺） | `L0` Raw | 仅入库待查，**严禁训练** |
| **`L1` Contract-Clean** | 过 `swift_data_gate.py` 全量 P0 + PII/Oracle 零泄露 + 图片路径与 `tool_call` schema 合法 | `L1–L2` Filtering / Deduplication | 允许进入 Stage 1 拓扑分析 |
| **`L2` Topology-Clean** | 过 Stage 1（非巨型单体、非孤儿压缩尾、`<think>` 尾循环可控、无无效覆写死循环） | `L3` Format & Structural Normalization | 允许进入 Stage 2 无头沙盒 |
| **`L3` Geometry-Verified** | 过 Stage 2 几何硬检（无头执行成功、非空、无悬浮散件/埋地/深穿模、OCCT B-Rep & `--probe` 通过、2D 动效与零文本重叠通过） | `L7` Executable Environment Verification | 可作 RL Prompt 池与语法锚点 |
| **`L4` Photometric & Perceptual Verified** | 过 Stage 2 光度学直方图（无欠曝黑帧/过曝白块、阴影对比度达标、PBR 粗糙度/金属度非平光灰泥）、相机视锥/射线可见度达标、且过冻结 `DINOv2` + `Depth Anything V2` + `SigLIP 2` 底线 | `L4` Domain-Aware Quality Gate + Perceptual Verification | 可进入 Stage 3 因果审计与 Stage 4 VLM 评审 |
| **`L5` Surgically Masked & Cognitively Refined** | 过 Stage 3 因果转移审计 + 执行 Action B（原子轮次级 `loss=False` 掩码屏蔽坏轮/倒退轮、保留修复轮与有效摘要轮）与/或 Action C（`PRFT` 尾循环裁剪、保真视觉自评 `L5` 补全） | `L4–L5` Generative Refinement & Cognitive Completion | **`Tier-B` 洁净训练池**（可参与均衡 SFT / 复盘） |
| **`L6` VLM-Jury Certified** | 过 Stage 4 校准后 VLM 评审团（预提交锚点 + 4 维 `ProRubric` 零否决 + `FORK` 精确率 + 多候选 `Swap-Pair` 胜出，校准于 100 题人工金标集） | `L6` Judge-Verified Alignment | 高质量 3D SFT / RFT 候选 |
| **`L7` High-Impact Golden Seed** | 经 Action D（`LIMI`/`LIMR`/`XMAS` 边际影响力 × 跨模态多样性精选）提纯出的 `200–800` 条高信息密度多轮修复范本 | `LIMI / LIMR` Agency Efficiency Frontier | **`Tier-A Golden Seed`**（极简冷启动 / `FEST` / On-Policy RFT 首选） |

---

## 二、四级成本漏斗评估器（`$0` 确定性遥测先行 → 校准后 VLM 收口）

核心经济学原则：**绝不在未过几何/光度/因果硬检的垃圾轨迹上花一分钱 VLM Token**。面对 30,000 条原始多模态混排（或 6,000 条纯 3D 候选），四级漏斗逐层筛除 `75%–85%` 缺陷样本：

```mermaid
flowchart TD
    RAW["原始 3D/视觉代码轨迹池 (L0 -> L1 swift_data_gate)"] --> S1
    subgraph S1["Stage 1: $0 AST + 轨迹拓扑门禁 (<10ms/行, 多核 CPU)"]
        S1A["1A 模块化 vs 单体脚本评分 (拦截 39KB Dump)"]
        S1B["1B 压缩链完整性 & 孤儿续尾分类 (CompactionRL)"]
        S1C["1C <think> 尾循环/Slack 探测 (PRFT/Concise/MicroMouse)"]
        S1D["1D Write:Edit 手术比 & 依赖 DAG 冗余度 (2609.18417)"]
    end
    S1 -- "硬缺陷 -> Action A 丢弃<br/>约 60-70% 进 Stage 2" --> S2
    subgraph S2["Stage 2: $0 无头场景图 + 光度学 + 冻结编码器 (1-5s/行)"]
        S2A["2A 复用升级本地检查器: BVH 悬浮/深穿模 + 射线可见度 + 视锥占比"]
        S2B["2B 光度学直方图 (Y p5/p50/p95, 黑/白剪裁, 局部对比, PBR 熵)"]
        S2C["2C 冻结 GPU 编码器: DINOv2 多视角一致 + Depth Anything V2 + SigLIP 2"]
    end
    S2 -- "几何/黑屏/遮挡/离题 -> Action A 或 L7 修复队列<br/>约 30-40% 进 Stage 3" --> S3
    subgraph S3["Stage 3: 多轮视觉接地与因果编辑转移审计"]
        S3A["3A 假 read_image 幻觉检测 (MED 2602.01334 / GCA 2610.23148)"]
        S3B["3B 逐轮因果进展 ΔQ_t 分类 + 原子 loss_mask 手术图"]
    end
    S3 -- "仅 15-25% 幸存者进 Stage 4" --> S4
    subgraph S4["Stage 4: 校准后 VLM 视觉评审团 (Kimi K3.1 Pro, 62.7% Cache)"]
        S4A["离线预提交锚点 (2607.05904) + 4 维 ProRubric (2609.38847) + FORK (2610.33512)"]
        S4B["同题多候选双向 Swap-Pair 优选 (2611.38264)"]
        S4C["100 题人工金标集校准硬门槛 (Spearman ρ>=0.80, FPR_poison<=5%)"]
    end
    S4 --> ACT["四路外科动作: A 拒绝 | B 轮次 loss_mask | C L4/L5 精炼 | D LIMI 200-800 黄金层"]
```

---

### 2.1 Stage 1：`$0` AST 与轨迹拓扑门禁（`<10 ms/行`，纯 Python/Node 多核流式）

直接挂载在 `data_qa_tools.py`（本地未发布） 的 `row_offsets.bin` 索引管线上，零 LLM 调用即可产出结构化 `stage1_topology_card`：

| 子检测器 | 计算指标与公式 | 硬拦截 / 手术阈值 | 理论与本地依据 |
|---|---|---|---|
| **1A · 模块化 vs 单体倾倒分** | 解析 Python `ast` / JS 词法统计首轮（或单轮）写入：`turn1_code_bytes`、`turn1_loc`、`fn_count`、`max_fn_loc`、`has_early_render_before_15kb`；定义单体风险分 $M_{\text{mono}} = \frac{\text{turn1\_bytes}}{18\text{KB}} \cdot \mathbb{1}[\text{read\_img\_before\_25KB} = 0]$ | Blender 多轮轨：`turn1_bytes > 24 KB` 且首轮前无渲染验证 → 标记 `monolith_dump`（交 Action B 掩码或 Action A 拒绝）；单轮 PBR 先验脚本强制限制混入比例 `< 5%` 且必须配结构化函数拆分（`fn_count >= 4`） | 本地实证 `T3-v4pbr-ckpt200` 因 `3d_prior_blender` 导致首轮暴涨至 `39.4 KB / 972 LOC`、`5/6` 崩溃样本 0 次看图 |
| **1B · 压缩链完整性与孤儿续尾分类** | 检测 `_COMPACT_RESUME_RE`（`data_qa_tools.py:L62`），结合：① 摘要是否包含显式文件清单与当前渲染/几何状态锚点；② 续尾中是否出现 `read_folded_before_trainable_edit`（`swift_data_gate.py:L65`）；③ 是否存在非摘要有效交付轮（防 `compaction_summary_only_target`） | 分为 3 类：`complete_turn0`（全保留）、`anchored_continuation`（仅对摘要后重新 `Read`/渲染验证过的轮次置 `loss=True`，按 `CompactionRL` 保留有效摘要轮梯度）、`orphan_ungrounded_tail`（无状态锚点直接 `Edit` → **Action A 硬拒**）；全局 SFT 中续尾占比强制封顶 **`≤ 20%`**（逆转 `data_v4_clean` `99.6%` 倒挂！） | [`CompactionRL 2607.05378`](https://arxiv.org/abs/2607.05378)（`2026-07-06`，mask 摘要轮暴跌 `-7.8 pp`）；本地 `749/752` 续尾偏斜 |
| **1C · `<think>` 冗余 Slack 与尾循环探测** | 统计单轮 `<think>` 长度占比 `think_share = tok(think) / tok(turn)`、4-gram 滑动窗口重复率 `rep4`、自检回溯标记密度（`"Wait"`, `"Let me double check"`, `"Actually"` 每千字出现次数）、以及抽样低成本前向 **Relative Potential（REP）**（`MicroMouse`） | `rep4 > 0.28` 或回溯词密度 `> 8/ktok` 或单轮 `<think> > 4K` 且紧随简单 1 行 `Edit` → 标记 `think_tail_loop`（转 **Action C1 `PRFT` 尾循环裁剪**）；严禁把 `<think>` 粗暴压至 `<35%` 原始诊断链（防 `2607.09786` CoT 黑盒化） | [`PRFT 2611.37223`](https://arxiv.org/abs/2611.37223)（`2026-11-27`，长度砍半精度反涨 `+4.7%~+6.7%`）；[`Concise-9B 2611.02278`](https://arxiv.org/abs/2611.02278)（`2026-11-01`，86% 砍在答后 slack）；[`MicroMouse 2611.02710`](https://arxiv.org/abs/2611.02710)（`2026-11-02`，`1.7s/CoT`、`+5.5%` 精度）；[`StratEdit 2612.04220`](https://arxiv.org/abs/2612.04220) |
| **1D · `Write:Edit` 手术比与依赖 DAG 冗余度** | 统计同一文件的全量 `Write` 覆写次数 vs 局部 `Edit` 次数（`surgical_edit_ratio = n_edit / (n_write_overwrite + n_edit)`）；基于文件路径/变量读写构建轮次级**静态依赖 DAG**（参考 [`arXiv:2609.18417`](https://arxiv.org/abs/2609.18417)），标记输出从未被后续轮引用的空转探测轮与连续报错轮（`tool_error_streak >= 3`） | 多轮修改同一脚本时全量 `Write` 覆写 `>= 3` 次且 `surgical_edit_ratio < 0.25` → 降权或掩码覆写轮；DAG 死分支轮标记 `unconsumed_detour`（转 Action B 掩码或 Action C2 剪枝） | [`arXiv:2609.18417`](https://arxiv.org/abs/2609.18417)（`2026-09-16`，AACL 2026 Findings，较 vanilla SFT `+1.7 pp`、消息数 `-40%`、推理 token `-48%`）；本地 `Bash:Edit=515:21` 教训 |

---

### 2.2 Stage 2：`$0` 无头场景图、光度学与冻结视觉编码器遥测（`1–5 s/行`）

这是攻克“3D 数据难以评定质量”和 `aesthetic_lighting = 5.31–6.03` 天花板的**最高杠杆层**。本节首先精确盘点我方现有本地检查器的已有能力与缺口，再给出可直接落盘的增量遥测规格：

#### （1）本地 4 大检查器复用与增量缺口盘点

| 领域与本地脚本 | 已有可直接复用的 `$0` 硬遥测（源码核验） | 必须补齐的 Stage 2 增量遥测（直击 `aesthetic_lighting` & 几何漏网之鱼） |
|---|---|---|
| **Blender `bpy`**<br>`judge_inspect_blender.py`（本地未发布） + `render_blender_multiview_v2.py`（本地未发布） | ✅ `BVHTree` 精确表面接触 BFS（`floating_part_count`、`gap_m`、`min_z_ground_gap`）<br>✅ 48 岛连通分量拆分（Union-Find）<br>✅ 匿名化 `light_inventory`（类型/能量/色温）与 `material_node_summary`<br>✅ Cycles OIDN 降噪与高弹射（`max>=8, transmission>=8`） | ➕ **① 深度穿模分离**（`bvh_overlap` 区分浅接触与深穿模）<br>➕ **② 相机射线可见度 `vis_pct` + 视锥 2D 屏幕占比 `occ_pct`**（捕获埋地 `bld04` / 遮挡）<br>➕ **③ 光度学直方图**（`Y_p5/p50/p95`、欠曝黑帧比、过曝白块比、Sobel 局部阴影对比度）<br>➕ **④ PBR 粗糙度/金属度分布熵 & 默认灰泥占比** |
| **Three.js (r180)**<br>`judge_inspect_threejs.cjs`（本地未发布） + `verify_xhs_output.cjs` | ✅ 内存 `WebGLRenderer.prototype.render` + `OrbitControls` Hook（零磁盘改动）<br>✅ 匿名化 `part_001..N`、`total_triangles`、`geometry_types`、`material_features`（`physical/transmission/emissive/metallic/env_map`）、`lights`、`subject_bbox.min_y_ground_gap`、`part_transforms` 动效差分 | ➕ **① `THREE.Raycaster` 相机→主体 128 点射线可见度**（零漏检捕获 `tjs04` 相机进墙黑屏！）<br>➕ **② NDC 投影视锥占比 & 边缘裁切比**<br>➕ **③ Part 间 AABB/OBB 悬浮与深穿模检查**<br>➕ **④ 冻结 `rAF` 仅 `<canvas>` 光度学直方图 + 动画 `MAD` + 粗糙度/金属度熵** |
| **CadQuery (2.6.1)**<br>`cad_inspect.py`（本地未发布） | ✅ 静态 AST 安全禁令 + `--no-render` (`<0.8s`)<br>✅ OCCT `BRepCheck_Analyzer`、正有向体积、2-流形水密、装配体成对 B-Rep 布尔零干涉（L794–805 `!common.IsDone()` 已加固 `_voxel_overlap_mm3` 兜底与 `"boolean_failed": True` 拦截）、连通性、`--probe` 参数灵敏度、6 视图/剖面/爆炸图 | ➕ 借鉴 [`ConCAD 2609.34494`](https://arxiv.org/abs/2609.34494) 增加**源码参数约束覆盖率**（检测硬编码魔数 vs 参数化变量比例，并与 `--probe` 敏感度联合验收） |
| **2D Web 动画**<br>`check_2d_v3.mjs`（本地未发布） | ✅ 零豁免后门、6 关键帧非 HUD `MAD >= 1.5` / `SSIM <= 0.985` / 变化面积 `>= 1.5%`、双视口文字重叠 `<= 10%`、`overflow:hidden` 拦截、禁 WebGL 混入 | ➕ **光度学/对比度检查**（前景—背景 WCAG 亮度对比度、色彩熵）+ **SVG 节点数/代码体积上限**（防 `21×` SVG 碎笔画膨胀） |

#### （2）核心增量遥测精确实现公式与 `$0` 拦截阈值

**A. 几何接触、深穿模与相机射线可见度（Blender `bpy` / Three.js 通用规格）**：
```python
# 1. 深度穿模分离（修补 judge_inspect_blender.py:L255 将浅接触与深穿模均记为 gap=0 的盲区）
#    对任意满足 bvh_a.overlap(bvh_b) 的非地面、非父子壳体部件对 (A, B)：
#    沿顶点法向内缩 eps = max(0.015, 0.015 * min(diag_a, diag_b)) 采样 A 的 64 个内部/表面点，
#    用奇数次射线相交（ray-parity）或 B 的 BVH 距离判点是否深陷 B 内部：
#    deep_penetration_ratio(A, B) = (# inner points of A strictly inside B) / 64
#    硬拦截条件: 非嵌套装配下 deep_penetration_ratio > 0.12 且体积交叠比 > 0.08 -> 标 `severe_interpenetration`

# 2. 相机视锥 2D 屏幕占比 & 射线可见度（直接抓 tjs04 相机进墙遮挡 & bld04 主体埋地）
#    对 authored_hero 相机及 4/6 标准视角，使用 bpy_extras.object_utils.world_to_camera_view(scene, cam, pt)
#    (Three.js 用 pt.clone().project(camera) 到 NDC [-1, 1]^2)：
#      - frustum_in_bounds_pct: 落在 u,v in [0,1] 且 depth > clip_start 的主体采样点占比（要求 >= 0.70）
#      - screen_bbox_occupancy: 投影 2D 包围盒面积 / 画面总面积（要求 in [0.10, 0.92]；<0.06 过远，>0.96 穿镜/爆框）
#      - raycast_visibility_pct: 从 cam.location 向 128 个主体表面采样点发射 scene.ray_cast()，
#        首击物体属于主体且击中距离与目标距离差 < 0.05*radius 的比例（authored_hero 要求 >= 0.35；<0.15 必为遮挡/埋地！）
```

**B. 光度学直方图与 PBR 材质丰富度遥测（`$0` 直接抓出 80%+ `aesthetic_lighting ≤ 5.0` 废片！）**：
对每张渲染图（剔除纯背景或基于 Alpha/前景投影框计算前景区域 `FG`），计算 ITU-R BT.709 亮度 $Y = 0.2126 R + 0.7152 G + 0.0722 B \in [0, 255]$ 及以下 6 项确定性指标：

| 光度 / PBR 指标 | 计算方式 | 异常告警 / 拦截阈值（常态场景；若 Prompt 显式含 `night/dark/neon/silhouette` 自动切换夜景档） | 捕获的真实缺陷 |
|---|---|---|---|
| **亮度分位动态范围** | $Y_{p5},\; Y_{p50},\; Y_{p95}$ 与 $\mathrm{DR} = Y_{p95} - Y_{p5}$ | 常态：$Y_{p95} < 60$ 或 $Y_{p50} < 18$（**漆黑废片**）；$\mathrm{DR} < 35$（**灰蒙平光**）；夜景档：$Y_{p95} < 45$（连高光/自发光都没有） | Cycles 光源能量过低、点光源半径/衰减错配、无主光/无环境光 |
| **欠曝黑像素与过曝剪裁比** | $\text{pct\_black} = \text{mean}(Y_{\text{FG}} < 12)$；$\text{pct\_clip} = \text{mean}(Y_{\text{FG}} > 248)$ | 常态：$\text{pct\_black} > 0.55$；全档：$\text{pct\_clip} > 0.20$ | 相机暗角遮挡、过曝自发光白糊一片 |
| **局部阴影塑形对比度** | 前景区 Sobel 梯度幅值均值 $G_{\text{sobel}}$ + $8\times 8$ 网格亮度标准差中位数 $\sigma_{\text{local}}$ | $G_{\text{sobel}} < 6.0$ 且 $\sigma_{\text{local}} < 8.0$ | 仅靠均匀 `AmbientLight` / 平直 `Background` 照亮、毫无体积光影层次 |
| **PBR 粗糙度 / 金属度香农熵** | 收集场景所有已绑定材质的 `(roughness, metallic)`（若接入程序纹理/贴图节点自动计为高变化桶），离散化为 5 档后计算香农熵 $H_R, H_M$ 与默认灰泥占比 `pct_default_clay`（`roughness ∈ [0.48, 0.52] & metallic == 0 & 无纹理节点`） | 多物件场景（`mesh_count >= 5`）：`pct_default_clay > 0.75` 且 $H_R < 0.35$ 且无程序纹理节点 | **直击我方 Blender `aesthetic_lighting = 5.31` 头号元凶**：模型全用默认 `Principled BSDF` 参数，塑料灰泥感极重！ |
| **光源配置合理性** | 由 `light_inventory` 校验：非 `judge_lit` 场景是否仅有单一默认点光或零色温对比（如所有灯同白光无冷暖/主辅/轮廓光层次） | 作为软评分特征进入 `L4` 分级与 Stage 4 评审提示（不单独硬杀，防误杀极简工业白模） | 提前标注“缺少主辅/轮廓光分层”供 Action C4/D 使用 |

**C. `$0` 冻结视觉基础编码器（闲置单卡 A100/H100 批处理，约 `15–30 ms/样本`）**：
借鉴 [`CodingDINO` (`arXiv:2611.40817`, `2026-11-30`)](https://arxiv.org/abs/2611.40817) 在同源 `Qwen3.8-27B` Blender/Three.js 上用冻结 `DINOv2/v3` + `Depth Anything V2` 将 `3DHarnessBench` 从 `0.449` 暴拉至 **`0.887`**（Betti 拓扑误差降 **`-45.6%`**）的实证：
1. **DINOv2**（[`arXiv:2304.07193`](https://arxiv.org/abs/2304.07193)）多视角特征一致性：计算 4/6 视角渲染图 CLS/Patch embedding 两两余弦相似度均值 $\bar{s}_{\text{DINO}}$——若某视角因背面破洞、空帧或 2D 纸片作弊导致与其他视角特征断崖暴跌（$\min_v s_v < \bar{s} - 0.25$ 或 $\bar{s} < 0.45$），直接判视角崩坏；若有参考图（如 `3DCodeFactory` 锚点图），直接算 DINOv2 特征相似度；
2. **Depth Anything V2**（[`arXiv:2406.09414`](https://arxiv.org/abs/2406.09414)）相对深度 3D 浮雕检验：对主视角渲染图跑单目相对深度推理，计算前景区域相对深度四分位距 `IQR(depth_FG)` 与有效深度梯度——直接拦截“用 2D 贴图平面冒充 3D 场景”或“相机正对平整墙壁”的伪通过样本；
3. **SigLIP 2**（[`arXiv:2502.14786`](https://arxiv.org/abs/2502.14786)，`2025-02-20`，原生增强密集特征与局部定位）文图语义底线：计算 `max_{v ∈ views} cos(SigLIP2(Prompt), SigLIP2(Render_v))`——设定保守下限（由 100 题金标集标定 P2 分位），在调用 Kimi 前零成本踢掉“文不对题/完全画错对象”的垃圾样本。

---

### 2.3 Stage 3：多轮视觉接地与因果编辑转移审计

即便终局渲染图通过了 Stage 2，多轮轨迹内部的**错误推理与伪看图步骤**一旦带 `loss=True` 进入 SFT，就会直接毒害模型的交互习惯。Stage 3 将每条多轮轨迹建模为带环境状态的转移链：
$$(s_t,\; \text{Render}_t,\; \mathbf{T}_t) \xrightarrow{\;\text{Critique}_{t+1},\; \text{CodeDiff}_{t+1}\;} (s_{t+1},\; \text{Render}_{t+1},\; \mathbf{T}_{t+1})$$
其中 $\mathbf{T}_t$ 是 Stage 2 对中间已保存渲染图（或关键检查点重渲染）提取的客观遥测向量（或由工具日志解析的报错/几何统计）。

#### （1）三类“假 `read_image` 幻觉”自动捕获（泛化 `swift_data_gate.py:L690` 10×）
依据 GAIR-NLP [`MED` (`arXiv:2602.01334`, `2026-02-01`)](https://arxiv.org/abs/2602.01334)（揭示视觉工具 RL 往往只学会“不报错地调用工具”，并未学会用视觉观测纠正内在错误）、[`GCA` (`arXiv:2610.23148`, `2026-10-16`)](https://arxiv.org/abs/2610.23148)（终局训练压崩证据支撑率 `84.0%→42.9%`）与 [`ReVISE` (`arXiv:2608.29374`, `2026-08-29`)](https://arxiv.org/abs/2608.29374)：

1. **Type-I 闭眼吹捧（Telemetry-Contradicted Blind Praise）**：助手刚调用 `read_image(Render_t)` 后，文本中输出肯定结论（`"looks great / well-lit / properly grounded / no visual defects"`），但 Stage 2 遥测 $\mathbf{T}_t$ 显示硬缺陷（`Y_p95 < 55` 黑屏、`pct_black > 0.55`、`floating_part_count > 0`、`raycast_vis < 0.25` 或 `canvas_non_empty == False`）→ **标记 `blind_praise_hallucination`（该轮强制 `loss=False`；若为终局轮则整行 Action A 拒绝）**。
2. **Type-II 嘴炮不改（Uncoupled Critique-to-Diff）**：助手在 `Critique_{t+1}` 中正确指出灯光太暗或部件悬浮，但紧随其后的 `CodeDiff_{t+1}`（AST Diff 解析）**未修改任何光源/世界背景/材质/变换坐标节点**，或直接结束交付 → **标记 `unexecuted_visual_critique`（该轮 `loss=False`）**。
3. **Type-III 无看图盲改（Blind Multi-Turn Thrashing）**：连续 $\ge 3$ 轮修改几何/材质/相机代码却 `0` 次对自产渲染图调用 `read_image`（精确捕获本地 `T2 core2` `0/13` 自产图读取病理）→ **禁止入选 `Tier-A Golden Seed`，多轮轨道降权或标记 `no_self_render_inspection`**。

#### （2）逐轮因果分类与手术标定（5 类精确标签）
对每个包含代码写入/编辑的助手轮次计算客观综合质量分变化 $\Delta Q_t = Q_{\text{stage2}}(s_{t+1}) - Q_{\text{stage2}}(s_t)$：

| 轮次因果类别 | 判定条件 | SFT 监督价值 | 默认动作（对接 Action B/C） |
|---|---|---|---|
| **`Constructive_Scaffold`** | 首轮写出结构清晰（`<20 KB`）、成功编译并渲染出可见骨架 | **高** | `loss=True` 保留 |
| **`Verified_Visual_Repair`** | 先 `read_image(Render_t)` → 文本诊断与 $\mathbf{T}_t$ 缺陷一致 → 局部 `Edit` → $\Delta Q_t > +\delta$ | **最高（黄金示范）** | `loss=True` 必留；计入 `LIMI` 加权核心分 |
| **`Syntax_Error_Recovery`** | 上一轮报错被本轮最小 `Edit` 修复且恢复可执行 | **中高（恢复示范）** | 仅本恢复轮 `loss=True`，**前一报错轮 `loss=False`**（`VideoPkg 2612.06392`） |
| **`NoOp_or_DeadEnd_Loop`** | $|\Delta Q_t| < \epsilon$ 且未解锁后续依赖（DAG 死枝）或连续相同报错 | **负（诱发拖沓循环）** | **原子块 `loss=False`** 或 DAG 无损剪枝（`2609.18417`） |
| **`Regressive_Edit`** | $\Delta Q_t < -\delta$（改出新报错/新悬浮/变黑，对应 `LEGO-Anything` `29.6%` 倒退） | **极负（直接毒害 SFT）** | **原子块 `loss=False`**（若终局未回滚恢复则整行 **Action A 拒绝**） |

---

### 2.4 Stage 4：仅对幸存者运行的校准后 VLM 视觉评审团 + 100 题人工金标校准

经过 Stage 1–3 过滤，只有 **`~15%–25%`** 的高潜力幸存轨迹（已通过全部几何、光度、冻结编码器与因果基线）才会进入付费 VLM 评审（如 `kimi-k3.1-pro`，复用 `62.7%` 前缀缓存），把 API 预算全部花在**真正需要视觉审美与语义忠实度裁决的刀刃上**：

1. **防作弊与去偏置四件套（复用 2026 H2 一手实证）**：
   - **离线预提交视觉期望锚点（Commit-Before-Inspect，[`arXiv:2607.05904`](https://arxiv.org/abs/2607.05904)）**：对每个 Prompt 仅依据文本**在看见任何候选渲染图之前**一次性生成“预期主体构件 + 空间关系 + 目标光影氛围 + 3–5 条否决红线”（离线缓存复用）。该机制将无参考裁判的合理性假阳性率从 `0.719` 压降至 **`0.012`**，从根源阻断 VLM 面对“干净但缺核心部件的极简 3D 场景”瞎打高分；
   - **4 维 `ProRubric` 合取门控（[`arXiv:2609.38847`](https://arxiv.org/abs/2609.38847)）+ `FORK` 精确率约束（[`arXiv:2610.33512`](https://arxiv.org/abs/2610.33512)）**：将评判拆为 4 个协议级维度（`D1 结构/造型忠实`、`D2 多视角一致与构图`、`D3 光照/PBR 材质与氛围美学`、`D4 提示词细节与动效完整`），**任一维度触发一票否决条款（穿模、悬浮、暗黑不可辨、极简敷衍）即该维归 `0`**，杜绝线性加权和下的“靠炫光粒子买回断腿几何分”；叠加 `FORK` 精确率惩罚冗余堆砌与离题杂物；
   - **最小暴露 vs. AST 去注释 `IPR`（[`arXiv:2604.17768`](https://arxiv.org/abs/2604.17768) / [`Pictor-27B 2612.02434`](https://arxiv.org/abs/2612.02434)）+ [`FineProofEnvs`](https://huggingface.co/blog/FineEnvs/fineproofenvs-rl-2b-prover) 围栏加固**：默认仅传入 `Prompt + 预提交锚点 + 匿名化 Stage 2 光度/几何摘要 + 2×2/3×2 多视角拼图 + Hero 图`（**绝不喂入 Agent 自评文本与原始含注释源码**，防止 `+4.7/+8.5` 注释注入与信息量偏置）；仅在需复核交互逻辑时传入 **AST 剥离全部注释与死代码** 的精简代码，并加随机分隔符围栏与防指令注入后缀；解析失败标 `judge_error` 剔除，绝不赋 `0`；
   - **同题多候选 `Swap-Pair` 优选（[`arXiv:2611.38264`](https://arxiv.org/abs/2611.38264)）**：当同一 Prompt 拥有多条幸存轨迹（Best-of-$N$ 合成或 RFT 筛选）时，**绝不做单次多图 Listwise 排序**（诱饵翻转 `+22–31 pp` + 图像过载 [`2606.20364`](https://arxiv.org/abs/2606.20364)），而是对 Stage 4 `ProRubric` 分最高的 Top-$K$（$K \le 3$）执行双向 `AB + BA` `Swap-Pair` 盲比，选出唯一最高美学与忠实度的赢家入库。
2. **100 题人工金标集校准协议（上线前强制门禁，防裁判本身失准）**：
   借鉴 [`CalibratedRubric` (`arXiv:2607.29252`, `2026-07-31`)](https://arxiv.org/abs/2607.29252) 的 Beta-Bernoulli 可测性过滤（将人类一致性从 $\kappa = 0.604$ 提至 **`0.743`**）与 IRT 精简准则库思路，在清洗 3 万条语料前**必须一次性人工精标 100 条 3D 轨迹金标集**：
   - **分层构成（100 条）**：`40` 条人工确认的高质量正例（Three.js 12 / Blender 12 / CadQuery 8 / 2D 8，涵盖 L1–L4 与昼/夜光影）+ **`40` 条已知隐蔽毒药负例**（从历史 SFT 失败池抽取：漆黑渲染 8、相机遮挡/埋地 6、悬浮/穿模 6、灰泥平光 6、Turn-1 `39KB` 单体 5、假 `read_image` 吹捧 5、孤儿无头续尾 4）+ **`20` 对边界近似质量成对比较样本**（专测 `aesthetic_lighting` 5.5 vs 7.5 细粒度区分力）。
   - **强制放行门槛（不达标则冻结上线，迭代 Stage 2 阈值与 Stage 4 Rubric）**：
     - 全漏斗综合分 vs 人工盲评分：**Spearman $\rho \ge 0.80$**、协议条款 **Cohen's $\kappa \ge 0.72$**；
     - **有毒负例误放行率（`FPR_poison`）$\le 5\%$**（40 条毒药最多误放 2 条，且几何/遮挡/黑屏类硬毒药必须 **`0%`** 放行！）；
     - **高质量正例误杀率（`FNR_good`）$\le 10\%$**（防止过严误删稀缺 L3/L4 好数据，落实反摆锤纪律！）；
     - 20 对边界样本的 `Swap-Pair` 方向准确率 **$\ge 85\%$** 且 `AB/BA` 反转率 **`< 20%`**。

---

## 三、四路外科清洗动作策略（超越二元 Keep / Drop）

传统数据清洗只有“留整行”或“删整行”两种粗糙选择，面对我方**磁盘上已耗尽干净 3D 多轮数据（`0M` 增量存货）且教师合成高达 `$1.5–$5.5/条`、`1.3h/题`** 的现实，粗暴整行丢弃会让有效样本枯竭，而粗暴整行保留则会引入单体塌陷与错误模仿。基于上述四级漏斗输出的结构化 `row_quality_card`，执行精确的**四路外科动作策略**：

### 3.1 四路动作路由决策表

| 动作 | 适用对象（漏斗诊断画像） | 具体操作与硬约束 | 预期占比（3D 原始池） |
|---|---|---|---|
| **Action A · 硬拒绝 (`drop_rows`)** | 终局无法运行/渲染空帧/黑屏/严重遮挡/深穿模/大悬浮；无锚点孤儿续尾（`orphan_ungrounded_tail`）；终局 `read_image` 严重幻觉且无修复；`ProRubric` 任一维触发一票否决；PII/Oracle 泄露 | 移出训练集，连同 `row_quality_card` 与失败截图/遥测写入 **`Tier-C Quarantine`**（充当 `DataEvolve` 经验池反例与 RL P2-Plus 抗作弊攻击样本） | `~35%–50%` |
| **Action B · 轮次级外科 `loss_mask` (`loss=False`)** | 终局达 `L4/L6` 高质量，但中间含报错尝试轮、倒退编辑轮（`Regressive_Edit`）、空转死循环轮、盲夸 `read_image` 轮，或含 Turn-1 偏大脚本但后续有高质量多轮视觉修复 | **保留坏轮及其报错/渲染反馈作为上下文**，仅对坏轮的整个 `assistant + parallel tool_call` 原子块写入 `"loss": false`；**仅对 `Constructive_Scaffold`、`Verified_Visual_Repair`、`Syntax_Error_Recovery` 与有效压缩摘要轮保持 `"loss": true`** | `~25%–35%`（**救活大量高成本 3D 多轮轨迹！**） |
| **Action C · GAIR `L4/L5` 严格保真精炼** | 轨迹整体达 `L4–L6`，但存在：① `<think>` 尾循环/答后 slack 过长；② 依赖 DAG 上有零副作用死查轮；③ 有真实有效 `CodeDiff`（$\Delta Q_t > 0$）但 `Critique` 为空洞套话；④ 几何 `≥8.0` 但仅灯光平庸（`aesthetic_lighting ≤ 5.5`）的近优样本 | **C1**：`PRFT` 风格裁剪 `<think>` 重复自检尾循环（保前置诊断链）；<br>**C2**：DAG 剪除零状态副作用死分支；<br>**C3**：`L5` 证据绑定重写视觉自评（**严禁改任何代码/工具参数！**）；<br>**C4**：高价值近优场景送入隔离沙盒跑 1–3 轮打光精修，**必须重过 Stage 1–4 (`L7`) 才准入** | `~10%–20%`（与 Action B 可组合） |
| **Action D · `LIMI` / `LIMR` / `XMAS` 黄金层精选** | 全部通过 `L6` 认证的高品质轨迹（含经 B/C 手术达标者） | 按综合边际价值分 $S_{\text{gold}} = S_{\text{qual}} \cdot S_{\text{limr}} \cdot S_{\text{div}}$ 聚类分层，提纯出 **`200–800` 条 `Tier-A Golden Seed`** + `2,000–6,000` 条 `Tier-B` 洁净池/RL 题池 | `Tier-A`: `~1%–3%` (`200–800` 条)<br>`Tier-B`: `~15%–25%` |

---

### 3.2 Action B（轮次级外科 `loss_mask`）的理论依据与 `ms-swift` 硬不变量

2026 年多项重磅研究精准划定了多轮 Agent SFT `loss_mask` 的“该遮什么、绝不能遮什么”边界：
1. **遮报错动作、留报错上下文以教纠错（[`VideoPkg`, `arXiv:2612.06392`](https://arxiv.org/abs/2612.06392), `2026-12-03`）**：对模型自身导致的失败工具调用**掩码其 loss，但把失败调用与工具报错反馈完整留在上下文中**，从而在不模仿错误的前提下教会模型条件化的错误恢复！
2. **遮错误探索与峰后徘徊（[`MicroMouse`, `arXiv:2611.02710`](https://arxiv.org/abs/2611.02710), `2026-11-02`）**：直接删除有害片段会破坏上下文连贯性，而通过选择性掩码连续势能下降（错误探索）与峰后徘徊（冗余自检）可在 Full-CoT SFT 上带来 **`+5.5%`** 贪婪精度、**`+2.6%`** Pass@1 与 **`-8.8%`** 输出长度缩减。
3. **绝不掩码有效的上下文压缩摘要轮（[`CompactionRL`, `arXiv:2607.05378`](https://arxiv.org/abs/2607.05378), `2026-07-06`）**：若把多轮压缩轨迹里的摘要轮 mask 掉，长程表现直接暴跌 **`-7.8 pp`**！
4. **关于环境观测监督的前沿边界（[`ActObs`, `arXiv:2609.20715`](https://arxiv.org/abs/2609.20715), `2026-09-17`）**：对于纯离线 SFT 交付，工具返回观测默认 `loss=False`；但如果该 SFT 是为后续 GRPO RL 做短程冷启动，`ActObs` 证明适度监督结构化工具/环境观测 token 可防止动作—观测梯度正交、提升后续 RL 的 `pass@16`（`+3.4 pp`）与跨域代码编辑（`+4.2 pp`）——可作为未来冷启动小消融选项，但**绝不可对长 HTML/base64/冗余 stdout 盲目开观测 loss**。

**必须严格满足的 5 条 `ms-swift 4.6.1` / `swift_data_gate.py`（`L1052-L1095`，本地未发布） 原子手术不变量**：
1. **Turn-Block 原子同步**：同一轮内的 `assistant` 消息与紧随其后的全部并行 `tool_call` 消息**必须设置完全相同的 `"loss"` 布尔值**（否则触发 `parallel_tool_call_loss_mismatch` / `assistant_tool_call_loss_mismatch` P0 阻断）；
2. **最低有效监督底线**：整条轨迹手术后至少保留 **`≥ 2` 个有效 `loss=True` 助手轮**（且可训助手轮占比 `≥ 30%`，单轮脚本至少保留 `1` 轮），绝不产生 `zero_trainable_turns` 或退化成全上下文仅训一句 `"Done!"`；
3. **读前编辑依赖保护**：若某轮 `Edit(file)` 为 `loss=True`，其前置 `Read(file)` 的工具响应严禁被折叠或清空（防 `read_folded_before_trainable_edit`）；
4. **图文对齐保护**：若某轮视觉自评为 `loss=True`，其紧邻前序 `<image>` 绑定必须完好存在且通过 Stage 2 非黑屏验证（防 `omitted_image_before_supervised_observation`）；
5. **Turn-1 巨型单体保护**：仅当 `>24 KB` 首轮单体脚本之后存在 `≥ 2` 轮高质量 `read_image → surgical Edit` 修复且修复带来 $\Delta Q > 0$ 时，才允许对首轮置 `loss=False` 以救回后续视觉自修复片段；否则整行交 Action A 拒绝（防止模型学到“直接写 40 KB 盲交卷”）。

---

### 3.3 Action C（GAIR `L4/L5` 精炼）的反幻觉护栏

GAIR-NLP `Data Darwinism`（[`2602.07824`](https://arxiv.org/abs/2602.07824)）与 `DataEvolve`（[`2603.14420`](https://arxiv.org/abs/2603.14420)）的核心教训是：`L4` 清洗聚焦去噪与格式归一而不捏造事实，`L5` 认知补全必须忠实于已有推导逻辑。在可执行 3D 代码轨迹上，Action C 必须执行**三条铁律**：
- **铁律 ①（代码只读红线）**：`C1`（`<think>` 尾循环裁剪）、`C2`（DAG 死查分支裁剪）与 `C3`（`L5` 视觉自评补全）**严禁修改任何已执行代码文件内容或工具调用参数**！一旦要修改任何一行代码（`C4` 光照精修），必须走真实隔离沙盒重新执行、重新渲染并重新跑完 Stage 1–4 闭环（`L7`），彻底杜绝“改了代码却留着旧渲染图”的图文错位毒药；
- **铁律 ②（证据绑定 `L5` 重写）**：`C3` 仅在 $\Delta Q_t > 0$（Stage 2 证实后一轮代码 diff 确实修了真实问题）而原自评含糊敷衍时触发；重写 Prompt 同时输入 `(Render_t, Stage2_Telemetry_t, CodeDiff_{t+1}, Render_{t+1})`，要求只基于真实改动与可见像素写出精准诊断与修改计划，并强制通过 Stage 3 一致性复检；
- **铁律 ③（CoT 可监控性红线）**：`C1` 裁剪 `<think>` 仅限识别出的**决策后重复自查尾循环**（`PRFT` / `Concise-9B`），保留完整的初始空间规划、坐标系推演与视觉缺陷定位因果链，避免触碰 [`arXiv:2607.09786`](https://arxiv.org/abs/2607.09786) 证实的“粗暴压长导致 CoT 黑盒化、审计检出暴跌 `7–35 pp`”。

---

### 3.4 Action D（`LIMI` / `LIMR` / `XMAS` 黄金层精选）：从 30,000 条到 `200–800` 条 `Golden Seed`

[`LIMI` (`arXiv:2509.17567`, `2025-09-22`)](https://arxiv.org/abs/2509.17567) 确立了 **Agency Efficiency Principle**：仅用 **78 条**战略精选的多轮自主轨迹，就在综合 Agent 基准上取得 `73.5%`、反超 10,000 条样本训练的模型 **`+53.7%`**（样本量缩减 **`128×`**）；[`LIMR` (`arXiv:2502.11886`, `2025-02-17`)](https://arxiv.org/abs/2502.11886) 用 Learning Impact Measurement 精选 `1,389` 条超越全量 `8,523` 条；[`XMAS` (`arXiv:2510.01454`, ICML 2026)](https://arxiv.org/abs/2510.01454) 通过小代理模型跨模态注意力矩阵奇异值轨迹聚类，在 LLaVA-665k 上丢弃 `50%`、Vision-Flan 上丢弃 **`85%`** 样本而零掉点；[`LESS` (`arXiv:2402.04333`)](https://arxiv.org/abs/2402.04333) 证明仅选 `5%` 高低秩梯度影响力样本即可超越 `100%` 全量 SFT；[`Finetuning with Sampling` (`arXiv:2610.02140`, `2026-10-01`)](https://arxiv.org/abs/2610.02140) 进一步揭示通过分布塑形采样可显著缩小 SFT 与 RL 的泛化与防遗忘鸿沟。

面向我方 `Qwen4-35B-A3B`（零样本已 `32/32` 通过基础 3D，主攻 Blender `aesthetic_lighting = 5.31`、复杂 CAD/2D 缺口与精简轮次）及 `Qwen3.8-27B` RFT 回灌，定义 **三因子黄金层精选打分**：

$$S_{\text{gold}}(x) = \underbrace{S_{\text{qual}}(x)}_{\text{L6 质量与多轮修复密度}} \times \underbrace{S_{\text{limr}}(x)}_{\text{当前基座边际学习价值}} \times \underbrace{S_{\text{div}}(x)}_{\text{跨模态与结构多样性}}$$

1. **$S_{\text{qual}}(x) \in [0, 1]$**：仅对通过 `L6` 认证的样本非零；优先奖励 `aesthetic_lighting >= 7.5`、PBR 粗糙度/金属度熵高、且包含 **`≥ 1` 次 `Verified_Visual_Repair`**（看图定位真实光影/几何缺陷 → 精准 `Edit` → Stage 2 客观分跃升）的完整 Turn-0 轨迹；
2. **$S_{\text{limr}}(x) \in [0, 1]$（对齐当前目标基座短板，杜绝无效过训！）**：
   - 用当前目标基座（`Qwen4-35B-A3B` 或 `Qwen3.8-27B`）对候选 Prompt 跑低成本探针（或匹配历史弱项画像）：
     - 若基座零样本已轻松拿 `≥ 8.0` 且零硬缺陷 → 属**已饱和简单题**（赋予低权重 `0.15`，避免无意义拉大 `rel_L2` 引发通用遗忘）；
     - 若基座零样本 `pass@1` 失败或 `aesthetic_lighting ≤ 5.5`、但 `pass@8` 可解或处于可学习前沿（如 Blender L3/L4 复杂打光/玻璃/体积光、CadQuery 装配约束、2D 复杂交互）→ 赋予**最高学习影响力 `1.0`**；
     - 进阶校验：在小规模代理微调（如 20 步 LoRA 探针）上复现 `LIMR` / `LESS` 轨迹—基座进展相关性，剔除负迁移离群样本；
3. **$S_{\text{div}}(x) \in [0, 1]$（跨模态与结构去冗余）**：
   - 将所有 `L6` 候选按 **`(引擎 4 轨 × 复杂度 L1–L4 × 光影氛围 昼/夜/室内/工作室 × 缺陷修复类型 几何/光照/材质/相机/动效)`** 分桶，桶内用 **DINOv2 终局图向量 + 代码 AST 特征向量**（可选升级为 `XMAS` 代理跨模态注意力奇异值轨迹）执行 k-center / 亚模贪心采样，确保每簇只保留最高 $S_{\text{qual}} \cdot S_{\text{limr}}$ 的 1–2 条范本。
4. **分级落盘产物**：
   - **`Tier-A Golden Seed`（`200–800` 条）**：专供 `Qwen4-35B-A3B` 极简 `FEST` 种子（仅在 Week 1 CAD/2D 零样本 `pass@8 < 15%` 时触发）、On-Policy RFT 回灌或 `LIMI` 风格极小漂移精修；
   - **`Tier-B Clean Bulk / RL Prompt Bank`（`2,000–6,000` 条）**：全部 `L5` 洁净样本；在 Zero-SFT MoE RL 路线下，**直接剥离教师答案，只提取 `(Prompt + 离线预提交视觉锚点 + 初始残缺工作区快照)` 喂给 Repair-RL**，把原本可能毒害 SFT 的中等轨迹零损耗转化为高价值 RL 环境！
   - **`Tier-C Quarantine`（全部 Action A 拒绝样本）**：带结构化缺陷码归档，专门支撑 `DataEvolve` 经验池与 RL 开训前 **P2-Plus 暴露度审计**（[`arXiv:2611.29651`](https://arxiv.org/abs/2611.29651)）。

---

## 四、端到端成本、吞吐与校准预算（以 30,000 条多模态混排为例）

假设待清洗总量 **30,000 行**（其中 ~20,000 行通用/SWE/数学文本，~10,000 行 3D/CAD/2D 视觉代码候选，含约 6,000 条需无头渲染验证的纯 3D 轨迹），在本机现有资源（64 核闲置 CPU 容器池 + 1 张闲置 A100/H100 跑冻结视觉编码器 + `kimi-k3.1-pro` 8 并发、62.7% 前缀缓存）上的精确预算：

| 漏斗阶段 | 输入规模（3D 轨） | 预计通过率 | 核心硬件 / 外部调用 | 单行耗时 | 总墙钟时间 | 预估 API 费用 |
|---|---:|---:|---|---:|---:|---:|
| **Stage 1（AST + 拓扑 + `swift_data_gate`）** | `10,000` 行 | `~65%` (`6,500`) | 纯 CPU 32–64 核 | `<10 ms` | **`< 1 分钟`** | **`$0`** |
| **Stage 2A/2B（无头 Blender/Three.js/CAD/2D + 光度学）** | `6,500` 行 | `~55%` (`3,575`) | CPU 48–64 核并行容器（1–5s/行，Blender 32-sample 快速模式） | `~2.5 s` 均摊 | **`~4–6 分钟`** | **`$0`** |
| **Stage 2C（冻结 DINOv2 + Depth Anything V2 + SigLIP 2）** | `3,575` 行（~14K 图） | `~75%` (`2,680`) | `1× A100/H100` FP16 批处理 | `~25 ms` | **`< 2 分钟`** | **`$0`** |
| **Stage 3（因果转移审计 + 原子 `loss_mask` + DAG 标定）** | `2,680` 行 | `~75%` (`~2,000` 进 Stage 4) | CPU 多核（仅对关键中段检查点按需补渲染） | `~0.5 s` | **`~2–5 分钟`** | **`$0`** |
| **Stage 4（校准 VLM 评审团 + 头部 `Swap-Pair` + 100 题校准）** | `~2,000` 幸存行（仅原始 3D 池 **`20%`**！） | `~50%–65%` (`1,000–1,300` `L6`) | `kimi-k3.1-pro` 8–12 并发（复用 62.7% 缓存） | `~2.5 s/call` | **`~15–25 分钟`** | **`~$25–$45`**（相比全量 10K 盲评省 **`~80%`**！） |
| **Action C3/D（局部 `L5` 自评重写 + `LIMI`/`XMAS` 精选）** | `~1,200` `L6` → **`200–800` `Tier-A`** | 输出 `Tier-A` + `Tier-B` | `1× GPU` 特征聚类 + 少量按需 `L5` 重写 | — | **`~5–10 分钟`** | **`~$5–$15`** |
| **端到端总计** | **10,000 条 3D 候选** | **`~200–800` 黄金 + `~2,000` 洁净/RL 池** | 零占用主训集群，全在单机完成 | — | **`~30–50 分钟`** | **`~$30–$60`** |

> **关键对比**：此前单次 120 题教师多轮合成需 `$160–$222` 且耗时数天，而运行完整 4 级 `3D-Darwin` 漏斗清洗 **10,000 条 3D 候选轨迹仅需 `~45 分钟` 与 `$30–$60`**，却能在开训前拦截几乎全部漆黑/遮挡/悬浮/单体/假看图毒药，并将稀缺高成本多轮轨迹通过 Action B 轮次级 `loss_mask` 救活率提升 **2–3×**。

---

## 五、已核验一级信源与本地源码索引表

### 5.1 一级学术与官方文献（全部经 arXiv / 官方页核验日期与摘要）

| 简称 | 完整标题 | 精确日期 | 核心贡献与本协议对应位置 | 核验链接 |
|---|---|---|---|---|
| **Data Darwinism I** | *Data Darwinism Part I: Unlocking the Value of Scientific Data for Pre-training* | `2026-02-08` | `L0–L9` 演化阶梯、`L4` 结构精炼与 `L5` 认知补全（§1.2, §3.3） | [arXiv:2602.07824](https://arxiv.org/abs/2602.07824) |
| **DataEvolve (Part II)** | *Data Darwinism Part II: DataEvolve -- AI can Autonomously Evolve Pretraining Data Curation* | `2026-03-15` | 闭环经验池+策略池自动演化清洗（`+3.96` 分，§1.2, §3.3） | [arXiv:2603.14420](https://arxiv.org/abs/2603.14420) |
| **LIMI** | *LIMI: Less is More for Agency* | `2025-09-22` | 78 条精选轨迹反超 10K 样本 `+53.7%`（§1.1, §3.4） | [arXiv:2509.17567](https://arxiv.org/abs/2509.17567) |
| **LIMR** | *LIMR: Less is More for RL Scaling* | `2025-02-17` | Learning Impact Measurement 精选 `1,389/8,523`（§3.4） | [arXiv:2502.11886](https://arxiv.org/abs/2502.11886) |
| **LIMO** | *LIMO: Less is More for Reasoning* | `2025-02-05` | 极少高密度认知模板激发推理（§3.4） | [arXiv:2502.03387](https://arxiv.org/abs/2502.03387) |
| **MED (Vision Tool-Use)** | *What Does Vision Tool-Use Reinforcement Learning Really Learn?* | `2026-02-01` | 解耦真实视觉纠错 vs 表面工具合规（§1.1, §2.3） | [arXiv:2602.01334](https://arxiv.org/abs/2602.01334) |
| **3DCodeFactory** | *3DCodeFactory: Scaling Training Data for 3D Code Agents* | `2026-11-21` | 视觉锚点 + 多维 Rubric 过滤 `5,045` 多轮 3D 轨迹（§1.1, §2.2） | [arXiv:2611.28783](https://arxiv.org/abs/2611.28783) |
| **3DCodeVerse** | *3DCodeVerse: Exploring 3D Worlds as Code* | `2026-10-15` | 2M 可执行 3D 代码库 + 执行/空间测量/视觉反馈 DAG 闭环（§1.1） | [arXiv:2610.22341](https://arxiv.org/abs/2610.22341) |
| **CodingDINO** | *CodingDINO: Learning to Represent What We See as Code with Agentic RL* | `2026-11-30` | 冻结 DINOv2/v3 + Depth Anything V2 将 Blender 从 `0.449→0.887`（§2.2） | [arXiv:2611.40817](https://arxiv.org/abs/2611.40817) |
| **BlenderFORGE** | *BlenderFORGE: Framework for Optimizing Reactive 3D-Graphics Editing Ability of MLLMs* | `2026-11-07` | 确定性 `bpy` 沙箱状态导出与扰动编辑（§2.2） | [arXiv:2611.10768](https://arxiv.org/abs/2611.10768) |
| **ConCAD** | *ConCAD: Constraint-Aware Image-to-CAD Generation with Dual-Granularity Rewards* | `2026-09-28` | 代码级参数约束 + B-Rep 几何双粒度检验（§1.1, §2.2） | [arXiv:2609.34494](https://arxiv.org/abs/2609.34494) |
| **SceneEval** | *SceneEval: Evaluating Semantic Coherence in Text-Conditioned 3D Indoor Scene Synthesis* | `2025-03-18` | 显式规范 + 碰撞/支撑隐式几何一致性评测（§1.1） | [arXiv:2503.14756](https://arxiv.org/abs/2503.14756) |
| **LEGO-Anything** | *LEGO-Anything: Coding Agents for 3D Scene Reconstruction* | `2026-09-28` | 揭露多轮 3D 编辑 `29.6%` 倒退率与 RGB 几何盲区（§1.1, §2.3） | [arXiv:2609.36380](https://arxiv.org/abs/2609.36380) |
| **3DCodeEdit** | *3DCodeEdit: Benchmarking Instruction-Guided 3D Program Editing* | `2026-10-28` | 缺陷优先审视提示大幅改善 3D 自检（§2.3） | [arXiv:2610.38231](https://arxiv.org/abs/2610.38231) |
| **Pictor-27B** | *Code-based Image Generation: Benchmarking, Baselines, and Improved Rewards* | `2026-12-01` | AST 去注释防 `+4.7/+8.5` 注释提示词注入（§2.4） | [arXiv:2612.02434](https://arxiv.org/abs/2612.02434) |
| **VideoPkg** | *VideoPkg: Bringing Code-as-Action to Small Video Agents* | `2026-12-03` | 对模型导致的失败工具调用置 `loss=False`、保留报错上下文教恢复（§3.2） | [arXiv:2612.06392](https://arxiv.org/abs/2612.06392) |
| **MicroMouse** | *MicroMouse: Masking Harmful Supervision in Long CoT via Relative Potential* | `2026-11-02` | REP 相对势能定位并掩码错误探索与峰后徘徊（`+5.5%` 精度、`1.7s/CoT`，§2.1, §3.2） | [arXiv:2611.02710](https://arxiv.org/abs/2611.02710) |
| **DAG Trajectory Refinement** | *Dependency-Aware Trajectory Refinement for Efficient Multi-Turn Agent Fine-Tuning* | `2026-09-16` | 轮次依赖 DAG 剪枝冗余死轮（`+1.7 pp`、消息 `-40%`、token `-48%`，§2.1, §3.3） | [arXiv:2609.18417](https://arxiv.org/abs/2609.18417) |
| **ActObs** | *Don't Mask the Environment: Observation Supervision Changes How Agents Explore Under RL* | `2026-09-17` | SFT 环境观测监督对下游 GRPO 探索的影响边界（§3.2） | [arXiv:2609.20715](https://arxiv.org/abs/2609.20715) |
| **CompactionRL** | *CompactionRL: Reinforcement Learning with Context Compaction for Long-Horizon Agents* | `2026-07-06` | Mask 压缩摘要轮暴跌 `-7.8 pp`（§2.1, §3.2） | [arXiv:2607.05378](https://arxiv.org/abs/2607.05378) |
| **PRFT** | *PRFT: Prefix Rejection Fine-Tuning for Multimodal Reasoning Distillation* | `2026-11-27` | 裁剪多模态视觉歧义触发的重复自查尾循环（长度砍半、精度 `+4.7%~+6.7%`，§2.1, §3.3） | [arXiv:2611.37223](https://arxiv.org/abs/2611.37223) |
| **Concise-9B** | *Concise-9B: Removing the Slack from a Reasoning Model's Thinking* | `2026-11-01` | 精准剥离 `86%` 答后思考 slack（§2.1, §3.3） | [arXiv:2611.02278](https://arxiv.org/abs/2611.02278) |
| **StratEdit** | *StratEdit: Curing Overthinking via 0.3% Weight Edits Without RL* | `2026-12-02` | 答后回溯量化与 `<0.3%` 权重治理（§2.1） | [arXiv:2612.04220](https://arxiv.org/abs/2612.04220) |
| **GCA** | *Grounded Credit Assignment in RL for Multi-Turn Search Agents* | `2026-10-16` | 终局优化压崩证据支撑率 `84.0%→42.9%`（§1.1, §2.3） | [arXiv:2610.23148](https://arxiv.org/abs/2610.23148) |
| **ReVISE** | *Think, Look, and Revise: Inconsistency-Aware Visual Self-Correction in MLLMs* | `2026-08-29` | 不一致感知的视觉自校正（§2.3） | [arXiv:2608.29374](https://arxiv.org/abs/2608.29374) |
| **XMAS** | *Data Selection for Fine-tuning Vision Language Models via Cross Modal Alignment Trajectories* | `2025-10-01` (ICML'26) | 跨模态注意力奇异值轨迹聚类去冗余 `50%–85%`（§1.1, §3.4） | [arXiv:2510.01454](https://arxiv.org/abs/2510.01454) |
| **LESS** | *LESS: Selecting Influential Data for Targeted Instruction Tuning* | `2024-02-06` | 低秩梯度影响力精选 `5%` 数据超越 `100%`（§1.1, §3.4） | [arXiv:2402.04333](https://arxiv.org/abs/2402.04333) |
| **Finetuning w/ Sampling** | *Finetuning with Sampling: SFT Learns Better Than You Think* | `2026-10-01` | 分布塑形采样缩小 SFT 与 RL 泛化差距（§1.1, §3.4） | [arXiv:2610.02140](https://arxiv.org/abs/2610.02140) |
| **DINOv2 / Depth V2 / SigLIP 2** | 冻结视觉基础编码器（多视角一致 / 单目相对深度 / 密集局部语义） | `2023-04` / `2024-06` / `2025-02` | Stage 2C `$0` 冻结感知底线（§2.2） | [2304.07193](https://arxiv.org/abs/2304.07193) · [2406.09414](https://arxiv.org/abs/2406.09414) · [2502.14786](https://arxiv.org/abs/2502.14786) |
| **Stage 4 校准裁判栈** | `Commit-Before-Inspect` (`2607.05904`) · `ProRubric` (`2609.38847`) · `FORK` (`2610.33512`) · `Swap-Pair` (`2611.38264`) · `CalibratedRubric` (`2607.29252`) · `Informativeness Bias` (`2604.17768`) · `Judging to Improve 3D` (`2606.20364`) · `FineProofEnvs` (`2026-11-24`) | `2026-04`–`2026-11` | 预提交锚点、协议合取、精确率惩罚、双向成对、Beta-Bernoulli 金标校准与围栏加固（§2.4） | [2607.05904](https://arxiv.org/abs/2607.05904) · [2609.38847](https://arxiv.org/abs/2609.38847) · [2610.33512](https://arxiv.org/abs/2610.33512) · [2611.38264](https://arxiv.org/abs/2611.38264) · [2607.29252](https://arxiv.org/abs/2607.29252) · [FineProofEnvs](https://huggingface.co/blog/FineEnvs/fineproofenvs-rl-2b-prover) |

### 5.2 本地只读审计源码路径清单
- `${WORKSPACE}/ai-employees/rsi/swift_data_gate.py`（本地未发布）（v3.0：P0/P1 规则、`L690-720` 纯色检测局限、`L1052-1095` 原子 `loss` 契约）
- `${WORKSPACE}/ai-employees/rsi/data_qa_harness.py`（本地未发布） 与 `${WORKSPACE}/ai-employees/rsi/data_qa_tools.py`（本地未发布）（只读切片审计与 `row_offsets.bin` 索引）
- `${WORKSPACE}/3d-animation-agent/scripts/judge_inspect_blender.py`（本地未发布） 与 `${WORKSPACE}/3d-animation-agent/scripts/render_blender_multiview_v2.py`（本地未发布）（`BVHTree` 表面接触、光源/材质清单、像素均值/标准差基线）
- `${WORKSPACE}/3d-animation-agent/scripts/judge_inspect_threejs.cjs`（本地未发布）（内存 WebGL/OrbitControls Hook 与匿名场景图遥测）
- `${WORKSPACE}/3d-animation-agent/scripts/cad_inspect.py`（本地未发布） 与 `${WORKSPACE}/3d-animation-agent/scripts/check_2d_v3.mjs`（本地未发布）（OCCT B-Rep/干涉/`--probe` 与 2D 6 帧动效/重叠硬门控）
