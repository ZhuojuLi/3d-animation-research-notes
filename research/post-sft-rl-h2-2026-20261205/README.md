# Post-SFT 强化学习（2026 H2）前沿调研与面向 `Qwen3.8-27B` 视觉代码 Agent 的执行总纲

> 公开整理版 · 2026-12-05。保留成文时点的核验边界与结论；环境路径、内部镜像/节点标识、原始提交编号与未发布本地附件已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或标注为“本地未发布”。

> [!IMPORTANT]
> **🚀 Phase 2 战略转向（`2026-12-05` 更新）**：由于 **`Qwen4-35B-A3B`**（Apache 2.0，2026-12-04 首发）已在本地实测达成 `32/32` 干净通过（`6.93` VLM，`1.67×` 提速），团队后续主线已切换至在 **Qwen4** 上优化。  
> 👉 **最新主执行蓝图请直达：[QWEN4_MIGRATION_BLUEPRINT.md](QWEN4_MIGRATION_BLUEPRINT.md)**（配套专项报告：[06 本地规格与差距](06_qwen4_local_spec_and_delta.md) · [07 Qwen4 MoE RL/LoRA/抗遗忘](07_qwen4_moe_rl_lora_antiforgetting.md) · [08 Qwen4 RL 基建与 SGLang vs vLLM](08_qwen4_rl_infra_sglang_vs_vllm.md)）。  
> 下文完整保留已交叉核验的 **`Qwen3.8-27B` 稠密版基线分析**以及被 Qwen4 路线 **100% 复用的 `00` 事实核查、`01` SFT 瓶颈、`02` Rubric/VLM 奖励与 `04` 多轮 3D Agent RL 设计**。

> **调研与交叉核验日期**：`2026-12-05`  
> **核验状态**：全部 6 份分报告（`00` 基线核查 + `01` 内部瓶颈诊断 + `02`–`05` 外部 H2 2026 专项）均已通过独立一级信源检索与本地实证交叉核验（**0 捏造文献、0 时间错位、43/43 本地实证路径有效、0 凭据泄露**）。  
> **核心适用栈**：稠密多模态 **`Qwen3.8-27B`**（BF16 `27.36B`，`48` 层 GatedDeltaNet + `16` 层 Full-Attention，27 层 ViT + `visual.merger`，原生 `256K` RoPE）｜Four Visual Tracks（Three.js r180 / Blender 4.2&5.0 `bpy` / CadQuery 2.6.1 / 2D Web）+ ModelForge 通用保底（`MF20/MF300`）｜算力 `8–24× H100/H800 (80GB)` 离线共享集群｜异族裁判 `kimi-k3.1-pro`（3D 视觉）+ `deepseek-v4.1-flash-1017`（Gate A 通用）。

---

## 一句话总决策（Executive Decision）

**立即停止以“放大离策略全参 SFT + 55:45 通用回放 + 后期 WiSE-FT 权重融合”作为继续拉升 3D 与通用双指标的主线。**  
2026-12-05 的本地实验已经证伪了全参 SFT 的 Epoch-2 方向性遗忘墙（`B1`）与 WiSE-FT 挽救路径（`B2`），而硬盘干净多轮 3D SFT 语料已耗尽（`B5`）。与此同时，2026 下半年（尤其是 9–12 月刚刚落地在**同底座 `Qwen3.8-27B`** 上的 `CodingDINO`、`RA-GRPO`、`Pictor-27B` 以及 `verl v0.10.0` / `Score Centering` / `ProRubric` / `Swap-Pair` / `The Intruder Threshold`）给出了一条**低卡、抗遗忘、免海量新 SFT 语料**的破局路径：

1. **起点**：从 **Epoch-2 塌陷前的健康通用锚点 `T3 ckpt160`（Gate A `+5.0%`）或现役冠军 `champ-opta-a025`** 起步（严禁从已过漂的 `ckpt200` 或已证伪的 `a075/a080` 起步）。
2. **参数化**：采用 **全线性层 + Hybrid-GDN 均匀低秩 LoRA `r=8`（消融 `r=16` / DoRA）** + 零扫参 `Intruder Threshold` 分层 `alpha_pattern`（`β=0.7`）+ `10×` 学习率（`2e-5`）+ `GBS ≤ 32` 题 + **`freeze_vit=true, freeze_aligner=true`**（单检查点从 `402.56 GiB` 骤降至 **`104–208 MiB`**，`<150 ms` 热更新，且 `disable_adapter()` 零额外显存算精确参考 KL）。**严禁在稠密 27B VLM 上盲用 `r=1`、`r≥128` 或 AdaLoRA！**
3. **奖励与多轮环境**：保留 11-27 **`PhyCAD HBA` 四层严格保序硬门控**（`L0–L2` 零 VLM 短路），在 `L3` 升级为 **离线预提交视觉期望锚点 + `ProRubric` 协议级合取维度 + 35% 组内共享 `Rubric Dropout` + `FORK` 精确率防简化/防巨石脚本约束 + 仅对头部 `K≤3` 胶着候选运行双向 `Swap-Pair`**（明确**否决** $G=8$ 单次多图 Listwise RULER）；在多轮信用分配上仅叠加三个严格正交无冲突插件（`RA-GRPO` 报错段掩码 + 仅限全挂组的条件 `CovGPO` + 封顶 `≤10%` 的 `GCA` 看图接地信用），并新增 **Track 5 `MF20` 确定性短程行为微桶 RL** 根治 `0.0028%` 饥饿问题。
4. **优化器与基础设施**：算法采用 **`GSPO-token`（或 `SAPO` 软门控）+ `Dr.GRPO` 无偏优势 + `DAPO` Clip-Higher `[0.20, 0.28]` / Dynamic Sampling + `Score Centering` + `IcePop [0.5, 2.0]` + `ReMind` 留存复习 + 轻 KL（`β=0.01`）**；工程上实行**两级切换**：**第 1 周用现网缓存的 `ms-swift v4.6.1`（仅走 HF/FSDP2 `swift rlhf`，严禁走 Megatron GRPO 或 `sleep_level=2`）在单机 `8×H100` 跑通 30 步 P3 验证（`~4–5h`）**，**第 2–3 周切换 `verl v0.10.0`（`separate_async` + `enable_switch=True` 借卡 + `VLContinuousTokenBuilder` + `Score Centering`）在 `16×H100/H800` 上 1 天跑完 220 步 Stage 3 生产 Repair-RL**。

---

## 1. 基线备忘录独立事实核查要点（Highlights from `00`）

