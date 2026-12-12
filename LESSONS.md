# 经验导读

以下要点从已有笔记中提炼，每条链接回原始研究或实验报告。它们适用于项目已记录的设置，具体参数与数字以对应文档为准。

## 1. 交付验收要在干净环境重跑

原目录能打开页面，不足以证明交付物完整。HTML 可能仍依赖留在工作区的 bundle、资源或服务。验收离线单文件时，复制到空目录冷加载，检查外部请求，再核对画面与状态。

来源：[旧 dev 交付失败诊断](3d-animation-agent/reports/round2-line-a-eval-20261124-001/old-dev-failure-diagnosis.md)、[首版失败复盘](research/3d-agent-round1-failure-retrospective-and-round2-audit-20261125/README.md)。

## 2. 可运行、机制正确和画面可读分别验证

程序执行成功不能代替动画质量。运动轨迹、接触与支撑、事件时序、主体可见性、镜头意图和美观度需要不同证据。技术规则与视觉判断分别报告，并保留失败样本和各自分母。

来源：[动画方法综述](research/3d-animation-methods-and-technique-selection-20261121.md)、[评估体系](research/3d-agent-evaluation-system-20261122/README.md)、[Eval v3](3d-animation-agent/reports/eval-v3-devtest-v2-20261125-001/REPORT.md)。

## 3. 修复数据必须真的包含缺陷

标成 repair 的任务可能只是健康场景检查。造数要覆盖真实缺陷、局部编辑、健康对照和从零生成，记录修复前后的证据；健康对照同时教会模型什么时候应该停止修改。

来源：[数据构造复盘](research/3d-agent-data-construction-retrospective-20261123/README.md)、[造数手册](3d-animation-agent/docs/DATA-PLAYBOOK.md)。

## 4. 训练轨迹需要保留真实请求上下文

仅从终端输出重建轨迹会遗漏 system、工具 schema、图片、历史思考或压缩边界。采集、转写、训练模板和推理协议需要对齐；转换后还要检查实际 tokenizer 渲染与监督位置。

来源：[采集来源审计](3d-animation-agent/reports/harness-data-provenance-20261124-001/REPORT.md)、[数据转换报告](3d-animation-agent/reports/sft-conversion-20261123-001/REPORT.md)、[参数规范](3d-animation-agent/docs/STANDARD-PARAMS.md)。

## 5. 配比要看监督与更新，不能只数记录

短单轮和长多轮混合时，记录数、输入 token、有效监督位置、权重和 loss reduction 会给出不同的“占比”。先把这几本账算清，再看批量、裁剪、重复曝光和分轨验证，才能解释某类行为为什么没学到。

来源：[配比与监督权重](research/3d-agent-sft-mix-loss-20261123/README.md)、[Packing 与并行效率](research/3d-agent-training-efficiency-packing-parallelism-20261124/README.md)。

## 6. 把及时收尾纳入能力定义

有些失败发生在已经通过检查之后：模型继续截图、微调和重验，最后超时。采集需要明确完成条件、轮数预算与自然结束标记；训练数据也应包含验通后交付、健康场景不乱改的行为。

来源：[首版失败与 Round 2 审查](research/3d-agent-round1-failure-retrospective-and-round2-audit-20261125/README.md)、[多轮 SFT 文献经验](research/agent-sft-lessons-and-data-recipes-20261125/README.md)。

## 7. 教师写得更精炼，不一定更适合学生

跨模型改写思考链可能改变文体与 token 分布。NLL 可以辅助诊断这种变化，但 NLL 下降本身不能证明任务能力改善或没有遗忘。最终仍需训练后在留出任务与通用能力上做对照。

来源：[CoT 压缩问题](3d-animation-agent/reports/student-cot-projection-exp-20261125-001/COT-PRUNE-OFFPOLICY-ISSUE.md)、[NLL / 投影实验](3d-animation-agent/reports/student-cot-projection-exp-20261125-001/REPORT.md)、[Finetuning with Sampling](research/arxiv-2610.02140/README.md)。

## 8. 越过单轮简单脚本天花板：面向多文件复杂工程与原生参数同构

