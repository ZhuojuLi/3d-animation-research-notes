# 04 · 面向精简 RSI 架构的蓝队造数与基准演化闭环工程规格（`rsi/bench_factory/`）

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **设计日期**：`2026-12-07`
- **架构目标**：遵循“零重型多智能体胶水、纯 Python 3.10+ 标准库、无状态单步落盘（Meta `Ralph Loop`）、先确定性脚本+人工抽检闭环再逐步自动化”的工程原则，把**“造题/修题权限”与“验收/裁判权限”物理拆开**，与现有 `ai-employees/rsi/` 契约无缝咬合。

---

## 一、物理权限拆分与 4 条硬隔离红线的代码级落地

```mermaid
flowchart LR
    subgraph GEN["造题与修题域（Write: hill-climb 候选池 ONLY）"]
        S1["1. 多源候选造题器<br/>bench_synth.py"]
        R1["受控顺序修题器<br/>bench_repair.py"]
    end

    subgraph FIREWALL["单向 Hash 防火墙（不可变物理隔离）"]
        HC["hill_climb 子集 (80%)<br/>允许看错例与修题"]
        HO["holdout 子集 (20%)<br/>SHA-256 锁死，永不驱动修题"]
    end

    subgraph GATE["冻结裁判与准入域（Read-Only Grader & Anchor Gate）"]
        G0["0. STCG 欠定义静态审计<br/>spec_test_gate.py"]
        G1["1. 冻结验证器 + 参考梯队锚点<br/>anchor_gate.py"]
        H1["5% 人工抽检检查点<br/>Human Checkpoint"]
    end

    subgraph REG["版本化题库与生命周期状态机（bench_lifecycle.py）"]
        AF["active_frontier<br/>高区分度 ZPD 必测池"]
        RC["regression_canary<br/>饱和退役 10-15% 抽测池"]
        QR["quarantined<br/>高 CAD / 高方差隔离池"]
    end

    S1 -->|"hash(task_id) % 5"| HC
    S1 -->|"hash(task_id) % 5 == 0"| HO
    HC --> G0 --> G1
    HO -.->|"仅出验收回归总分"| G1
    G1 -->|"未过锚点（最多 K=4 轮）"| R1 --> HC
    G1 -->|"通过锚点"| H1 --> AF
    AF -->|"连续 2 轮 pass@3=100%"| RC
    AF -->|"持续家族反转 / STCG>=3"| QR
    AF -->|"仅输出脱敏失败模式聚类<br/>+ forbidden_keys.json"| RED["红队 / 训练侧<br/>(严禁接触 holdout 题面)"]
```

### 四条硬隔离红线的强制代码约束

1. **红线 1 · 单向隔离防火墙（Holdout Firewall）**：
   - 候选池落盘瞬间按确定性 `int(sha256(canonical_task_id)[:8], 16) % 5 == 0` 强切 `20%` 入 `holdout`、`80%` 入 `hill_climb`，并将 `holdout_membership_sha256` 写入不可变回执（借鉴 Meta `Benchmark Factory` §II，每轮重校验 Hash）。
   - `bench_repair.py` 在代码层**拒绝加载 `split == "holdout"` 的任何题目、轨迹或失败日志**；向红队/训练侧导出的失败聚类报告只允许引用 `active_frontier` 的聚合失分模式，且自动把 `hill_climb + holdout + active_frontier + regression_canary` 全量指纹同步写入 `forbidden_keys.json` 防污染门禁。
2. **红线 2 · 裁判与题库版本解耦冻结（Frozen Grader Decoupling）**：
   - 每个演化周期启动前，先用 `eval_sanity.py` 对验证器脚本（正例 100% 过、空补丁/0 字节/注释空操作/跨题补丁 0% 过）做沙盒自检并锁死 `grader_sha256` 与 `expected_tier_ordering_sha256`。
   - 自动修题循环对验证器目录只读挂载；**任何验证器或 Rubric 权重改动必须单独递增 `grader_version`，并在历史冻结参考模型存档产物上重放标定（Replay Calibration）后方可生效**。
   - 未过锚点时，严格按 Meta 最小过拟合自由度顺序执行修复：
     `① 调整筛选/复杂度生成参数 (Sourcing/Params) → ② 澄清欠定义题面 (Presentation) → ③ 修复沙盒环境错误 (Pipeline) → ④ 剔除经证实坏题并沉淀过滤规则 (Defective Task Drop) → ⑤ 最后才允许微调及格阈值（连续两次动阈值强制挂起等待人工审批）`。