针对用户贴入的行业动态基线备忘录，[00_baseline_factcheck.md](00_baseline_factcheck.md) 经一级公开信源逐条核验，**有 3 项关键纠偏直接影响我方立项与技术选型**：

| 基线条目 | 核查结论 | 必须纠正的事实与对我方的直接影响 |
|---|---|---|
| **CoreWeave Serverless Training 默认配置 & *LoRA Without Regret*** | **Partially Verified（重大纠偏）** | ① *LoRA Without Regret* 发布于 **`2025-09-29`**（属 2025 基线，非 2026 H2），其 Rank-1 仅对稀疏奖励 RL 成立（SFT 需高秩且大 batch 敏感）。<br>② **最关键纠偏**：CoreWeave 官方目录确实锁定每模型 LoRA 秩，但**仅对稀疏 MoE（`gemma-4-26B-A4B-it`、`Qwen3.6-35B-A3B`）默认 `Rank = 1`**，而对我方同款稠密模型 **`Qwen/Qwen3.8-27B` 锁定为 `Rank = 8`**（BYO-LoRA 推理上限 `16`）！绝不可在稠密 27B 上盲照抄 `r=1`。 |
| **Hugging Face Rubric-based RL 事后复盘（声称 2026-06）** | **Attribution Conflation（来源混用）** | **不存在 HF 官方在 2026-06 发布的“Rubric-RL Post-Mortem”博文**。该传闻混杂了 4 个独立一手源：① 清华 THUNLP `arXiv:2606.04923`（`2026-06-03`，CHERRL/RHDA，登 HF Daily Papers）与 `arXiv:2605.12474`（`2026-05-12`）；② HF `2026-06-08` OpenEnv 生态发布；③ HF `2026-07-16`/8 月安全事件复盘（ExploitGym Agent 越狱入侵 HF 4.5 天）；④ HF `2026-11-24` `FineProofEnvs` 裁判宽松度与提示注入实战复盘。 |
| **OpenPipe / CoreWeave Kyle Corbitt（2026-05 Cognitive Revolution）** | **Partially Verified（时间线澄清）** | `2026-05-01` 播客、**ART·E 96%（RULER 95%）vs o3 90% / $80 训练费**、以及 **10 万条 Hacker News 标题 RM 在 ~100 步发生表面模式 Reward Hacking** 全部属实；但底层发布为 2025 基线（ART·E `2025-04-29`、RULER `2025-07-11`、CoreWeave 收购 `2025-09-03`）。且经源码实审，上游 `OpenPipe/ART` 至今不支持多模态图像前向与多图 RULER。 |
| **Dwarkesh × John Schulman 圆桌（2026-09）— Horizon Generalization & EdgeBench** | **Partially Verified（归因与口径精确化）** | 确切日期 **`2026-09-11`**，三人圆桌（Schulman + **Charlie O'Neill** + Beren Millidge）。**Horizon Generalization 概念与 EdgeBench 引用主要由 Charlie O'Neill 提出**（并警示其更多反映可验证结构化环境里的视界延长，未必等价于跨领域通用推理）；EdgeBench 一级源为字节 Seed（`arXiv:2607.05155`, `2026-07-06`），134 题 ≥12h 长程交互拟合 log-sigmoid（$R^2=0.998$），**环境学习速率每 ~3 个月翻倍**。 |
| **Dwarkesh × Noam Brown（2026-09）** | **Verified** | **`2026-09-17`**。文件夹放答案的 **Eval Awareness** 与“~2 个月发布周期 vs 多月任务时长”评测困境均完全属实。 |
| **Will DePue × Sabrina Halper Show** | **Partially Verified（1 天时区差）** | 美区首发 **`2026-11-29`**（东八区 11-30 传播）。“前沿闭源与头部开源（如 Kimi K3）无架构黑魔法差异、壁垒在工程执行/后训练/基建”核心观点属实。 |

---

## 2. 我方已实证的六大 SFT 核心瓶颈（Evidence Matrix from `01`）

经 [01_internal_sft_bottlenecks.md](01_internal_sft_bottlenecks.md) 只读核验（43/43 本地日志与评测回执路径验证通过），当前 `Qwen3.8-27B` SFT 管线面临 **6 类相互锁死的结构瓶颈**：

