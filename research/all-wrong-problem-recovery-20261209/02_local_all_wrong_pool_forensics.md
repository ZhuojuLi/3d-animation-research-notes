# 02 · 本地两大“全模型答错”硬骨头池实证尸检

> 公开整理版 · 2026-12-09（2026-12-10 收录）。保留成文时点的核验边界与结论；本机路径及原始评测/筛选产物已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或标注为“本地未发布”。
>
> **遵循证据优先归因准则**：不凭聚合报错表下结论。对本地两套实际已存在的“双模型全错”池逐一核对原始记录、缓存、截断状态与错误归因，严格隔离所有 `local_holdout_25` / `quarantined` 盲测集。

---

## 一、两套本地双错池总览

| 池名称 | 路径与规模 | 构成（涉及模型） | 表面看上去的问题 | 实查后的真相 |
|---|---|---|---|---|
| **池 A：`scicode-validation-probe` 双错池** | `${SHARED_DATA}/scicode-validation-probe/ds1017_sft_final/ds_true_failed_for_analysis.jsonl`（本地附件未发布）<br>**`249` 条**（2026-12-09 刚跑完） | 从 22,532 条 `SciCode-Programming-Problems` 清洗出 14,188 条 → `Qwen3.8-Flash-Next` 1× 错 3,549 条 → `ds1017`/`k3.1` 筛出 `1,566` 条 → `ds1017` 高思考蒸馏后仍未过门禁的 **Qwen + DS1017 双错池** | 看似 249 道“Qwen 与 DeepSeek 全军覆没”的科研代码硬骨头 | **100% `stdout_nan_inf`（9/9）实为已做对的误杀**；`cross_family_verify` 拒批（185 条）中 **21.6%（40/185）明确指控题面/公式本身有错**；另有 6 条 `problem_broken`、6 条 `verify_unparsed`、43 条沙盒报错/超时（含 `label.py` 陷阱） |
| **池 B：`qwennext-sft-data` `v1_prod` 双错池** | `${WORKSPACE}/qwennext-sft-data/runs/v1_prod/outcomes.jsonl` + `student_screen.jsonl`（本地附件未发布）<br>**`884` 条**（总 `rejected_teacher_failed` `1,083` 条中 `student=0/2` 的子集） | `Qwen3.8-Flash-Next`（2 次尝试 0/2，`hard_verified`）且 `Kimi-K3.1-Pro`（自适应最多 4 次均未入库）跨 5 赛道双错：`SuperGPQA 220` / `SciCode 213` / `HLE 206` / `MM-Std 138` / `MM-Vis 107` | 看似 884 道跨模态/知识/代码“学生+Kimi 全错”难题 | 缓存核查（`1,748` 学生 + `1,851` Kimi 调用）显示：**学生 `43.5%`（`761/1,748`）系 32K/16K 筛选预算 `length` 截断**（`SciCode` 达 **`70.6%`**）；Kimi 在 MCQ 上已有 **`146+` 条答对 `ground_truth`**，仅因品牌/重复度/`>32K`/视觉线索门槛被刷掉 |

---

## 二、池 A（`scicode-validation-probe`, `N = 249`）深度解剖

### 2.1 分阶段统计与 Stage 4 60 题基线互印

先看该池上游的 60 题分层人工深查基线（`${SHARED_DATA}/scicode-validation-probe/deep_audit_60/AUDIT_60_REPORT.md`，本地附件未发布）：
- 在 `3,549` 条 `Qwen` 1× 错题中，人工逐题审计 60 题发现：**`PROBLEM_OR_LABEL_NOISE` 高达 `45.0%`（27/60）**，**`JUDGE_FALSE_NEGATIVE` 达 `18.3%`（11/60）**，真正的 `TRUE_QWEN_CAPABILITY_GAP` 仅占 **`35.0%`（21/60）**。

再看经过 `ds1017` + `k3.1` 筛毒与 `ds1017` 蒸馏后留下的最终 **`249` 条双错池**（`${SHARED_DATA}/scicode-validation-probe/ds1017_sft_final/FINAL_SFT_SUMMARY.json`，本地附件未发布，与本轮逐条统计）：