3. **红线 3 · 验证器优先于 LLM-as-a-Judge（Verifier-First Hierarchy）**：
   - 严格实行三级验真优先级（对齐 `BenchBench` Eq. 1 + `AgencyBench-V2` + `Commit-Before-Inspect` `2607.05904`）：
     - **Level-1 确定性程序断言（权重主干，0 幻觉）**：CAD 的 OCCT 体积/表面积/质心/包围盒容差（`cad_inspect.py`）；Blender 的无头 Cycles 实渲染 + BVH 悬浮/穿模 `gap_m` + 128 射线相机可见度 + BT.709 光度直方图（`judge_inspect_blender.py`）；Three.js 的 Playwright `window.app.*` 状态遥测 + WebGL 零报错 + 多视角/帧间运动 RMS（`judge_inspect_threejs.cjs`）；代码/工具题的 `solve.sh + test.sh` 三态差分断言。
     - **Level-2 离线冻结锚点的原子化视觉/文本 Rubric（仅用于确定性断言无法覆盖的审美/语义项）**：借鉴 `Commit-Before-Inspect`（`2607.05904`）在**出题入库时就离线冻结每道题的预期构件与正反判据清单（`committed_anchors`）**，评测时拆成 `yes/no` 原子项（`AgencyBench` 模式），严禁无锚点印象打分。
     - **Level-3 跨家族校准**：每版 Rubric 在 30–50 题人工锚点集上维持双家族（`Kimi` × `GPT-Astra`）一致性 Scott's $\pi / \kappa \ge 0.72$。
4. **红线 4 · 先跑通“小规模人工复核闭环”，再放开自动化**：
   - Phase 1 全程以单命令确定性 CLI 脚本运行，每批候选集（如 20–40 题）通过锚点后强制打印 `5%`（至少 3–5 题）人工复核抽样单并等待人工签发 `bench_accept_receipt.json`，待实测 `Broken% <= 5%` 且 `STCG >= 3` 比例 `< 5%` 稳定两轮后，再接入 `round_runner.py` 自动触发。

---

## 二、极简模块布局与四阶段流水线（与现有 `rsi/` 零冲突衔接）

建议在 `${WORKSPACE}/ai-employees/rsi/bench_factory/` 下新增 **5 个单职责纯标准库脚本**（总代码量控制在 `~1,200` 行以内，复用现有 `rsi/contract.py`、`rsi/sandbox.py`、`rsi/eval_runner.py`）：