| 编号 | 瓶颈类别 | 核心本地量化实证（截至 `2026-12-05`） | 关键本地证据 |
|---|---|---|---|
| **B1** | **通用能力方向性遗忘墙（Epoch-2 悬崖）& 通用 VL 盲区** | `T3 v4-pbr`（55% 通用 : 45% 3D，`178.2M` sup tok）在 **`ckpt160 → ckpt200`** 出现陡崖：3D 单轮 `6/10 → 8/10`、Three.js 多轮 `16/16 (+56.2% GSB)`，但 **Gate A `mf_eval_20` 骤降 `-30 pp`（`+5.0% → -25.0%`）**；表面平滑的总 `eval_loss`（`0.56399→0.56382`）掩盖了全部 4 条通用通道同步反弹。同时 `data_v4_pbr` 含 `7,542` 张 3D 图、**`0` 张通用图**，解冻的 `visual.merger` 已无监控漂移 `0.6025%`。 | `WISE_FT_DUAL_GATE_VERDICT.md`、`weight_drift_rel_l2.json`、`v4-pbr/logging.jsonl` |
| **B2** | **WiSE-FT 权重融合在方向性漂移下被正式证伪** | `2026-12-05` 实测 `ckpt200_a075`（`rel_L2=0.5674%`）与 `a080`（`0.6084%`）虽把标量漂移拉回 `ckpt160`（`0.6462%`）以下，**双门禁全面双输**：Gate A 反跌至 **`-35.0% / -30.0%`**（比 raw `ckpt200` 更差！对 `champ-opta-a025` 为 `-15.0%`），3D 硬过率跌 `8/10→7/10`，复发 MF20 `#04` `8,192`-tok 截断，`a075` 更在 `#18` 新增“未读文件臆造行号”幻觉。 | `WISE_FT_DUAL_GATE_VERDICT.md` |
| **B3** | **多轮视觉自修崩塌、Blender 巨石脚本塌陷 & 128K 压缩爆炸** | `bench-3d-multiturn-v1`（`2026-12-05`）严重劈叉：Three.js 胜 `16/16 (+56.2%)`，但 **Blender 从 `16/16 (5.81)` 崩至 `10/16 (4.00, -43.8% GSB)`**——根因是 `3d_prior_blender` 诱发 **`2.2×` 巨石首轮脚本（`39.4 KB / 972 LOC` vs Base `17.6 KB`）**，看图次数 `7.7→2.9`，`5/6` 崩溃样本 **`0` 次看图**死于 1 行低级 bug；`t3600` Blender L3/L4 仍 `0/5`。另 `data_v4_clean` 中 **`99.6%`（749/752）** 多轮样本为中途压缩续写尾；`internal-V3` `128K` 盲折 `Read` 致 `Bash:Edit=515:21` 轮数翻倍；`aesthetic_lighting` 长期卡 `6.03`、`tjs04/bld04` 遮挡埋地。 | `bench-3d-v1/SUMMARY.md`、`t3600/summary_all.json`、`t3-data-v4-scale-sufficiency` |
| **B4** | **MF20/MF300 工具并发、干净停机退化 & `8,192` 思考死循环** | 冠军 `champ-opta-a025` 仍落后 SOTA `-10.3%`（`ch=43` `0G:3S:3B`，并发工具 `0 vs 3`）；`T2-640/ckpt160/a075/a080` 反复在同一题 `#04` 陷入 `8,192`-tok 纯思考零正文截断；`behavior_pair` 在 180M SFT 中仅占 **`0.0028%`（12/2,538 包）**，完全被淹没。 | `return-audit-champ-opta`、`mf_eval_20/replay_summary.json` |
| **B5** | **SFT 干净数据枯竭 & 教师合成成本/能力天花板** | 硬盘 `<=124K` 干净 `3d_multiturn`（36.5M）与 Blender PBR（3.42M）已 **`100%` 耗尽（`0M` 剩余）**；盲扩单轮数据仅稀释多轮占比；Kimi 多轮视觉合成耗时 `~1.3h/题`（且受 `logging_proxy` `4.5×` 计费 bug 阻塞），工业 CAD 无辅助合成 **`0/70` 命中**；纯 CE SFT 无法消除 1 行 API 运行时脆弱性。 | `t3-data-v4-scale-sufficiency`、`kimi31-data-synthesis-eval-audit` |
| **B6** | **窄 LR 积分悬崖、402.6 GiB 存储爆炸 & Hybrid-GDN LoRA 缺口** | 全参 SFT 仅容 $\sum\eta_t \in [6\text{–}9]\times 10^{-4}$ 极窄窗口；脉冲 `<think>` 吃掉 `33.5%–55.2%` loss 权重；全参含优化器检查点达 **`402.56 GiB/档`**；`T3 v4-pbr` 漂移前 5 的张量**全部是深层 GDN `linear_attn.in_proj_b.weight`（`1.03–1.10%`）**，且早期 9B 混合 GDN 朴素 LoRA NLL 落后全参 `-40%`。 | `weight_drift_rel_l2.json`、`SELECTION.md`、`pulsed-thinking-efficient-training` |

---

## 3. 2026 H2 范式跃迁：如何逐一击穿 B1–B6

以下严格基于 **2026 H2（2026-07 至 2026-12）已核验一级文献**（明确与 2025/H1 2026 基线区分），汇总直接攻破各瓶颈的核心方法：

### 3.1 攻破 `B1 / B2 / B6`：Hybrid-GDN 低秩 LoRA RL vs. OPD vs. Grafting（源自 `03`）
- **为什么不是 Rank-1 LoRA，也不是 `r≥128` 或 AdaLoRA？**
  - **下限**：`Gap-Init`（`2602.01522`）证明 VLM 随机 Rank-1 跨视觉-文本模态鸿沟发生正交性塌陷；**CoreWeave 生产文档**证实稠密 `Qwen/Qwen3.8-27B` 锁定 **`r=8`**（Rank-1 仅限多专家 MoE）。
  - **上限**：**`Structure Over Scale`**（`arXiv:2611.27148`, `2026-11-20`）发现冷启动 GRPO LoRA 在高秩存在断崖式 **Rank Collapse**（DeepMath-Hard `73.1% @ r=64 → 4.7% @ r=128`），而 **DoRA** 彻底消除该塌陷；**`When Gradient Importance Lies`**（`arXiv:2605.07366` v2 `2026-08-14`）证明 GRPO 梯度地形平坦（max/min `2.17×`），套用 SFT 式 AdaLoRA 非均匀秩反而掉 **`-4.5 pp`**。
  - **抗遗忘谱定律与 GDN 闭环**：**`The Intruder Threshold`**（`arXiv:2607.23711`, `2026-07-26`）从底座奇异值谱零扫参导出分层入侵维度阈值（已在 SSM **`Mamba-2.8B`** 验证），通过分层 `alpha_pattern`（`β=0.7`）直降遗忘 **`-62%`**；结合全线性层 + GDN 投影成对挂载（并按需通过命名张量同步测试 `in_proj_a/b` 与 1D `A_log/dt_bias/conv1d`），单检查点从 `402.56 GiB` 压至 **`104–208 MiB`**。
- **打破 2026 H2 两大抗遗忘迷思（为什么不能迷信“零 KL 纯 RL”或“盲目 SDFT”）**：
  - **RL 也会遗忘**：`CPO`（`arXiv:2607.04364`, `2026-07-05`, `Qwen3-VL-8B`）、`ReMind`（`arXiv:2606.03087`, rev `2026-09-29`）与 `Endogenous Forgetting`（`arXiv:2611.35529`, `2026-11-26`）证实无保护的在线 RLVR 存在跨任务与同域遗忘；**必须组合 `LoRA disable_adapter()` 零显存轻 KL（`β=0.005–0.01`）+ `ReMind` 零额外采样留存复习（`+3.81 pp`）+ 10–15% 通用锚点**。
  - **盲用 OPD/SDFT 不可取，但同族专项 OPD 威力巨大**：`12,124+` H800h 大规模审计（`arXiv:2610.19789`, `2026-10-14`）证明 10 种 Agent 自蒸馏均未稳定超过 GRPO，且朴素 OPD 会 reward-hack 陷入超长复读塌陷（`arXiv:2610.03185`, `2026-10-02`）；**且黑盒 `kimi-k3.1-pro` 存在词表/无 logits 墙，不能直接做白盒 OPD**。但我方可精准启用三项**同族白盒 OPD 手术刀**：① 阿里 Qwen 团队 **`COPD`**（`arXiv:2607.19046`, `2026-07-21`）对比 `reasoning_effort=low` vs `xhigh` 精准斩杀 `B4` `8,192` 思考死循环；② **`$S^2$VOPD`**（`arXiv:2608.14144`, `2026-08-14`）无标注降采+加噪视觉自蒸馏，必要时零标注守护 `B1` `visual.merger`；③ **`TS-OPD`**（`arXiv:2610.05974`, `2026-10-05`）/ `MOPD` 作为多轨专家掉点 `>2 pp` 时的无损合模后手。另 CMU **`Donor Grafting`**（`arXiv:2610.05872`, `2026-10-05`）解释了为何后期 WiSE-FT 失败（`B2`），给出基于早期 Base 供体向量嫁接的离策略补丁方案。

