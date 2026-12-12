# 3D Animation Research Notes

面向 **代码驱动的 3D 场景与动画（Blender `bpy` / Three.js）、2D 多文件交互动画、CadQuery 参数化工业装配** 的多模态 Agent 后训练研究档案库：沉淀从长上下文 SFT、数据清洗与质量门禁、RSI 红蓝闭环到 Post-SFT 强化学习（RLVR / LoRA-MoE / OPD）的论文精读、架构蓝图与受控实验记录。

> **配套代码仓与主页**
> - **评测沙箱与视觉返修飞轮**：[`agentic-3d-bench`](https://github.com/ZhuojuLi/agentic-3d-bench)（Three.js r180 + Blender Cycles 加固沙箱、主动多机位裁判 v2、RFT/DPO 数据飞轮）
> - **后训练四环 RSI 与编排控制面**：[`posttrain-rsi-ops`](https://github.com/ZhuojuLi/posttrain-rsi-ops)（训前门禁、0-GPU 选点、同口径盲审与 `agentfork` 护栏）
> - **Agentic RL 理论与轻量 PyTorch 靶场**：[`AgenticRL-Guide`](https://github.com/ZhuojuLi/AgenticRL-Guide)
> - **个人工程主页**：[zhuojuli.github.io](https://zhuojuli.github.io/)

最近更新：**2026-12-12** · 收录 **158 份研究文档**、**42 篇论文单篇精读**、**35 份工程规格**、**34 份实验报告**。

---

## 精选入口（首次阅读先看这 5 处）

| 方向 | 核心看点 | 主入口 |
| --- | --- | --- |
| **1. 受控实验与训练定案** | `256K + HCPF-Lite` 全参 SFT 对照 `384K`、10% 通用锚点零增量包防遗忘、`core20` 超时根因 | [**24 小时三大核心决策报告（Exp #1–#3）**](3d-animation-agent/reports/exp-24h-20261129/REPORT.md) · [result.json](3d-animation-agent/reports/exp-24h-20261129/result.json) · [9B Loss 加权 A/B](3d-animation-agent/reports/exp-9b-loss-weight-gpu38-20261129/REPORT.md) |
| **2. Post-SFT RL 与 `Qwen4-35B-A3B` 迁移** | 2026 H2 强化学习全景（Rubric/VLM 防刷分、低秩 LoRA/OPD 抗遗忘、十大 RL 框架）与 MoE Zero-SFT 蓝图（11 份报告） | [**Qwen4 迁移执行蓝图**](research/post-sft-rl-h2-2026-20261205/QWEN4_MIGRATION_BLUEPRINT.md) · [**27B 总纲**](research/post-sft-rl-h2-2026-20261205/README.md) |
| **3. 3D SFT 数据质量评测与自主清理 Agent** | `data_v4_pbr` 十大隐蔽毒药取证、GAIR-NLP `DataEvolve`/`ProX`/`MED` 深拆与 `3D-Darwin` 四级漏斗规格（8 份报告） | [**总纲与复刻裁决**](research/3d-sft-data-cleaning-agent-20261207/README.md) · [`rsi/data_evolve_3d/` 规格](research/3d-sft-data-cleaning-agent-20261207/05_replicable_3d_data_evolve_agent_spec.md) |
| **4. RSI 蓝队评测与基准演化** | 三大造题陷阱与本机 32 题元审计、无标注门禁、双区制 IRT 状态机与 `rsi/bench_factory/` 四红线规格（6 份报告） | [**总纲与工程裁决**](research/blue-team-benchmark-evolution-20261207/README.md) · [`rsi/bench_factory/` 规格](research/blue-team-benchmark-evolution-20261207/04_minimal_blue_team_architecture_spec.md) |
| **5. 论文精读与实战避坑** | 42 篇单篇精读索引与同源文献提炼的工程避坑清单 | [**Paper List（42 篇）**](PAPERS.md) · [**经验导读（LESSONS）**](LESSONS.md) |

---

## 核心专题与完整目录

### A. 2026-12 前沿 RSI、数据清理与 Post-SFT RL 专题

- **2026-H2 Agent 评测冷启动、多轮后训练数据合成与四维 RSI 全景调研（2026-12-12，6 份交叉核验报告）**：[**总纲与九条实证裁决**](research/agent-posttrain-data-and-eval-2026h2-20261212/README.md)
  - 分册：[01 · 34 项 Agent 基准与统一 Harness 一手核验](research/agent-posttrain-data-and-eval-2026h2-20261212/01_benchmarks_and_harness_verification.md) · [02 · Coding/Terminal Agent 数据与 MoE+QSA RL](research/agent-posttrain-data-and-eval-2026h2-20261212/02_coding_terminal_agent_data_2026h2.md) · [03 · Tool/MCP/`pass^k`/办公与多轮视觉文档数据](research/agent-posttrain-data-and-eval-2026h2-20261212/03_tool_policy_and_work_agent_data_2026h2.md) · [04 · `RedRSI-Serve` / RAI Studio / `AlphaEvolve` 与推理基建 RSI](research/agent-posttrain-data-and-eval-2026h2-20261212/04_redrsi_serve_and_infra_rsi_2026h2.md) · [05 · `RRSI` / `ModularRSI` / 脚手架与模型共进化 RSI](research/agent-posttrain-data-and-eval-2026h2-20261212/05_harness_rsi_rrsi_modularrsi_2026h2.md)

- **跨领域后训练数据自动化闭环、2026 H2 三轴通用能力分桶与 `+52.5pt` 扩量验收（2026-12-10，4 份报告）**：[**总纲与七条实证裁决**](research/posttrain-closed-loop-and-3axis-taxonomy-20261210/README.md)
  - 分册：[01 · 2026 H2 跨榜三轴多标签能力分桶与零漂移实证](research/posttrain-closed-loop-and-3axis-taxonomy-20261210/01_2026h2_3axis_capability_taxonomy_and_drift_elimination.md) · [02 · 数据闭环五大深坑取证与双向思考预算治理](research/posttrain-closed-loop-and-3axis-taxonomy-20261210/02_five_data_pipeline_traps_and_ppl_forensics.md) · [03 · 可执行 `assert` 四源扩量与 `+52.5pt` 独立验收复盘](research/posttrain-closed-loop-and-3axis-taxonomy-20261210/03_exec_assert_4source_scaling_and_50pt_acceptance.md)
- **全模型答错（Negative Zero-Variance）难题的验证导向回收与 SFT 合成（2026-12-09/10，5 份报告）**：[**总纲与六条工程裁决**](research/all-wrong-problem-recovery-20261209/README.md)
  - 分册：[01 · 文献核验与机制盲区深拆](research/all-wrong-problem-recovery-20261209/01_literature_verification_and_gap_analysis.md) · [02 · 本地双错池（249 + 884）实证尸检](research/all-wrong-problem-recovery-20261209/02_local_all_wrong_pool_forensics.md) · [03 · 工程落地流程、7 道硬门控与 30 题对照实验规格](research/all-wrong-problem-recovery-20261209/03_recovery_pipeline_gates_and_pilot_spec.md) · [**04 · 30 题受控 A/B 实测结果与四层零痕迹门禁**](research/all-wrong-problem-recovery-20261209/04_empirical_arm_a_vs_b_and_4layer_hygiene_results.md)
- **RSI 蓝队评测与基准演化（2026-12-07，6 份报告）**：[**总纲与工程裁决**](research/blue-team-benchmark-evolution-20261207/README.md)
  - 分册：[01 · 三大陷阱与本机 32 题元审计](research/blue-team-benchmark-evolution-20261207/01_local_eval_forensics_and_three_traps.md) · [02 · 四条造数范式源码深拆](research/blue-team-benchmark-evolution-20261207/02_four_synthesis_paradigms_deep_dive.md) · [03 · 无标注门禁与双区制 IRT 状态机](research/blue-team-benchmark-evolution-20261207/03_meta_eval_gates_and_irt_lifecycle.md) · [04 · `rsi/bench_factory/` 极简规格](research/blue-team-benchmark-evolution-20261207/04_minimal_blue_team_architecture_spec.md) · [05 · 41 篇论文与 21 仓索引](research/blue-team-benchmark-evolution-20261207/05_local_papers_and_repos_archive.md)
- **3D SFT 数据质量与自主清理 Agent（2026-12-07，8 份报告）**：[**总纲与复刻裁决**](research/3d-sft-data-cleaning-agent-20261207/README.md)
  - 分册：[00 · GAIR 核查与开源盘点](research/3d-sft-data-cleaning-agent-20261207/00_gair_factcheck_and_opensource_inventory.md) · [01 · 本地 3D 病理与 QA 缺口](research/3d-sft-data-cleaning-agent-20261207/01_local_3d_data_pathology_and_qa_gaps.md) · [02 · GAIR 数据 Agent 深拆](research/3d-sft-data-cleaning-agent-20261207/02_gair_nlp_data_agents_deep_dive.md) · [03 · 前沿清理体系横评](research/3d-sft-data-cleaning-agent-20261207/03_frontier_data_cleaning_agents_2025_2026.md) · [04 · 3D 评估漏斗与轮级手术](research/3d-sft-data-cleaning-agent-20261207/04_3d_trajectory_quality_metric_and_surgical_cleaning.md) · [05 · `rsi/data_evolve_3d/` 规格](research/3d-sft-data-cleaning-agent-20261207/05_replicable_3d_data_evolve_agent_spec.md) · [06 · 48 篇论文与 13 仓索引](research/3d-sft-data-cleaning-agent-20261207/06_local_papers_and_repos_archive.md)
- **2026 H2 Post-SFT RL 全景与 `Qwen4-35B-A3B` 迁移（2026-12-05，11 份报告）**：[**Qwen4 迁移执行蓝图**](research/post-sft-rl-h2-2026-20261205/QWEN4_MIGRATION_BLUEPRINT.md) · [**27B 总纲**](research/post-sft-rl-h2-2026-20261205/README.md)
  - 分册：[00 · 基线核查](research/post-sft-rl-h2-2026-20261205/00_baseline_factcheck.md) · [01 · 内部 SFT 瓶颈](research/post-sft-rl-h2-2026-20261205/01_internal_sft_bottlenecks.md) · [02 · Rubric/VLM RL](research/post-sft-rl-h2-2026-20261205/02_rubric_vlm_rl_h2_2026.md) · [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) · [04 · 多轮 3D Agent RL](research/post-sft-rl-h2-2026-20261205/04_multiturn_visual_3d_agent_rl_h2_2026.md) · [05 · RL 框架选型](research/post-sft-rl-h2-2026-20261205/05_rl_infra_frameworks_h2_2026.md) · [06 · Qwen4 本地规格与差距](research/post-sft-rl-h2-2026-20261205/06_qwen4_local_spec_and_delta.md) · [07 · Qwen4 MoE RL/抗遗忘](research/post-sft-rl-h2-2026-20261205/07_qwen4_moe_rl_lora_antiforgetting.md) · [08 · Qwen4 RL 基建与 SGLang](research/post-sft-rl-h2-2026-20261205/08_qwen4_rl_infra_sglang_vs_vllm.md)
- **RSIGym 深拆、SFT 后 CoT 控长与 SII/GAIR RSI 精读（2026-12-03）**：
  - [**RSIGym 与 CoT 控长总览**](research/rsigym-and-post-sft-cot-length-control-20261203/README.md) · [01 · RSIGym 深拆](research/rsigym-and-post-sft-cot-length-control-20261203/01-rsigym-deep-dive.md) · [02 · 2026 H2 CoT 控长全景](research/rsigym-and-post-sft-cot-length-control-20261203/02-post-sft-cot-length-control-2026h2.md)
  - [**SII / GAIR-NLP RSI 精读（`801-30B`）**](research/sii-801-30b-rsi-2026/README.md) · [**Red-Blue 后训练 RSI 闭环知识库**](research/red-blue-post-training-rsi-flywheel-2026h2.md)

### B. 3D → 2D / 工业 CAD 跃迁、长上下文定案与 Repair-RL（2026-11）

<details>
<summary>展开查看 2026-11 核心战略定案、Frontier v3.0 规格、<code>realhard6</code> 尸检与 RL 收敛蓝图</summary>

1. **Revision 3 / Option 2 长上下文训练定案（2026-11-28）**：[**4 模型无尘室独立裁决**](research/xhs-384k-to-200k-data-adaptation-20261127/CLEANROOM-4MODEL-VERDICT-384K-TRAIN-256K-SERVE.md) · [**Option 2 CAD/2D 数据、独立评估与混训配比总蓝图**](research/xhs-384k-to-200k-data-adaptation-20261127/OPTION2-CAD-2D-DATA-EVAL-MIX-MASTER-PLAN.md) · [**全工作区版本差异与改动对照清单**](3d-animation-agent/docs/OPTION2-VERSION-DIFF-AND-CHANGE-CHECKLIST.md) · [XHS Option 2 统一训练标准](3d-animation-agent/docs/XHS-UNIFIED-SFT-STANDARD.md) · [Rev 1/2 历史归档索引](research/xhs-384k-to-200k-data-adaptation-20261127/archive/README.md)
2. **Frontier v3.0 2D & CAD 出题规格与分类树（2026-11-28）**：[**出题与反作弊验收规格**](3d-animation-agent/docs/FRONTIER-2D-CAD-TASK-DESIGN-V3.md) · [CadQuery-Tree v3.0](3d-animation-agent/configs/taxonomies/cadquery_tree_v3_0.json) · [Anim2D-Tree v3.0](3d-animation-agent/configs/taxonomies/anim2d_tree_v3_0.json)
3. **`realhard6` 盲测尸检与 3D → 工业 CAD / 高精 2D 跃迁（2026-11-28）**：[**跨轨总方案档案**](3d-animation-agent/docs/REALHARD6-AND-3D-TO-2D-CAD-BLUEPRINT-20261127.md) · [蓝图总纲](research/distill-3d-to-2d-cad-blueprint-20261127/README.md) · [01 · 384K 训练与 256K 沙盒](research/distill-3d-to-2d-cad-blueprint-20261127/01-sandbox-context-spec.md) · [02 · 工业 CAD 跃迁](research/distill-3d-to-2d-cad-blueprint-20261127/02-cad-capability-plan.md) · [03 · 高精 2D 与四阶段配比](research/distill-3d-to-2d-cad-blueprint-20261127/03-2d-capability-and-mixing-plan.md) · [三轨交付规格 v2.1](3d-animation-agent/docs/THREE-TRACK-DELIVERABLE-SPEC.md) · [Canary-12 与 AGY 盲测复盘](3d-animation-agent/docs/CANARY-12-AND-AGY-PROBE-REPORT-20261127.md)
4. **SFT 后 Repair-RL、Opus 5.5 去杂糅收敛与防刷分（2026-11-27）**：[3DCodeFactory 精读](research/arxiv-2611.28783/README.md) · [**Opus 5.5 联合去杂糅与终极收敛蓝图**](research/3d-agent-rl-opus-review-and-consolidation-20261127/README.md) · [**可执行工程计划书**](3d-animation-agent/docs/plans/2026-11-27-post-sft-repair-rl-and-rft-plan.md) · [RL 全景调研 v3.0](research/3d-agent-post-sft-rl-survey-20261127/README.md) · [31 大踩坑避坑手册](research/visual-3d-agent-rl-pitfalls-and-lab-lessons-20261127/README.md) · [2026 H2 大厂技术博客专题](research/frontier-labs-agentic-rl-blogs-2026h2/README.md)
5. **动画质量、早期 SFT 复盘与学生中心纠偏**：[运动、镜头与技术选型综述](research/3d-animation-methods-and-technique-selection-20261121.md) · [评估体系联合调研](research/3d-agent-evaluation-system-20261122/README.md) · [3DCodeVerse 精读](research/arxiv-2610.22341/README.md) · [单轮 vs 长程多轮复盘](3d-animation-agent/reports/oneshot-vs-longhorizon-3dcodefactory-20261126/REPORT.md) · [多轮 Agent SFT 经验](research/agent-sft-lessons-and-data-recipes-20261125/README.md) · [首版训练失败复盘](research/3d-agent-round1-failure-retrospective-and-round2-audit-20261125/README.md) · [DAgger](research/arxiv-2605.12913/README.md) · [Finetuning with Sampling](research/arxiv-2610.02140/README.md) · [SDFT](research/arxiv-2601.19897/README.md) · [本地 CoT/NLL 实验](3d-animation-agent/reports/student-cot-projection-exp-20261125-001/REPORT.md)

</details>

### C. 全量索引与工程速查

| 分类 | 入口 |
| --- | --- |
| 全部研究文档与统计附件 | [research/README.md（158 份）](research/README.md) |
| 工程规格、数据守则与分类树 | [3d-animation-agent/docs/README.md（35 份）](3d-animation-agent/docs/README.md) · [造数手册](3d-animation-agent/docs/DATA-PLAYBOOK.md) · [全链路参数规范](3d-animation-agent/docs/STANDARD-PARAMS.md) |
| 训练、评测与失败归因实验报告 | [3d-animation-agent/reports/README.md（34 份）](3d-animation-agent/reports/README.md) · [Eval v3 重评报告](3d-animation-agent/reports/eval-v3-devtest-v2-20261125-001/REPORT.md) |
| 基准、公开数据与大厂阅读笔记 | [3D/CAD 基准与 27B 边界](research/3d-and-cad-benchmarks-datasets-27b-boundaries-20261125/README.md) · [OpenAI / Anthropic 分享阅读](research/3d-agent-openai-anthropic-reading-notes-20261121.md) |
| 早期历史原文与来源清册 | [history/README.md（5 份）](history/README.md) · [PROVENANCE.md](PROVENANCE.md) · [import-manifest.json](catalog/import-manifest.json) · [papers.json](catalog/papers.json) |

### D. 独立协作实验区（`nsp-exp/`）

两人协作推进的 NSP（Next-Step Prediction）实验独立存放于 `nsp-exp/`，与上述 3D/CAD 后训练资料解耦：第 01 轮八卡实验已完成（保留历史时 `v2` 每次尝试比 ReDiST 少生成 `24.3%` token，`v2` 与强 Raw 各 `0/672` 次成功显式提交），第 02 轮讨论中。
- 入口：[**按轮次接手**](nsp-exp/rounds/README.md) · [协作规范](nsp-exp/COLLABORATION.md) · [第一轮结果](nsp-exp/RESULTS.md) · [第二轮讨论](nsp-exp/rounds/02-follow-up/README.md) · [NSP 语料压缩包](nsp-exp/h100-round3-corpora.tar.gz)

---

## 目录结构与阅读边界

```text
3d-animation-research-notes/
├── README.md                 # 总导览与精选入口
├── PAPERS.md / LESSONS.md    # 42 篇论文单篇精读索引 & 实战避坑导读
├── research/                 # 158 份专题调研、文献深拆与架构蓝图
├── 3d-animation-agent/       # 工程规格（docs/）、分类树（configs/）与实验报告（reports/）
├── catalog/                  # 来源清单（import-manifest.json）与论文引用表（papers.json）
├── history/                  # 早期方案历史原文（5 份）
└── nsp-exp/                  # 独立双人 NSP 协作实验（按轮次组织）
```

- **时点与口径说明**：本仓库按成文时点保留研究与实验档案；论文数字、本地实验结果与待验证建议分开看待，旧文档中的“当前 / 下一步”不代表此刻状态。
- **公开与脱敏边界**：路径统一使用占位符，不包含原始会话、运行日志、凭据、模型权重、私有训练数据或论文原文 PDF/HTML 副本。详见 [PROVENANCE.md](PROVENANCE.md)。

## License

Apache-2.0（见 [LICENSE](LICENSE)）。