强基座（如 `Qwen3.8-27B`）已具备可观的单轮短代码生成基线，继续堆砌单文件玩具题几乎不提升复杂工程与审美上限，甚至会干扰长程多轮工具习惯。高收益蒸馏应聚焦：多模块工程组织（前端 ES6 多文件 + 本地静态服务、CAD 参数+零件+装配分模块与 `STEP` 零干涉验证）、保留原生 `auto-compact` 分段与第一人称 `<think>`、对坏轮仅置二值 `"loss": False` 保留纠错闭环，并遵循“不传多余定制参数、训推工具面与默认档位原生同构”原则。

来源：[三轨顶级交付规格 v2.0](3d-animation-agent/docs/THREE-TRACK-DELIVERABLE-SPEC.md)、[2026 样本学习与 v2.0 分类树](research/cad-2d-sample-study-and-taxonomy-v2-20261126/README.md)、[全链路管线对齐联合审核](research/three-track-pipeline-alignment-audit-20261126/README.md)、[单轮 vs 长程多轮证据](3d-animation-agent/reports/oneshot-vs-longhorizon-3dcodefactory-20261126/REPORT.md)。

## 9. SFT 之后的强化学习：严禁多机制叠床架屋，走“单模型三轨等权 Repair-RL（≤64K）→ 全长 384K RFT 回灌”

1. **去杂糅数学红线（同一优势张量只留唯一 `PhyCAD HBA` 骨架）**：将 `GDPO`（多指标白化求和）、`GVPM max(A,0)`（单边截断破坏零均值）、`SRaR`（轮次偏置击穿保序）与 `HBA` 叠加会直接破坏 $\lambda_L > 2\lambda_w$ 严格跨层保序与组内零均值平衡！在线奖励只保留 **确定性四层 $L \in \{0,1,2,3\}$ + $L_3$ 层内居中秩 $\tilde{A}_i \in [-1, 1]$（含相对强参考帧单边退化扣分）**，token 级只做二值 `loss_mask` 绝不乘加篡改优势符号。
2. **`2×8 H800` 物理算力现实：短程 `Repair-RL` 破局，离线 `RFT` 写回 `384K` 长程能力**：在 16 卡集群上直接跑从零 `384K` 多图在线 RL 单步需 ~15 小时（物理不可行）；改为从 SFT 自身 `L1–L3` 中等瑕疵快照起步跑 `≤64K`、`≤12` 轮 `Repair-RL`（单步 `20–30 分钟`，5–6 天跑完 300 步），再用该检查点采全长 `384K` 轨迹经五维门控 + 双序 `Best-of-2` 做 1 epoch `RFT` 回灌，即可在单周周期内兼得精修深度与长程稳定性。
3. **三轨同模按题组归一化 + 轨内 Token 均值 `(1/3, 1/3, 1/3)` 等权合并**：组相对优势本就在同题 $G$ 条候选内部算，三轨绝不跨组混比；只需先在每轨内部按可训输出 token 总数做均值、再按 `(1/3, 1/3, 1/3)` 等权求和（配 `10–15%` 通用 SWE 回放 + `low-var KL` $\beta=0.01$），防止 3D 长轨迹吞没 CAD 短轨迹梯度；仅当某轨连续两次评测倒退 `>2 pp` 时才解锁单轨 LoRA + `OPD` 备选。

来源：[主审 × Claude Opus 5.5 联合去杂糅与终极收敛蓝图](research/3d-agent-rl-opus-review-and-consolidation-20261127/README.md)、[Opus 5.5 独立审查报告](research/3d-agent-rl-opus-review-and-consolidation-20261127/opus-review.md)、[SFT 后强化学习全景调研 v3.0](research/3d-agent-post-sft-rl-survey-20261127/README.md)、[2026 同源 31 大踩坑避坑大全](research/visual-3d-agent-rl-pitfalls-and-lab-lessons-20261127/README.md)。

## 10. 视觉与几何验证器铁律：先补 4 处脚本硬漏洞，在线异族判秩，本地 27B 仅作影子共谋监控