### 3.2 攻破 `B3 / B5`：从静态加权 Rubric / Listwise 转向非加性协议裁判 + 选择性 `Swap-Pair`（源自 `02`）
- **证伪多图 Listwise RULER**：`2026-11-27` 重磅论文 **`One Worse Image Flips the Winner`**（`arXiv:2611.38264`）证明向 VLM Listwise 组内塞入一张全败劣质图即可导致头部胜负多翻转 **`22–31 pp`**（在 GRPO 组内稳定复现），叠加 3D 多视角图像过载（`2606.20364`），直接判了 $G=8$ 单次多图 RULER 死刑；其双向 **`Swap-Pair`** 领先 Listwise **`+11.4`** HPSv2.1 胜率。
- **反 Reward Hacking 五连击**：
  1. **`ProRubric`**（`arXiv:2609.38847`, `2026-09-30`）：用**协议级合取维度 + 一票否决失败条款**取代扁平加权和（`+10.8` 恰当性），彻底阻断“堆粒子/UI 买分掩盖核心几何穿模”；
  2. **`FORK / Eat Your Precision`**（`arXiv:2610.33512`, `2026-10-24`）：补入 Precision 约束抑制纯 Recall 驱动的代码臃肿与视觉灌水（对基座胜率 `10.6%→68.0%`）；
  3. **`Rubric Dropout`**（`arXiv:2608.11669`, `2026-08-12`）：同组共享每步丢弃 `30–50%` 非否决子条款（OOD `+6~7` 分，完胜自适应重加权）；
  4. **预提交视觉期望锚点（`More Convincing, Not More Correct`, `arXiv:2607.05904`, `2026-07-07`）**：即使跨家族三裁判集成仍放过 **`55%`** 合理性作弊，离线在看到候选前先令 Kimi 根据 Prompt 提交预期视觉构件锚点，将假阳性率从 `0.719` 压降至 **`0.012`**；
  5. **训前暴露度审计（`Which Loopholes Get Found?`, `arXiv:2611.29651`, `2026-11-22`）+ `GRAFT`（`arXiv:2610.17062`, `2026-10-12`）**：用 $\text{Exposure}=\text{Propensity}\times\text{FPR}$ 在 RL 前 `12/12` 预测困难题首发漏洞；若上自动监控器，绝不直接重罚（防学会隐蔽作弊），仅熔断或梯度隔离。

### 3.3 攻破 `B3 / B4 / B5`：同底座 `Qwen3.8-27B` 多轮视觉 RL 与无教师任务缩放（源自 `04`）
- **三篇 11-30 / 12-01 直接基于 `Qwen3.8-27B` 的同底座铁证**：
  - **`CodingDINO`**（`arXiv:2611.40817`, `2026-11-30`）：同底座 `Qwen3.8-27B` + 同教师 `DeepSeek-V4.1-Flash`，实证 SFT 在 Blender `3DHarnessBench` 上卡死 `0.449`（同 Base `0.450`），**多轮视觉一致性 RL（DINOv2/v3 + Depth Anything V2 相对深度）将其拉至 `0.887`（Betti 拓扑误差 `-45.6%`）**，且单遍无看图版保留 `85.4%`（`0.866`），证明多轮 RL 真正把空间先验写进权重！
  - **`Who Drew That Pixel? / RA-GRPO`**（`arXiv:2612.00307`, `2026-11-30`）：渲染归因 ID 通道使 `Qwen3.8-27B` **4 轮击败 16 轮且省 `84%` Token**；训练期 `RA-GRPO` 28/28 击败 GRPO（`+1.3%` 步时开销），且对失败脚本**仅罚报错段、前序正确代码掩码置 `0`**——零成本根治 `B3` 1 行 Bug 连坐整份 Blender 脚本！
  - **`Pictor-27B`**（`arXiv:2612.02434`, `2026-12-01`）：`Qwen3.8-27B` 仅用 `2K` 题 GRPO（`250` 步）拉升 GenEval2 `+18.0` 至 `49.5`（超越教师混合），同时揭示去注释/死代码对防 `IPR` 裁判注入（`+4.7/+8.5` 虚抬）的必要性。
- **反巨石脚本、反自审失明与无教师造题**：
  - 协议强制 `Skeleton-First → Render → Surgical Edit`（`CodingDINO` 未渲染禁 `finish` 约束）+ 怀疑论缺陷前置（`3DCodeEdit` `2610.38231` 让 `Qwen3.8-27B` Blender 编辑率 `26.0%→50.3%`）+ 沙盒自动 `best_snapshot` 回滚（对抗 `LEGO-Anything` `29.6%` 越改越差且绝不惩罚看图动作防 `ReLook` 罢工）。
  - 信用分配严守“机制不互殴”：唯一主干 `PhyCAD HBA` + 仅叠加 `RA-GRPO` 报错段掩码 + **仅限全挂组**的条件 `CovGPO`（`arXiv:2607.22724`, `+5.5/+7.4 pp`）+ 封顶 `≤10%` 的 `GCA` 视觉接地信用（`arXiv:2610.23148`，阻断纯终局 GRPO 把有据率从 `84.0%` 压崩至 `42.9%`）。
  - 破解 `B5` 语料耗尽与 CAD `0/70`：用 **`BlenderFORGE` 程序化扰动（`$0` 教师成本）** + **`DEO` 冻结 API 变异+Metropolis 选题**（`arXiv:2609.34279`, 省 `>50%` 耗时）+ **`OC-GRPO`**（`arXiv:2607.19313`, 难题骨架提示+IS 纠偏 `+13.7%`）；长程扩展期启用 `CompactionRL`（`2607.05378` 全局 Token 归一化+保留摘要轮梯度）+ `Elastic Horizon`（`2609.07247` 成功轨迹 `P90` 闭环控轮省 `25%` Token）。