| 阶段 | 脚本模块 | 核心职责与输入输出 | 硬门禁（不过即阻断） |
|---|---|---|---|
| **Stage 1<br>多源候选造题** | `bench_synth.py` | 按配比组合四条造题通道：<br>① **`failure_skeleton`**（消费上轮 `active_frontier` 确认失败簇 → `StressEval` 难度卡 $\Psi_i$ → 虚构实体推理骨架 → 渲染新题）；<br>② **`live_harness`**（封装线上 ModelForge 新回流失败题 / 仓库新 PR + `AgencyBench` 多轮编辑子任务与遥测钩子）；<br>③ **`programmatic_3d_cad`**（`DyVal/DyCodeEval/VeriWorld` 参数化 CAD 零件 DAG 与 3D 空间拓扑变体，程序直出精确 Ground Truth）；<br>④ **`external_fresh`**（外部新发布防污染题接入） | 每题必带 `source_lineage`、可执行 `verifier_spec` 或离线 `committed_anchors`，且与历史题库/训练集 15-word shingle 相似度 `< 0.50` |
| **Stage 2<br>静态审计与梯队锚点** | `spec_test_gate.py`<br>`anchor_gate.py` | ① Hash 强切 `80% hill_climb` / `20% holdout`；<br>② 跑 `STCG` 双家族去锚定静态审计（仅看 `prompt + verifier/rubric`，隐藏参考解），剔除 `min(J_A, J_B) >= 3` 的欠定义/过严题及题面解法泄漏题；<br>③ 调用现有 `eval_runner.py` 跑固定强/中/弱参考梯队（如 `Qwen4-35B-A3B` ≻ `Qwen3.8-27B-Base-t3600` ≻ `Qwen3.5-9B/Low-effort`），校验 `Run-Health`、梯队间隔 $\delta \ge 0.05$、难度带 $[0.10, 0.85]$、`DS >= 0.35`、`CAD >= 0.60` | `Run-Health = 100%`；`STCG >= 3` 零放行；最多允许在 `hill_climb` 上按固定 5 级顺序修题 $K=4$ 轮，超限转人工裁决 |
| **Stage 3<br>人工抽检与版本化入库** | `bench_registry.py` | 抽取 `max(5, 5%)` 道“全员同幅低分或边界分”候选样本生成一页式复核单；凭人工确认回执写入不可变 `benchmark_registry.json`（冻结 `suite_sha256`、`grader_sha256`、`holdout_sha256`）并同步刷新 `forbidden_keys.json` | 无 `evaluator_sanity_receipt.json` + 人工准入回执，拒绝发布新版题库 |
| **Stage 4<br>例行评测与生命周期流转** | `bench_lifecycle.py` | 对新训 Checkpoint 跑 `active_frontier` 全量 + `regression_canary` 15% 分层抽样；按**双样本量区制**（$N<100$ 用 Wilson 带 + 点二列相关 + `CAD` + 连续 2 轮 `pass@3=100%`；$N \ge 100$ 且过 ADEMP 恢复校验后启用 `Fluid Benchmarking` 2PL Fisher 信息选测）自动流转三池，并向红队/训练侧输出脱敏 `frontier_diagnosis_handoff.json` 与下轮 ZPD 目标窗口 | 饱和题自动降级防主榜虚高；高 `CAD`/高方差题自动隔离；`holdout` 只出红绿灯总分，零细节外泄 |

---

## 三、三份核心机器可读 JSON 契约（极简无冗余）

### 3.1 单题标准规格 `candidate_task.json`（兼容代码 / 3D / CAD / 多轮 Agent）

```json
{
  "schema_version": "rsi.blue_eval.task.v1",
  "task_id": "cad_zpd_r04_flange_coupler_017",
  "split": "hill_climb",
  "domain": "cad_parametric",
  "synthesis_paradigm": "programmatic_structural",
  "source_lineage": {
    "parent_failure_cluster": "W03_boolean_hole_misalignment",
    "difficulty_card": {
      "bottleneck_step": "polar_array_bolt_circle_and_keyway_clearance",
      "trigger": "asymmetric_stepped_hub_with_6x_through_holes"
    },
    "generator_seed": 2026120717
  },
  "declared_zpd_band": [0.25, 0.65],
  "budget_contract": {"max_turns": 16, "wall_timeout_s": 1800},
  "prompt": "Build a parametric CadQuery script `part.py` exporting `out.step` for a stepped shaft flange coupler...",
  "verifier_spec": {
    "tier": "deterministic_sandbox",
    "entrypoint": "3d-animation-agent/scripts/cad_inspect.py",
    "grader_sha256": "<64-hex>",
    "ground_truth_invariants": {
      "connected_solids": 1,
      "volume_mm3": {"target": 48215.4, "rel_tol": 0.015},
      "bbox_mm": {"target": [90.0, 90.0, 42.0], "abs_tol": 0.5}
    },
    "committed_rubric_anchors": []
  },
  "stcg_static_audit": {"judge_a": 1, "judge_b": 2, "max_gap": 2, "passed": true}
}
```

### 3.2 版本化题库注册表与生命周期账本 `benchmark_registry.json`

