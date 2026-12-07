# 3D Animation Research Notes

围绕 **代码驱动的 3D 场景与动画（Blender `bpy` + Three.js）、2D Web 多文件交互动画、CadQuery 参数化建模与工业装配、多模态长程 Agent 数据构造、Option 2 全链路 `Static YaRN 1.5×` 不切分硬训 `384K` + `256K` 统一沙盒，以及 SFT 后确定性 Repair-RL 与 256K RFT 收敛方案**，整理已有论文精读、大厂技术复盘、工程经验和实验记录。

仓库更新于 **2026-12-07**。在前期 3D 动画与后训练资料基础上，新增 **3D SFT 数据质量评测与自主清理 Agent 深度调研及可复刻架构规格（GAIR-NLP `ProX`/`Data Darwinism`/`DataEvolve`/`LIMI`/`LIMR`/`daVinci-*`/`MED`、前沿清理体系横评、`data_v4_pbr` 一手病理取证、`3D-Darwin` 四级成本漏斗与 `rsi/data_evolve_3d/` 洁净室工程蓝图，8 份交叉核验报告）**、**2026 H2 Post-SFT 强化学习全景调研（Rubric/VLM 防刷分、低秩 LoRA/DoRA 与 OPD 抗遗忘、多轮视觉 3D Agent RL、十大 RL 基建选型）与 `Qwen4-35B-A3B` 多模态 MoE Zero-SFT 迁移执行蓝图（11 份交叉核验报告）**、**RSIGym（`arXiv:2610.10310`）架构深拆与 2026 H2 SFT 后思维链过长（Overthinking）治理全景**、**SII × GAIR-NLP × Xinxu AI 体系 RSI 精读（`801-30B` 39 页全文 + `Nex-N3` / `Nex-N2.6` / `ASI-Evolve` / `DataOrchestra`）** 与 **2026 H2 红蓝双边对抗后训练 RSI 闭环知识库**。NSP 实验的代码、权重和运行状态单列如下。

## 从这里开始