### 3.4 攻破 `B4 / B6`：替代 Vanilla GRPO 的 2026 H2 组合优化器与 TIM 治本方案（源自 `03` + `05`）
- **策略目标**：**`GSPO-token`（`2507.18071`）或 `SAPO` 软门控（`2511.20347`）/ `CISPO`（`2506.13585`）** + **`Dr.GRPO` 无偏优势**（消除 `/σ_G` 与 `/|y|` 错长膨胀，根治 `B4`）+ **`DAPO` Clip-Higher `[0.20, 0.28]` / Dynamic Sampling / 软超长惩罚** + **`GEPO`（`arXiv:2607.16850`, `2026-07-18`）** 多轨异质熵均衡（平衡 CAD 低熵语法与 Three.js 高熵美学）。
- **训推失配（TIM）2026 H2 治本组合**：我方稠密 27B 天然免受 MoE 路由漂移（无需 `R3`），但 48 层 GDN 极怕数值累积漂移。必配四件套：① **`Score Centering`**（Together AI, `arXiv:2609.20807`, `2026-09-17`, `<1%` 开销加性消偏，与 IS 正交叠加）；② **`IcePop / Seq-MIS [0.5, 2.0]`**（`2512.23075`）+ **`VeXact`**（`2605.14220`）步级 `p99 |Δlogp| < 0.1` 审计；③ **严格 `TITO` / `VLContinuousTokenBuilder`**；④ 推理端锁死 **`mamba_cache_dtype="float32"` + `enable_fp32_lm_head=true` + `--mamba-cache-mode align` + `--mm-encoder-tp-mode data`**。

---

## 4. 面向我方精确栈的推荐架构与框架选型

### 4.1 十大 Agentic RL 框架裁决（基于 `05` 源码级核验）

| 选型定位 | 框架与核验版本 | 核心理由与硬约束 |
|---|---|---|
| **Phase 0 / Probe P3 首周速验（单机 8 卡）** | **`ms-swift v4.6.1`**（`2026-11-13`，现网已缓存） | 零新镜像摩擦；**仅走 HF/FSDP2 `swift rlhf`**（源码核实 `rollout_mixin.py:L645-735` 原生零合并 NCCL `FlattenedTensorBucket` LoRA 热更新 + `async_generate` + `MultiTurnScheduler` TITO + GSPO/CISPO/SAPO）。**两项红线**：① **严禁走 Megatron GRPO**（`swift/megatron/trainers/grpo_trainer.py:L139/426/443` 仍为 `# TODO: async generate` 与 `# TODO: dynamic num of samples`）；② **严禁开 `--sleep_level 2`**（会每步回退重传 `54.7 GB` 底座）。 |
| **Phase 1 / Stage 3 生产主力（16–24 卡）** | **`verl v0.10.0`**（`2026-12-03`） | 2026 H2 唯一同时具备 **`Qwen3.8-27B` 原生配方** + V1 `separate_async` **`enable_switch=True`（闲置训练卡自动借调给 Rollout）** + **`Multimodal Continuous Token`（`#6804`，解决多轮多图 TITO 与免重复 ViT）** + **Score Centering** + `batch_invariant` 0-diff FSDP + 粘性 DP 路由（前缀命中 `0.81→0.86`）+ `cache_salt` + `lora_as_adapter` / `save_lora_only` + 多模态异步 OPD + `uv.lock` 离线可复现构建。 |
| **强力备选（第 2 顺位）** | **`SkyRL v0.5.0`**（`2026-11-17`）& **`AReaL v2.1.2`**（`2026-12-05`） | `SkyRL` 默认开 Score Centering、`sticky_least_loaded` `+1.4×`、且 `skyrl-tx` 是**唯一成熟离线自托管 Tinker 服务端**；`AReaL` 微服务全异步且已合入 `Qwen3.6-27B VLM LoRA GRPO #1444`。 |
| **明确排除（不做主训练器）** | `OpenPipe/ART v0.5.24`、`prime-rl v0.12.0`、`slime v0.4.0`、`Tinker`、`Agent Lightning`、`TRL` | **`ART`** 源码 `tokenize.py` 硬编码 `pixel_values=None` 并 `del image_processor`、`ruler.py` 为纯文本 `json.dumps`、`ServerlessBackend` 仅云端；**`prime-rl`** 的 `qwen3.8-27b` 配方设 `image=0` 且 LoRA 无 NCCL 广播（但贡献了最权威的 27B 压测数据）；**`slime`** 重全参 Megatron+SGLang 无一等 PEFT 热更新；**`Tinker`** 封闭云端不可入离线集群。 |

### 4.2 端到端异步架构与 `8× / 16× / 24×` H100/H800 分卡方案

基于 `prime-rl v0.12.0` 在 `Qwen3.8-27B` 上的实测铁律（推理 **`TP=2 × DP=4` 吐字 `5.7k tok/s` 完胜 `TP=8` `3.1k tok/s`**；1:1 拆分时训练卡空等 `85–90%`）以及我方 `10–120s` 慢渲染特征，必须采用 **异步解耦 + 非对称 2:1 推训比（或 `verl enable_switch=True`）+ 双分辨率图像解耦**：

```mermaid
flowchart LR
    subgraph Rollout["Rollout 池: vLLM >=0.31/0.34 (TP=2 x DP=K, FP32 GDN & LM Head, Sticky DP)"]
        R["Qwen3.8-27B Base (54.7 GB 冻结)<br/>+ Hot-Swap LoRA r=8/16 (104-208 MiB)"]
    end
    subgraph Sandbox["离线 CPU/Docker 渲染沙盒池 (allow_network=false, 32-64 并发, Fork 只读判分)"]
        S["Three.js r180 (6-View + Object-ID)<br/>Blender 4.2/5.0 (4-View + bpy JSON + best_snapshot)<br/>CadQuery (--no-render <0.8s + --probe) / 2D check_2d_v3 / MF20 微桶"]
    end
    subgraph Judge["两级异步奖励微服务 (OpenEnv 风格, 零自评)"]
        J1["L0-L2 确定性硬门控 (0 VLM 短路)<br/>+ 重建子题 DINOv2+Depth Anything V2 ($0)"]
        J2["仅 L3 幸存 -> kimi-k3.1-pro (8-16 并发, 62.7% Cache)<br/>Stage A: 预提交锚点 + ProRubric + 35% Dropout + FORK<br/>Stage B: 仅 Top-3 胶着 (<0.15) 跑双向 Swap-Pair (4-10 次/组)"]
    end
    subgraph Train["LoRA Trainer 池 (FSDP2, Freeze ViT+Aligner, 零显存 disable_adapter KL)"]
        T["Replay Buffer (丢零方差组, Staleness<=1-2, ReMind 15%)<br/>GSPO-token/SAPO + Dr.GRPO + Score Centering + IcePop<br/>+ RA-GRPO 报错段掩码 + 条件 CovGPO + <=10% GCA"]
    end
    R -- "写码 / Edit" --> S
    S -- "低分拼版回看 (<=1.5K tok, 最近3图滑窗)" --> R
    S -- "终态高清图 + 结构化状态" --> J1
    J1 -- "L0-L2 定分" --> T
    J1 -- "仅 L3" --> J2
    J2 -- "严格保序 HBA 优势" --> T
    T -. "NCCL/IPC LoRA 热更新 (<150ms) + cache_salt" .-> R
```