1. **开 RL 前必须封死现行检查器的 4 处可刷分漏洞**：① `verify_xhs_output.cjs` 须用 `page.clock.install()` 冻结自转时钟并仅截 `<canvas>` 测 `MAD`（防自转或弹 HTML 框骗过交互检查）；② `cad_inspect.py` 中 `BRepAlgoAPI_Common.IsDone()=False` 必须判为干涉失败（防造病态几何绕过零干涉检查），且在线先跑 `--no-render` 秒级短路；③ `check_2d_v2.mjs` 须补普通 HTML 文本重叠与剥离伪装 `overflow: hidden` 检查；④ `threejs_rubric_judge.py` 须对齐 `11-26` 小红书多文件 `http.server` 契约。
2. **防同源自我共谋（Self-Judge Collusion）**：静态相关性高（`r=0.838`）不代表抗得住几百步对抗性 RL，且本地自托管 `27B` 裁判在 `16×H800` 上会占走一半显卡。在线仅对 $L_3$ 幸存样本（约占 30%–50%）调用**异族模型（如 `kimi-k3.1-pro`）**输出带前置 `"reasoning"` 的 Rubric 分并**只取层内秩**；本地 `27B` 仅作离线影子裁判监控 `27B 分 − 异族分` 漂移（`>0.15` 立即熔断回滚），正反双序成对盲评专用于离线 `Best-of-2` 与留出终审。

来源：[LEGO-Anything](research/arxiv-2609.36380/README.md)、[3DCodeEdit](research/arxiv-2610.38231/README.md)、[ManimCode](research/arxiv-2611.08294/README.md)、[AeSlides](research/arxiv-2604.22840/README.md)、[RULER](research/arxiv-2609.25270/README.md)、[InterWebCoder](research/arxiv-2610.28610/README.md)、[Anthropic 生产黑客复盘](research/arxiv-2511.18397/README.md)。

## 11. （历史过渡方案，已被第 12 条 Option 2 替代）原生 `256K` `HCPF-Lite@256K` 探索与 1 行分块 CE 补丁

> 注：本条记录的 `HCPF-Lite@256K` 切分与关闭 YaRN 策略已于 2026-11-27 晚被 4 模型独立裁决（第 12 条 **Revision 3 / Option 2**）正式废止并归档至 `archive/`；其中 **全参分块 CE `16384` + FP32 `main_grad` 省下 `22.7 GiB` 显存** 的实测机制继续沿用。

1. **拒绝非标 `200K` 中间数，确认原生 `256K`（`262,144`）为合理线上沙盒基准**。
2. **1 行修复全参分块 CE 释放 `22.7 GiB` 显存**：移除 `gdn_v3_plugin.py:213` 对 `output_layer.weight.requires_grad` 的拦截并保持 `PREC_AWARE=false`（FP32 `main_grad` 精确原地累加），在 `32×H100` 上直接解锁 `384K` 完整序列全参训练（含 `freeze_vit=false, freeze_aligner=false`）。

来源：[Rev 1/2 历史方案归档说明](research/xhs-384k-to-200k-data-adaptation-20261127/archive/README.md)、[历史 Rev 2 联合审定原文](research/xhs-384k-to-200k-data-adaptation-20261127/archive/joint-consolidation.md)、[A100 分块 CE 实测 JSON](research/xhs-384k-to-200k-data-adaptation-20261127/archive/a100-experiments/exp1_gpu1_verified_results.json)。

## 12. Revision 3 / Option 2 终局定案：全链路 `Static YaRN 1.5×` 不切分硬训 `384K` + `256K` 统一沙盒，以及 `realhard6` 反作弊尸检（2026-11-28 唯一真值）

