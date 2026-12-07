# 05 · 可直接复刻的 3D 数据清洗与演化 Agent 架构规范（`ai-employees/rsi/data_evolve_3d/`）

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口、原始提交编号及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **文档日期**：`2026-12-07`
- **作者角色**：`agent-3d-rl`（系统架构与可实施工程规格）
- **核心目标**：将 GAIR-NLP 的 **`DataEvolve`（Data Darwinism Part II，[`arXiv:2603.14420`](https://arxiv.org/abs/2603.14420)）**、**`ProX`（程序化确定性清洗算子，[`arXiv:2409.17115`](https://arxiv.org/abs/2409.17115)）**、**`DataOrchestra`（`Untouch/Drop/Clean` 路由，[`arXiv:2607.24717`](https://arxiv.org/abs/2607.24717)）**、**`MED`（视觉工具因果增益 vs 误伤分解，[`arXiv:2602.01334`](https://arxiv.org/abs/2602.01334)）**、**`LIMI / LIMR`（极简高杠杆黄金子集筛选，[`arXiv:2509.17567`](https://arxiv.org/abs/2509.17567) / [`arXiv:2502.11886`](https://arxiv.org/abs/2502.11886)）** 与 **`DatasetResearch`（廉价下游代理门禁，[`arXiv:2508.06960`](https://arxiv.org/abs/2508.06960)）** 进行**洁净室原生复刻与 3D 多模态深度升级**，无缝嵌入我方现有的 `ai-employees/rsi/` 契约体系（`data_qa_harness.py` v3.0 + `data_qa_tools.py` + `swift_data_gate.py` + `sandbox.py` + `red.py verify-train-gate` + `blue.py` 负向记忆），彻底破解“**3D 混合 SFT 数据在纯文本质检中拿 `4.51/5.0, P0=0`，但下游 `data_v4_pbr` 开训后仍出现 Blender 巨石脚本崩塌（`16/16 → 10/16`）、`aesthetic_lighting` 触顶与通用工具退化**”的根本痛点。
- **代码边界、合规与安全红线**：严格遵守 `rsi/config.json`（本地未发布） 的单写者分区（代码仓 `R/rsi/data_evolve_3d/` 归 `dev`，运行态 `D/rsi/data_evolve/` 归 `rsi-lead`）；因上游 `GAIR-NLP/DataEvolve` 根目录缺失 `LICENSE` 文件且 `GAIR-NLP/OpenSWE` 为 `AGPL-3.0`（详见 [00_gair_factcheck_and_opensource_inventory.md](./00_gair_factcheck_and_opensource_inventory.md)），本规范全量代码须在 `ai-employees/rsi/data_evolve_3d/` 下采用纯 Python stdlib **洁净室自主实现**（零拷贝非宽松协议源码）；严禁原地修改原始输入 JSONL；全链路继承 `reject_symlink_chain`、整行凭据前置脱敏（零密码/密钥回显）与不可变 SHA-256 规范 JSON 回执。

---

## 1. 为什么现有 `data_qa_harness.py` v3.0 还不够？与 `GAIR DataEvolve` 的双边差距对齐

通过实查现有代码仓与最新运行回执（`k31-data-qa-t3-clean-v4-clean-20261204/ds_data_qa_receipt.json`（本地未发布） 及 `data_v4_pbr/build_report.json`（本地未发布）），我们可以清晰看到两端各自的长板与致命短板：

1. **现有 `ai-employees/rsi/data_qa_harness.py`（v3.0）的现状与缺口**：
   - **已有强基建**：单遍 0-token 多核预处理（`data_qa_tools.py`（本地未发布） 36s 扫完 1.1 GB 建 8B/行 `row_offsets.bin` + `corpus_xray.json`）、`swift_data_gate.py`（39 项 P0 + 20 项 P1）、`audit_rules.py`、8–9 并发 Kimi K3.1 Pro 只读分片侦探（在 `data_v4_clean` 的 `39,978` 行上 `8` 并发 `13` 分片耗时 `309.47s`，产出 `overall_good_data_score = 4.51/5.0, P0=0, P1=6, P2=25, audit_clean_needed=1,786`，另一实测 9 并发 `219.73s / $6.92`，Prompt Cache `60.1%–62.7%`）、跨家族 `--provider astra` 盲审、`ds_data_qa_receipt.json` 不可变回执。
   - **四大结构性缺口**：
     - ① **只审不洗（Read-Only One-Pass）**：虽然产出 `curation_actions` 与 `new_python_checks_to_promote`（以及 `1,786` 条 `audit_clean_needed`），但完全靠人工回写规则、没有自动化的“设计算子 → 沙盒单测 → 误报门禁 → 执行产出 `cleaned_train.jsonl`”闭环；
     - ② **3D 视觉与执行盲区**：`data_qa_tools.py:cmd_inspect_images`（L1841–1935）仅对已有 PNG 做 `all(lo == hi)` 纯色检测，**从未在质检阶段调用已有的无头渲染检查器**（`judge_inspect_blender.py`（本地未发布）、`judge_inspect_threejs.cjs`（本地未发布）、`cad_inspect.py`（本地未发布）、`check_2d_v3.mjs`（本地未发布））测量 BVH 悬空、光影直方图、相机遮挡或 DINOv2/Depth 一致性；因此即便基于 `data_v4_clean` 派生出 `data_v4_pbr`（`35,614` 行 / `4,275` 条 3D 行），下游 `T3-ckpt200` 依然在 Blender 上跌至 `10/16`（Turn-1 `39.4 KB` 巨石崩塌、`5/6` 崩溃零看图）；
     - ③ **无演化记忆与防摆锤门禁**：没有版本化 `strategy_pool.json` 与 `experience_pool.jsonl`，也没有 Gold-Set `FPR ≤ 2%` 自动卡口，手改规则容易陷入“修一处伤十处”的摆锤震荡；
     - ④ **未闭环至训前 `verify-train-gate` 与下游 Proxy Canary**：`red.py`（本地未发布） L2286 的 `verify-train-gate` 目前仅校验三方绑定（`data_manifest` ↔ `leak_receipt` ↔ `data_audit_receipt`），尚未把清洗回执、视觉遥测与低成本下游代理微训（Canary）纳入硬门禁。
2. **上游 `GAIR-NLP/DataEvolve`（[`arXiv:2603.14420`](https://arxiv.org/abs/2603.14420)，[github.com/GAIR-NLP/DataEvolve](https://github.com/GAIR-NLP/DataEvolve)，深度拆解见 [02_gair_nlp_data_agents_deep_dive.md](./02_gair_nlp_data_agents_deep_dive.md)）源码核验与不可照搬之处**：
   - 上游 `pipeline.py` + `config.py` 提供了极佳的四阶段演化骨架：`observer/`（一次性观察 `10×10` 样本写 `experience_database.jsonl`）→ `prompt_designer/`（读经验池 + `get_best_prompt()` 继承 `source_id` 写 `prompt.jsonl`）→ `executor/`（调 `clean/sample_clean.sh` 对样本跑清洗）→ `quality_judge/`（评 `(text, refined_text)` 写回经验池并更新 `score_objective`）。
   - **但若直接照搬到 3D 多模态代码轨迹会立刻翻车**：① 上游面向纯文本预训练语料，靠 LLM 重写整条文本——直接重写 3D 多轮轨迹会**凭空编造未执行代码、破坏 `tool_call` JSON 与 `<image>` 标签计数**且成本失控；② 上游含交互式 `input("Re-run? (y/n)")`、无根目录 `LICENSE` 文件、无 SHA-256 回执、无防软链与凭据脱敏、无 3D 渲染遥测、无 `DataOrchestra` 式的 `Untouch` 旁路、无 Gold-Set `FPR` 防摆锤闸门、无下游 Proxy Canary。

### 1.1 核心架构映射总表（`GAIR DataEvolve + ProX + LIMI + DatasetResearch` → `ai-employees/rsi/data_evolve_3d/`）

| 能力模块 | 上游研究原型 | 我方现有 `ai-employees` 可复用资产 | `rsi/data_evolve_3d/` 目标实现与关键升级 |
|---|---|---|---|
| **Agent 1 · 观察发现** | `DataEvolve` `observer/` (`experience_database.jsonl`) | `data_qa_tools.py prep` (`row_offsets.bin` + `corpus_xray.json`) + `data_qa_harness.py` Stage 2 + `blue.py:negative_memory.jsonl` | **`observer.py` (`ObserverAgent`)**：合并 0-token X-Ray + **Stage-2 无头 3D 渲染遥测批统计** + `--failure-brief` 失败回溯 + `clean_ctrl*` 随机对照，输出结构化 `DefectCluster[]` 并双向同步负向记忆 |
| **Agent 2 · 策略设计** | `DataEvolve` `prompt_designer/` (`prompt.jsonl`) + `ProX` 程序化算子 | `swift_data_gate.py` + `audit_rules.py` + `rsi/sandbox.py`（`RLIMIT_*` 进程沙盒） | **`strategy_designer.py` (`StrategyDesignerAgent`)**：双轨产物——主产 **`prox_python_op`**（纯 stdlib 白名单 AST 确定性算子/轮次 `loss_mask` 手术器/`<think>` 裁剪器），辅产 **`l4_l5_bounded_prompt`**（仅限认知文本改写，硬锁源码 SHA-256 不可变）；**入池前必过 `sandbox.py` 单测 + Gold-100 `FPR ≤ 2%` 防摆锤硬门禁** |
| **Agent 3 · 清洗执行** | `DataEvolve` `executor/` + `ProX` 确定性执行 + `LIMI / LIMR` 选子集 | 128 核 CPU / 2.0 TiB RAM + `judge_inspect_blender.py` + `judge_inspect_threejs.cjs` + `cad_inspect.py` + `check_2d_v3.mjs` + 单卡 A100/H100 | **`cleaner_executor.py` + `render_telemetry.py` + `turn_surgeon.py` + `limi_selector.py`**：多核流式执行五级漏斗，逐行落盘 `row_quality_card.jsonl` 与 `surgical_diff_ledger.jsonl`，产出全量 **`cleaned_train.jsonl`** 与 `200–800` 条 **`limi_golden_seed.jsonl`** |
| **Agent 4 · 评测与代理门禁** | `DataEvolve` `quality_judge/` + `DatasetResearch` Proxy Eval | `eval_compare.py`（Kimi 8 并发换位盲审）+ `data_qa_harness.py`（`astra` 跨家族盲审）+ `red.py verify-train-gate` | **`quality_judge.py` + `proxy_canary.py`**：`Swap-Pair` 跨家族清洗前后成对盲评 + Gold-100 Spearman $\rho$/FPR 校验 + **廉价下游微训 Canary**（NLL 通道检 + 20 步 LoRA micro-SFT + 10 题 3D 快测 + `MF20` Gate A `<1 pp` 漂移），产出不可变 **`data_evolve_receipt.json`** 接入 `red.py verify-train-gate` 四方强绑定 |

---

## 2. 端到端系统架构与闭环状态机

```mermaid
flowchart TB
  IN["Raw Train/Val JSONL (只读)\n+ Optional --failure-brief\n+ Gold-100 Benchmark (50好/50毒)"]

  subgraph PREP["Stage 0 · 0-Token 预处理 & 3D 渲染遥测预热 (复用现有基建)"]
    P1["data_qa_tools.py prep\nrow_offsets.bin (8B/行) · row_meta.jsonl · corpus_xray.json"]
    P2["render_telemetry.py (仅扫 ~12% 3D 行, 32-64 CPU 核)\njudge_inspect_blender.py · judge_inspect_threejs.cjs\ncad_inspect.py --no-render · check_2d_v3.mjs · Photometric"]
    P3["1-GPU 冻结视觉编码 (单卡 A100/H100)\nDINOv2-L + SigLIP2 + Depth Anything V2 多视角一致性"]
    P1 --> P2 --> P3
  end

  subgraph LOOP["DataEvolve 演化内环 (max_iters = 3..5, 早停防过拟合)"]
    A1["Agent 1 · ObserverAgent\n合并 X-Ray + 遥测分布 + 分层切片 + clean_ctrl\n→ DefectCluster[] + ruled_out_hypotheses"]
    MEM[("D/rsi/data_evolve/pools/\nexperience_pool.jsonl (flock append-only)\nstrategy_pool.json (versioned DAG)")]
    A2["Agent 2 · StrategyDesignerAgent\n生成两类候选策略:\n1) prox_python_op (AST/遥测/loss_mask/think裁剪)\n2) l4_l5_bounded_prompt (源码SHA256不可变)"]
    GATE{"Anti-Pendulum 准入门禁\n1) AST 白名单安全扫描\n2) rsi/sandbox.py 单测 & Schema 守恒\n3) Gold-100: FPR <= 2.0% & ΔRecall >= 0"}
    A3S["CleanerExecutor (Sample Mode)\n在分层探测集 (50-100 行/桶) 试跑候选策略"]
    A4J["Agent 4A · QualityJudge (跨家族 Swap-Pair)\nBefore/After 成对盲评 + Gold Spearman ρ\n更新 experience_pool & strategy score"]

    A1 --> MEM
    MEM --> A2
    A2 --> GATE
    GATE -- "FAIL (记录 rejected_fp_gate 负向经验)" --> MEM
    GATE -- "PASS (promote candidate)" --> A3S --> A4J --> MEM
    A4J -- "仍有确认 P0/P1 且 Δscore >= 0.05" --> A2
  end

  subgraph FULL["全量流式执行 & 下游 Proxy Canary 终审"]
    A3F["Agent 3 · CleanerExecutor (Full Streaming Mode)\n按冻结 strategy_pool_sha256 全量流式清洗\n→ cleaned_train.jsonl + limi_golden_seed.jsonl\n+ row_quality_card.jsonl + surgical_diff_ledger.jsonl"]
    A4C["Agent 4B · ProxyCanary (DatasetResearch 代理门禁)\n1) Val 5 通道 NLL 快检 (3 min)\n2) 20-step LoRA Micro-SFT (Qwen4-35B-A3B / 27B)\n3) 10-case 3D 快测 + MF20 Gate A (漂移 < 1 pp)"]
    RCPT["不可变 data_evolve_receipt.json (SHA-256)\n→ red.py verify-train-gate 四方强绑定\n→ blue.py negative_memory.jsonl 同步"]
    A3F --> A4C --> RCPT
  end

  IN --> PREP --> A1
  A4J -- "收敛 / 达 max_iters / 锁定 best_strategy_bundle" --> A3F
```

### 2.1 四大 Agent 的职责契约与关键防错设计

#### Agent 1：`ObserverAgent`（`rsi/data_evolve_3d/observer.py`）
- **输入**：
  1. `prep_dir` 产物（`prep_manifest.json`、`corpus_xray.json`、`row_offsets.bin`、`row_meta.jsonl`、`slices/<id>/slice_stats.json`）；
  2. `render_telemetry.jsonl` 批统计摘要（按 `channel × backend` 汇总：渲染崩溃率、BVH 悬空 `gap_m > 0.02` 比例、黑屏/欠曝 `lum_p50 < 20` 或 `black_pixel_pct > 0.85` 比例、过曝 `clipped_white_pct > 0.40` 比例、相机视锥占比 `< 0.08` 或 `> 0.92` 比例、DINOv2/Depth 多视角一致性分位数、盲目 `read_image` 视觉自夸矛盾率）；
  3. 历史 `experience_pool.jsonl` + `D/rsi/negative_memory.jsonl`（防止反复把已排除的误报重新提报）；
  4. 可选 `--failure-brief`（如最新评估报告中 Blender 39.4KB 巨石脚本、L3/L4 `aesthetic_lighting = 4.75` 等真实失败回溯线索）。
- **执行机制**：复用 `data_qa_harness.py` 的 `ThreadPoolExecutor` 并发只读模式（`kimi-k3.1-pro` 默认；若输入含 Kimi 合成数据则自动对对应分片强制切换跨家族 `--provider astra` / `deepseek`），每个 Worker 可通过 `data_qa_tools.py fetch --window-around` 和新增的 `data_qa_tools.py fetch-telemetry --rows ...`（毫秒级同时拉取源码窗口 + 渲染遥测 JSON + 关键帧路径）做至多 `8` 次取证。
- **输出**：结构化 `DefectCluster[]`（每个簇含 `cluster_id`、`channel`、`backend`、`severity`、`status: confirmed|candidate|expected`、`affected_rows`、`msg_indices`、`telemetry_signature`、`recommended_op_family: prox_python_op | turn_loss_mask | l4_l5_repair | hard_reject`）与 `ruled_out_hypotheses[]`。

#### Agent 2：`StrategyDesignerAgent`（`rsi/data_evolve_3d/strategy_designer.py`）
- **核心设计原则（ProX 确定性优先 + Anti-Pendulum 防摆锤）**：
  - 读入 `experience_pool.jsonl`（含所有历史被拒算子的 `rejection_reason` 与误杀行号）和当前最优策略父节点 `parent_strategy_id`。
  - **强制算子分层优先级**：能用 `$0` 确定性 `prox_python_op` 解决的缺陷，**严禁**生成高成本且有幻觉风险的 LLM 改写策略！
  - **两类受控策略产物**：
    1. **`prox_python_op`（纯 Python AST 白名单算子）**：必须实现固定接口 `def transform_row(row: dict, telemetry: dict | None) -> tuple[str, dict, list[dict]]:`，返回 `(action, new_row, diff_events)`，其中 `action ∈ {"keep", "drop", "mask_turns", "trim_think", "clean_span", "fix_schema"}`。模块顶部禁止任何非白名单 `import`（仅允许 `ast, copy, hashlib, json, math, re, statistics`），通过自定义 AST 校验器拦截 `open/eval/exec/__import__/os/subprocess/socket`。
    2. **`l4_l5_bounded_prompt`（有界 L4/L5 认知改写配置）**：严格限定 `allowed_fields`（仅限 `think_block` 冗余压缩或 `read_image` 后的视觉诊断文本对齐真实 `Render_t` 遥测与 `CodeDiff_{t+1}`），并强制绑定 **`code_immutability_check: true`**——执行后校验所有代码块与 `tool_call.arguments` 的规范 SHA-256 与改写前 100% 字节一致，任何未经沙盒重跑的代码篡改一律自动回滚拒收！
  - **三道入池硬门禁（`operator_gate.py`）**：
    1. **静态 AST 安全扫描 + Schema 回归**：验证不越权、不破坏 `swift_data_gate.validate_row` 的全部 39 项 P0（特别是 `image_tag_count_mismatch`、`parallel_tool_call_loss_mismatch`、`assistant_tool_call_loss_mismatch`、`zero_trainable_turns`）；
    2. **`rsi/sandbox.py` 隔离单测**：在 `RLIMIT_AS=512 MiB, RLIMIT_CPU=10s, RLIMIT_NOFILE=128` 临时空目录中运行算子自带的 `unit_tests` + 框架幂等性测试（`op(op(x)) == op(x)`）；
    3. **Gold-100 误报门禁（Anti-Pendulum Gate）**：在冻结人工金标集 `gold_100.jsonl`（50 条全渠道验证正例 + 50 条已知投毒反例，覆盖 Blender 单体正例、Three.js 多轮正例、合法空 `<think>`、合法无参 `TaskList`、`behavior_pair` 等高危易误杀边界）上运行，**硬性要求**：
       - `gold_good_false_positive_rate <= 0.02`（50 条正例至多误伤 1 条，且 `drop` 误杀必须为 `0`！）；
       - `gold_bad_recall_delta >= 0.0`（且对目标缺陷族召回净增 `> 0`）；
       - `new_p0_introduced == 0`。
       - 未过门禁的算子直接标为 `status="rejected_fp_gate"` 并把被误伤的金标行特征写入 `experience_pool.jsonl`，防止下一轮震荡重犯。

#### Agent 3：`CleanerExecutor`（`rsi/data_evolve_3d/cleaner_executor.py` + 3 个子模块）
- **流式零内存爆炸设计**：按 `row_offsets.bin` 将大文件切成 1,000 行/片，通过 `ProcessPoolExecutor` 在 32–64 个 CPU Worker 上流式执行五级漏斗，严禁任何 Worker 全量加载 1.2 GB 文件：
  1. **Stage 1（`$0` AST / 协议 / `prox_python_op` 清洗）**：执行 `strategy_pool.json` 中按 `execution_order` 排序的 `active` 确定性算子（含 `swift_data_gate` P0 硬拦截、`audit_rules` 凭据跨轮脱敏、`<think>` 重复循环与超长冗余裁剪、孤立不可恢复 compaction tail 标记）。
  2. **Stage 2（`$0` 无头 3D 渲染遥测与视觉编码，仅针对 3D 行）**：`render_telemetry.py` 按后端路由复用现有已验证脚本，**仅对通过 Stage 1 的 3D 行（如 `data_v4_pbr` 中约 `4,275` 行，占全库 `12%`）执行**：
     - **Blender (`3d_prior_blender` / Blender multi-turn)**：在临时目录提取最终及关键中间 `.py` 脚本，调用现有 `judge_inspect_blender.py`（本地未发布）（Blender 5.0 隔离容器 `bench-3d-sandbox:local` 或本机 headless，快速档 `16` spp + OIDN），直接获取 **BVH 表面接触/悬空 `gap_m`、`light_inventory`、`material_node_summary`、`judge_lit`、4 视角 PNG**；
     - **Three.js (`3d_prior_threejs` / Three.js multi-turn)**：在临时目录解压页面文件，调用现有 `judge_inspect_threejs.cjs`（本地未发布）（内存注入 `WebGLRenderer` Hook，零改盘），直接获取 **`mesh_count`、`instanced_mesh_count`、`lights`、`subject_bbox`、`motion_telemetry`、控制台报错数、多视角 PNG**；
     - **CadQuery**：调用 `cad_inspect.py`（本地未发布） `--no-render`（`<0.8s`/行，现行脚本已于 L794–804 内置 `!common.IsDone()` 体素降级 `_voxel_overlap_mm3` 防漏洞）提取 OCCT `BRepCheck_Analyzer`、实体连通数、两两 `0.0 mm³` 布尔干涉与 `--probe` 参数响应；
     - **2D Web Animation**：调用 `check_2d_v3.mjs`（本地未发布） 提取 DOM 溢出、文本重叠、`k=21` 留白与像素差分；
     - **统一光度直方图 + 1-GPU 冻结视觉特征（`photometric_dino.py`）**：对每张自产/渲染 PNG 计算亮度 `p5/p50/p95`、纯黑像素占比（`lum < 8`）、过曝白像素占比（`lum > 248`）、局部对比度标准差、边缘密度；可选在单卡 A100/H100 批量跑冻结 **`DINOv2-L` + `SigLIP2` + `Depth Anything V2 Small`**（与 `CodingDINO` [`arXiv:2611.40817`](https://arxiv.org/abs/2611.40817) 同口径），计算多视角语义一致度与前景深度有效率，全部汇总写入 **`row_quality_card.jsonl`**。
  3. **Stage 3（`turn_surgeon.py` · 轮次级手术 `loss_mask` — Action B，融合 `MED` [`arXiv:2602.01334`](https://arxiv.org/abs/2602.01334) 因果拆解与 `DataOrchestra` [`arXiv:2607.24717`](https://arxiv.org/abs/2607.24717) `Untouch` 旁路）**：
     - 对高质量正常行直接走 `untouch_keep` 零改写旁路（防止过洗退化）；针对稀缺多轮 3D 轨迹中的局部坏轮，不再“一刀切删整行”，而是精准将有害轮（`Call Harm / Schema Harm`）设为 `"loss": false`，完整保留真实视觉修复轮（`Call Gain`）为 `"loss": true`：
       - **Turn-1 巨石脚本倾倒轮**（`Write > 32 KB` 且未经先行骨架渲染直接写死，随后触发报错）→ 掩码为 `loss: false`，保留其后“报错 → `read_image` → 局部 `Edit` 修复成功”的黄金恢复段为 `loss: true`；
       - **连续报错原地打转轮 / 退步编辑轮**（`Render_{t+1}` 遥测分低于 `Render_t` 或触发语法回退）→ 掩码为 `loss: false`；
       - **对着黑屏/省略图盲目自夸轮**（`lum_p50 < 12` 或前轮为 `(omitted older viewport image)` 却给出具体光影赞美）→ 掩码为 `loss: false`（或送 Stage 4 做 L4/L5 有界修复）；
       - **`CompactionRL`（[`arXiv:2607.05378`](https://arxiv.org/abs/2607.05378)）铁律保护**：上下文压缩的 `<summary>` 交接轮**强制维持 `loss: true`**（实证 mask 摘要轮在 `Terminal-Bench 2.0` 掉 `-7.8 pp`）；若同一消息组含并行 `tool_call`，严格保持整组 `loss` 标志一致以通过 `swift_data_gate.py` 的 `parallel_tool_call_loss_mismatch` 校验；若手术后剩余可训轮数为 `0` 则自动降级为 `Action A (drop)`。
  4. **Stage 4（有界 L4/L5 LLM 局部认知修复 — Action C）**：仅对 `row_quality_card` 标记为 `near_miss_repairable` 的高价值 3D 行（默认上限 `<= 600` 行）运行，执行后必过 **源码 SHA-256 不可变校验 + `swift_data_gate.validate_row` 零 P0 校验**，失败自动回退原行（或转为 `loss_mask`）。
  5. **Stage 5（`limi_selector.py` · `LIMI / LIMR` 黄金种子筛选 — Action D）**：在所有存活的优质 3D 轨迹上计算综合价值分：
     $$\text{Score}_{\text{LIMI}}(r) = 0.30\,Q_{\text{scene\_photo}}(r) + 0.30\,Q_{\text{causal\_visual\_edit}}(r) + 0.25\,Q_{\text{vlm\_jury}}(r) + 0.15\,D_{\text{diversity\_margin}}(r)$$
     按 `backend × scene_complexity × edit_pattern` 分层贪心去重（15-词 shingle + DINOv2 特征余弦去重 `< 0.92`），产出 **`limi_golden_seed.jsonl`**（`200–800` 条高信息密度轨迹，直接供给 **`Qwen4-35B-A3B` Zero-SFT / 极简种子 RL 或 RFT**！），同步产出全量 **`cleaned_train.jsonl`** 与每行操作审计账本 **`surgical_diff_ledger.jsonl`**。

#### Agent 4：`QualityJudge` & `ProxyCanary`（`quality_judge.py` + `proxy_canary.py`）
- **4A · 跨家族质量裁判（`quality_judge.py`）**：
  - **严格异族红线**：遵循 `ds-data-qa/SKILL.md` §4，凡由 `kimi-k3.1-pro` 合成的 3D 数据，禁止仅用 Kimi 自评，自动启用 **`--provider astra` (`gpt-6.2-astra`)** 或 **`deepseek-v4.1-flash-1017`** 做跨家族盲审；对 `DeepSeek` 合成数据或一般数据默认 8 并发 **`kimi-k3.1-pro`**（复用 `eval_compare.py` 已验证的 `AB+BA` 匿名换位 `Swap-Pair` + 3 票争议裁决 + `62.7%` Prompt Cache）。
  - **三维量化验收**：① 清洗前后成对胜率（`cleaned_win_rate`）；② 在 `gold_100.jsonl` 上的 `FPR <= 2.0%`、Recall 与 Spearman $\rho \ge 0.75$；③ 将漏网的新缺陷结构化回写至 `experience_pool.jsonl`，决定是否触发下一轮 `StrategyDesigner` 演化（默认 `max_iters=3`，最高 `5`；连续 2 轮 `Δgold_f1 < 0.01` 或 `Δpairwise_win < 0.02` 自动收敛早停）。
- **4B · 下游代理金丝雀（`proxy_canary.py`，复刻 `DatasetResearch` 廉价真实验证）**：
  - 绝不盲信单靠 LLM Judge 涨分就烧 16–24 卡全量开训！在放行 `cleaned_train.jsonl` 前，执行两级廉价代理校验：
    - **Canary L1（单卡验证通道 NLL 快检，~3 min，1×H100/A100）**：检验全通道（3D + 4 个通用验证通道 `coding / swe_agent / math_stem / general_qa`）损失分布与 Token 长度/思考占比偏移，拦截类似 `T3-v4-pbr` 隐藏的通用通道反弹；
    - **Canary L2（20 步 LoRA 微训金丝雀，~25–35 min，1×8 H100 节点）**：用 `cleaned_train.jsonl` 的分层子样（或 `limi_golden_seed.jsonl` + 通用锚点）在目标底座上跑 **20 步 LoRA micro-SFT**（**`Qwen4-35B-A3B`** 走 FSDP2 host-pinned PLE `r=8`；或 **`Qwen3.8-27B`** 走 `swift:4.6.1` LoRA `r=16`），训完自动复用现有 `eval_runner.py` 契约跑 **10 题 3D 快测（5 Three.js + 5 Blender，核查零巨石崩溃、有效 `read_image` 次数与 `aesthetic_lighting` 非退化）+ `MF20` Gate A（`deepseek-v4.1-flash-1017` 裁判，实测 `115.8s`）**，用完 `finally` 强制清卡归零并落 `gpu_release_receipt.json`。
  - **硬放行门禁**：`3D_canary_pass_delta >= 0` 且 `3D_monolith_crash == 0` 且 `MF20_net_delta_pp >= -1.0` 且 `MF20_length_cuts_delta <= 0`。
- **4C · 不可变回执与 `red.py verify-train-gate` 四方强绑定**：
  - 产出不可变规范 JSON **`data_evolve_receipt.json`**，并向 `audit_rules.py:verify_training_dual_gates()` 与 `red.py verify-train-gate` 增加最小向后兼容扩展：
    - 当轮次目录 `rdir` 下存在 `data_evolve_receipt.json`（或传入 `--require-data-evolve`）时，自动启用 **Quad-Binding（四方强绑定）**：
      `data_manifest.data_sha256 == leak_receipt.train_sha256 == data_audit_receipt.input_sha256 == data_evolve_receipt.cleaned_output_sha256`（且 `evolve_status == "pass"`, `gold_fpr <= 0.02`, `proxy_canary.verdict == "pass"`, `evolve_ts >= manifest_ts` 或由 `data_evolve` 同步生成的新 `data_manifest.json` 严格同源绑定），同时把 `ruled_out` / `rejected_fp_gate` 负向经验按 `blue.py:record_negative_memory()` 幂等写入 `D/rsi/negative_memory.jsonl`。

---

## 3. 精确目录树、核心 JSON Schemas、Agent Prompt 契约与 CLI 规范

### 3.1 代码仓与运行态目录树（严格遵循 `rsi/config.json` 单写者分区）

```text
# 1) 代码仓（sole_writer = dev, git_tracked = true, 纯 Python 3.10+ stdlib 主控）
${WORKSPACE}/ai-employees/rsi/data_evolve_3d/
├── __init__.py
├── cli.py                  # 主入口：--request / --output / --self-test / --resume / --verify-binding
├── schemas.py              # 复用 rsi/contract.py validate_schema() 定义全部 4 份强 Schema
├── pools.py                # experience_pool.jsonl (flock append-only) & strategy_pool.json (原子 DAG)
├── render_telemetry.py     # 3D 多核无头渲染调度（复用 3d-animation-agent/scripts/ 现成检查器）
├── photometric_dino.py     # Photometric 直方图（CPU）+ 可选 1-GPU DINOv2-L/SigLIP2/Depth 批算
├── observer.py             # Agent 1: ObserverAgent（消费 prep + render_telemetry → DefectCluster[]）
├── strategy_designer.py    # Agent 2: StrategyDesignerAgent（生成 prox_python_op & l4_l5_prompt）
├── operator_gate.py        # 静态 AST 白名单 + rsi/sandbox.py 单测 + Gold-100 FPR <= 2% 硬闸门
├── turn_surgeon.py         # 轮次级手术 loss_mask（保恢复轮、保 Compaction 摘要轮、保并行 tool_call 一致）
├── cleaner_executor.py     # Agent 3: 多核流式执行引擎 + L4/L5 源码不可变修复 + surgical_diff_ledger
├── limi_selector.py        # LIMI/LIMR 黄金子集打分与多样性贪心筛选（200-800 条）
├── quality_judge.py        # Agent 4A: 跨家族 Swap-Pair 盲评 + Gold Spearman ρ/FPR 校准
├── proxy_canary.py         # Agent 4B: 通道 NLL 快检 + 20 步 LoRA Micro-SFT + 10 题 3D + MF20 Gate A
├── prompts.py              # 固化版本化 Prompt 模板（含零凭据回显、防摆锤与源码不可变约束）
└── builtin_ops/            # 首批内置已验真确定性 ProX 算子（Phase 1 开箱即用）
    ├── op_monolith_blender_mask.py     # Turn-1 >32KB 巨石脚本报错轮 loss=False 手术器
    ├── op_orphan_compact_filter.py     # 孤立不可恢复 compaction tail 分流器
    ├── op_think_slack_trimmer.py       # 重复循环/脉冲超长 <think> 裁剪器
    ├── op_blind_read_image_guard.py    # 黑屏/省略图视觉自夸轮 loss=False 手术器
    └── op_3d_telemetry_hard_gate.py    # BVH 悬空/黑屏/相机裁切/CAD干涉硬拒绝算子

# 2) 配套单元测试（并入 ai-employees/tests/ 回归基线）
${WORKSPACE}/ai-employees/tests/
└── test_data_evolve_3d.py  # 0-token 离线全链单测（AST拦截、sandbox限额、Gold FPR门禁、loss_mask不变量、四方绑定）

# 3) 运行态数据区（sole_writer = rsi-lead, git_tracked = false）
${SHARED_DATA}/ai-employees/rsi/data_evolve/
├── gold/
│   ├── gold_100.jsonl                  # 人工金标冻结集（50 良 + 50 毒，含 SHA-256 锁盘）
│   └── gold_100.manifest.json          # 金标版本、标注口径与标签分布
├── pools/
│   ├── experience_pool.jsonl           # 跨轮累积经验池（flock 独占锁、幂等按 exp_id、上限 50 MiB）
│   ├── strategy_pool.json              # 版本化策略 DAG（含 active/candidate/rejected_fp_gate/retired）
│   └── ops_archive/<strategy_id>.py    # 经沙盒与 FPR 验收的不可变 Python 算子源码快照
└── runs/<evolve_run_id>/
    ├── prep/                           # 复用 data_qa_tools.py prep 产物（row_offsets.bin 等）
    ├── telemetry/
    │   ├── render_telemetry.jsonl      # 3D 场景图 + 光度 + DINOv2/Depth 逐行遥测
    │   └── thumbs/<row_id>/            # 可选渲染预览缩略图（供 VLM Jury 复用，跑完可定期 GC）
    ├── iterations/iter_01..05/         # 每轮 Observer / Designer / Sample Clean / Judge 完整证据
    ├── outputs/
    │   ├── cleaned_train.jsonl         # 清洗后全量训练集
    │   ├── limi_golden_seed.jsonl      # 200-800 条 LIMI/LIMR 黄金种子集
    │   ├── row_quality_card.jsonl      # 每行完整四级质量卡（流式 JSONL）
    │   ├── surgical_diff_ledger.jsonl  # 每行增删改/loss_mask/L4 改写不可变审计日志
    │   └── data_manifest.json          # 同步生成的下游标准 manifest（供 red.py 消费）
    ├── canary/                         # ProxyCanary NLL + 20-step LoRA + 3D/MF20 评测与清卡回执
    ├── EVOLVE_REPORT.md                # 人类可读演化总结（对比每轮 Gold F1/FPR 与前后样本）
    └── data_evolve_receipt.json        # 不可变规范 JSON 总回执（接入 red.py verify-train-gate）
```

---

### 3.2 四大核心数据结构精确 JSON Schema

#### （1）`experience_pool.jsonl`（每行一条，继承 `blue.py:record_negative_memory` 的 `flock` 幂等追加与防凭据红线）

```json
{
  "schema": "rsi-data-evolve-experience-v1",
  "exp_id": "exp_20261207_blender_monolith_001",
  "recorded_at": "2026-12-07T08:15:00+00:00",
  "evolve_run_id": "de-v4pbr-20261207",
  "source_agent": "observer | quality_judge | operator_gate | proxy_canary",
  "category": {
    "channel": "3d_prior_blender | 3d_multiturn | 3d_prior_threejs | cadquery | 2d_web | swe_agent | general",
    "backend": "blender | threejs | cadquery | canvas2d | text"
  },
  "outcome": "confirmed_defect | ruled_out | rejected_fp_gate | effective_fix | canary_regression",
  "defect_code": "blender_turn1_monolith_zero_visual_read",
  "telemetry_signature": {
    "write_chars_p50": 39400,
    "read_image_count": 0,
    "lum_p50_lt_20_rate": 0.18
  },
  "evidence": {
    "affected_rows_count": 142,
    "denominator": 786,
    "sample_rows": [104, 219, 388],
    "msg_indices": [2],
    "round_relative_ref": "iterations/iter_01/observer_clusters.json#cluster_02"
  },
  "lesson_zh": "单轮 >32KB 且无骨架渲染步骤的 Blender 样本直接全删会损失 18% 材质先验；改为保留合法后置修复轮、仅 mask 报错倾倒轮或降权至 3d_prior 可使 Gold FPR 保持 0.0%。",
  "related_strategy_id": "strat_op_monolith_v2",
  "synced_to_negative_memory": true
}
```

#### （2）`strategy_pool.json`（版本化演化 DAG，追踪谱系 `parent_strategy_id`、沙盒证明与 Gold-100 误报门禁结果）

```json
{
  "schema": "rsi-data-evolve-strategy-pool-v1",
  "pool_version": "1.2.0",
  "updated_at": "2026-12-07T09:10:00+00:00",
  "gold_manifest_sha256": "<64-hex>",
  "active_bundle_sha256": "<64-hex>",
  "strategies": [
    {
      "strategy_id": "strat_blender_dark_and_float_v2",
      "parent_strategy_id": "strat_blender_dark_and_float_v1",
      "iteration": 2,
      "status": "active",
      "op_type": "prox_python_op",
      "target_channels": ["3d_prior_blender", "3d_multiturn"],
      "target_backends": ["blender"],
      "execution_order": 20,
      "code_path": "pools/ops_archive/strat_blender_dark_and_float_v2.py",
      "code_sha256": "<64-hex>",
      "design_rationale_zh": "结合 judge_inspect_blender.py BVH gap_m 与亮度直方图，拦截全黑/严重悬空废片，豁免刻意夜景/发光自照明场景（emissive_count > 0 且 lum_p95 >= 90）。",
      "code_immutability_enforced": true,
      "gate_proof": {
        "ast_whitelist_passed": true,
        "sandbox_receipt_sha256": "<64-hex>",
        "unit_tests_passed": "6/6",
        "idempotency_passed": true,
        "swift_gate_new_p0": 0,
        "gold_eval": {
          "gold_good_total": 50,
          "gold_good_fp_count": 0,
          "gold_good_fpr": 0.0,
          "gold_good_dropped": 0,
          "gold_bad_total": 50,
          "gold_bad_recall": 0.88,
          "gold_f1": 0.9362,
          "passed_anti_pendulum_gate": true
        }
      },
      "judge_scores": {
        "pairwise_win_rate_vs_raw": 0.84,
        "vlm_spearman_rho_on_gold": 0.81,
        "judge_model": "gpt-6.2-astra",
        "cross_family_verified": true
      }
    }
  ]
}
```

#### （3）`row_quality_card.json`（单行全维质量卡，作为 `row_quality_card.jsonl` 的每行结构）

```json
{
  "schema": "rsi-data-evolve-row-card-v1",
  "row": 1042,
  "channel": "3d_multiturn",
  "backend": "blender",
  "source_id": "3dcf_bld_0042",
  "byte_offset": 184920312,
  "raw_row_sha256": "<64-hex>",
  "stage1_ast_topology": {
    "swift_p0": [],
    "swift_p1": ["omitted_image_before_supervised_observation"],
    "audit_bucket": "clean_needed",
    "max_write_chars": 18420,
    "is_compact_recovery_tail": false,
    "think_share_of_sup": 0.41,
    "write_to_edit_ratio": 0.25,
    "passed": true
  },
  "stage2_render_telemetry": {
    "executed": true,
    "engine": "blender-5.0.0",
    "elapsed_s": 4.3,
    "render_ok": true,
    "mesh_count": 19,
    "bvh_max_floating_gap_m": 0.004,
    "frustum_occupancy_pct": 0.42,
    "light_count": 3,
    "judge_lit_fallback": false,
    "pbr_node_ratio": 0.89,
    "photometric": {
      "lum_p5": 14.2,
      "lum_p50": 112.6,
      "lum_p95": 228.4,
      "black_pixel_pct": 0.06,
      "clipped_white_pct": 0.01,
      "local_contrast_std": 41.8
    },
    "frozen_vision": {
      "dinov2_multiview_sim": 0.84,
      "siglip2_prompt_align": 0.78,
      "depth_valid_ratio": 0.91
    }
  },
  "stage3_causal_turns": {
    "total_assistant_turns": 6,
    "visual_read_turns": 3,
    "grounded_visual_edits": 2,
    "blind_self_praise_turns": [3],
    "regressive_edit_turns": [],
    "masked_msg_indices": [7],
    "preserved_summary_msg_indices": []
  },
  "stage4_vlm_jury": {
    "invoked": true,
    "judge_model": "gpt-6.2-astra",
    "prorubric_pass": true,
    "scores": {
      "geometry_structure": 4.5,
      "aesthetic_lighting": 4.2,
      "visual_grounding": 4.0,
      "edit_hygiene": 4.6
    },
    "composite_score": 4.33
  },
  "final_decision": {
    "action": "mask_turns",
    "limi_utility_score": 0.864,
    "selected_for_limi_golden": true,
    "applied_strategy_ids": ["strat_blind_read_mask_v1", "strat_think_trim_v2"],
    "cleaned_row_sha256": "<64-hex>"
  }
}
```

#### （4）`data_evolve_receipt.json`（不可变规范总回执，直接接入 `red.py verify-train-gate`）

```json
{
  "v": 1,
  "schema": "rsi-data-evolve-receipt-v1",
  "evolve_run_id": "de-v4pbr-20261207",
  "rules_version": "3.0.0",
  "completed_at": "2026-12-07T11:42:18+00:00",
  "status": "pass",
  "exit_code": 0,
  "input": {
    "raw_train_jsonl": "${SHARED_DATA}/3d-agent-sft/.../train.swift.jsonl",
    "raw_input_sha256": "<64-hex>",
    "raw_rows_scanned": 35614,
    "reached_eof": true
  },
  "evolution": {
    "iterations_run": 3,
    "stop_reason": "converged_delta_f1_lt_0.01",
    "strategy_pool_sha256": "<64-hex>",
    "active_strategy_ids": [
      "strat_blender_dark_and_float_v2",
      "strat_monolith_turn_mask_v1",
      "strat_blind_read_mask_v1",
      "strat_think_slack_trim_v1"
    ],
    "rejected_strategies_count": 2
  },
  "outputs": {
    "cleaned_train_jsonl": "${SHARED_DATA}/ai-employees/rsi/data_evolve/runs/de-v4pbr-20261207/outputs/cleaned_train.jsonl",
    "cleaned_train_sha256": "<64-hex>",
    "cleaned_rows": 33418,
    "limi_golden_seed_jsonl": "${SHARED_DATA}/ai-employees/rsi/data_evolve/runs/de-v4pbr-20261207/outputs/limi_golden_seed.jsonl",
    "limi_golden_sha256": "<64-hex>",
    "limi_golden_rows": 640,
    "action_counts": {
      "untouch_keep": 29104,
      "mask_turns": 3128,
      "l4_l5_repaired": 412,
      "trim_or_clean_span": 774,
      "hard_reject_drop": 2196
    },
    "bucket_conservation_ok": true
  },
  "render_telemetry_summary": {
    "three_d_rows_total": 4275,
    "three_d_rendered_ok": 3918,
    "three_d_render_failed": 357,
    "infra_error_retries": 4,
    "infra_error_unresolved": 0
  },
  "gold_benchmark_gate": {
    "gold_manifest_sha256": "<64-hex>",
    "gold_good_fpr": 0.0,
    "gold_good_dropped": 0,
    "gold_bad_recall": 0.92,
    "vlm_spearman_rho": 0.83,
    "passed": true
  },
  "proxy_canary": {
    "enabled": true,
    "base_model": "Qwen4-35B-A3B",
    "mode": "nll_plus_20step_lora_sft",
    "val_general_nll_max_rebound": 0.0004,
    "three_d_smoke_pass": "10/10",
    "three_d_monolith_crashes": 0,
    "mf20_net_delta_pp": 0.0,
    "mf20_length_cuts_delta": 0,
    "gpu_release_receipt_sha256": "<64-hex>",
    "verdict": "pass"
  },
  "cost_and_timing": {
    "wall_clock_s": 4120.5,
    "api_usd_est": 34.80,
    "gpu_hours": 3.8
  },
  "artifacts": {
    "out_dir": "${SHARED_DATA}/ai-employees/rsi/data_evolve/runs/de-v4pbr-20261207",
    "evolve_report_md": ".../EVOLVE_REPORT.md",
    "row_quality_card_jsonl": ".../outputs/row_quality_card.jsonl",
    "surgical_diff_ledger_jsonl": ".../outputs/surgical_diff_ledger.jsonl"
  }
}
```

---

### 3.3 核心 Agent Prompt 契约要点（`rsi/data_evolve_3d/prompts.py`）

1. **`ObserverAgent` Prompt 契约**：继承 `data_qa_harness.py:build_slice_brief()` 的全部反误报与零凭据红线，额外注入 `render_telemetry_summary`（按 `channel × backend` 的 BVH 悬空、亮度分位、DINO/Depth 异常列表）并要求每个 `DefectCluster` **必须指明能否由 `$0` `prox_python_op` 解决**；同时强制读取 `experience_pool.jsonl` 避免重复提出已被证伪假设。
2. **`StrategyDesignerAgent` Prompt 契约**：
   - 输入：`DefectCluster[]` + `experience_pool.jsonl`（含所有历史 `rejected_fp_gate` 教训）+ 当前最优父策略 `parent_strategy`；
   - 硬约束：① 优先输出纯 Python 确定性算子 `transform_row(row, telemetry)`（严禁非白名单 import / I/O / 网络），附带 ≥3 条正反例单元测试（必须包含 1 条刻意防误杀边界用例）；② 对多轮轨迹缺陷**优先生成 `mask_turns`（轮次级 `loss: false`）而非粗暴 `drop`**，并强制遵守 `CompactionRL` 摘要轮保留 `loss: true` 与并行 `tool_call` 同掩码不变量；③ 仅当确定性算子无法处理认知文本缺陷时才允许提出 `l4_l5_bounded_prompt`，且必须声明 `code_immutability_enforced=true`。
3. **`QualityJudge` Prompt 契约**：输入 `(raw_card, cleaned_card, diff_summary, rendered_multi_view_pngs)`，严格执行 **Commit-Before-Inspect**（先据 prompt 列出 3–5 项必现视觉/几何锚点再评图）+ **`ProRubric` 合取门禁**（硬缺陷一票否决）+ **双序匿名换位 `AB+BA`（`Swap-Pair`）**，输出结构化 JSON 并为每条未解决残余缺陷写明可供下一轮 `StrategyDesigner` 消费的精准根因标签。

---

### 3.4 统一 CLI 规范与 `red.py verify-train-gate` 集成接口

完全对齐 `rsi/data_qa_harness.py` / `rsi/sandbox.py` / `rsi/red.py` 的 RSI v1.1 CLI 合同（标准退出码：`0=pass, 2=blocked/invalid, 3=incomplete, 4=flagged_review, 5=timeout`）：

```bash
# 1) 0-token 离线自检（验证 AST 白名单拦截、sandbox.py 限额、Gold FPR 门禁拒收、loss_mask 守恒与四方绑定）
python3 ${WORKSPACE}/ai-employees/rsi/data_evolve_3d/cli.py --self-test

# 2) 仅执行 Stage 0-2 0-token 3D 无头渲染遥测预热（128 核主机 32-48 并发，可安全 --resume）
python3 ${WORKSPACE}/ai-employees/rsi/data_evolve_3d/cli.py telemetry \
  --dataset ${SHARED_DATA}/3d-agent-sft/.../train.swift.jsonl \
  --out-dir ${SHARED_DATA}/ai-employees/rsi/data_evolve/runs/<run_id> \
  --cpu-workers 48 --dino-gpu cuda:0 --resume

# 3) 完整四 Agent 演化 + 全量清洗 + LIMI 选种 + ProxyCanary（支持 --request req.json）
python3 ${WORKSPACE}/ai-employees/rsi/data_evolve_3d/cli.py evolve \
  --dataset ${SHARED_DATA}/3d-agent-sft/.../train.swift.jsonl \
  --val-dataset ${SHARED_DATA}/3d-agent-sft/.../validation.swift.jsonl \
  --source-index ${SHARED_DATA}/3d-agent-sft/.../source_index.train.jsonl \
  --failure-brief ${SHARED_DATA}/ai-employees/rsi/rounds/<prev_round>/weakness_report.json \
  --gold-set ${SHARED_DATA}/ai-employees/rsi/data_evolve/gold/gold_100.jsonl \
  --out-dir ${SHARED_DATA}/ai-employees/rsi/data_evolve/runs/<run_id> \
  --output ${SHARED_DATA}/ai-employees/rsi/rounds/<round_id>/data_evolve_receipt.json \
  --observer-provider kimi --judge-provider astra --max-iters 3 \
  --limi-target-rows 600 --canary-model Qwen4-35B-A3B --resume

# 4) 升级后的 red.py verify-train-gate 四方强绑定校验（在现有三方绑定基础上增加 data_evolve_receipt.json）
python3 ${WORKSPACE}/ai-employees/rsi/red.py verify-train-gate \
  --round ${SHARED_DATA}/ai-employees/rsi/rounds/<round_id> \
  --require-data-evolve
```

**对现有 `rsi/audit_rules.py` 与 `rsi/red.py` 的最小增量改造（<60 行，100% 向后兼容）**：
- 在 `audit_rules.py:verify_training_dual_gates()` 新增可选参数 `evolve_receipt: dict[str, Any] | None = None, require_evolve: bool = False`：当传入或 `require_evolve=True` 时，校验 `evolve_receipt["outputs"]["cleaned_train_sha256"] == m_sha == l_sha == a_sha`、`cleaned_rows == m_rows`、`status == "pass"`、`gold_benchmark_gate.passed is True`、`gold_good_fpr <= 0.02`、`proxy_canary.verdict == "pass"` 且 `completed_at` 合法非过期；
- 现有 `89` 条 `pytest` 回归用例在默认 `require_evolve=False` 下零破坏全绿，新增 `test_data_evolve_3d.py` 覆盖四方绑定篡改/陈旧/FPR 超标/Canary 失败的全部阻断场景。

---

## 4. 30,000–35,614 行（1.1–1.2 GB）多模态 3D+通用混合语料的精确墙钟时间与成本预算

以我方真实主力混合盘 **`data_v4_pbr`（本地未发布）**（`35,614` 行 / `1.2 GB` / `178.17M` sup tokens，其中 **3D 行仅 `4,275` 行 = `12.0%`** [`747` `3d_multiturn` + `786` `3d_prior_blender` + `2,742` `3d_prior_threejs`]，其余 `31,339` 行为 SWE/代码/通用）为锚点，结合本机实测硬件（**`128` 核 CPU / `2.0 TiB` RAM** + 集群 GPU 节点）与已有 Kimi/Astra 实测账单（`ROADMAP.md`（本地未发布）：`data_qa_tools.py prep` = `36.06s`；Kimi 8–9 并发 QA `39,978` 行 = `309s / ~$6.9–$8.5`；Kimi 8 并发视觉盲审 `1.78s/次`），精确核算如下：

| 流水线阶段 | 实际处理规模 | 计算资源 / 并发配置 | 墙钟耗时 | GPU 卡时 | API 费用（估算） |
|---|---|---|---:|---:|---:|
| **Stage 0 · 0-Token Prep & X-Ray** (`data_qa_tools.py prep`) | 全量 `35,614` 行 (`1.2 GB`) | CPU `32` 核 | **`~0.7 min`** (`42s`) | `0` | `$0.00` |
| **Stage 1 · 确定性 AST / `swift_data_gate` / `prox_python_op`** | 全量 `35,614` 行 | CPU `48` 核流式 | **`~0.8 min`** | `0` | `$0.00` |
| **Stage 2A · 无头 3D 渲染 + 场景图 + 光度遥测** | **仅 `4,275` 条 3D 行**（`786` Blender + `2,742` Three.js + `747` 多轮 + `7,542` 已有帧） | 本机闲置 CPU：`32` Blender 进程（`3–4` 线程/进程）+ `48` Playwright 进程（串/并行分批，内存峰值 `<120 GiB` / `1.5 TiB` 可用） | **`~10–14 min`**（Blender `~3m` + Three.js `~4m` + 多轮帧/回放 `~4m`） | `0` | `$0.00` |
| **Stage 2B · 冻结 DINOv2-L + SigLIP2 + Depth Anything V2** | `~4,000` 有效 3D 场景 × `4` 视角 = `16,000` 图 | `1×` A100/H100（单卡，Batch `64`，`~300–400 img/s`） | **`~1.5 min`** | `0.03` | `$0.00` |
| **演化内环 · Observer + StrategyDesigner + Sample Clean + Judge（`3` 轮）** | 每轮分层样本 `80` 行 × `3` 轮 + Gold-100 验收 | Kimi `8` 并发（`62%` Cache）+ `astra` 跨家族复核（仅关键 3D 分片） | **`~12–18 min`** | `0` | **`~$12–$20`** |
| **全量 Stage 3–4 · `turn_surgeon` 手术掩码 + 有界 L4/L5 局部修补 + `LIMI` 选种** | 全量流式掩码 + 仅 **`~400` 条高价值 near-miss 3D 行** L4/L5 认知对齐 | CPU `48` 核 + Kimi `8` 并发（每行仅改写诊断/思考段，`~3K` out tok） | **`~8–12 min`** | `0` | **`~$6–$12`** |
| **Stage 4A · 校准 VLM 视觉终审（仅 3D 幸存关键子集 / `LIMI` 候选）** | `~1,200` 条 3D 幸存候选（4-view 拼图 + Commit-Before-Inspect） | Kimi `8–12` 并发（非 Kimi 源）+ `astra`/`deepseek` 抽盲（Kimi 源），`~1.8s/call` | **`~15–22 min`** | `0` | **`~$15–$28`** |
| **Stage 4B · ProxyCanary 下游代理门禁** | Val 5 通道 NLL + **20 步 LoRA micro-SFT** + 10 题 3D 快测 + `MF20` Gate A | `1×8 H100`（单机 8 卡，`~25–35 min`）+ `deepseek` `MF20` 评（`115.8s`） | **`~30–40 min`** | `~4.0–5.0` | **`~$1.50`** |
| **合计 · 完整标准版（含全 3D 遥测 + VLM 终审 + 20 步 GPU Canary）** | **`35,614` 行 → `cleaned_train.jsonl` + `600` 条 `limi_golden_seed.jsonl`** | **CPU 48 核 + 1×8 H100 (半小时) + 8 并发 API** | **`~78–109 min`（1.3–1.8 小时）** | **`~4.0–5.0` 卡时** | **`~$35–$62`** |
| **合计 · 极速复用版（后续轮次复用已沉淀 `strategy_pool.json` + 仅 NLL Canary）** | 同规模增量清洗 | CPU 48 核 + 1 卡 GPU 5 分钟 + Kimi 抽检 | **`~18–25 min`** | **`~0.1` 卡时** | **`~$8–$15`** |

> **关键经济学结论**：对比一次失败的 16×H100 / 24×H800 全量 27B/Qwen4 训练浪费（动辄 `100–300` 卡时 + 数天人工排障），花费 **`~1.5 小时 / ~$45 / ~4.5 卡时`** 把全部 3D 行跑完无头场景图与光度遥测、过 Gold-100 `FPR ≤ 2%` 门禁并在开训前通过 20 步真实下游 Canary 验证，ROI 超过 **`20×–50×`**；且所有沉淀进 `strategy_pool.json` 的 `prox_python_op` 在后续数据迭代中以 **`$0` 成本**永久复用！

---

## 5. 三阶段分步实施计划（8 天从 MVP 落地到全 RSI 闭环）

| 阶段与工期 | 交付模块（`R/rsi/data_evolve_3d/`） | 关键技术动作 | 可证伪完成验收门禁（Go / No-Go） |
|---|---|---|---|
| **Phase 1 · MVP 闭环（Day 1–2）** | `cli.py`, `schemas.py`, `pools.py`, `observer.py`, `strategy_designer.py`, `operator_gate.py`, `cleaner_executor.py`（Stage 1）, `builtin_ops/`（前 4 个算子）, `tests/test_data_evolve_3d.py` | 1. 人工冻结 `D/rsi/data_evolve/gold/gold_100.jsonl`（从已知好坏例抽 50 良 + 50 毒，含 Blender PBR 正例、`behavior_pair`、合法空 `<think>` 边界）；<br>2. 接通 `data_qa_tools.py prep` → `ObserverAgent` → `StrategyDesignerAgent` → `rsi/sandbox.py` + Gold-100 `FPR ≤ 2%` 门禁 → 流式 `cleaned_train.jsonl` 与不可变 `data_evolve_receipt.json`；<br>3. 跑通 `cli.py --self-test` | ① `pytest tests/test_data_evolve_3d.py` 100% 通过且原有 `89` 条回归全绿；<br>② 故意注入 1 个“误删合法 Blender 单体”和 1 个“带 `os.system` 越权”的候选算子，门禁 100% 拦截并写入 `experience_pool.jsonl`；<br>③ 在 `data_v4_pbr` 上 2 分钟内跑完 Stage 1 流式清洗且 `swift_data_gate.py` 复验 `0` 新增 P0 |
| **Phase 2 · 全量 3D 渲染遥测 + 轮次手术 + `LIMI` 选种（Day 3–5）** | `render_telemetry.py`, `photometric_dino.py`, `turn_surgeon.py`, `limi_selector.py`, `quality_judge.py` | 1. 接入已有 `judge_inspect_blender.py` / `judge_inspect_threejs.cjs` / `cad_inspect.py --no-render` / `check_2d_v3.mjs` 实现 48 核多进程无头遥测（支持 `--resume` 断点续跑与 `infra_error` 自动重试）；<br>2. 上线 `1-GPU` 冻结 `DINOv2-L + SigLIP2 + Depth Anything V2` 批算与光度直方图；<br>3. 上线 `turn_surgeon.py`（Turn-1 巨石报错轮与盲目 `read_image` 轮 `loss=False` 手术 + `CompactionRL` 摘要轮强保）+ 有界 L4/L5 修复（硬校验 `code_sha256` 不可变）+ `limi_selector.py`；<br>4. 在 `data_v4_pbr` 全部 `4,275` 条 3D 行上跑通实测 | ① 全量 `4,275` 条 3D 行遥测 `≤ 15 min` 完成、`infra_error_unresolved == 0`；<br>② `QualityJudge` 在 `gold_100.jsonl` 上达到 **`FPR ≤ 2.0%`、`Recall ≥ 85%`、Spearman $\rho \ge 0.75$**；<br>③ 成功产出 `cleaned_train.jsonl` 与 `200–800` 条 `limi_golden_seed.jsonl`，抽检 `30` 条 `mask_turns` 行 100% 保持语法/schema/`<image>`/`parallel_tool_call` 合法 |
| **Phase 3 · 下游 ProxyCanary 与 `red.py` 全闭环接入（Day 6–8）** | `proxy_canary.py`, `audit_rules.py`（四方绑定扩展）, `red.py`（`--require-data-evolve`）, `blue.py`（负向记忆同步）, `dashboard/build_master_board.py` 摘要挂接 | 1. 实现 `proxy_canary.py`（Val 5 通道 NLL 快检 + `1×8 H100` 20 步 `Qwen4-35B-A3B` / `Qwen3.8-27B` LoRA micro-SFT + 10 题 3D 快测 + `MF20` Gate A + 强制清卡回执 `gpu_release_receipt.json`）；<br>2. 将 `data_evolve_receipt.json` 接入 `red.py verify-train-gate` 四方强绑定；<br>3. 对 `data_v4_pbr` 做首次端到端 `raw vs cleaned vs limi_golden` 对比 Canary 验证，并接入下轮 **Qwen4-35B-A3B Zero-SFT / 极简种子 RL & RFT 飞轮** | ① `red.py verify-train-gate --require-data-evolve` 对篡改 SHA-256、陈旧时间戳、FPR 超标或 Canary 失败 100% 返回 `exit 2`；<br>② 对比未清洗 `data_v4_pbr`，清洗后版本在 20 步 Canary 上满足 **3D Blender 零巨石崩溃 + `read_image` 回升 + `MF20` Gate A 漂移 `< 1.0 pp`**；<br>③ 总看板正常展示 `data_evolve` 轮次卡片（零凭据泄露、`max_summary_bytes <= 1 MiB`） |

---

## 6. 与现有 Qwen4-35B-A3B RL 路线的直接衔接结论

本规格与 2026-12-05 确立的 [QWEN4_MIGRATION_BLUEPRINT.md](../post-sft-rl-h2-2026-20261205/QWEN4_MIGRATION_BLUEPRINT.md) 形成完美上下游咬合，绝不重复造轮子：
1. **服务 Zero-SFT / 极简种子路线（`LIMI` 输出）**：因为 `Qwen4-35B-A3B` 零 SFT 已在 `bench-3d-multiturn-v1` 跑出 `32/32 (6.93 VLM)`，无需再用 35K 良莠不齐数据做重型全参 SFT；`rsi/data_evolve_3d/` 产出的 **`limi_golden_seed.jsonl`（`200–800` 条经无头渲染 + 光度 + 因果修复验证的顶配样本）** 恰好专供 CAD/2D 低基线子域的 `<500` 条微冷启动与 Stage-4 On-Policy RFT 精筛回灌；
2. **复用同一套 3D 渲染遥测引擎**：`render_telemetry.py` 封装的 Blender BVH/灯光遥测、Three.js `WebGLRenderer` Hook、CadQuery `--no-render` 与 1-GPU DINOv2+Depth 模块，**既是离线 SFT/RFT 清洗漏斗的 Stage 2，也是在线多轮 RL 沙盒的 L0–L2 确定性硬门禁与 `$0` 重建奖励器**，一次开发、双线复用！