| 硬件档位 | 框架与分卡拓扑 | 并发沙盒与裁判 | 预计单步墙钟与周期（`≤64K` Repair-RL） |
|---|---|---|---|
| **1 节点 `8×H100`**（如 `node-h100-a`/`node-h100-b`） | **`ms-swift v4.6.1`** HF/FSDP2：`4` 卡 Rollout（`TP2×DP2`）+ `4` 卡 LoRA Trainer（单卡 `~48–58 GiB`） | `32–48` CPU 核（24–32 容器）+ Kimi `8` 并发 | **`~7–10 min/步`**；**30 步 Probe P3 仅需 `~3.5–5 小时`** |
| **2 节点 `16×H100/H800`**（主力生产） | **`verl v0.10.0`** V1：`8` 卡 Rollout（`TP2×DP4`）+ `8` 卡 Trainer 开 **`enable_switch=True`**（或 `12R+4T`） | `64–96` CPU 核（48–64 容器）+ Kimi `12–16` 并发 | **`~5–7 min/步`**（`256` 轨迹/步）；**220 步 Stage 3 仅需 `~18–26 小时`（约 1 天）** |
| **3 节点 `24×H100/H800`**（高通量/长程） | **`verl v0.10.0`** 纯解耦 2:1：`16` 卡 Rollout（`TP2×DP8`, `~11.4k tok/s`）+ `8` 卡 Trainer | `96–128` CPU 核（64–96 容器）+ Kimi `16+` 并发 | `~5–6 min/步`（`512` 轨迹/步）；支持 Stage 2/3 `128K–256K` 扩展与异步 OPD |

> **关键显存与视觉 Token 红线（`05` 精确核算）**：`Qwen3.8-27B` 仅 16 层 Full-Attn 使 64K BF16 KV 仅 **`4.14 GiB/序列`**（4× 低于纯 Attention 27B），单 `TP=2` 副本可并发 `~40–50` 条平均半长 64K 轨迹；但 6 视角 `1280×720` 原图单轮即吃掉 `5,520` 视觉 Token！必须严格实行**双分辨率解耦**：高清原图落盘给硬检与 Kimi 裁判，回喂策略模型的 `read_image` 强制走拼版 `MAX_PIXELS ≤ 401,408`（单轮 `≤1.5K` 视觉 Token）+ 最近 3 轮视觉滑窗 + 训练端融合线性 CE（输出头显存 `65→6.4 GiB`）。

---

## 5. 优先级三阶段最小实验路线图（可证伪门禁 + 预算 + RSI 接入）