| `fail_stage` | 条数 | 占比 | `DS1017` 沙盒执行态 | 本轮核查实锤发现 |
|---|---:|---:|---|---|
| `cross_family_verify` | **185** | 74.3% | 全部 `passed`（退出码 0） | `failure_category`：`wrong_formula_or_physics` 78、`wrong_algorithm_or_logic` 70、`bad_numeric_or_nan` 26、`violates_explicit_spec` 9、`incomplete_or_stub` 2。<br>**关键发现**：正则扫描 `brief_reason` 显示 **`40 / 185 = 21.6%` 明确指出了题面公式/算例本身存在物理或数学错误**，但 `problem_broken` 字段却仍标 `False`！ |
| `sandbox_exec` | **43** | 17.3% | `timeout` 19、`AssertionError` 8、`ValueError` 5、`TypeError` 3、`AttributeError` 3、`UnknownError` 2、`UnboundLocalError` 1、`ImportError` 1、`truncated_no_code` 1 | 既包含真算法/复杂性超时（如 `scicode_row126_L57` Qwen/DS 双超时），也包含 `label.py` 自身对输出类型/dummy 调用的脆弱断言（如 `scicode_row27640_L22238`、`scicode_row110_L47`） |
| `hygiene:stdout_nan_inf` | **9** | 3.6% | 全部 `passed` | **9 / 9（100%）`cross_family_verify.verified_correct == True`！** 全因问题本身要求对不可达状态输出 `np.inf` 或 `nan`（如 `Transition time matrix: [[8., inf, 8.]]`、`critical stress = not reached (np.inf)`）而被卫生门控误杀！ |
| `problem_broken` | **6** | 2.4% | 全部 `passed` | 如 `scicode_row7247_L6055`（局部交换 vs Levenshtein 编辑距离矛盾）、`scicode_row10347_L8693`（闭区间 `0..50` 与 `domain_size=50` 矛盾） |
| `verify_unparsed` | **6** | 2.4% | 全部 `passed` | 裁判返回未成功解析，需重判确认，未必真错 |

### 2.2 分层抽检 10 条原始案例的实证观察

从 `249` 条中随机分层抽取 4 条 `sandbox_exec` + 6 条 `cross_family_verify` 核查原始 `problem_description`、`qwen_code`、`ds_code`、`ds_stderr` 与 `cross_family_verify`：

1. **大量“双错”实为题面公式自带 Bug，两模型忠实照抄题面反而被扣分**（印证必须做 Step 1 题面自洽剔除）：
   - `scicode_row9176_L7653`（`tier3_k31_rescued`）：题面直接给出 $F_x = \sum 24\varepsilon/r^2 [2(\sigma/r)^{12}-(\sigma/r)^6](x-p_x)$（多除了一次 $r$ 变成 $r^{-4}$ 量级），`Qwen` 与 `DS` 均按题面公式实现，结果排斥力暴增到 `~10^16`，跨家族裁判以 `wrong_formula_or_physics` 拒批却未标 `problem_broken=True`。
   - `scicode_row21424_L17412`（`tier2_logic_fail`）：题面错误地把电导率写成 $\sigma \propto \mathcal{I}_1$（正确 Mott 公式应为 $\mathcal{I}_0$），导致对称态密度下 $\mathcal{I}_1=0$、Seebeck 系数发散。`Qwen` 与 `DS` 忠实按题面实现双双判错。
   - `scicode_row12183_L10190`（`tier1_exec_fail`）：题面给出的突触电流符号与生物物理常规 $g(E_{syn}-V)$ 相反，`DS` 默认用物理常规 `-1.0` 反而被裁判以“违背题面显式公式”判错。

2. **真实难题中，`Qwen` 与 `DS` 的失败形态截然不同（直接决定 Step 2 与方案 C 的可用性）**：
   - **真硬能力短板型**：如 `scicode_row20688_L16849`（潮汐瓦解事件切向分量潮汐力缺少 `-1` 压缩项）、`scicode_row9467_L7894`（Smoluchowski 凝聚方程损耗项错误截断 $j \le M-k$ 漏算大团簇吞并损耗）、`scicode_row22110_L17929`（图同构计数错误除以自同构数）、`scicode_row126_L57`（2D 蛋白折叠 Langevin 动力学双超时）。
   - **轨迹长度与完结度对比**（全量 `249` 条统计）：
     - `DS1017`：`248/249`（`99.6%`）正常 `stop`，`206/249`（`82.7%`）代码在沙盒跑通，完成 token 中位 **`15,367`**；
     - `Qwen3.8-Flash-Next`：仅 `127/249`（`51.0%`）沙盒跑通，`97` 条直接运行时报错（`AssertionError`/`ValueError`/`TypeError`），`18` 条超时，思维链动辄 `35K–49K`。
   - **工程启示**：若在这批题上机械执行初稿 Step 2“优先选与学生同源的 `Qwen` 轨迹保留前缀”，有一半题目 `Qwen` 前半段就在报错崩溃或早已陷入 40K 死循环，并不存在高质量可保留前缀；而直接把 `DS` 前缀喂给 `Qwen` 续写则会遇到跨家族 OOD 与品牌词汇风险。**只有当诊断确认错误属于局部后期缺陷（如 `scicode_row9467_L7894` 仅损耗项求和上界写错、`scicode_row22110_L17929` 仅末步误除自同构数）时，局部修复（方案 C）才划算；整体建模/超时失败直接提炼结构化 Hint 走方案 A 重写更稳。**