1. **Train Long (`384K` Unsplit), Synthesize & Serve Short (`256K` Sandbox)**：4 模型独立无尘室裁决与 `32×H100` 实测（`start-full-32g-s3-v1` Step 1 `peak_alloc=61.97 GiB / peak_reserved=73.48 GiB, loss=1.0625`）证实：`Qwen3.8-27B` 仅 `6.25%` 维度使用 RoPE，开启 **`Static YaRN 1.5×`**（`max_position_embeddings=393216, factor=1.5, original_max_position_embeddings=262144`）全参 SFT 后在 `≤256K` 残余误差 `<0.5%`，且彻底消灭 `HCPF-Lite` 切分造成的 `200K–384K` Off-Policy 因果泄漏。**全链路（Stage 1–4 与 `vLLM --max-model-len 327680`）严格锁定同一套 `Static YaRN 1.5×` `config.json`**；全新造数、评测与线上沙盒统一锁定 `256K (262,144)` + `auto-compact=208000 (80%)` + `max_output=32768` + `MAX_TOOL_RESULT_TOKENS=16384`，且压缩提示词严禁写死 `/384K` 或 `/256K` 分母。
2. **封堵 `ms-swift 4.5.2` 双暗坑与统一 7 通道 PyArrow Schema**：写入自定义 `loss_scale` 会静默绕过 `IgnoreEmptyThinkLossScale`，必须把空 `<think>` 拆分为 `{"loss": False, "loss_scale": 0.0}` + 正文 `{"loss": True, "loss_scale": w_ch}`；`validation.jsonl` 强制 `loss_scale=1.0` 确保分轨 `val_loss` 无偏；全轨统一为无顶层 `tools` 键的 7 通道 Schema（`--is_binary_loss_scale false`，`[8, 20, 20, 16]` 层切分 + 2D `(tok<=393216, img<=80)` 守卫）。

## 13. 2026-11-29 24 小时三大实证修订：`256K+HCPF-Lite` 全参反杀 `384K`、零增量包 10% 通用防遗忘、以及 `core20` 超时根因证伪

1. **`256K Native + HCPF-Lite` 训练 + 推理期零样本 `Static YaRN 1.5×` 在同监督预算下全线击败直接 `384K` 训练**：在完全匹配 `40.8M` 监督 token 下，`exp1b_lora256` 比 `exp1a_lora384` 快 `22.4%`、吞吐高 `+52.6%`、峰值激活显存低 `20.25 GiB`，且统一挂载 `Static YaRN 1.5×` 评测 `val_384k`（`2.53M` token）时在 `≤256K`（`1.2743` vs `1.2826`）与 **`>256K`（`1.2916` vs `1.2996`）** 均更优，沙盒首达 `L1=2/4`（vs `0/4`）。
2. **Hybrid GDN（75% GatedDeltaNet）模型绝不用 LoRA 替代全参**：`256K` 全参 SFT（`optimizer_cpu_offload=true`）仅比同长度 LoRA 慢 `7.8%`（仍比 `384K` LoRA 快 `16.4%`），但因能更新 `A_log / dt_bias / conv1d` 等线性递归核心状态，验证集 NLL 降幅多出 **`+40%`**（`1.2325` vs `1.2882`），`>256K` 动作 token 降幅近翻倍（`0.3368` vs `0.3586`），且显著抑制沙盒无止境 bash 循环。
3. **只看通用 NLL 会漏检“隐蔽行为遗忘”；`10%` 五域通用塞尾隙 packing 零增量包救回（但必须卡死 `coding` 源 `<think>` 长度）**：3 组 `0%` 通用模型通用 NLL 均低于基线，但 40 题 Live 生成全线暴跌（`agent_swe_tool` 全部塌缩至 `0/8`）。将 `10%` 五域通用塞进 `256K` 尾隙（`533` pack 零增量，`GatedDeltaNet` 已静态验明透传 `cu_seqlens` 严格跨文档隔离），保留 `99.6%` 3D NLL 收益（`1.2332` vs `1.2325`）并将 Live 通用拉升至 **`77.5%`**（`agent_swe_tool 100%`、`math_stem 100%`、`general_qa 95%`）。同时抓出 `coding` 锚点源平均 `<think>` 高达 `37,462` 字符导致截断的暗坑——27B 生产必须对 `coding`/`structured_json` 锚点 `<think>` 设 `≤2K` token 上限。
4. **Frontier v3.0 瓶颈在教师良率而非 27B 消化能力；`reasoning_effort=medium` 无法治愈 `core20` 超时**：27B Base 看 Frontier v3.0 黄金代码 NLL 仅 `0.4118`（`gt10=0.14%`），但 `kimi-k3.1-pro` Best-of-2 良率仅 `25%`（~$220–260/pass）且暴露 `cad_inspect.py` 2 处误报；健康 Chromium 沙盒复测证实 `27b_med` 虽恢复 `6.8` 次读渲染图/题与 `L2=2/4, L3+=1/4`，仍 `4/4` 撞 `2400s` 超时（单轮 `<think>` 高达 `100K` 字符），必须加 `--max-turns` 与显式收尾预算。

