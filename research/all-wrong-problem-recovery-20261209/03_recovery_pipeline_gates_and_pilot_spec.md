# 03 · 工程落地流程、7 道硬门控与 30 题对照实验规格

> 公开整理版 · 2026-12-09（2026-12-10 收录）。保留成文时点的核验边界与结论；本机路径、内部推理端点及未收录的本地代码/模型路径已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或标注为“本地未发布”。
>
> **设计目标**：把初稿流程升级为可直接接入 `${WORKSPACE}/qwennext-sft-data` 与 `${SHARED_DATA}/scicode-validation-probe`（本地代码与产物未发布）的工程规格：零成本先捞回伪失败，再用“三方自洽审查 → 双模式诊断（`Local-repair` / `Hint-restart`） → `SRCL` 分布内精炼 → 7 道硬门控”产出洁净 SFT 数据，不硬榨的真难题自然留给 RLVR。

---

## 一、升级后的五步工程流水线（修复初稿 4 处盲区）

```mermaid
flowchart TD
    A["全模型失败原始池<br/>(池A 249条 / 池B 884条)"] --> B["Stage 0 · $0 伪失败清洗与预捞回<br/>1) 踢出 blind_holdout25/去污命中<br/>2) 放行仅stdout打印预期inf/nan误杀(9条)<br/>3) 80K预算重跑length截断(池B 761次)<br/>4) 教师答对仅品牌/超长被拒转SRCL直救(146+次)"]
    B --> C["Stage 1 · 三方自洽审查 (Label可信门禁)<br/>输入: 题面 + label.py/GT + 双方错解<br/>拦下: 题面公式错(21.6%)/示例冲突/Label Bug"]
    C -- "suspect" --> Q["题面与Label修复池<br/>(禁止引导SFT)"]
    C -- "trusted" --> D["Stage 2 · 轨迹诊断与模式分流<br/>检查Qwen是否早崩/全错假设<br/>产洁净JSON: diagnosis+correction+milestones+checks"]
    D --> S["机械+语义防泄漏清洗<br/>删答案/等价式/泄漏词<br/>+ 禁引入Prompt未出现的新常数/变量名"]
    S -- "repair_mode=suffix<br/>(仅限Qwen自产晚错前缀, ≤2轮)" --> E1["方案C: Local-repair<br/>Qwen-Next 独立复算补全"]
    S -- "repair_mode=restart<br/>或C失败回退" --> E2["方案A: Hint-restart<br/>仅原题+洁净Hint从零重解"]
    E1 & E2 --> F["Stage 3 · SRCL 分布内盲审重写<br/>仅输入原题+通过的核心骨架, 去Hint耦合/补动机"]
    F --> G["Stage 4 · 7道入库硬门控"]
    G -- "全通过" --> H["入库 SFT (标记 silver_reasoning)<br/>只保留1条最短完整正向CoT"]
    G -- "未通过但label可信" --> R["留作 RLVR / 难题评测种子<br/>(problem + GT/label.py + verifier)"]
```

---

## 二、每一步的具体工程约束（对齐本地代码库）

### Stage 0 · `$0` 伪失败剥离（在任何“看答案诊断”前执行）
1. **盲测隔离校验**：强制查 `DecontamIndex`（含 `eval_benchmarks_quarantined` 与 `eval_benchmarks_v2_quarantined`），命中任何验证/测试集或 Canary 一律禁入训练恢复池。
2. **修复假阴性 Hygiene**：对 `scicode-validation-probe` 的 `hygiene:stdout_nan_inf`（9 条），改为“仅当 `label.py` stdout 不含 `nan/inf` 或 `cross_family_verify` 判错时才拒批”，`verified_correct=True` 的 9 条直接回收。
3. **截断与非真错重跑**：对 `v1_prod` 中 `finish_reason="length"` 的 `student` 样本，先用本地部署的 `qwen-flash-next`（`${LOCAL_INFER_ENDPOINT}`）按 `max_tokens=65536` 补跑一次 `pass@2`；若能独立跑对，直接归入纯正前向 `main_zpd` / `self_replay`，不必走特权提示流程。
4. **教师已答对仅合规拒批捞回**：对 `v1_prod` 中 `ans_match=True` 仅因 `teacher_brand_self_id`、`degenerate_ngram_repetition` 或 `>32K` 被拒的样本，直接送 `v2/gates_and_refine.py` 的 `SRCL` 精炼（`$0` 本地 `qwen-flash-next` 按正确思路骨架去品牌重写后重验），预计可直接捞回数百条无需 Hint 恢复的洁净样本。