```json
{
  "schema_version": "rsi.blue_eval.registry.v1",
  "registry_version": "bench-3d-agent-v2.1",
  "frozen_at": "2026-12-07T16:00:00+08:00",
  "grader_lock": {
    "grader_bundle_version": "grader-v1.4",
    "grader_bundle_sha256": "<64-hex>",
    "evaluator_sanity_receipt": "D/rsi/bench_factory/v2.1/evaluator_sanity_receipt.json"
  },
  "reference_ladder_anchor": {
    "tiers": [["Qwen4-35B-A3B-High"], ["Qwen3.8-27B-Base-t3600"], ["Qwen3.5-9B-Instruct"]],
    "margin_delta": 0.05,
    "difficulty_band": [0.10, 0.85],
    "hill_climb_metrics": {"tier_rates": [0.61, 0.36, 0.16], "ds": 0.48, "cad": 0.79, "broken_pct": 0.025},
    "holdout_membership_sha256": "<64-hex>",
    "holdout_regression_check": "PASS"
  },
  "pools": {
    "active_frontier_ids": ["..."],
    "regression_canary_ids": ["js_l1_02_lathe_porcelain_teapot", "js_l1_04_acrylic_newton_cradle"],
    "quarantined_ids": ["js_l1_01_faceted_lantern_prism"]
  },
  "irt_regime": {"evaluated_models_n": 6, "mode": "small_n_wilson_point_biserial"}
}
```

### 3.3 向红队/训练侧输出的单向诊断契约 `frontier_diagnosis_handoff.json`

- 直接兼容现有 `rsi/contract.py` 的 `weakness_report.json` 结构，但严格增加两道防火墙字段：
  1. `holdout_gate_verdict: "PASS" | "FAIL"`（**仅返回布尔总闸门，零题号、零错例、零分项泄漏**）；
  2. 每条 `weakness_cluster` 强制携带 `repair_owner ∈ {"model_posttrain", "harness_template", "evaluator_bug"}`（源自 [`2607.28802`](https://arxiv.org/abs/2607.28802)）、`onset_phase / bottleneck_step`（源自 `Failure as a Process` [`2607.09510`](https://arxiv.org/abs/2607.09510)）与全库禁入哈希 `forbidden_keys_sha256`。

---

## 四、三阶段低风险实施路线图（先手工闭环核验，再全自动）

1. **Phase 1（第 1–2 天，$0 GPU 即可启动）：存量 32+10+20 题元审计入库与静态门禁基线**
   - 将现有 `bench-3d-multiturn-v1`（32 题）、`5-suite`（10 题）与 `MF20` 统一纳管入 `benchmark_registry.json` v2.0：把已实证饱和的 `js_l1_02`、`js_l1_04` 迁入 `regression_canary`，对 `js_l1_01` 等双语修饰歧义题在 `hill_climb` 做 STCG 静态审计澄清，并把 `Run-Health` + `t3600` 轮数封顶合同写死进 `anchor_gate.py`。
2. **Phase 2（第 3–5 天）：打通“CAD/3D 参数化造题 + StressEval 失败骨架造题”小批量（24–32 题）人工复核闭环**
   - 优先上线 100% 程序可验的 **CAD 参数化生成器** 与 **Blender/Three.js 多轮局部编辑题（`AgencyBench` 遥测钩子模式）** + 基于 `T3-ckpt200` 真实 Blender 失败簇的 `StressEval` 骨架题；跑 3 档参考模型校验梯队 margin、`DS`、`CAD` 与 `STCG`，经 5% 人工复核确认 `Broken% <= 5%`。
3. **Phase 3（第 6 天起）：接入 `round_runner.py` 实现 ZPD 自动选测与饱和退场**
   - 每轮新 Checkpoint 完训后自动测 `active_frontier` + `15% regression_canary`，自动更新三池状态并触发下一轮 ZPD 缺口补题；当累计评测模型矩阵达 $N \ge 100$ 且通过 `2607.15190` ADEMP 自恢复仿真（$r \ge 0.80$）后，一键切换至 `fluid-benchmarking` 2PL 最大 Fisher 信息自适应选测。