来源：[24 小时三大核心决策验证报告（2026-11-29）](3d-animation-agent/reports/exp-24h-20261129/REPORT.md)、[9B Loss 加权 Mini-A/B 报告](3d-animation-agent/reports/exp-9b-loss-weight-gpu38-20261129/REPORT.md)。
3. **`realhard6` 尸检与反作弊硬检教训**：纯肉眼看着色渲染图与静态零干涉无法阻止“透视分裂”（`xhs_anchor_agate_2d`）、“静态死壳假机构”（`xhs_anchor_press_cad`）与“文本喂饭公式题”（`hell6`）。真正能拉升 `Qwen3.8-27B` 跨越 `Qwen3.8-Max` 的高难轨迹，必须依赖 **CAD 解析内省（`BRepAdaptor_Surface` + `HLRBRep_Algo` 红线叠图 + `!common.IsDone()` 硬拦截 + 多相位/变参 `--probe`）** 与 **2D 统一相机投影（`projection25d.js` + `overlay_diff_2d.mjs` + `check_2d_v3.mjs` 去作弊后门 + 非 HUD 运动门禁）**。

来源：[4 模型无尘室独立裁决（Option 2）](research/xhs-384k-to-200k-data-adaptation-20261127/CLEANROOM-4MODEL-VERDICT-384K-TRAIN-256K-SERVE.md)、[Option 2 CAD/2D 与混训配比总蓝图](research/xhs-384k-to-200k-data-adaptation-20261127/OPTION2-CAD-2D-DATA-EVAL-MIX-MASTER-PLAN.md)、[`realhard6` 尸检与跨轨总方案档案](3d-animation-agent/docs/REALHARD6-AND-3D-TO-2D-CAD-BLUEPRINT-20261127.md)、[全工作区版本差异与改动对照清单](3d-animation-agent/docs/OPTION2-VERSION-DIFF-AND-CHANGE-CHECKLIST.md)。

## 14. 2026-12-10 跨领域后训练数据闭环实证铁律：三轴多标签零漂移分桶、四层剥卡门禁、二维分桶 PPL 与 `+52.5pt` 四源扩量

1. **跨榜归因必须用“独立并行多标签 + 三轴正交坐标”替代单选细类瀑布流**：单选分类在 `>50%` 多错因共存题上颠倒顺序即产生 `29.9pp–50pp` 漂移（`arXiv:2611.13140`）；改用 `C1..C6` 独立原子能力 × `学科/模态` × `M1..M4` 失效机制后，`960` 题实测顺序漂移恒为 **`0.00pp`**，且自动剥离 `M4` 疑似脏题不进合成线。
2. **双错题严禁喂答案补写 CoT（`Raw-Label` 盲检泄密率 `80%`），且 `Arm A v2` 剥离规格后必过四层 4-gram 零痕迹门禁**：仅拦“提示”二字仍会漏过 `27.6%` 的被剥离规格 4-gram 复述与 `"provided text in the prompt"` 归因幻觉；同时严禁在无 `<think>` 上下文时对裸短答案按 PPL 降权（`99,631` 条实测 `Spearman = -0.7071` 长度混淆，误伤 `95.2%` `\boxed{}` 简答题）。
3. **代码判分必须模块命名空间隔离（`__name__ = 'candidate_solution'`），扩至万级必须四源异构 + `20:55:25` 难度金字塔**：`5,479` 条科学代码包经独立验收确立黄金标尺（`Qwen3.8-Next 34.5%` vs `Kimi-3.1 85.0%` / `DeepSeek 87.0%`，`+52.5pt` 净空间，`0/500` 扰动负控误放）；`[MULTI_ASSERT_DIAG]` 全断言收集将两轮沙盒自修产率从 `57.2%` 提至 `66.8%–69.9%`，四源扩量强制题干 Embedding `<=0.85` 与归一化 AST `<=0.80`。