---

## 三、池 B（`qwennext-sft-data/runs/v1_prod`, `N = 884`）深度解剖

在 `v1_prod` 的 `2,401` 条最终记录中，共有 `1,083` 条 `rejected_teacher_failed`，其中 **`884` 条是 `student_pass=0/2`（`hard_verified`）且 `Kimi-K3.1-Pro` 也没通过入库**的“双错池”。通过还原 `DiskResponseCache` 的 SHA-256 键离线检索 `api_cache/`（匹配到 `1,748` 条学生缓存、`1,851` 条 Kimi 缓存），发现两项惊人的伪失败占比：

### 3.1 学生（`Qwen3.8-Flash-Next`）在 `v1_prod` 筛选阶段 `43.5%` 死于预算截断

| 赛道 | `student_pass=0/2` 且 Kimi 未入库题数 | 学生缓存总次数 | `finish_reason="stop"` | **`finish_reason="length"`（截断）** | 截断占比 |
|---|---:|---:|---:|---:|---:|
| `scicode` | 213 | 412 | 121 | **291** | **`70.6%`** |
| `knowledge_hle` | 206 | 412 | 212 | **200** | **`48.5%`** |
| `knowledge_supergpqa` | 220 | 434 | 232 | **202** | **`46.5%`** |
| `multimodal_standard` | 138 | 276 | 238 | **38** | `13.8%` |
| `multimodal_vision` | 107 | 214 | 184 | **30** | `14.0%` |
| **合计** | **884** | **1,748** | **987** | **761** | **`43.5%`** |

- **直接原因**：`run_v1_production.py` 筛选时给纯文/代码设了 `screen_max_tokens=32768`、给多模态设了 `16384`，远低于官方评测的 `80K`（`81,920`）预算。这 `761` 次截断根本不能算“推理无解”，先调回合理预算或走 `SRCL` 精简思路重跑即可自然分流出一大批能直接做对的题。

### 3.2 教师（`Kimi-K3.1-Pro`）在 MCQ 上已有 `146+` 条其实做对了答案

对 `884` 条中的 MCQ 样本核对 Kimi 缓存回复发现：
- **仅看 `knowledge_supergpqa`、`multimodal_vision`、`multimodal_standard`、`knowledge_hle` 的 MCQ 缓存**，就已经出现 **至少 146 次 `ans_match == True`**，却因以下门控被并入了 `rejected_teacher_failed`：
  - `qrep.ok == False`（`80` 次 `SuperGPQA` + `23` 次 `MM-Vis` + `17` 次 `MM-Std` + `1` 次 `HLE`，主要触发 `teacher_brand_self_id` 或 `degenerate_ngram_repetition`）；
  - `completion_tokens > 32768` 超出训练截断上限（`15` 次 `SuperGPQA`、`3` 次 `MM-Std`）；
  - 虽 `ans_match == True` 且 `qrep.ok == True`，但在多模态里触发了 `visual_grounding_fail`（`16` 次 `MM-Std` + `2` 次 `MM-Vis`）或在 `SuperGPQA`/`MM-Std` 超长（`4` + `3` 次）。
- **结论**：对于这批“教师其实已推对答案、仅因品牌自称/过度重复/缺少显式视觉坐标词/超 32K 被拒”的样本，**根本不需要做“看着答案编思维链”**——直接走 **`SRCL` 分布内精炼重写（`Qwen-Next` 无特权提纯 + 补视觉锚点/去品牌）** 即可低成本高质量捞回。