| 想看什么 | 入口 |
| --- | --- |
| **3D SFT 数据质量评测与自主清理 Agent 调研（2026-12-07 新增，8 份报告）**：GAIR-NLP 16+ 项数据工程事实与协议核查、`data_v4_pbr` 十大隐蔽毒药一手取证（解释 `4.51/5.0` QA Pass → Blender `-43.8%` 崩塌）、`DataEvolve`/`ProX`/`DataOrchestra`/`LIMI`/`MED` 可复刻算法、前沿数据清理 Agent 横评、`3D-Darwin` 四级评估漏斗与轮级 `loss_mask` 手术、`rsi/data_evolve_3d/` 洁净室架构规格及 48 篇论文/13 个参考仓索引 | [**总纲与复刻裁决（主入口）**](research/3d-sft-data-cleaning-agent-20261207/README.md) · [00 · GAIR 核查与开源盘点](research/3d-sft-data-cleaning-agent-20261207/00_gair_factcheck_and_opensource_inventory.md) · [01 · 本地 3D 病理与 QA 缺口](research/3d-sft-data-cleaning-agent-20261207/01_local_3d_data_pathology_and_qa_gaps.md) · [02 · GAIR 数据 Agent 深拆](research/3d-sft-data-cleaning-agent-20261207/02_gair_nlp_data_agents_deep_dive.md) · [03 · 前沿清理体系横评](research/3d-sft-data-cleaning-agent-20261207/03_frontier_data_cleaning_agents_2025_2026.md) · [04 · 3D 评估漏斗与轮级手术](research/3d-sft-data-cleaning-agent-20261207/04_3d_trajectory_quality_metric_and_surgical_cleaning.md) · [05 · `rsi/data_evolve_3d/` 规格](research/3d-sft-data-cleaning-agent-20261207/05_replicable_3d_data_evolve_agent_spec.md) · [06 · 48 篇论文与 13 仓索引](research/3d-sft-data-cleaning-agent-20261207/06_local_papers_and_repos_archive.md) |
| **2026 H2 Post-SFT 强化学习全景与 `Qwen4-35B-A3B` MoE 迁移蓝图（2026-12-05 新增，11 份报告）**：基线事实核查、内部 27B SFT 六大瓶颈（`B1–B6`）、Rubric/VLM 防刷分、低秩 LoRA/OPD/MoE 抗遗忘、多轮视觉 3D Agent RL、十大 RL 框架源码审计，以及 `Qwen4-35B-A3B`（`105.84 GiB` / `38.19 GiB` PLE）Zero-SFT 迁移与 SGLang vs vLLM 落地拓扑 | [**Qwen4 迁移执行蓝图（主入口）**](research/post-sft-rl-h2-2026-20261205/QWEN4_MIGRATION_BLUEPRINT.md) · [**27B 总纲与复用总览**](research/post-sft-rl-h2-2026-20261205/README.md) · [00 · 基线核查](research/post-sft-rl-h2-2026-20261205/00_baseline_factcheck.md) · [01 · 内部 SFT 瓶颈](research/post-sft-rl-h2-2026-20261205/01_internal_sft_bottlenecks.md) · [02 · Rubric/VLM RL](research/post-sft-rl-h2-2026-20261205/02_rubric_vlm_rl_h2_2026.md) · [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) · [04 · 多轮 3D Agent RL](research/post-sft-rl-h2-2026-20261205/04_multiturn_visual_3d_agent_rl_h2_2026.md) · [05 · RL 框架选型](research/post-sft-rl-h2-2026-20261205/05_rl_infra_frameworks_h2_2026.md) · [06 · Qwen4 本地规格与差距](research/post-sft-rl-h2-2026-20261205/06_qwen4_local_spec_and_delta.md) · [07 · Qwen4 MoE RL/抗遗忘](research/post-sft-rl-h2-2026-20261205/07_qwen4_moe_rl_lora_antiforgetting.md) · [08 · Qwen4 RL 基建与 SGLang](research/post-sft-rl-h2-2026-20261205/08_qwen4_rl_infra_sglang_vs_vllm.md) |
| **RSIGym 架构深拆与 2026 H2 SFT 后思维链过长治理（2026-12-03 新增）**：`RSIGym`（`2610.10310`）EaaS 五微服务/三轨/`RSI-Index` 精确验算，以及 `StratEdit`/`Concise-9B`/`PRFT`/`Muted Distillation`/`AES`/`DASH`/`STP` 与 `2607.09786` 监控红线 | [**总览与工程裁决**](research/rsigym-and-post-sft-cot-length-control-20261203/README.md) · [01 · RSIGym 深拆](research/rsigym-and-post-sft-cot-length-control-20261203/01-rsigym-deep-dive.md) · [02 · 2026 H2 CoT 控长全景](research/rsigym-and-post-sft-cot-length-control-20261203/02-post-sft-cot-length-control-2026h2.md) |
| **SII × GAIR-NLP RSI 精读与红蓝后训练 RSI 知识库（2026-12-03 新增）**：`801-30B` 39 页全文精读、`Nex-N3`/`Nex-N2.6`/`ASI-Evolve`/`DataOrchestra` 核验与 27B 迁移裁决 | [**SII / GAIR-NLP RSI 精读**](research/sii-801-30b-rsi-2026/README.md) · [**Red-Blue 后训练 RSI 闭环知识库**](research/red-blue-post-training-rsi-flywheel-2026h2.md) |
| **NSP 双人实验协作**。第 01 轮八卡实验已完成。保留历史时，v2 每次尝试比 ReDiST 少生成 24.3% 的 token，v2 与强 Raw 各有 0/672 次成功显式提交。第 02 轮正在讨论如何解释这两个结果。 | [**按轮次接手**](nsp-exp/rounds/README.md) · [协作规范](nsp-exp/COLLABORATION.md) · [第一轮结果](nsp-exp/RESULTS.md) · [第二轮讨论](nsp-exp/rounds/02-follow-up/README.md) |
| **2026-11-29 实证实验最新突破：`256K+HCPF-Lite` 全参反杀 `384K`、10% 通用零增量包防遗忘、Frontier v3.0 与 `core20` 超时根因** | [**24 小时三大核心决策验证报告（Exp #1–#3）**](3d-animation-agent/reports/exp-24h-20261129/REPORT.md) · [result.json](3d-animation-agent/reports/exp-24h-20261129/result.json) · [9B 有界 Loss 加权 Mini-A/B](3d-animation-agent/reports/exp-9b-loss-weight-gpu38-20261129/REPORT.md) |
| 论文列表、分类与 42 篇单篇精读 | [Paper list](PAPERS.md) |
| 从项目与同源文献提炼的实战避坑经验 | [经验导读](LESSONS.md) |
| **Revision 3 / Option 2 终局定案：全链路 `Static YaRN 1.5×` 硬训 `384K` + `256K` 统一沙盒与 CAD/2D 配比总案（2026-11-28 唯一真值）** | [**4 模型无尘室独立裁决（Option 2）**](research/xhs-384k-to-200k-data-adaptation-20261127/CLEANROOM-4MODEL-VERDICT-384K-TRAIN-256K-SERVE.md) · [**Option 2 CAD/2D 数据、独立评估与混训配比总蓝图**](research/xhs-384k-to-200k-data-adaptation-20261127/OPTION2-CAD-2D-DATA-EVAL-MIX-MASTER-PLAN.md) · [**全工作区版本差异与改动对照清单**](3d-animation-agent/docs/OPTION2-VERSION-DIFF-AND-CHANGE-CHECKLIST.md) · [XHS Option 2 统一训练标准](3d-animation-agent/docs/XHS-UNIFIED-SFT-STANDARD.md) · [Rev 1/2 历史归档索引](research/xhs-384k-to-200k-data-adaptation-20261127/archive/README.md) |
| **Frontier v3.0 2D & CAD 超越 `Qwen3.8-Max` 高复杂度出题规格与分类树（2026-11-28 新增）** | [**Frontier v3.0 2D & CAD 出题与反作弊验收规格**](3d-animation-agent/docs/FRONTIER-2D-CAD-TASK-DESIGN-V3.md) · [CadQuery-Tree v3.0](3d-animation-agent/configs/taxonomies/cadquery_tree_v3_0.json) · [Anim2D-Tree v3.0](3d-animation-agent/configs/taxonomies/anim2d_tree_v3_0.json) |
| **`realhard6` 四方真高难盲测尸检与 3D $\to$ 工业 CAD / 高精 2D 跃迁四分册蓝图（2026-11-28 新增）** | [**`realhard6` 尸检与跨轨总方案档案**](3d-animation-agent/docs/REALHARD6-AND-3D-TO-2D-CAD-BLUEPRINT-20261127.md) · [蓝图总纲](research/distill-3d-to-2d-cad-blueprint-20261127/README.md) · [01 · 384K 训练与 256K 沙盒](research/distill-3d-to-2d-cad-blueprint-20261127/01-sandbox-context-spec.md) · [02 · 工业 CAD 跃迁](research/distill-3d-to-2d-cad-blueprint-20261127/02-cad-capability-plan.md) · [03 · 高精 2D 与四阶段配比](research/distill-3d-to-2d-cad-blueprint-20261127/03-2d-capability-and-mixing-plan.md) |
| **SFT 后强化学习、Opus 5.5 去杂糅收敛与同源防刷分总览** | [**Opus 5.5 联合去杂糅与终极收敛蓝图**](research/3d-agent-rl-opus-review-and-consolidation-20261127/README.md) · [**可执行工程计划书（Option 2 对齐）**](3d-animation-agent/docs/plans/2026-11-27-post-sft-repair-rl-and-rft-plan.md) · [RL 全景调研 v3.0](research/3d-agent-post-sft-rl-survey-20261127/README.md) · [31 大踩坑避坑手册](research/visual-3d-agent-rl-pitfalls-and-lab-lessons-20261127/README.md) · [2026 H2 大厂技术博客专题](research/frontier-labs-agentic-rl-blogs-2026h2/README.md) |
| 全部研究与阅读笔记 | [117 份研究文档与统计附件](research/README.md) |
| 数据守则、Frontier v3.0 规格、三轨交付规格、版本对照清单、`realhard6`、Canary-12、RL 计划与分类树 | [35 份工程文档与分类配置](3d-animation-agent/docs/README.md) |
| 训练、评测、失败原因与阶段整合实验报告 | [34 份实验报告](3d-animation-agent/reports/README.md) |
| 早期方案的完整历史原文 | [5 份历史笔记](history/README.md) |

## 目录分工

研究笔记在 `research/`，3D 工程方案、配置和实验报告在 `3d-animation-agent/`，来源与论文索引在 `catalog/`，早期笔记在 `history/`。两人共同进行的 NSP 实验集中在 `nsp-exp/`，每轮的问题、对话、决定和结果由[轮次索引](nsp-exp/rounds/README.md)串起来。

## 推荐阅读路线

1. **Revision 3 / Option 2 唯一权威战略（2026-11-28 定版）**：[**4 模型无尘室独立裁决**](research/xhs-384k-to-200k-data-adaptation-20261127/CLEANROOM-4MODEL-VERDICT-384K-TRAIN-256K-SERVE.md) → [**Option 2 CAD/2D 数据、独立评估与混训配比总蓝图**](research/xhs-384k-to-200k-data-adaptation-20261127/OPTION2-CAD-2D-DATA-EVAL-MIX-MASTER-PLAN.md) → [**全工作区版本差异与改动对照清单**](3d-animation-agent/docs/OPTION2-VERSION-DIFF-AND-CHANGE-CHECKLIST.md) → [XHS Option 2 统一标准规范](3d-animation-agent/docs/XHS-UNIFIED-SFT-STANDARD.md) → [Rev 1/2 历史方案归档](research/xhs-384k-to-200k-data-adaptation-20261127/archive/README.md)。
2. **`realhard6` 四方真高难盲测尸检与 3D $\to$ 工业 CAD / 高精 2D 跃迁**：[**`realhard6` 尸检与跨轨总方案档案**](3d-animation-agent/docs/REALHARD6-AND-3D-TO-2D-CAD-BLUEPRINT-20261127.md) → [02 · 工业 CAD 跃迁蓝图](research/distill-3d-to-2d-cad-blueprint-20261127/02-cad-capability-plan.md) → [03 · 高精 2D 与四阶段配比](research/distill-3d-to-2d-cad-blueprint-20261127/03-2d-capability-and-mixing-plan.md) → [三轨顶级交付产物规格 v2.1](3d-animation-agent/docs/THREE-TRACK-DELIVERABLE-SPEC.md) → [2D/CAD Canary-12 与 AGY 盲测复盘（含勘误）](3d-animation-agent/docs/CANARY-12-AND-AGY-PROBE-REPORT-20261127.md)。
3. **SFT 之后的强化学习、Opus 5.5 去杂糅收敛与视觉防刷分避坑（2026-11-27 重磅新增）**：[3DCodeFactory 精读（§6 留白起点）](research/arxiv-2611.28783/README.md) → [**主审 × Claude Opus 5.5 联合去杂糅与终极收敛蓝图（工程落地首选）**](research/3d-agent-rl-opus-review-and-consolidation-20261127/README.md) → [**单模型三轨 Repair-RL 与 384K RFT 计划书**](3d-animation-agent/docs/plans/2026-11-27-post-sft-repair-rl-and-rft-plan.md) → [SFT 后强化学习全景调研 v3.0](research/3d-agent-post-sft-rl-survey-20261127/README.md) → [2026 同源 31 大踩坑避坑大全](research/visual-3d-agent-rl-pitfalls-and-lab-lessons-20261127/README.md) → [2026 H2 八大前沿实验室技术博客专题](research/frontier-labs-agentic-rl-blogs-2026h2/README.md)。
4. **理解动画质量与验收**：[运动、镜头和技术选型综述](research/3d-animation-methods-and-technique-selection-20261121.md) → [评估体系联合调研](research/3d-agent-evaluation-system-20261122/README.md)。
5. **理解数据与早期 SFT 训练复盘**：[3DCodeVerse 精读](research/arxiv-2610.22341/README.md) → [单轮 vs 长程多轮对照复盘](3d-animation-agent/reports/oneshot-vs-longhorizon-3dcodefactory-20261126/REPORT.md) → [多轮 Agent SFT 文献与经验](research/agent-sft-lessons-and-data-recipes-20261125/README.md) → [首版训练失败复盘](research/3d-agent-round1-failure-retrospective-and-round2-audit-20261125/README.md)。
6. **探索学生中心纠偏与自蒸馏桥接**：[DAgger 精读](research/arxiv-2605.12913/README.md) → [Finetuning with Sampling 精读](research/arxiv-2610.02140/README.md) → [SDFT 在线自蒸馏精读](research/arxiv-2601.19897/README.md) → [本地 CoT / NLL 实验](3d-animation-agent/reports/student-cot-projection-exp-20261125-001/REPORT.md)。

## 工程速查

- [造数手册与能力边界](3d-animation-agent/docs/DATA-PLAYBOOK.md)
- [全链路参数与避坑规范](3d-animation-agent/docs/STANDARD-PARAMS.md)
- [Eval v3 评测与历史重评报告](3d-animation-agent/reports/eval-v3-devtest-v2-20261125-001/REPORT.md)
- [3D / CAD 基准与公开数据](research/3d-and-cad-benchmarks-datasets-27b-boundaries-20261125/README.md)
- [OpenAI / Anthropic 技术分享阅读](research/3d-agent-openai-anthropic-reading-notes-20261121.md)

## 如何理解这些记录

这是按成文时点保留的研究资料集。论文报告的数字、本地实验结果、待验证建议分别看待；旧笔记里的“当前”“下一步”不代表此刻状态。部分文档来自 AI 辅助调研与并发子智能体全文+附录精读，阅读状态和已有边界保留在原文中。

仓库保留原有相对目录，方便从研究结论追到工程方案和实验报告。3D 研究笔记使用环境路径占位符，原始会话、运行日志、凭据、模型、训练数据、论文全文 HTML/PDF 和第三方源码快照未收录。未发布附件已明确标注，上游论文与代码使用公开链接。NSP 八卡实验目录随附正式训练所用的四份 JSONL。[NSP 语料压缩包](nsp-exp/h100-round3-corpora.tar.gz)

详见 [整理与来源说明](PROVENANCE.md)、[文档来源清单](catalog/import-manifest.json) 与 [论文引用索引](catalog/papers.json)。

## 后续积累

新增论文时记录原文链接、版本、核心问题、方法、实验口径、局限和项目启发；明确区分“已精读”“综述引用”“待核验”。新增实验时保留日期、设置、分母、对照与结论边界，再更新相应目录和 paper list。