来源：[跨领域后训练数据闭环与三轴分桶档案](research/posttrain-closed-loop-and-3axis-taxonomy-20261210/README.md)、[双错题 30 题受控 A/B 实测结果](research/all-wrong-problem-recovery-20261209/04_empirical_arm_a_vs_b_and_4layer_hygiene_results.md)。

## 15. 2026-12-12 从单轮升级至 Agent 后训练与四维 RSI 铁律：低税冷启动、抗作弊状态沙盒、四维解耦与商用协议红线

1. **Agent 评测冷启动先按“基础设施税”分层，严防非确定性裁判盲区**：优先以 `Terminal-Bench 4.1`（66 题确定性容器）+ `tau2/tau3-Banking`（免 Docker 纯 Python `pass^k`）+ `JobBench`（2 vCPU/2 GB 轻容器）配合 `Harbor + EvalScope`（辅 `Inspect AI/OptStop` 控冗长成本）冷启动，把 KVM 重资产推迟至后期；同时切记 `JobBench` 采用 `grok-4.3` LLM-as-a-Judge 而非程序化测试，必须锁裁判版本、配 `<1%` 负对照与 `Commit-Before-Inspect` 门禁。
2. **多轮 Agent 造数与 MoE+QSA RL 防坍缩组合**：纯验证器 RL 会剧烈放大容器 Reward Hacking（`TMin`），必须串联 `HVTB` 蜜罐 + `Truthgate` 宿主机纯净重跑 + `5` 臂负对照；治理 `Qwen3.8-Flash-Next`（`~148k` 冗长）优先零在线 RL 层（轨迹级 `Stop-DPO + AC-DPO + SRFT 坏轮掩码 + Muted Distillation`，守住 `2607.09786` CoT 可监控性红线），进入稀疏 MoE+QSA 长程 RL 必须齐备 `TITO + R³ + 冻结确定性 topk + IcePop + CompactionRL 全局 1/|M| 归一化`；`SUP` 账本严禁混入 `role="tool"` 观测正文。
3. **四维 RSI 解耦（Serving $\perp$ Infra/Algorithm $\perp$ Frozen-Model Harness $\perp$ Model-Weight Data/RL）与商用协议硬红线**：演进 Harness 时锁定模型权重、评测数据/权重时锁定 Harness SHA（`Alternating Freeze`，避开 `2609.09134` 拟合争抢与 `CoEvo-RSI` 脑体失配），以 `RRSI`（Apache-2.0）重复基线噪声地板 $\delta$ + Cost Rule + `k=4` `P/C/N` 对比归因和 3 级 Serve-Cascade（静态 $\to$ 16 探针 `max|Δlogp|` 无损 $\to$ 256K 零崩溃）为首批零算力门禁；严格隔离非商用/强传染红灯池（`GAIR/OpenSWE` AGPL-3.0、`ModularRSI`/`APIGen-MT-5k` CC BY-NC、`HyperAgents`/`Vision2Web`/`SWE-CoWork` CC BY-NC-SA、`Toolathlon-Trajectories` 禁训）。

来源：[2026-H2 Agent 评测、多轮数据合成与四维 RSI 总纲](research/agent-posttrain-data-and-eval-2026h2-20261212/README.md)、[01 · 基准核验](research/agent-posttrain-data-and-eval-2026h2-20261212/01_benchmarks_and_harness_verification.md)、[02 · Coding/Terminal 数据](research/agent-posttrain-data-and-eval-2026h2-20261212/02_coding_terminal_agent_data_2026h2.md)、[03 · Tool/Office 数据](research/agent-posttrain-data-and-eval-2026h2-20261212/03_tool_policy_and_work_agent_data_2026h2.md)、[04 · 推理基建 RSI](research/agent-posttrain-data-and-eval-2026h2-20261212/04_redrsi_serve_and_infra_rsi_2026h2.md)、[05 · Harness/共进化 RSI](research/agent-posttrain-data-and-eval-2026h2-20261212/05_harness_rsi_rrsi_modularrsi_2026h2.md)。