### Stage 1 · 三方自洽审题（专门查杀那 21.6% 隐性毒题）
在初稿 Prompt 的 `LABEL_SUSPECT` 基础上，**显式补充以下必查规则**（针对在 `249` 条实盘审计中发现的问题）：
- 若推理模型已经指明“**按题面显式公式计算会导致物理量纲/守恒律破坏，且 `label.py` 私自改了公式/参数/符号**”（如 `scicode_row9176_L7653`、`scicode_row21424_L17412`、`scicode_row12183_L10190`），必须强制输出 `label_status: "suspect"`，**严禁标成 `wrong_formula_or_physics` 送入恢复池**。
- 若代码依赖输入文件/非固定随机结果/未声明 API 签名，且 `label.py` 自身在 `asr_env` 独立沙盒重跑超 15s 或输出依赖特定随机数种子（无固定 seed），一并踢入 `suspect`。

### Stage 2 · 诊断器、前缀选择规则与升级版机械清洗
1. **轨迹选择与 Prefix 准入规则**：
   - 仅当学生轨迹（`Qwen-Next`）满足：**非运行时早崩、有明确可验证中间输出、且错误定位在前半段之后（如后 `40%` 代码或末步舍入/边界）**时，才置 `repair_mode: "suffix"`；
   - 若 `Qwen` 早崩而 `DS`/`Kimi` 跑通沙盒但在逻辑/物理上出错，**不要直接拿 `DS/Kimi` 代码作 `Qwen` 续写前缀**（防跨家族 OOD 与品牌词汇泄漏），而置 `repair_mode: "restart"`，把 `DS` 暴露的错因和正确思路抽进结构化 `hint`。
   - `suffix` 最多试 **2 轮**（每轮 `2–4` 候选）；全败则说明极可能存在上游隐含建模错误（Prefix Poisoning），立即丢弃前缀转为 `Hint-restart`（最多 2 轮）。
