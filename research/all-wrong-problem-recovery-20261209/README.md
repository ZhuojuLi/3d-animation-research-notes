# 全模型答错（Negative Zero-Variance）难题的验证导向回收与 SFT 合成深度调研（2026-12-09）

> 公开整理版 · 2026-12-09（2026-12-10 收录）。保留成文时点的核验边界与结论；本机路径、内部推理端点及未收录的本地数据集/代码仓已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或标注为“本地未发布”。
>
> **调研起点**：针对两份同源初步方案（《全模型答错题目的验证导向回收与 Hint/局部修复流程》），逐篇查证 2026 下半年一手文献、实盘审计本地两套“全模型答错”硬骨头池，补齐工程盲区并形成可直接落地的流程与 30 题对照实验规格。  
> **隔离与证据声明**：严守本地工作区盲测隔离红线，零读取 `eval_pools/local_holdout_25/`；全部本地统计均来自非盲测训练/探测产物，并明确区分**已实测事实**与**待实验验证假设**。

---

## 一、核心裁决（6 条结论）

1. **初步文档的总体方向成立，但存在“白盒 Logit OPSD → 黑盒 API 合成”的关键机制跨层错配**：
   - 初稿引用的 **RSTG**（[arXiv:2608.00782](https://arxiv.org/abs/2608.00782)）、**PS-OPSD**（[arXiv:2608.01589](https://arxiv.org/abs/2608.01589)）、**Critique-Conditioned OPSD / CCSD**（[arXiv:2610.13744](https://arxiv.org/abs/2610.13744)）、**SSR / Steer, Don't Tell**（[arXiv:2611.00796](https://arxiv.org/abs/2611.00796)）和 **SD-Zero**（[arXiv:2604.12002](https://arxiv.org/abs/2604.12002)），原论文**全部基于白盒 token 级 KL 蒸馏（OPSD）或 RL+OPD**（学生只看题面做 rollout，教师在后台看特权信息打分）。
   - 在当前基于 API 的纯 SFT 生产流（`Qwen3.8-Flash-Next` / `Kimi-K3.1-Pro` / `DeepSeek-v4.1-flash`）中，若将“特权提示/修复方向”直接塞进生成器 prompt 产字后再删掉 prompt 入训，必然引入 **Exposure Bias（`PSP`, [arXiv:2609.29051](https://arxiv.org/abs/2609.29051)：“无信息却过度自信”）**、**Long-CoT 快捷方式退化（`Purified OPSD`, [arXiv:2607.02234](https://arxiv.org/abs/2607.02234)）** 与 **隐蔽 Hint 依赖不显式写进思维链（[arXiv:2505.05410](https://arxiv.org/abs/2505.05410)）**。
   - 因此 **不能仅靠“去掉 Hint 词”的字符串清洗**，必须增加 **SRCL 分布内盲审重写**（[arXiv:2609.30652](https://arxiv.org/abs/2609.30652)）、**新增常数溯源检查** 与 **跨家族无跳步验证**。

2. **本地实盘审计证明：现有“双错池”中 30%–60% 根本不是“推理难题”，严禁直接送去做答案条件化合成**：
   - **池 A（`scicode-validation-probe` `${SHARED_DATA}/scicode-validation-probe/ds1017_sft_final/FINAL_SFT_SUMMARY.json` & `ds_true_failed_for_analysis.jsonl`，本地附件未发布，`N = 249`，Qwen+DS1017 双错）**：
     - **`9 / 249`（`3.6%`）属 Hygiene 误杀**：`cross_family_verify` 明确判 `verified_correct=True`，仅因题面要求打印 `inf`/`nan` 被 `stdout_nan_inf` 拦下，**`$0` 直接回收**；
     - **`40 / 185`（`21.6%`）跨家族判错实为题面公式/算例本身有错**：即使字段 `problem_broken=False`，`brief_reason` 已明确指出题面公式/物理定义错误（如 `scicode_row9176_L7653`、`scicode_row21424_L17412`），另有 `6` 条 `problem_broken=True`、`6` 条 `verify_unparsed`；
     - **`43 / 249` 沙盒执行失败中混有 `label.py` 验证陷阱**（如 `scicode_row110_L47` 均触发 `label.py:223` dummy 除零校验）。
   - **池 B（`qwennext-sft-data` `v1_prod` `${WORKSPACE}/qwennext-sft-data/runs/v1_prod/MORNING_BRIEFING.md`，本地附件未发布，`hard_verified` + `rejected_teacher_failed`，`N = 884`，Qwen 0/2 + Kimi 未过）**：
     - 学生 `Qwen3.8-Flash-Next` 在筛选缓存（`1,748` 条）中 **`43.5%`（`761 / 1,748`）实为 `finish_reason="length"` 截断**（`scicode` 在 32K 下截断高达 **`70.6%`**, `291/412`），远未到需要看答案引导的程度；
     - 教师 `Kimi-K3.1-Pro` 在缓存的 MCQ 失败中已有 **`146+` 条回复其实答对了 `ground_truth`**，仅被 `quality_filters`（`teacher_brand_self_id` / `degenerate_ngram_repetition`）、`max_train_tokens=32768` 上限或 `visual_grounding_fail` 拦下——可低成本清洗/重写捞回。

3. **修正初稿“优先保留学生（Qwen）前缀做局部续写”的默认策略**：
   - 在 `scicode-validation-probe` 双错池（`249` 条）中，`Qwen` 仅 `51.0%`（`127/249`）沙盒退出码为 0、`97` 条直接运行时崩溃、思维链尾长可达 `49K`；而 `DS1017` `99.6%`（`248/249`）正常 `stop`、`82.7%`（`206/249`）沙盒退出码为 0（中位 `15.4K` tokens）。
   - 若强锁 `Qwen` 早崩前缀容易陷入 **Prefix Poisoning（上游隐含建模错误锁死后续 3 轮修复）**；若直接锁 `DS` 前缀让 `Qwen` 续写，又会引发跨家族分布偏移与 `5.4%` 品牌泄漏。
   - **修正路由**：先对两条失败轨迹各自定位 `first_error`——仅当 `Qwen` 轨迹确实跑通前半段且错误出现较晚（如算法边界/收尾索引/复杂度超时）时走 **方案 C（Local-repair）**；否则优先用双错诊断提炼干净结构化 Hint 后让 `Qwen-Next` **方案 A（Hint-restart）** 从零重解，最后再用 `SRCL` 去口吻精炼。

4. **代码类 `label.py` 不能当作“物理真理”，只能作沙盒对照与不变量参考**：
   - 本地 60 题分层深查（`${SHARED_DATA}/scicode-validation-probe/deep_audit_60/AUDIT_60_REPORT.md`，本地附件未发布）已实锤 **`45.0%`（`27/60`）为题面或 `label.py` 噪声**、**`18.3%`（`11/60`）为裁判假阴性**。若把有 Bug 的 `label.py` 喂给诊断器，会系统性训坏模型物理直觉。必须在进入诊断前先过“**题面-物理-Label 三方自洽门禁**”。

5. **全流程严禁在生产阶段用 `Raw-label`（方案 B），且 `silver reasoning` SFT 必须设上限**：
   - 根据 `Provable Benefits of RLVR over SFT`（[arXiv:2606.22938](https://arxiv.org/abs/2606.22938)），纯靠监督模仿正轨难以教会模型在真实推理死胡同中高效回溯；若真难题过多、且依赖特权信息重构，极易在 SFT 阶段引入假设锁死与 `AA-Omniscience`（[arXiv:2511.13029](https://arxiv.org/abs/2511.13029)）过自信幻觉。
   - 建议：无法在不泄露答案/不跳步的前提下由 `Qwen-Next` 独立复现的题，**直接留作 `RLVR` 种子池（`problem + gold_answer/test_harness + verifier`）**，不要硬榨成 `SFT` 轨迹。

6. **30 题受控 A/B 实验与跨领域迁移已实盘完成（2026-12-10 回填，详见分卷 `04`）**：
   - 在 `SciCode` 洁净双错题上同预算对比证实：**`Arm A v2`（中性科学规格闭卷重解）首次硬门控回收率 `46.7%`（`14/30`）、独立盲检上帝视角泄密率 `0.0%`、中位 `<think>` 压缩 `3.21×`（`38.2K → 11.9K` tok）**；而 `Arm B Raw-Label` 盲检伪推导/泄密率高达 **`80.0%`**，正式淘汰。全量 `44` 道洁净盲区题零泄密净回收 `19/44`（`43.2%`）。
   - 向多学科 HLE / 多模态视觉迁移时抓出朴素正则漏检的 **`27.6%`（`8/29`）隐蔽剥卡痕迹**（4-gram 原句复述与题干归因句），据此固化四层去脚手架零痕迹门禁与同题兄弟轨迹自动替换。

---

## 二、分卷文档导航

| 分卷 | 内容重点 |
| --- | --- |
| [01 · 文献核验与机制盲区深拆](01_literature_verification_and_gap_analysis.md) | 逐篇查证 `RSTG`、`PS-OPSD`、`CCSD`、`SSR`、`SD-Zero`、`Purified OPSD`、`PSP`、`RAVR`、`RLVR vs SFT`、`CoT 不忠实性` 等 14 篇核心文献；剖析白盒 OPSD 与黑盒 API 合成的 4 个机制鸿沟与反直觉风险 |
| [02 · 本地双错池（249 + 884）实证尸检](02_local_all_wrong_pool_forensics.md) | 对 `scicode-validation-probe`（`249` 条 Qwen+DS 双错）与 `qwennext-sft-data/runs/v1_prod`（`884` 条 Qwen 0/2 + Kimi 未过）的逐项拆分、误杀/毒题/截断量化及典型原始案例引证 |
| [03 · 工程落地流程、7 道硬门控与 30 题对照实验规格](03_recovery_pipeline_gates_and_pilot_spec.md) | Stage 0 `$0` 预捞回 → 题面/Label 验真分流 → 双轨迹联合诊断与机械/AST 防泄漏清洗 → 7 道入库硬门控可执行规则 → 30 题 Pilot 实验设计、预算账本与 SFT/RLVR 边界 |
| [04 · 30 题受控 A/B 实测结果、44 题扩推与四层零痕迹门禁（2026-12-10 回填）](04_empirical_arm_a_vs_b_and_4layer_hygiene_results.md) | `Arm A v2`（`46.7%` 回收、`0.0%` 泄密、`3.21×` CoT 压缩）vs `Arm B Raw-Label`（`80.0%` 泄密）实测裁决、HLE/视觉迁移发现的 `27.6%` 隐蔽剥卡残留及四层零痕迹门禁 |