| 阶段与周期 | 核心执行动作 | GPU 与 API 成本估算 | 可证伪 Go / No-Go 硬门禁 |
|---|---|---|---|
| **Stage 0 · 48h 止漏与三探针（`P1 / P2-Plus / P3`）**<br>*(第 1 周，零新镜像摩擦)* | 1. **封堵 4 类硬验证器漏洞**：`cad_inspect.py` L221 `!IsDone()`、Three.js 冻结 `rAF`+`<canvas>` MAD+CDN 扫描、Blender `bpy` 埋地/相机遮挡 JSON+`best_snapshot`+未渲染禁 `finish`、`check_2d_v3.mjs` 去 `overflow:hidden`。<br>2. **`P1` 信号密度**（各轨 32 题 × `G=8`）与 **`P2-Plus` 暴露度审计 + `Image-Only vs AST-Stripped IPR` A/B**（30 道难题 × 6 类对抗样本，含注释/`<canvas>` 注入、极简几何、39KB 单体 dump，离线预生成 Kimi 视觉锚点）。<br>3. **`P3` 30 步微型 LoRA RL 消融**（单机 `8×H100` `ms-swift v4.6.1` HF/FSDP2，从 `ckpt160` 起步，CadQuery+2D+`MF20` 微桶）：**Arm 1** 10 类全线性+配对 GDN `r=8`（`alpha_pattern β=0.7`, `lr=2e-5`, `GBS=16`, `GSPO-token+Dr.GRPO+IcePop+β_KL=0.01+ReMind 15%`）；**Arm 2** `r=16` **DoRA**；**Arm 3** 补挂 `in_proj_a/b`（视 vLLM 版本）或对照不含 GDN 的失败基线。 | • **GPU**：`1×8×H100` 约 **`15–24` 节点小时**（P3 每臂 30 步 `~4–5h`）<br>• **Kimi API**：P2 审计 + P3 裁判合计约 **`$30–$60`**<br>• **存储**：LoRA `<210 MiB/档` | **全部通过方可进 Stage 1**：<br>① `P1` 非死组率 `≥60%`，`infra_error < 5%`；<br>② `P2-Plus` 6 类攻击最大 `Exposure < 0.02`、对抗检出胜率 `≥85%`、注入漂移 `= 0`；按实测敲定 `D1/D4` 走 Image-Only 或 AST-Stripped IPR；<br>③ `P3` `p99 \|Δlogp\| < 0.1`、LoRA 热更新 `<1s`、熵降 `<30%`、CAD/2D `L3` 净涨 `≥+5 pp`、**Gate A `mf_eval_20` 掉点 `<2 pp`**、**0 新增 `8,192`-tok 思考死循环**。*(若 `r=8/16` 较全参对照掉 `>3 pp` 再升级全参后手)* |
| **Stage 1 · 正式五轨短程 Repair-RL（`≤64K`，`150–250` 步）**<br>*(第 2–3 周，升级 `verl v0.10.0`)* | 1. 推送离线镜像 `<internal-registry>/verl:0.10.0-qwen38`（含 `vLLM >=0.34`, `VLContinuousTokenBuilder`, `Score Centering`, `enable_switch=True`, 沙盒容器 `allow_network=false`）。<br>2. 构造 **`3,000–5,000` 零泄漏任务池**：30% Three.js（含 `DEO` 变异）+ 25% Blender 程序化扰动修复（`$0` 教师成本）& 多轮重建（重建题用 `$0` `CodingDINO` DINOv2+Depth 奖）+ 20% CadQuery（难题启用 `OC-GRPO`）+ 10% 2D + **15% `MF20` 7 类行为微桶**。<br>3. 跑满 200–220 步：`PhyCAD HBA` + Stage A/B（Top-3 `Swap-Pair`）+ `RA-GRPO` 错段掩码 + 条件 `CovGPO` + `≤10%` `GCA` + `Elastic Horizon` + `ReMind 15%`；若仍有 `>0` 条 `8,192` 思考死循环，追加短程 50–100 步同族 **`COPD`**（`low` vs `xhigh`）修剪。 | • **GPU**：`2×8×H100/H800` 约 **`20–30` 节点小时**（`~1` 天完训 220 步，较旧 32 卡全参方案省一半卡且快 3×）<br>• **Kimi API**：约 **`$150–$350`**（`4–10` 次/组 × 62.7% 缓存 + `L0–L2` 短路 + 扰动题 `$0` DINO）<br>• **存储**：总检查点 `<2.5 GiB` | **全部通过方可提榜/晋级 Stage 2**：<br>① `bench-3d-multiturn-v1` **Blender 从 `10/16` 拉回 `≥15/16`、VLM `≥6.2`**（Turn-1 均值回落 `<22 KB`，`read_image ≥5.5`/题，`0` 次看图崩溃清零）；<br>② Three.js 保持 **`16/16`** 且 `aesthetic_lighting` 突破 **`6.03 → ≥7.0`**；<br>③ **Gate A `mf_eval_20` 不跌反涨（`≥+5.0%`）、`#04/#10` 死循环归零、`ch=43` 并发工具恢复**；<br>④ 独立 `frozen_blind_holdout` 同步正增益（防 Goodhart）。 |
| **Stage 2 · `128K–256K` 长程写回 & 接入 `ai-employees/rsi/` 红蓝飞轮**<br>*(第 4 周起，持续迭代)* | 1. **长程扩展**：用 Stage 1 冠军在 `128K/256K` 沙盒跑 `CompactionRL` 全局 Token 归一化 + 保留摘要轮梯度（或 `N=4` on-policy RFT 写回）；若任一轨或通用 VL 出现 `>2 pp` 跷跷板，触发同族 **`TS-OPD`/`MOPD`** 或 **`$S^2$VOPD`**（零标注视觉锚定）无损合模；可选蒸馏本地轻量 `Probe Judge`（`2608.30005`）降 Kimi 成本 50%。<br>2. **无缝接入 `ai-employees/rsi/` 现有闭环**：<br>   • 训练侧每 `25` 步由 `verl CheckpointCallback` 导出 `208 MiB` LoRA，触发 `eval_runner.py`（自动落盘 `gpu_release_receipt.json`）→ `eval_compare.py`（Gate A `deepseek-v4.1-flash-1017` + Gate B `kimi-k3.1-pro` 盲审 + 27B 影子共谋差 `<0.15` 熔断）→ `blue.py reconcile/propose`；<br>   • 红方升级 `data_synth_harness.py`：用 `EvoProbe` 阶段诊断 + `DEO` 冻结 API 定向变异 + `BlenderFORGE` `$0` 扰动消费 `confirmed (n>=3)` 缺陷聚类；<br>   • 实行**三层物理隔离题库**（`active_frontier` / 蓝方不可见 `frozen_blind_holdout` / `online_fresh` 线上 ModelForge 回流）+ 每轮轮换提示词模板防 Eval-Awareness；人工审批经 `D/approvals/` 才允许改 `champions.json` 或提榜。 | • **GPU**：每轮 RSI 增量迭代 `16×H100` `~12–18h` + 自动评测 `~2h`<br>• **API**：Kimi+DeepSeek 约 **`$100–$200/轮`** | **持续稳态门禁**：<br>① `128K` 轮数与 `Bash:Edit` 比恢复正常、`256K` 三套件全过；<br>② 连续 3 轮 RSI 对 `origin_base` 通用/VL/安全 **0 累计退化**；<br>③ 困难题跃迁抽检（`<20% → >60%`）0 假阳性 Reward Hacking。 |

### 在线 Reward-Hacking 六道实时熔断红线（Stage 0–2 全程生效）
1. **困难题跃迁必检（`2611.29651`）**：每 25 步自动捞出“历史通过率 `<20%` 突然跳升 `>60%`”的题目渲染图做人工目检 20 组（90%+ 首发 Hack 藏于此处）。
2. **`Swap-Pair` 反转率监控**：连续 20 步 `AB` vs `BA` 反转率 `>40%` → 触发早停或调温。
3. **训练分 vs. 异族盲审 / 27B 影子裁判剪刀差**：剪刀差 `>0.15` 或 `frozen_blind_holdout` 连续 2 步下滑 → 立即熔断回滚（`2605.12474` / `2607.05904`）。
4. **几何极简 / 代码膨胀双红线（`FORK` + `B3`）**：网格三角面/图元数骤降 `>30%` 或 Blender 脚本中位数 `>25 KB` 且 `read_image < 3` → 立刻收紧 `L2` 硬门控。
5. **裁判异常处理（`FineProofEnvs`）**：API 超时或格式非法标记 `judge_error=True` 从该步优势剔除，**绝不赋 `0.0`** 扭曲组均值。
6. **不完美监控器禁罚分（`GRAFT 2610.17062`）**：自动 Hack 检测器仅用于告警/熔断（或梯度路由至可切除辅助 Adapter），绝不直接并入负奖励教模型隐藏作弊。

---

## 6. 跨报告显式分歧裁决、未决未知项与分报告导航

### 6.1 交叉审计发现的 4 项跨报告分歧与裁决