2. **比初稿更严格的 Hint 清洗器（防 [2505.05410](https://arxiv.org/abs/2505.05410) 隐蔽依赖）**：
   - 除拦截“参考答案/label.py/根据提示”、答案字符串和等价数值表达外，还必须做 **“新常数/新标识符增量扫描”**：
     - 抽取 `hint` 中出现的所有浮点数、科学计数法常数（如 `1.38e-23`、`2.202`）及非常规函数/模块名（不在 `{numpy, scipy, math, typing}` 且未在原题干和选定前缀中出现）；
     - 若 `hint` 引入了原题和前缀里均未出现的关键数值常数或特定库函数技巧，**自动剥离或降级重试生成更抽象的物理/数学方向提示**（只保留“检查量纲一致性/利用能量守恒约束”，不给出具体校正因子）。

### Stage 3 · `SRCL` 分布内盲审重写（消除 Hint 痕迹与 Unsupported Jump）
- 当 `Local-repair` 或 `Hint-restart` 产出的候选解通过沙盒/答案检验后，在落盘入训前增加一步 **`qwen-flash-next` 无特权自洽重述**（仅向 `Qwen-Next` 提供**原题 + 抽出的高层步骤纲要（不含修复上下文与原错解）**，要求生成线性、紧凑、自包含的 `reasoning_content + content` 并重新通过沙盒与答案检验）：
  - **收益 1**：物理切断 Hint Prompt 对文本分布的残留污染（消除“自信地跳过必要推导”的 `PSP` 风险）；
  - **收益 2**：自然剔除长探索死循环（压低 `36K` 冗余）与跨家族痕迹，与 `${WORKSPACE}/qwennext-sft-data/src/qwennext_sft/v2/gates_and_refine.py`（本地未发布）现有 `SRCL` 流水线完全复用。

---

## 三、7 道入库硬门控的具体实现口径

对应初稿提出的 7 条门控，映射到本地代码库的精确实现：

| # | 门控项 | 本地实现与硬阈值建议 |
|---|---|---|
| 1 | **干净隔离沙盒执行** | 复用 `${WORKSPACE}/qwennext-sft-data/src/qwennext_sft/scicode_sandbox.py`（本地未发布）强制 `cwd=TemporaryDirectory`、`--jobs 24`（严禁 80 并发制造假超时）、环境变量禁网且不得挂载 `label.py`；仅当 `label.py` 本身不应打印 `nan/inf` 时拦截异常输出。 |
| 2 | **答案等价 + 变异杀伤** | 数值/数组题用 `np.allclose` 领域容差 + 物理不变量检查；代码题对 `test_harness` 开 **AST 变异审计（至少杀死 ≥ 85% 的符号反转/轴偏移/常数微扰变异体）**，补齐 `v1_prod` `run_mutation_audit=False` 漏洞。 |
| 3 | **非硬编码与沙盒作弊拦截** | AST 扫描生成代码禁止读取外部未知路径/环境变量/`inspect`/`eval` 与直接硬编码输出常量（`print(常量)` 无计算图直接拒批）。 |
| 4 | **过程自洽与无跳步审计（LLM Judge）** | 用 `DeepSeek-v4.1-flash`（`max_tokens >= 8192`）做盲审，Prompt 明确检查：**① 思维链中关键常数/变换是否全部由前文推得（防 [2505.05410](https://arxiv.org/abs/2505.05410) 隐蔽 Hint 跳步）；② 代码实现与 `reasoning_content` 结论是否一致（防推对写错）**。 |
| 5 | **无特权与品牌泄漏** | 合并 `quality_filters.py` 与 `v2/gates_and_refine.py`（`${WORKSPACE}/qwennext-sft-data/src/qwennext_sft/`，本地未发布）正则全集，并补充新常数泄漏正则与多模态 `VISUAL_GROUNDING_CUES_RE`。 |
| 6 | **防机械复刻（文本 + AST 相似度）** | 对代码题先剥注释与变量名归一化（`ast.parse` 抽取标准化 AST 子树 5-gram Jaccard / 结构编辑相似度 + 归一化 token 序列匹配）：**相似度 `>= 0.85` 自动拦下转人工审核或强迫重写**，防止模型仅仅把 `label.py` 改名抄一遍。 |
| 7 | **格式、去重与 Tokenizer 门禁** | 批内 TF-IDF 余弦相似度 `< 0.85` 去重；`DecontamIndex` 二次校验（0 重叠）；实跑 `${MODEL_ROOT}/Qwen3.8-Flash-Next` `AutoTokenizer` + 团队 `swift-normalize.py::validate_sft_content` 全过，且打上 `provenance_tier = "silver_recovery"` 标签（与纯盲解样本隔离统计）。 |

---

## 四、30 题可控对照实验方案（立即可执行）

### 4.1 样本抽取（`N = 30`，确保干净且无盲测污染）
- **15 题科研代码**：从 `${SHARED_DATA}/scicode-validation-probe/ds1017_sft_final/ds_true_failed_for_analysis.jsonl`（本地未发布）经过 Stage 1 人工+自动复核确认**题面清晰且 `label.py` 无 Bug**的真难题中抽取（剔除那 9 条 `stdout_nan_inf` 误杀和 40+ 条疑问题面）。
- **15 题知识推理**：从 `${WORKSPACE}/qwennext-sft-data/runs/v1_prod/outcomes.jsonl`（本地未发布）的 `hard_verified + rejected_teacher_failed`（优先 `UGPhysics` / `OlympiadBench_TO` / `MegaScience`）中抽取 **80K 重跑仍未过且 GT 经复核可信**的真难题。

### 4.2 相同 API 预算下的 4 组对照（每题总生成预算固定 `≤ 6` 次调用）

| 实验组 | 预算分配（每题） | 控制变量与作用 |
|---|---|---|
| **Baseline：No-Hint Retry** | 纯原题 `pass@6`（`$0` 本地 `qwen-flash-next`） | 验证是不是纯粹“多采几次就能过”，排除伪难题基准线 |
| **Arm B：Raw-label** | 直接看完整 `label.py`/参考解生成 6 条候选 | 对照组：测最高通过率与最高泄漏/复刻/跳步率 |
| **Arm A：Hint-restart** | 1 次诊断产洁净 Hint + 4 次从零求解 + 1 次 `SRCL` 盲审重写 | 检验结构化无答案提示的独立求解率与迁移质量 |
| **Arm C：Local-repair (+SRCL)** | 1 次诊断 + 2 轮×2 候选局部续写（失败切 `Hint-restart`）+ 1 次 `SRCL` 盲审重写 | 主推方案：检验前缀保留能否兼顾回收率与低跳步率 |

### 4.3 定量验收指标（决定是否放量）
1. **净入库转化率**（通过全部 7 道门控的比例，重点观察 `Arm C / Arm A` 相对 `Baseline` 的净增量）；
2. **隐性病灶率（人工全读 30 题产出，零抽样盲区）**：
   - `Unsupported Jump`（无前文动机突然用对关键技巧/常数）比例；
   - 代码与 `label.py` AST 相似度 `>= 0.85` 复刻比例；
   - `label_status` 漏判毒题回流比例；
3. **Token 效率与成本**：平均总生成 token（含诊断与重写消耗）与成库样本思维链长度分位数；
4. **SFT 放量门禁**：若 30 题全盘中 **Arm C/A 净入库率 < 25%** 或 **Unsupported Jump > 15%**，则**不启动大批量 SFT 回收**，直接把清理后 `label` 可信的难题转存至 **RLVR 题库**，把 API 预算集中投入更高质量的 v2 外部知识发芽流水线（`${WORKSPACE}/research/qwennext-v2-external-corpus-seed-germination-20261208/README.md`，本地未发布）。