| 编号 | 冲突来源 | 分歧焦点 | Verifier 裁决与实证验证路径 |
|---|---|---|---|
| **D1** | `05` vs `02` | `05` 提出将 OpenPipe `ruler.py` 移植为单次 8 候选多图 Listwise VLM-RULER；`02` 引用 `arXiv:2611.38264`（`2026-11-27`）证实多图 Listwise 存在 `+22–31 pp` 诱饵翻转与 3D 图像过载。 | **采纳 `02`**：**否决** $G=8$ 单次多图 Listwise，改用 **`L0–L2` 短路 + Stage A 协议 Rubric（35% Dropout）+ Stage B 仅 Top-3 双向 `Swap-Pair`**（`4–10` 次 Kimi/组，仍完全隐藏在渲染气泡内）。 |
| **D2** | `02` vs `04` | `02` 主张视觉裁判严格隐藏源码（Minimal Exposure + 信息量偏置 `2604.17768`）；`04` 引用 `Pictor-27B`（`2612.02434`, `Qwen3.8-27B`）证明 AST 去注释后的图+码联合裁判 `IPR` 较纯看图 `IR` 多涨 `+3.7` GM。 | **按维度拆轨 + P2 实测裁决**：美学/光影（`D2/D3` + `Swap-Pair`）**强制纯图零源码**；结构完整性/参数意图（`D1/D4`，尤其 CAD/Blender）在 **P2 探针做 `Image-Only` vs `AST-Stripped IPR`（或 `bpy/OCCT` 结构化 JSON + 图）A/B**，达标（注入漂移 `<1.0/100` 且 `Exposure < 0.02`）才放行 `IPR`。 |
| **D3** | `03` vs `05` | `03` 建议在 LoRA 外增加 `in_proj_a/b` 与 `modules_to_save`（GDN 1D `A_log/dt_bias/conv1d`）填补 `B6` 的 `-40%` 缺口；`05` 源码核实 vLLM 原生 LoRA 热更新**不同步 `modules_to_save` 底座 1D 张量**，且旧版 vLLM（`v0.25.1`）在 GDN 打包投影 LoRA 上存在 `vllm#47639` 崩溃风险。 | **严禁静默失配，纳入 P3 消融**：默认基线跑 **10 类配对全线性 LoRA**（`q/k/v/o + in_proj_qkv/in_proj_z/out_proj + gate/up/down`，`<150ms` 无痛热更新）；在 `vLLM >=0.31/0.34` 上测补挂 `in_proj_a/b`；**仅当系统侧显式加上 `<5 MiB` `update_named_param` 同步且 `VeXact p99 \|Δlogp\| < 0.1` 时，才允许开启 `modules_to_save`**。 |
| **D4** | `03` vs `04` | `Pictor-27B`（`04`）在 `Qwen3.8-27B` 上用了 LoRA `r=64`；`03` 引用 `Structure Over Scale`（`2611.27148`）与 CoreWeave 生产预设（`Qwen3.8-27B` 锁 `r=8`）警示冷启动 GRPO 高秩存在 Rank Collapse 悬崖（`r=64→128` 暴跌）。 | **采纳 `03` 低秩安全起点**：P3 从 **均匀 `r=8`（消融 `r=16` DoRA）** 起步，严禁 `r≥128` 或 AdaLoRA；仅当 `r=16` DoRA 在 P3 确证容量不足时才上探 `r=32/64`。 |

### 6.2 仍需在 Stage 0/1 实测关闭的 5 项开放未知（Open Unknowns）
1. **GDN 1D 循环参数在 RL（~1 bit/episode）中是否真如 SFT 一样关键？** 9B `-40%` 缺口发生在高信息密度 SFT 中；在低信息密度 RL 中，10 类全线性投影（含 `in_proj_qkv/z/out_proj`）是否已足够追平全参 RL，须由 P3 消融定论。
2. **`<internal-registry>/swift:4.6.1` 与本地 `vllm-openai:v0.25.1` 的实机 `vllm#47639` / `mamba_cache_dtype=float32` 兼容性**：需在 P3 Day-1 做 2 步冒烟确认是否必须直接拉齐 `vLLM >= 0.31/0.34`。
3. **`visual.merger` 冻结后的 3D 视觉美学上限**：Stage 1 为守住通用 VL 冻结 `visual.merger`，若多轮 Blender/Three.js 的视觉挑刺能力受限于对齐层，需验证是否通过 `$S^2$VOPD`（`2608.14144`）安全微调 `visual.merger` 而不损伤通用图文。
4. **`MF20` 微桶 RL 与 3D 垂直 RL 是“单 LoRA 联合五轨训”还是“双 LoRA 训后 `TS-OPD` 合模”更优？** 计划在 Stage 1 先跑单 LoRA 五轨联合（`GEPO` 熵均衡），设 `Gate A 掉点 > 2 pp` 为自动切分并启用 `TS-OPD` 的触发阈。
5. **从 `≤64K` Repair-RL 推广至 `256K` 长程任务时的 Horizon Generalization 衰减幅度**：受限于 Charlie O'Neill 警示的视界泛化边界，需在 Stage 2 实测 `64K` 训出的 LoRA 在 `128K/256K` 盲测集上的留存率，决定是否追加 `CompactionRL` / `RECAP` 或 `N=4` RFT 写回。

### 6.3 完整分报告导航（`00`–`05`）

| 报告 | 负责角色 | 核心交付与核验结论 | 链接 |
|---|---|---|---|
| **00** | `verifier` | 基线备忘录 6 组论断逐条一级信源核查与关键纠偏（含 CoreWeave `Qwen3.8-27B = Rank 8` 与 HF 2026-06 来源拆解） | [00_baseline_factcheck.md](00_baseline_factcheck.md) |
| **01** | `bottleneck-analyst` | 内部六大 SFT 瓶颈（`B1–B6`）实证矩阵、精确现网栈约束、11-27 RL 计划与历史调研盘点、Top 6 外部问题（43/43 本地链接核验通过） | [01_internal_sft_bottlenecks.md](01_internal_sft_bottlenecks.md) |
| **02** | `rubric-rl` | 2026 H2 Rubric-RL、VLM-as-a-Judge 与防 Reward Hacking（30 篇 H2 2026 + 20 篇基线，源码审计 ART RULER，给出 `ProRubric + Dropout + FORK + Top-3 Swap-Pair` 升级蓝图） | [02_rubric_vlm_rl_h2_2026.md](02_rubric_vlm_rl_h2_2026.md) |
| **03** | `lora-forgetting` | 2026 H2 低秩 LoRA/DoRA RL、OPD、抗遗忘与 GRPO 继任者（19 篇 H2 2026 + 13 篇 H1 + 22 篇基线，给出稠密 27B Hybrid-GDN 完整算法/超参矩阵与 P3 消融方案） | [03_low_rank_rl_antiforgetting_h2_2026.md](03_low_rank_rl_antiforgetting_h2_2026.md) |
| **04** | `agent-3d-rl` | 2026 H2 多轮视觉/3D Agent RL、长程信用分配、无教师课程与反 Eval-Awareness（42 篇 H2 2026 + 22 篇基线，含 `CodingDINO`/`RA-GRPO`/`Pictor-27B` 三篇 `Qwen3.8-27B` 同底座突破） | [04_multiturn_visual_3d_agent_rl_h2_2026.md](04_multiturn_visual_3d_agent_rl_h2_2026.md) |
| **05** | `rl-infra` | 2026 H2 十大 Agentic RL 框架源码级选型、27B GDN 显存/LoRA 热更新/TIM 精算与 `8×/16×/24×` H100/H800 两级落地拓扑（`ms-swift 4.6.1 → verl v0.10.0`） | [05_rl_infra_frameworks_h2_2026.md](05_rl_infra_frameworks_h2_2026.md) |
