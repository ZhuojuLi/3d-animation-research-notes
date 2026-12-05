# 05 · 2026 H2 Agentic RL 基础设施与框架深度选型及 MVP 架构设计

> 公开整理版 · 2026-12-05。返回总览：[README.md](README.md) · [QWEN4_MIGRATION_BLUEPRINT.md](QWEN4_MIGRATION_BLUEPRINT.md)。环境路径、内部镜像/节点标识与未发布本地附件已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或标注为“本地未发布”。

> **研究日期**：2026-12-05  
> **研究角色**：`rl-infra`（2026 H2 Agentic RL Infra & Frameworks 专项调研）  
> **目标基座与硬件约束**：稠密混合架构 **`Qwen3.8-27B`** BF16（`48` 层 GatedDeltaNet + `16` 层 Full-Attention，原生 `256K` 上下文，多模态 VL；现网 SFT 使用 `<internal-registry>/swift:4.6.1` / `4.5.2.muon` + `gdn_t3_plugin.py`，推理使用 `vLLM` / `SGLang`）；`8–24× H800/H100 (80GB)` + 本地 A100；离线/半离线共享集群（强容器隔离与无外网依赖）；多轮沙盒含 Three.js Playwright 无头 Chromium 6 视角渲染、Blender 4.2/5.0 bpy 4 视角渲染、CadQuery（单轨迹耗时 `10–120s`）及外部异族 VLM 裁判 `kimi-k3.1-pro`（`8+` 并发）。  
> **核验纪律**：所有框架版本、发布日期、PR 编号、API 行为、多模态与 LoRA 热更新能力均在 `2026-12-05` 通过 GitHub Releases Atom、PyPI JSON、上游源码直接读取及 Hugging Face `Qwen/Qwen3.8-27B` `config.json` 交叉核验；**严格区分 2024–2026 H1 基线工作与 2026 H2（2026 年 7–12 月）新进展**。

---

## 核心执行结论（Executive Summary）

针对 [01_internal_sft_bottlenecks.md](01_internal_sft_bottlenecks.md) 诊断出的六大 SFT 瓶颈（特别是 **B1/B2 遗忘墙与 `visual.merger` 无保护漂移、B3 多轮 Blender 单体脚本塌缩、B4 8192-tok 思考死循环、B6 402.56 GiB/ckpt 存储爆炸与 Hybrid GDN `in_proj_b` LoRA 缺口**），并直接回应其中的 **Question 6 (a/b/c)**，本报告给出**分阶段两级基础设施选型**：

1. **阶段 A（1 周内跑通 Probe P3 与单机 8×H100 27B LoRA 验证）→ 首选 `ms-swift v4.6.1`（HF/FSDP2 `swift rlhf` 路径，严禁用 Megatron GRPO）**
   - **最大复用红利**：现网 `node-h100-a`/`node-h100-b` 已缓存验证过 `<internal-registry>/swift:4.6.1`（发布于 `2026-11-13`），原生支持 `Qwen3.8-27B`、模板 `qwen38-compat`、`GSPO`/`CISPO`/`DAPO`/`SAPO`、`MultiTurnScheduler`（`TITO` 词元保真）与 `rollout_importance_sampling_mode`。
   - **源码级实证亮点**：`swift/rlhf_trainers/rollout_mixin.py`（L645–735）**已原生实现零合并 NCCL 扁平 LoRA 热更新**（`--vllm_mode server --vllm_enable_lora true` 通过 `FlattenedTensorBucket` + `update_adapter_flattened_param` 仅传输 `103.8 MiB` [`r=8`] / `207.5 MiB` [`r=16`] 而非 `54.7 GB` 全量底座）以及 `async_generate=True`（1-step 流水线异步队列）。
   - **源码级必避两大致命深坑**：① **`ms-swift v4.6.1`（乃至 `2026-12-05` 的 `main`）的 `swift/megatron/trainers/grpo_trainer.py` 在 L139/L426 仍为 `# TODO: async generate`、L443 仍为 `# TODO: dynamic num of samples`**——Megatron GRPO 是**纯同步阻塞**的，无法掩盖 10–120s 渲染与 Kimi 裁判延迟；② 严禁开启 `--sleep_level 2`，否则 `rollout_mixin.py:L654` 会每步强制回退 `_move_full_model_to_vllm()` 重传 `54.7 GB` 权重。

2. **阶段 B（2–3 节点 16–24×H100/H800 正式 Stage 3 多轮视觉 Repair-RL & OPD）→ 主力升级至 `verl v0.10.0`（2026-12-03 发布）**
   - **2026 H2 工业界多轮多模态异步 RL 的唯一六边形战士**：原生自带 `Qwen3.8-27B` 配方（`examples/grpo_trainer/run_qwen3_8_27b_megatron.sh`）与 `Qwen3.5-27B` FSDP2 配方（同构 `Qwen3_5ForConditionalGeneration`）；V1 统一异步训练器（`separate_async` + **`enable_switch=True` 在回放池未满时自动将闲置训练卡临时借调给 Rollout 生成**）；**Multimodal Continuous Token**（`#6804`，`VLContinuousTokenBuilder` 根治多轮图文 TITO 复分词漂移且避免每轮重复跑 ViT）；**Score Centering**（`arXiv:2609.20807`）+ `batch_invariant` 0-diff FSDP + 粘性 DP 会话路由（`#8179`，前缀缓存命中 `0.81→0.86`、提速 `10–15%`）+ `cache_salt` 步级 KV 隔离（`#8323`）+ `lora_as_adapter` / `save_lora_only` + 多模态异步 OPD + `uv.lock` 离线可复现构建。

3. **对 `OpenPipe/ART` 与其余 2026 H2 新兴框架的明确裁决**
   - **`OpenPipe/ART v0.5.24`（2026-11-04）**：**不采用其训练框架，仅移植其 RULER 组内相对评判思想并重写为多图 VLM 版**。源码级核验暴露三项硬阻断：① `src/art/preprocessing/tokenize.py`（L404/L633/L830/L915/L990）将 `pixel_values=None, image_grid_thw=None` 硬编码并执行 `del image_processor`，多模态训练未接通；② `src/art/rewards/ruler.py` 通过 `json.dumps(trimmed_messages)` 将轨迹拍平为纯文本传给 LiteLLM，无法原生向 `kimi-k3.1-pro` 发送多视角 PNG `image_url`；③ `ServerlessBackend` 绑定云端 CoreWeave/W&B，无法在离线集群运行。
   - **两大 2026 H2 强力备选**：**`SkyRL v0.5.0`（2026-11-17）**（原生 Qwen3.8 + VLM 图像 Agent RL + Score Centering 默认开启 + `sticky_least_loaded` +1.4× 吞吐 + **`skyrl-tx` 唯一成熟离线自托管 Tinker API 服务端**）与 **`AReaL v2.1.2`（2026-12-05）**（微服务全异步 + 已合入 `Qwen3.6-27B VLM LoRA GRPO #1444` + PEFT 磁盘 LoRA 键 `#1579` + 多模态 Agent 轨迹 `#1606` + Megatron Score Centering `#1884`）。
   - **明确不选用于 27B LoRA 多模态 MVP**：`THUDM/slime v0.4.0`（重全参 Megatron+SGLang，无一等 PEFT LoRA 热更新路径，v0.3.1 已移除 Megatron-Bridge）、`PrimeIntellect-ai/prime-rl v0.12.0`（虽然贡献了最有价值的 `Qwen3.8-27B` 实测基准，但其 Qwen3.5 VLM 仅限 MoE、Qwen3.8-27B 配方禁用了视觉 `image=0`，且 LoRA 不支持 NCCL 广播并会关闭融合内核）、`thinking-machines-lab/tinker`（云托管 API，无法入离线内网）、`microsoft/agent-lightning v1.0.3`（底层仍复用 `verl`，且多模态 QA 示例 `#577` 曾需关 prefix caching）、`huggingface/trl v1.19.0`（仅适合单机小规模验证或 MOPD 实验）。

4. **实证硬件配比结论（推翻早期 1:1 设想）**：
   - 基于 `PrimeIntellect-ai/prime-rl v0.12.0` 在 `Qwen/Qwen3.8-27B` 上实测的多轮编码 Agent RL 基准（`recipes/qwen3.8-27b/gpu/rl/h200.toml`）：① 推理分片 **`TP=2 × DP=4`（5.7k tok/s/节点）完胜 `TP=8`（3.1k tok/s/节点，慢近 2×）**；② 即使不含重渲染，1:1 训练/推理配比下训练卡空转高达 **85–90%**。
   - **我方推荐拓扑**：
     - **1 节点 `8×H100/H800`（Probe P3 / LoRA MVP）**：`4` 卡 Rollout（`vLLM TP=2 × DP=2`）+ `4` 卡 LoRA 训练（FSDP2 `CP=2/4`）+ 外部 CPU/Docker 沙盒渲染池（32–64 并发）；在 `verl` 下开启 `separate_async.enable_switch=True` 可在渲染高峰期自动借调训练卡补 Rollout；
     - **2 节点 `16×H100/H800`（Stage 3 生产）**：**非对称 `12` 卡 Rollout（`TP=2 × DP=6`）+ `4` 卡 LoRA FSDP2/Megatron 训练**，或 **整节点隔离 `8` 卡 Rollout（`TP=2 × DP=4`）+ `8` 卡训练开启 `verl separate_async.enable_switch=True`**（更干净的 NVLink/容器边界）；
     - **3 节点 `24×H100/H800`（满血加速）**：**`16` 卡 Rollout（2 节点 `TP=2 × DP=8`，~11.4k tok/s）+ `8` 卡训练（1 节点）**，精准命中 2:1 黄金配比。

---

## 一、2026 H2 Agentic RL 框架全景对照矩阵

> 以下所有星标、最新版本号与发布日期均于 **2026-12-05** 通过 GitHub API / Releases Atom 与 PyPI 实测核验。明确标出 **2026 H2（Jul–Dec 2026）** 的演进特征，与 2024–2026 H1 基线区隔。

| 框架（仓库） | 最新版本与发布日期（2026 H2 关键版本） | GitHub Stars (2026-12-05) | 训练 / 推理后端 | Qwen3.8-27B (GDN) 与多模态 VL 支持 | LoRA 热更新通道 | 异步解耦 Rollout 能力 | 2026 H2 TIM / 稳定性武器 | 离线集群与我方栈适配评级 |
|---|---|---|---|---|---|---|---|---|
| **[verl](https://github.com/verl-project/verl)** (`verl-project/verl`) | **`v0.10.0`** (`2026-12-03`)<br>H2: `v0.9.0` (08-14), `v0.9.1` (09-20), `v0.10.0` (12-03) | 24,464 | FSDP2 / Megatron-Bridge / VeOmni / TorchTitan + **vLLM 0.34 / SGLang** / TRT-LLM | **一级原生**：自带 `run_qwen3_8_27b_megatron.sh`、`run_qwen3_5_27b_fsdp.sh`；**Multimodal Continuous Token** (`#6804`) + 视觉占位符禁用 | **原生支持**：vLLM `lora_as_adapter` + SGLang LoRA E2E (`#7413`) + 单块 Host IPC 桶 (`#8352`) + `save_lora_only` (`#7061`) | **最强**：V1 统一异步 `separate_async` + **`enable_switch` 闲置训练卡借调 Rollout** (`#7373`) + `vllm_pd` P/D 分离 | **全套齐备**：Score Centering (`#8010/#8199`) + Top-p 支持对齐 + `batch_invariant` 0-diff FSDP (`#8026`) + `cache_salt` + 粘性 DP 路由 + 多模态异步 OPD | **★★★★★（Stage 3 生产主力首选）**<br>自带 `uv.lock` 与官方镜像，唯一同时补齐 GDN+多模态 TITO+异步借卡+Score Centering |
| **[ms-swift](https://github.com/modelscope/ms-swift)** (`modelscope/ms-swift`) | **`v4.6.1`** (`2026-11-13`)<br>H2: `v4.5.0` (08-14), `v4.5.3` (09-08), `v4.6.0` (10-13), `v4.6.1` (11-13) | 16,239 | HF/DeepSpeed/FSDP2 + Megatron-SWIFT + **vLLM / SGLang** | **零门槛原生**：`v4.5.0` 首发 Qwen3.8；已缓存 `swift:4.6.1` + `gdn_t3_plugin.py`；支持多模态 GRPO/OPD | **原生 NCCL 热更新**：`--vllm_enable_lora` 通过 `FlattenedTensorBucket` 仅传 LoRA（HF 路径，需避开 `sleep_level=2`） | **半残/分路径**：HF/FSDP2 路径支持 1-step `async_generate`；**Megatron GRPO 无异步（源码 `# TODO`）** | GSPO/CISPO/DAPO/SAPO + `rollout_importance_sampling_mode` + TITO 修复（`v4.5.3`）；**暂无内置 Score Centering** | **★★★★☆（Phase 0 / Probe P3 最快 MVP）**<br>复发现网 SFT 镜像零切换成本；适合单机 8 卡 HF/FSDP2 LoRA 速验 |
| **[SkyRL](https://github.com/skyrl-project/SkyRL)** (`skyrl-project/SkyRL`) | **`skyrl-v0.5.0`** (`2026-11-17`)<br>H2: `v0.3.0` (07-17), `v0.4.0` (10-01), `v0.5.0` (11-17) | 2,593 | FSDP / Megatron + **vLLM / SGLang** + **`skyrl-tx`（开源 Tinker 服务端）** | **原生支持**：`v0.4.0` 支持 `Qwen3.8`；`v0.5.0` 上线 VLM 序列打包、CP 及图像进入 Agentic RL | **支持**：LoRA + Delta Weight Sync + Ray Direct Transfer (RDT)/NIXL + `skyrl-tx` 多租户 LoRA 共享 | **极强**：HTTP 异步推理 + `vllm-router` **`sticky_least_loaded`**（40+ 轮多轮异步提速 `1.4×`）+ 动态丢弃零方差组 | **领先**：**Score Centering 默认开启** (`v0.5.0`) + **Top-P Sampler Replay** (`v0.4.0`) + R3 + 原生 OPD | **★★★★☆（强力备选 / 离线 Tinker 唯一选）**<br>若想用 Tinker 编程模型跑离线集群，必选 `SkyRL` |
| **[AReaL](https://github.com/areal-project/AReaL)** (`areal-project/AReaL`) | **`v2.1.2`** (`2026-12-05`)<br>H2: `v2.0.0` (07-01), `v2.1.0` (08-25), `v2.1.1` (11-04), `v2.1.2` (12-05) | 5,948 | Megatron / FSDP / Archon + **SGLang / vLLM**（微服务架构） | **高匹配度**：`v2.1.0` 专门合入 **`Qwen3.6-27B/35B-A3B VLM LoRA GRPO` (`#1444`)**、`v2.1.1` 多模态 Agent 轨迹 (`#1606`) | **支持**：`#1579` 输出标准 PEFT 磁盘 LoRA 供 vLLM 加载 + AWEX CUDA IPC/NCCL 权重服务 | **标杆级全异步**：`v2.0.0` 重构为训练/推理/Agent/权重更新四大微服务 + 显式陈旧度控制 + 拒绝组流式补采 | Megatron Score Centering (`#1884`) + 陈旧 token loss mask (`#1840`) + KPop 二值 KL 拒绝采样 + MOPD (`#1592`) | **★★★★☆（27B VLM 异步 RL 强力黑马）**<br>微服务解耦极契合慢渲染环境，但团队需承担脱离 `ms-swift` 迁移成本 |
| **[OpenPipe/ART](https://github.com/OpenPipe/ART)** (`openpipe-art`) | **`v0.5.24`** (`2026-11-04`)<br>H2: `v0.5.19` (08-14) – `v0.5.24` (11-04) | 10,909 | `LocalBackend` (Unsloth+TRL) / `art.megatron` (Stark) / `ServerlessBackend` (W&B) / `Tinker` | **严重受限**：`art.megatron` 注册了 `Qwen3.8-27B` 文本 LoRA，但 **`tokenize.py` 丢弃 `image_processor` 且硬编码 `pixel_values=None`** | **优秀（仅文本）**：`in_flight_lora` + `AdapterLeaseManager` 原生 vLLM LoRA 热更新 | 支持 Pipeline RL 与外部 vLLM 运行时（`art-vllm-runtime`） | FP32 logprob/梯度修复、TIS 缺失保护、零方差组跳过；**`ruler.py` 仅支持纯文本 `json.dumps`** | **★★☆☆☆（排除主框架；仅移植 VLM 版 RULER 算法）**<br>无多模态输入前向、`ServerlessBackend` 强绑云端 |
| **[prime-rl](https://github.com/PrimeIntellect-ai/prime-rl) + [verifiers](https://github.com/PrimeIntellect-ai/verifiers)** | `prime-rl` **`v0.12.0`** (`2026-12-04`)<br>`verifiers` **`v0.5.0`** (`2026-12-05`) | 2,291 / 4,834 | 自定义 FSDP2（torch.compile + Muon）+ **vLLM** + `ModelExpress 0.8.0` | **文本强、27B VL 缺口**：自带 `qwen3.8-27b/rl.toml`（但设 **`image=0` 纯文本**）；自定义 Qwen3.5 VLM 仅覆盖 MoE | **受限**：文档明确 **LoRA 不支持 NCCL 广播**（自动回退文件系统）且禁用融合内核 | **顶级**：全异步 + P/D 双向 Mooncake KV 溢出（长多轮保 `34.7k tok/s`）+ 环境端留存样本 + 内存快照无损续训 | FP32 LM head 对齐 vLLM + `mamba_cache_dtype=float32` + `renderers 0.3.0` 携带 `SamplerSupport` | **★★★☆☆（环境规范可借鉴，27B VL LoRA 有硬缺口）**<br>其 `verifiers v0.5.0` 沙盒/断点快照与 `qwen3.8-27b` 压测数据极具参考价值 |
| **[slime](https://github.com/THUDM/slime)** (`THUDM/slime`) | **`v0.4.0`** (`2026-10-09`)<br>H2: `v0.3.1` (08-06), `v0.3.2` (08-28), `v0.4.0` (10-09) | 8,911 | **Megatron-LM** + **SGLang**（原生耦合） | 支持 `qwen3_5` GDN + `--multimodal-keys`；但 `v0.3.1` **移除 Megatron-Bridge**（官方建议广泛模型转用 `radixark/miles`） | **无一等 PEFT LoRA 热更新**：核心围绕全参 Megatron + `delta` 磁盘差分同步 | **强**：`v0.4.0` 统一 `train.py` 全异步 + **`straw`** 持久化队列与张量存储 + 独立故障恢复 | `--use-score-centering` (`v0.4.0`) + top-p mask + R3 + GLM-5 确定性对齐 | **★★☆☆☆（不适合 27B LoRA MVP）**<br>面向百卡级全参 Megatron+SGLang（如 GLM-5/MoE）而非 8–16 卡 27B LoRA 迭代 |
| **[Agent Lightning](https://github.com/microsoft/agent-lightning)** (`agentlightning`) | **`v1.0.3`** (`2026-11-03`)<br>H2: `v1.0.0` (08-17) – `v1.0.3` (11-03) | 19,032 | 代理/遥测中间层（默认接入 **`verl`** 训练后端） | `v1.0.2` 打通图像轨迹进 `verl`（`#560`），但多模态示例曾需关 prefix caching（`#577`） | 依赖底层 `verl` | 基于 OpenTelemetry / HTTP Gateway 解耦任意外部 Agent 框架与 RL 训练器 | `v1.0.3` 增 Score Centering（`#651`）、前缀复分词失配诊断（`#646`）、本地图片 URI 解析（`#638`） | **★★★☆☆（可选无侵入适配层，非独立训练器）**<br>我方沙盒已高度自控，直连 `verl` AgentLoop 更少一层代理漂移风险 |
| **[Tinker](https://thinkingmachines.ai/tinker) + [tinker-cookbook](https://github.com/thinking-machines-lab/tinker-cookbook)** | SDK **`0.42.0`** (`2026-12-04`)<br>cookbook **`v0.8.0`** (`2026-12-05`) | 4,406 (cookbook) | 云端托管分布式 LoRA 训练 API（`forward_backward` / `sample`） | 托管支持多模态与 Inkling 2 系列，但**无法托管内网私有 Qwen3.8-27B SFT 权重** | 原生多租户 LoRA 采样切换（云端隐藏实现） | 客户端异步驱动 `RolloutLoop` + `EnvGroupBuilder`（`v0.8.0`） | 官方首推 LoRA Without Regret & OPD 范式 | **★☆☆☆☆（托管服务与离线集群冲突）**<br>不可直接用于内网涉密/离线算力；若复用其 API 范式须经 **`SkyRL (skyrl-tx)`** 自建 |
| **[TRL](https://github.com/huggingface/trl)** (`huggingface/trl`) | **`v1.19.0`** (`2026-11-25`)<br>H2: 持续小版本迭代至 `v1.19.0` | 19,904 | HF Accelerate / DeepSpeed / FSDP + vLLM colocate/server | 原生支持 Transformers 5.x VLM（含 Qwen-VL、Inkling 2 Mini） | 原生 PEFT LoRA + vLLM server 同步 | `AsyncGRPO`（`v1.19.0` 数组化打包提速 `+28%`）+ `DistillationTrainer` 支持 `environment_factory` 与 **MOPD** | `v1.19.0` 独立进程奖励计算防卡死；缺集群级 P/D 分离、Megatron 3D 并行与 GDN 专属优化 | **★★★☆☆（仅限单机 8 卡原型或 MOPD 试水）**<br>支撑 27B 64K–256K 跨节点多轮视觉 RL 工程护栏不足 |

---

## 二、三大重点框架源码级深度剖析

### 2.1 OpenPipe `ART` (`openpipe-art v0.5.24`) 与 `RULER` 深度审查

> **时间线澄清**（对齐 [00_baseline_factcheck.md](00_baseline_factcheck.md)）：`ART·E`（`2025-04-29`）与 `RULER`（`2025-07-11`）属于 **2025 基线工作**（CoreWeave/OpenPipe 创始人 Kyle Corbitt 于 `2026-05-01` 在播客中复盘）；OpenPipe 托管平台已整合进 **W&B Training (Serverless RL)**。2026 H2（`v0.5.19` 2026-08-14 → `v0.5.24` 2026-11-04）开源仓库的核心演进集中在**多后端扩展（新增 Stark 兼容 Tinker 的 `art.megatron` 后端 `v0.5.22` `#1133`）、`TrainerRank` 逻辑拓扑 API、共享前缀树 Megatron 打包（`#905`）、vLLM 0.31 历史钩子（`#1136`）以及 FP32 logprob/TIS 稳定性修复（`v0.5.21`）**。

#### 1. 精确架构与 API 形态
ART 采用**客户端—后端解耦（Client-Backend Split）**设计：
- **客户端（`art.TrainableModel` + `Trajectory` / `TrajectoryGroup`）**：在任意 CPU/编排进程运行业务逻辑，通过 `model.openai_client()` 向推理引擎发请求（自动请求 vLLM/Dynamo 返回 `prompt_token_ids`、`token_ids` 与 `logprobs`），打包为 `TrajectoryGroup` 提交给 `backend.train()`。
- **四类后端**：
  1. `ServerlessBackend`：调用云端 W&B Training / CoreWeave 集群（其 `README.md` 示例中直接列出了 `base_model="Qwen/Qwen3.8-27B"`，CoreWeave 服务端将其锁定为 **LoRA Rank=8**）；**依赖公网 SaaS，与我方离线集群和私有 SFT 权重完全不兼容**。
  2. `LocalBackend`（`src/art/local/backend.py` + `src/art/unsloth/service.py`）：面向单机，底层用 **Unsloth + TRL `GRPOTrainer`** 做 LoRA 更新，配合独立子进程 `art-vllm-runtime-server` 托管 vLLM，通过 `AdapterLeaseManager` 与 `in_flight_lora` 按 `model.name@step` 热切 LoRA 适配器；`v0.5.24`（`#1161`）刚修复了 Unsloth KL 参考适配器泄漏进 checkpoint 的问题。**瓶颈**：Unsloth 面向单卡/轻量化微调，无法承载 27B 64K–256K 多轮多模态分布式训练。
  3. `MegatronBackend`（`src/art/megatron/`，`v0.5.22` 新增）：Stark 的 Tinker 兼容 Megatron 训练器。我们在 `src/art/megatron/model_support/registry.py` 中直接核实到 **`QWEN3_5_DENSE_SPEC` 已明确包含 `"Qwen/Qwen3.8-27B"`**，并将原生 vLLM LoRA 状态标记为 `"validated"`，其官方推荐的稠密 GDN LoRA 目标模块清单极具参考价值（共 10 类线性投影）：
     ```python
     # 源自 OpenPipe/ART src/art/megatron/model_support/registry.py (2026-12-05 核验)
     _QWEN3_5_DENSE_TARGET_MODULES = (
         "q_proj", "k_proj", "v_proj", "o_proj",        # 16 层 Full-Attention
         "in_proj_qkv", "in_proj_z", "out_proj",        # 48 层 GatedDeltaNet
         "gate_proj", "up_proj", "down_proj",           # 64 层 SwiGLU MLP
     )
     ```
     *(注：此处刻意未含 `in_proj_a`/`in_proj_b`，恰恰印证了后文 §4.2 要重点排查的 GDN 打包投影 LoRA 与 `01` B6 中 `in_proj_b` 漂移问题！)*
  4. `TinkerBackend`：对接 Thinking Machines 云端 Tinker SDK。

#### 2. 源码级实证：为何 `ART` 无法直接用于我方 `27B VL + 自定义渲染沙盒`
直接审计 `OpenPipe/ART@main`（`2026-12-05`）核心文件后，发现两项文档未明说、但对视觉 Coding Agent **一票否决**的源码硬限制：
1. **多模态策略前向在分词阶段已被硬编码置空（Text-Only Stub）**：虽然 `TokenizedResult`（`src/art/preprocessing/tokenize.py` L374–375）和 `src/art/unsloth/train.py`（L417–424, L813）保留了 `pixel_values` 与 `image_grid_thw` 字段槽位，但 **`tokenize.py` L404/L633/L830/L915 全部硬编码 `pixel_values=None, image_grid_thw=None`，且 `tokenize_trajectory()` L990 赫然写着 `del image_processor, chat_template_kwargs, ...`**。这意味着策略模型在训练反向传播时**根本看不到渲染出的多视角 PNG 图像张量**！
2. **原生 `RULER`（`src/art/rewards/ruler.py`）是纯文本 JSON 序列化，不支持多模态 VLM 裁判**：`ruler()` 抽取组内轨迹公共前缀后，使用 `json.dumps(trimmed_messages)` 将所有轨迹拼进一条纯文本 `user_text`（`<trajectory id="1">...</trajectory>`）再交给 `litellm.acompletion`。如果把多视角截图塞入消息，要么被 `json.dumps` 序列化成巨型 base64 文本撑爆上下文，要么丢失视觉输入。
3. **结论与可复用资产**：**放弃采用 ART 作为训练框架**；但其 `ruler.py` 中已验证的工程模式——**公共前缀去重、组内全轨迹一次对比打分、Pydantic 强校验 `trajectory_id` 完整性、结构错位时带精准差异提示做 `_STRUCTURAL_ATTEMPTS = 2` 有界重试**——只需 ~80 行 Python 即可封装为**多图 VLM-RULER 奖励函数**（将每个幸存 `L3` 候选的 4/6 视角缩略图拼版或按 `image_url` 结构块送入 `kimi-k3.1-pro`），直接插入 `ms-swift` 或 `verl` 的奖励管线。

---

### 2.2 `ms-swift` (`v4.6.1`, 2026-11-13) — 现有 SFT 栈最大复用深度评估

我方现网 SFT 镜像 `<internal-registry>/swift:4.6.1` 已在 `node-h100-a`/`node-h100-b` 跑通 `Qwen3.8-27B` 128K 训练（`15,411 tok/s`，`61.11 GiB` 峰值显存）。因此必须源码级摸清 `ms-swift v4.6.1` 的 RL 能力边界。

#### 1. 2026 H2 关键 RL 进展（`v4.5.0` → `v4.6.1`）
- **`v4.5.0`（2026-08-14）**：首发完整支持 `Qwen3.8`（GDN 混合架构、原生视觉/视频、可调思考强度与历史思考保留 `#9914`）；修复 `GRPOVllmEngine.infer_async` 缺失 `LoRARequest` 注入（`#9856`）；修复 GRPO offload 与 FSDP2 CPU offload 兼容（`#9844`）。
- **`v4.5.3`（2026-09-08）**：**多模态 OPD 蒸馏（GRPO 路径）支持师生分离视觉输入**；修复 Megatron GRPO 词表并行 log-prob 梯度、colocate 模式 LoRA 权重同步 `IndexError` 与 sender 设备对齐、Rollout 失败时的 vLLM 清理顺序，以及**多步 Agent Rollout 的 Token-In/Token-Out（TITO）一致性**。
- **`v4.6.0`（2026-10-13）**：适配 `transformers >= 5.17` 与 **`vLLM 0.28+` colocate 权重同步/唤醒 API**（`#10311`）；对齐 SP、DAPO/CISPO/FIPO、GKD/GRPO（含 Liger 与 off-policy 路径）的损失与梯度计算（`#9977` 等）；加固 Rollout 服务端反序列化安全。
- **`v4.6.1`（2026-11-13）**：Chunked `selective_log_softmax` 替代逐 token 循环降显存（`#10337`）；Megatron 并行参数前置校验（`#10393`）；`--mtp_num_layers auto`（需 `mcore-bridge >= 1.7.0`，我方现网 `1.6.5` 暂保持禁用）；Entropack 弹性量化（`#10415`）。

#### 2. 源码级核验结果（好消息与致命陷阱并存）
通过直接审查 `modelscope/ms-swift@v4.6.1` 与 `main` 源码，得到三个极其关键的一手发现：

1. **【重大好消息】HF/FSDP2 路径原生支持零合并 NCCL LoRA 热更新 + 多模态缓存清理 + 1-Step 异步 Rollout**：
   - 在 `swift/rlhf_trainers/rollout_mixin.py`（L645–735）中，当 `tuner_type == 'lora'`、`--vllm_enable_lora true` 且首次底座同步完成后，`_move_model_to_vllm()` 跳过全量权重同步，直接调用 `_move_adapter_to_vllm()`：
     - **`--vllm_mode server` 模式**：将所有 LoRA 参数打包进 `FlattenedTensorBucket`，通过 `vllm_client.update_adapter_flattened_param(peft_config, metadatas, flattened_tensor)` 经 PyNCCL **一次广播（`r=8` 仅 `103.8 MiB`）**推送至全部 vLLM 推理服务；
     - **`--vllm_mode colocate` 模式**：通过 `TensorLoRARequest(..., load_inplace=True)` 原地热载入 `engine.add_lora()`；
     - **自动多模态缓存失效**（L661–671）：每次更新后调用 `reset_prefix_cache()` 及（在 `vLLM >= 0.16` 上）`reset_encoder_cache()`。
   - 在 `swift/rlhf_trainers/grpo_trainer.py` 中，已完整实现 `--async_generate true`（基于 `_queue` 的 1-step 生产/消费异步重叠）、`GSPO`（`importance_sampling_level='sequence_token'`）、`CISPO`/`DAPO`/`FIPO`/`SAPO`、`rollout_importance_sampling_mode`（TIS/MIS）、`enable_server_multi_turn`。
   - 在 `swift/rollout/multi_turn.py` 中，`MultiTurnScheduler` 通过 `get_response_token_data()` 强制保留推理引擎采样的原始 `response_choice.token_ids` 与逐 token `response_loss_mask`（工具返回与多轮注入图像占位符自动置 0），满足严格 TITO 契约。

2. **【致命深坑 #1】`ms-swift` 的 Megatron GRPO 截至 `2026-12-05` 仍不支持异步生成与动态样本数**：
   - 直接核验 `swift/megatron/trainers/grpo_trainer.py`（`v4.6.1` 及 `main` 最新提交）：
     - `L139: self.async_generate = self.args.async_generate  # TODO`
     - `L426: # TODO: async generate`
     - `L443: assert len(all_outputs) == len(all_requests)  # TODO: dynamic num of samples`
   - **工程后果**：如果拿 `ms-swift` 的 Megatron GRPO 跑我方 10–120s 渲染的 3D Agent，① 整个训练集群在 Rollout + 渲染 + Kimi 裁判期间将 **100% 同步空转**；② 无法在组内动态过滤死组（`infra_error` 剔除或零方差重采会触发 `L443` 断言失败！）。**因此用 `ms-swift` 做 MVP 时，必须走 HF/FSDP2 `swift rlhf` 路径，绝不走 Megatron GRPO！**

3. **【致命深坑 #2】`--sleep_level 2` 会静默击穿 LoRA 热更新**：
   - `rollout_mixin.py:L654` 的判断条件为 `if tuner_type == 'full' or (not self.base_sync_done or args.sleep_level == 2) or not self.rollout_enable_lora: self._move_full_model_to_vllm()`。一旦在 colocate 模式下为了省显存开启 `sleep_level=2`，**每一步都会被迫把 `54.7 GB` 全量底座重新同步进 vLLM**！因此 LoRA RL 必须采用 `--vllm_mode server`（推荐，物理隔离）或 colocate `sleep_level=1`。

4. **【能力天花板】**：`ms-swift` 的 `async_generate` 仍是 **1-step 浅度异步队列**（无独立 ReplayBuffer、无闲置训练卡动态借调 Rollout、无内置 Score Centering、无多节点 P/D 分离），因此定位为 **Phase 0（1 周落地 Probe P3 与单机 8 卡快速验证）**，大规模多节点长跑需交棒给 `verl v0.10.0`。

---

### 2.3 `verl` (`v0.10.0`, 2026-12-03) — 生产级多轮视觉异步 RL 首选

字节 Seed 团队主导的 `verl`（仓库已正式迁至 `verl-project/verl`，早期论文为 2024-09 基线 *HybridFlow* `arXiv:2409.19256`）在 **2026 H2（`v0.9.0` Aug 14 → `v0.9.1` Sep 20 → `v0.10.0` Dec 3）** 完成了向**统一 V1 异步训练器、多模态 AgentLoop、LoRA 生产化与低失配算法**的全面蜕变：

1. **原生 `Qwen3.8-27B` 与多模态长多轮支持**：
   - `v0.10.0` 已在仓库内置 **`examples/grpo_trainer/run_qwen3_8_27b_megatron.sh`**（GPU 默认 `TP=2, PP=1, CP=1, GEN_TP=8`，可直接按需改 `GEN_TP=2`）与同架构 **`run_qwen3_5_27b_fsdp.sh` / `run_qwen3_5_27b_fsdp_turbo.sh`**（`FSDP2` + `low_var_kl` + `data.image_key=images`）。
   - **Multimodal Continuous Token（`v0.9.1` `#6804`，`v0.10.0` 持续加固 `#8463`）**：专为多轮 VLM Agent 设计！`VLContinuousTokenBuilder` 通过 MRO 组合 `VLContinuousTokenMixin` 与 Qwen ChatML 文本构造器——在每一轮工具交互（如 Blender 渲染返回 4 视角 PNG）时**只增量展开图像占位符 token，绝不重复编码全历史图像、也绝不把历史文本反解再复分词**；直到整条轨迹结束，`AgentLoopWorker` 才对完整消息历史统一重建一次 `pixel_values` / `image_grid_thw`。同时 `vllm_async_server.py`（L620）自动注入 `banned_token_ids = get_vision_placeholder_token_ids(...)` 防止策略幻觉吐出视觉特殊 token，并修复了 pause/resume 跨步多模态处理器缓存失步（L1565）。
   - **AgentLoop 协程接口（`AgentLoopBase.run`）**：原生解耦“单条轨迹状态机 + 异步沙盒调用 + 精确 `response_mask` 掩码”，天然适配我方的 `Three.js` / `Blender` / `CadQuery` / `2D` Docker 沙盒和 `L0–L3` 分层校验 + `kimi-k3.1-pro` 异步裁判。

2. **统一 V1 异步架构与“闲置训练卡借调 Rollout”（直击我方慢渲染痛点）**：
   - `v0.10.0` 彻底移除旧版 V0 `ray_trainer.py`（`#8625`），统一到 **V1 Trainer 三种模式**：`sync`、`colocate_async`、`separate_async`。
   - **杀手级特性 `trainer.v1.separate_async.enable_switch=True`（`v0.9.1` `#7373`）**：在 `separate_async` 模式下，当本步 prompt 下发后、回放池尚未攒够可训练组（例如 Playwright/Blender 渲染与 Kimi 裁判出现长尾毛刺）时，**训练节点保持 Rollout 模式协助生成，直到自适应饥饿阈值满足再切回训练**；若需彻底物理隔离（如纯 LoRA 异构部署），也可设 `actor_rollout_ref.hybrid_engine=False`（`#7884`）由独立推理池全权服务。
   - **单控制器多模态传输加速**：`TransferQueue`（`v0.8.0` `#5401`，`v0.10.0` 升级至 `>=0.1.12`）解耦控制面与数据面，实测多模态训练最高提速 **`2×`**；`dispatch_mp_src_only=True`（`#8708`）消除模型并行冗余分发；`support_publish_weights=True`（`#8542`）允许权重发布/提交与下一步训练重叠。

3. **生产级 LoRA 热更新 + 极低存储开销（直击 `01` B6 402.56 GiB 痛点）**：
   - `vLLM`（`lora_as_adapter`）与 `SGLang`（`#5564`, `#7413`）均已打通原生 LoRA 适配器热更新；`v0.10.0` 新增单块 Host 内存 LoRA IPC 桶（`#8352`）、`model.lora.resync_base`（`#8032`，允许 colocate 休眠释放底座防主机 OOM）、FSDP1/FSDP2 `per-unit LoRA summon`（`#6512`）与 **`save_lora_only` 检查点（`#7061`）**——将我方单检查点磁盘占用从 `402.56 GiB` 压至 `~104–208 MiB`！
   - 若未来切回全参 RL，`delta_sharded` 差分同步（`v0.9.1` `#7227/#7324`）在 A800 上实测可提速权重同步 **`3.7×`（16 卡）至 `10.3×`（32 卡）**。

4. **2026 H2 最全的算法稳定性与显存默认优化**：
   - 内置 **Score Centering**（`#8010/#8196/#8199/#8824`，支持 FSDP/Megatron/VeOmni + top-k/top-p 截断支持集自动对齐）、**FSDP `batch_invariant` 0-diff 模式**（`#8026`，配 `rollout_logprobs_mismatch_count` 1-ULP 监控 `#8025`）、**粘性 DP 会话路由**（`#8179`，SWE-bench Pro 前缀缓存命中 `0.81→0.86`、长会话提速 `10–15%`）、**`cache_salt` 步级外部 KV 失效**（`#8323`）；
   - **`use_fused_kernels=True`（TileLang/Triton/Liger 融合线性交叉熵）与 `use_remove_padding=True` / `use_dynamic_bsz=True` 默认开启**（`#8926/#8944`），将 248K 大词表的输出头峰值显存从 **`49–65 GiB` 骤降至 `3.5–6.4 GiB`**（彻底避免我方 27B 在 80GB 卡上因 `vocab_size=248,320` 触发 LM head OOM！）；
   - **原生文本与多模态 On-Policy Distillation（OPD）**：同时支持同步与全异步（`#5041/#6056`），并在 `v0.10.0` 新增无额外教师流量的 **`forward_kl_topk_tail`**（`#7855`），可直接无缝承接我方“Stage 3 Repair-RL → 如有单轨掉点解锁 OPD/MOPD”的后备策略。
   - **离线部署友好度**：`v0.9.1` 起全面迁移至提交锁文件的 **`pyproject.toml + uv.lock`**（`#7127`），默认栈为 `vLLM 0.34.0 + Transformers 5.18.0`，极易打包为内网离线镜像。

---

## 三、2026 H2 新兴 Agentic RL 基础设施横向深度评估

除上述三大主力外，2026 H2 开源社区涌现出一批在**全异步解耦、VLM Agent 轨迹处理、低失配内核与自托管 API**方面极具突破性的框架：

### 3.1 `SkyRL` (`skyrl-project/SkyRL`, `skyrl-v0.5.0`, 2026-11-17) — 全能备选与离线 Tinker 服务端
- **H2 2026 核心进化**：UC Berkeley Sky Lab 与 Anyscale 主导，将 `skyrl-train` 与 `skyrl-tx`（**Tinker API 开源自托管服务端**）统一进 `skyrl` 主包。
  - `v0.3.0`（2026-07-17）：全面转向 HTTP 推理架构；针对 40+ 轮长程多轮异步 RL 设计 `vllm-router` 调度策略 **`sticky_least_loaded`**（按轨迹粘性路由保 KV 缓存 + 最少在途负载均衡，实测吞吐提升 **`1.4×`**）；异步动态采样 `sample_full_batch` 自动剔除零方差组。
  - `v0.4.0`（2026-10-01）：原生支持 **`Qwen3.8`**、GLM-5.3、Kimi K2.6/2.7；上线 **Top-P Sampler Replay**（复现 DeepSeek-V3.2 Keep Sampling Mask，不物化全词表 logits）、**Delta Weight Sync**、Ray Direct Transfer (RDT)+NIXL 分片传输与 Tinker Server 扩展性升级。
  - `v0.5.0`（2026-11-17）：上线 **Vision Language Models（序列打包、CP、图像进入 Agentic RL）**、**Score Centering 默认开启**（在 Lila Sciences 抗体设计任务中，NVFP4 rollout + BF16 trainer 无 SC 20 步塌缩，开 SC 稳定爬坡 80 步）、**原生 OPD 训练器**与 NVMe 磁盘优化器卸载。
- **对我方价值**：综合排名仅次于 `verl v0.10.0`（位列并列第二备选）；若团队希望采用 Thinking Machines 的 **Tinker API 极简编程模型**（把采样、前反向、LoRA 步进抽象成 REST/RPC 原语，彻底解耦多套 Agent 业务代码与底层集群）并在**离线内网集群**运行，**`SkyRL (skyrl-tx)` 是目前唯一成熟可落地的开源方案**。

### 3.2 `AReaL` (`areal-project/AReaL`, `v2.1.2`, 2026-12-05) — 微服务全异步与 27B VLM LoRA 黑马
- **H2 2026 核心进化**：蚂蚁集团 / 清华团队维护，仓库由 `inclusionAI/AReaL` 迁至 `areal-project/AReaL`。
  - `v2.0.0`（2026-07-01）：全面重构为**四大独立微服务架构**（Training、Inference、Agent、Weight Update）与统一 `areal` CLI，新增 AWEX CUDA IPC 权重传输。
  - `v2.1.0`（2026-08-25）：直接合入 **`feat(vlm): add Qwen3.6 LoRA GRPO training support for 27B and 35B-A3B`（`#1444`）** 与 **`fix: emit PEFT-standard disk LoRA adapter keys so vLLM can load them`（`#1579`）**——与我方 `Qwen3.8-27B` 同构！
  - `v2.1.1`（2026-11-04）& `v2.1.2`（2026-12-05）：支持**多模态 Agent 轨迹（`#1606`）**、减少 VLM Rollout 重复处理与传输（`#1671`）、过程奖励（`#1701`）、多目标策略蒸馏 MOPD（`#1592`）、**Megatron Score Centering（`#1884`）**、**可选陈旧 Rollout token 损失掩码（`#1840`）**、拒绝组按流补采（`#1905`）以及 **Pixel-Reasoner 视觉代理 GRPO 示例（`#1894`）**。
- **对我方价值**：在“慢沙盒 + 长尾延迟 + 27B VLM LoRA”场景下技术路线极度对口；唯一顾虑是社区生态体量（5.9K stars）和 `Qwen3.8` 新模板文档完整度略逊于 `verl`（24.5K stars）与现网 `ms-swift`，作为 **第二顺位异步备选**。

### 3.3 `Prime-RL` (`v0.12.0`, 2026-12-04) + `verifiers` (`v0.5.0`, 2026-12-05) — 工程风向标与 Qwen3.8-27B 实测参照
- **H2 2026 核心进化**：Prime Intellect 打造的千卡级 FSDP2 + vLLM 全异步框架。
  - `prime-rl v0.12.0`：按层单图 `torch.compile`（提速 `1.18–1.58×`）、原生 Muon、`ModelExpress 0.8.0` 广播（将权重更新推理暂停从 NCCL 的 `31.7s` 压至 `3.7s`）、**双向 P/D 推理下空闲轮次将 KV 溢出至 Mooncake 存储**（高载长多轮吐字从 `22.0k → 34.7k tok/s`，中位轮次延迟 `165s → 27s`）、**样本数据留驻环境 Worker（Orchestrator 仅传 `~15 KB` 头部而非 `2.5 MB` 120K 轨迹）**、以及**内存快照无损断点续训**（`[orchestrator.ckpt] rollouts = true`）。
  - `verifiers v0.5.0`（2026-12-05）：专注沙盒环境、评测与打分标准，支持自定义 Docker/VM 运行时、**容器+工具服务整体内存快照挂起与恢复**、Rubric 评分与 `Task.rescore()` 离线重评、以及 `renderers[multimodal]>=0.3.0` 携带 `SamplerSupport`。
- **源码级限制（为何暂不直接做我方主训练器）**：核验 `prime-rl@v0.12.0` `docs/advanced.md`（L29, L216, L234）与 `recipes/qwen3.8-27b/rl.toml`：
  1. `Qwen3.8-27B` 官方 RL 配方设 `[inference.vllm.limit_mm_per_prompt] image = 0, video = 0`（纯文本 RL），内置自定义 Qwen3.5 VLM 仅覆盖 **MoE** 变体，稠密 27B 视觉塔需自写自定义模型注册；
  2. **LoRA 不支持 NCCL 权重广播**（强制回退共享文件系统写入 `adapter_model.safetensors`），且开启 LoRA 时**自动跳过全部运行时算子融合**。
- **对我方的宝贵贡献**：其 `recipes/qwen3.8-27b/gpu/rl/h200.toml` 与 `h100.toml` 提供了 **2026-12 最权威的 `Qwen3.8-27B` 真实集群压测数据**（详见 §5 架构设计），且 `verifiers` 的环境沙盒解耦模式值得直接借鉴。

### 3.4 `slime` (`THUDM/slime`, `v0.4.0`, 2026-10-09) — 全参 Megatron+SGLang 重型引擎
- **H2 2026 核心进化**：清华 THUDM / 智谱 GLM-5 系列主力 RL 引擎，原生耦合 Megatron-LM 与 SGLang。`v0.3.0`（2026-05-31）引入 `slime/agent` 模块与可变全局批大小；`v0.3.1`（2026-08-06）加入 top-p mask、`--release-train`、FLOPs 均衡微批与磁盘 delta 同步，同时**移除 Megatron-Bridge**（官方建议广泛模型转用 `radixark/miles`）；`v0.3.2`（2026-08-28）打通 GLM-5 确定性训练/推理对齐与 CUDA 13；`v0.4.0`（2026-10-09）统一同步/全异步 `train.py`、引入 **`straw`** 持久化异步队列、独立故障恢复与 `--use-score-centering`。
- **排除原因**：核验 `slime/utils/arguments.py` 确认**缺少一等 PEFT LoRA 热更新路径**，高度围绕大规模全参 Megatron+SGLang（且移除 Megatron-Bridge 后新增/定制 `Qwen3.8-27B` 稠密 VL 维护成本高），更适合未来百卡级全参 MoE 训练，不适合当前 `8–16× H100/H800` 的 27B LoRA 敏捷闭环。

### 3.5 `Agent Lightning` (`v1.0.3`, 2026-11-03)、`Tinker` (`0.42.0`) 与 `TRL` (`v1.19.0`, 2026-11-25)
- **`microsoft/agent-lightning v1.0.3`**：定位为**代理框架无侵入桥接层**（通过 OpenTelemetry/Gateway 采集 LangChain/AutoGen/自定义 Agent 轨迹，经适配后喂给 **`verl`** 训练）。`v1.0.2`（2026-09-29）实现了 Qwen3.5-35B-A3B CISPO+R3（1,792 例将 SWE-bench Verified 从 `47.8% → 61.6%`）并打通多模态图像轨迹进 `verl`（`#560`），`v1.0.3`（2026-11-03）增加 Score Centering（`#651`）与前缀复分词失配诊断（`#646`）。**定位**：我方 3D 沙盒是自研轻量脚本而非黑盒外部 SDK，直接实现 `verl` 的 `AgentLoopBase` 省去一层 Gateway 代理与复分词风险（`#577` 曾因多模态代理需关闭 prefix caching）。
- **`thinking-machines-lab/tinker`（SDK `0.42.0`）+ `tinker-cookbook`（`v0.8.0`）**：Thinking Machines Lab 托管的低层训练原语平台（`forward_backward`, `optim_step`, `sample`），是 H2 2026 “LoRA RL + OPD”理念策源地，但**云端封闭托管无法用于离线/半离线集群与私有权重**；其协议已被 **`SkyRL (skyrl-tx)`** 与 **`ART (art.megatron)`** 开源实现。
- **`huggingface/trl v1.19.0`（2026-11-25）**：`AsyncGRPO` 数组化打包提速 `+28%`、`DistillationTrainer` 原生支持多教师 **MOPD** 与有状态 **`environment_factory`**（`#7215/#8453`）、支持 VLM LoRA。适合在单机 1–8 卡做小样本算法/MOPD 冒烟，但缺乏 27B 长多轮所需的跨节点 P/D、粘性路由与借卡异步调度。

---

## 四、2026 H2 面向 `Qwen3.8-27B` 稠密混合 GDN 多模态 LoRA Agent RL 的四大系统级关键技术

先锁定 **`Qwen/Qwen3.8-27B`** 经 Hugging Face `config.json` 实测核验的精确几何参数（与 `Qwen3.5-27B` 同属 `Qwen3_5ForConditionalGeneration`）：
- **骨干**：`64` 层 = **`48` 层 GatedDeltaNet（线性注意：`linear_num_key_heads=16, linear_num_value_heads=48, head_dim=128, conv_kernel=4`）** + **`16` 层 Full-Attention（GQA：`num_attention_heads=24, num_key_value_heads=4, head_dim=256`）**；`hidden_size=5120, intermediate_size=17408, vocab_size=248320, max_position_embeddings=262144`；总参数 `27.36B`（BF16 约 `54.7 GB`）。
- **视觉塔**：`27` 层 ViT（`415.9M` 参数，`patch_size=16, spatial_merge_size=2` → **每 `32×32` 像素 = `1` 个视觉 token**）+ `visual.merger`（`44.8M` 参数）。

### 4.1 异步解耦 Rollout + 训练：彻底消除 10–120s 渲染与外部 VLM 裁判造成的 GPU 空转

1. **为什么同步模式或 1:1 拆分在多轮视觉 Agent RL 中必然惨败？**
   - 根据 `PrimeIntellect-ai/prime-rl v0.12.0` 在 `Qwen3.8-27B` 上的实测（`recipes/qwen3.8-27b/gpu/rl/h200.toml`）：即使在纯文本 ScaleSWE 上，**1 训练节点 + 1 推理节点**每步耗时 `1–2.5 小时`，**训练节点有 `85–90%` 的时间处于空等状态**！
   - 叠加我方多轮视觉工作负载后更极端：单条 `≤64K` / `6–12` 轮 Repair-RL 轨迹包含 ~3–5 次 Playwright 无头 Chromium（6 视角）或 Blender Cycles（4 视角）渲染（累计 CPU/软件光栅化耗时 `15–90s`），外加 L3 幸存轨迹调用 `kimi-k3.1-pro`（`8–16` 并发，单次多图批评约 `8–20s`）。
2. **用 Little's Law 精确隐藏慢沙盒与裁判延迟**：
   - 假设 1 个推理节点（`8×H100`, `TP=2 × DP=4`）可持续解码 `~5,000 tok/s`，单条 `Repair-RL` 轨迹平均生成 `4,000` 辅助+代码 token（占 GPU 解码时间仅 `~0.8s` 均摊），但端到端墙钟时间因多轮渲染+裁判长达 `T_e2e ≈ 90s`。
   - 要喂饱 `5,000 tok/s` 解码吞吐，系统中必须同时维持的在途并发轨迹数为：
     $$N_{\text{inflight}} = \frac{5000\text{ tok/s} \times 90\text{ s}}{4000\text{ tok/traj}} \approx 112 \text{ 条并发轨迹（约 } 14 \text{ 道题} \times G=8 \text{）}$$
   - 这与 `prime-rl` 在 `8×H100` 上给 `Qwen3.8-27B` 标定的 `max_inflight = 128` 惊人吻合！只要有独立 CPU 沙盒池（`48–64` 核跑 32–64 并发 Playwright/Blender 容器）+ 异步 `asyncio` Kimi 裁判队列，**vLLM 连续批处理（Continuous Batching）在 A 轨迹渲染时立刻无缝解码 B 轨迹，推理 GPU 利用率可稳定维持在 `75–85%+`**！
3. **两级奖励短断 + 全异步训练重叠（2026 H2 最佳实践）**：
   - **三级异步流水线**：`vLLM Rollout 池` ↔ `独立 CPU/Docker 沙盒渲染池（L0–L2 秒级确定性门禁）` ↔ `异步 Kimi K3.1 Pro 裁判池（仅 L3 幸存样本进入，过滤掉 ~40–60% 失败样本，节省一半 API 费与延迟）` → `Replay Buffer（剔除零方差组 + 满批即触发）` → `LoRA Trainer`。
   - **消除训练卡空闲的两条路径**：
     - 路径 1（`verl v0.10.0` `separate_async.enable_switch=True`）：训练池平时参与 Rollout，凑够一个 `train_batch_size` 才瞬切回训练，适合 **8 卡或 16 卡（1–2 节点）**；
     - 路径 2（静态非对称解耦 `2:1` 或 `3:1` 推训比 + `staleness <= 1–2`）：配合 **Score Centering + 陈旧度上限（`max_off_policy_threshold=1..2`）**，适合 **16–24 卡**稳定长跑，推理端零暂停、训练端近满载。

---

### 4.2 LoRA 适配器热更新（从 `54.7 GB` 降至 `104–208 MiB`）与 Hybrid GDN 专属陷阱

#### 1. `Qwen3.8-27B` 全线性层 LoRA 精确参数量与传输体积账本
基于验证后的 `config.json`（冻结 ViT + `visual.merger`——直接封堵 [01_internal_sft_bottlenecks.md](01_internal_sft_bottlenecks.md) B1 中 `visual.merger` 在 0 张通用图下漂移 `0.6025%` 的风险），仅对 64 层 LLM 骨干的全部主线性投影（16 层 Full-Attn `q/k/v/o` + 48 层 GDN `in_proj_qkv/in_proj_z/out_proj` + 64 层 MLP `gate/up/down`）挂接 LoRA：

| LoRA Rank `r` | Full-Attn 参数 | GDN 参数 | SwiGLU MLP 参数 | **总可训参数量** | **BF16 传输/存盘体积** | **相对 `54.7 GB` 全量同步缩减比** | **相对 `402.56 GiB` 全参检查点缩减比（`01` B6）** |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`r = 1`**（仅推荐 MoE；稠密 27B 慎用） | 0.66M | 1.82M | 4.33M | **6.80M** | **13.0 MiB** | **4,311×** | **31,710×** |
| **`r = 4`** | 2.62M | 7.27M | 17.30M | **27.20M** | **51.9 MiB** | **1,080×** | **7,942×** |
| **`r = 8`**（CoreWeave 27B 默认值[^1]） | 5.24M | 14.55M | 34.60M | **54.39M** | **103.8 MiB** | **540×** | **3,971×** |
| **`r = 16`**（多轮视觉代码推荐起点） | 10.49M | 29.10M | 69.21M | **108.79M** | **207.5 MiB** | **270×** | **1,987×** |
| **`r = 32`**（高容量上限备选） | 20.97M | 58.20M | 138.41M | **217.58M** | **415.0 MiB** | **135×** | **993×** |

[^1]: 核验自 [00_baseline_factcheck.md](00_baseline_factcheck.md)：CoreWeave Serverless Training 对稠密 `Qwen/Qwen3.8-27B` 锁定 `Rank=8`（而非 MoE 使用的 `Rank=1`）。在 400 Gbps InfiniBand（~50 GB/s）或 NVLink（~450–900 GB/s）上，广播 `104–208 MiB` BF16 扁平张量桶的纯通信时间仅 **`~2–20 ms`**（端到端热载入含元数据处理 `< 150 ms`），彻底消灭 54.7 GB 全量同步的秒级/十秒级推理停顿，同时把 JuiceFS 磁盘占用从每步 `402.56 GiB` 降至 `~104–208 MiB`！

#### 2. 回应 `01` Q6(b)：Hybrid GDN LoRA 热更新 + `--mamba-cache-mode align` 两大实战陷阱
1. **陷阱一：`vllm-project/vllm#47639`（2026-07-05 报告 / 2026-08-19 修复）打包 GDN 投影部分 LoRA 崩溃**：
   - vLLM 内部将 Qwen3.5/Qwen3.8 的 GDN 投影融合为打包权重 `in_proj_qkvz` 与 `in_proj_ba`。若在旧版 vLLM（如早期 `v0.25.1` 分支）中只对 `in_proj_qkv` 挂 LoRA 而漏掉 `in_proj_z`，`expand_packed_lora` 会直接崩溃。
   - **同时呼应 `01` B6 的实证警告**：`T3 v4-pbr` 全参 SFT 中漂移排名前 5 的张量全部是深层 `linear_attn.in_proj_b.weight`（`1.03%–1.10% rel_L2`）！而 `ART` 的默认目标清单仅包含 `in_proj_qkv, in_proj_z, out_proj`（不含 `in_proj_a/in_proj_b`）。
   - **强制工程动作**：① 目标模块必须**成对完整挂载** `q_proj, k_proj, v_proj, o_proj, in_proj_qkv, in_proj_z, out_proj, gate_proj, up_proj, down_proj`；② 在 Probe P3 中对比挂载 `in_proj_a + in_proj_b`（需先验证当前 vLLM 镜像的 `packed_modules_mapping` 是否已合入 `vllm#47639` 后的修复，推荐 Rollout 镜像升级至 **`vLLM >= 0.31 / 0.34`**）；若在特定 vLLM 版本上 `in_proj_a/b` 不支持 LoRA 热载，则仅热载上述 10 类标准投影并验证 30 步收敛速度（RL 所需更新信息量远小于 SFT，通常 10 类全线性已足够）。③ **与 `03` 报告的 `modules_to_save`（`A_log / dt_bias / conv1d`）联防提示**：vLLM 原生 LoRA 热更新通道（`TensorLoRARequest` / `lora_as_adapter`）默认只刷新 2D LoRA A/B 矩阵，**不会自动同步 `modules_to_save` 中的 1D GDN 底座张量**；若在算法侧放开训练 `A_log / dt_bias / conv1d`（合计 `< 5 MiB`），系统侧必须额外叠加一次极轻量的命名张量增量同步（如 `vllm_client.update_named_param` 或 `verl` `delta_sharded`），否则训推两端将在 GDN 衰减率上产生隐性失配！
2. **陷阱二：`--mamba-cache-mode align` 与 LoRA 热更新、Prefix Caching 的交互**：
   - 在 Qwen3.5/Qwen3.8 上开启 `--enable-prefix-caching` 时，vLLM 强制使用 `--mamba-cache-mode align`，仅在**大对齐块边界（通常为 `528`–`784` tokens，而非标准 Transformer 的 16 tokens）**保存 GDN 循环状态快照。好消息是我方 3D Agent 的系统提示词 + 工具定义长度超过 `2K` tokens，天然跨越多个对齐块，能够有效命中缓存。
   - **同一步内（Multi-Turn 复用）**：vLLM 的前缀缓存哈希已纳入 `lora_int_id` 实现适配器隔离；在同一策略步 `step_k` 内，1 条轨迹的 `6–12` 轮交互和同题 `G=8` 采样共享同一个 `lora_int_id`，只要开启 **粘性 DP 路由**（`verl` `#8179` 或 `SkyRL` `sticky_least_loaded`），就能把多轮前缀缓存命中率拉至 **`81%–86%+`**！
   - **跨步更新（`step_k → step_{k+1}`）**：更新 LoRA 后 LLM 层 KV 必须失效——使用 `verl v0.10.0` 的 **`rollout.external_kv_cache_invalidation=salt`**（`#8323`）按步打 `cache_salt` 标，既精准隔离新旧步权重、又不冲击兄弟副本或外部 LMCache。更重要的是，**当 `freeze_vit=true` 且 `freeze_aligner=true` 时，视觉编码器权重完全不变，vLLM 的多模态 `mm_hash` 编码缓存理论上可跨步复用**（注：`ms-swift` 的 `_reset_vllm_cache()` 默认也会重置 `encoder_cache`，若重渲染场景图复现率高可安全关闭该行）。

---

### 4.3 训推 Logprob 失配（TIM）治理：2025 基线 vs 2026 H2 四大治本方案

即便推理（vLLM/SGLang）与训练（FSDP2/Megatron）加载完全相同的 BF16 权重，由于内核归约顺序、FlashAttention vs FlashInfer 差异以及异步陈旧度，两端的 $\log \pi_{\text{train}}$ 与 $\log \pi_{\text{rollout}}$ 仍会产生系统性漂移。**好消息是我们的 `Qwen3.8-27B` 是稠密模型，彻底免疫 MoE 专家路由漂移（无需部署 R3 Rollout Routing Replay）**，但 48 层 GatedDeltaNet 循环状态与长多轮视觉前缀对数值漂移极其敏感。

| 世代 | 技术方案 | 定位与机制 | 2026 H2 框架支持与我方必配建议 |
|---|---|---|---|
| **2025 基线** | **TIS / MIS & IcePop**（Yao et al., 2025） | 乘性截断重要采样比 $\min(\rho, C)$ 或对 $\rho \notin [0.5, 2.0]$ 置零；降低梯度方差，但本质是“治标”，在强失配或异步陈旧下仍存在漂移偏差 | `ms-swift`（`rollout_importance_sampling_mode`）、`verl` 全系内置；**作为安全网必开** |
| **2026 H2 核心突破 #1** | **Score Centering (SC)**（Marek & Ryabinin, Together AI, [`arXiv:2609.20807`](https://arxiv.org/abs/2609.20807), **`2026-09-17`**） | 证明 TIM 导致塌缩的根源是**与奖励无关的持续性梯度漂移（drift）**；通过减去采样器在每步前缀上的期望得分（利用采样器返回的 top-k logprobs + 重缩放尾项，**<1% 墙钟开销**）做**加性消偏**，且与 IS 完美正交叠加 | **`verl v0.10.0`**（`#8010/#8199` 全后端）、**`SkyRL v0.5.0`**（默认开启）、**`slime v0.4.0`**、**`AReaL v2.1.2`**（`#1884`）、**`agent-lightning v1.0.3`**（`#651`）；**Stage 3 异步必开！** |
| **2026 H2 核心突破 #2** | **Top-P / Top-K Sampler Replay（Keep Sampling Mask）** | 推理端返回每个采样 token 经 `top_p/top_k` 过滤后的存活支持集，训练端在完全一致的截断词表上重算归一化 logprob（不物化 248K 全词表 logits） | `verl v0.10.0`（`#8196` 与 SC 自动联动）、`SkyRL v0.4.0`、`slime v0.3.1`；**开启 `top_p < 1.0` 时必配** |
| **2026 H2 核心突破 #3** | **Multimodal Continuous Token / 严格 TITO** | 彻底禁止“推理文本 → 拼多轮聊天模板 → 重新分词”；直通推理原始 `token_ids` 与 `response_mask`，多模态仅在轨迹末统一重建视觉张量 | `verl v0.9.1/v0.10.0`（`VLContinuousTokenBuilder #6804`）、`ms-swift v4.5.3+`（`get_response_token_data`）；**P3 门禁 `p99 \|Δlogp\| < 0.1` 靠它守住** |
| **2026 H2 核心突破 #4** | **GDN & 输出头数值硬件对齐** | ① 推理端强制 **`mamba_cache_dtype="float32"`** 防 48 层 GDN 状态累积漂移；② 推理端开启 **`enable_fp32_lm_head=true`** 对齐训练端 FP32 logits；③ 可选开启 `verl` FSDP **`batch_invariant`** 0-diff 内核（`#8026`）用于 P3 诊断归因 | 经 `prime-rl v0.12.0` (`qwen3.8-27b/rl.toml`) 与 `verl v0.10.0` 实证；**必配于我方全部 vLLM 启动命令** |

---

### 4.4 长多轮多模态 KV Cache 与图像 Token 显存治理（精确算账）

#### 1. `Qwen3.8-27B` 混合架构带来的天然 4× KV Cache 红利
因为 64 层中仅有 **16 层**是 Full-Attention（GQA `4` KV heads × `head_dim=256`），另外 **48 层** GDN 仅占固定大小的循环状态（与序列长度无关！）：
- Full-Attention 每 token KV 显存（BF16）：$16 \times 2 \times 4 \times 256 \times 2\text{ B} = \mathbf{64\text{ KiB/token}}$（FP8 KV 为 `32 KiB/token`）；
- 48 层 GDN 循环状态（**FP32** 以保证 TIM 稳定）+ conv1d 缓冲：$48 \times (48 \times 128 \times 128 \times 4 + 10240 \times 4 \times 2)\text{ B} = \mathbf{0.144\text{ GiB/序列}}$（常数！）。

| 上下文长度 | Full-Attn KV (BF16) | Full-Attn KV (FP8) | GDN 循环状态 (FP32 常数) | **单序列总显存（BF16 KV）** | **`TP=2` 单副本（2×80GB，可用 KV 池 ~90 GiB）可同时容纳的满长序列数** |
|---|---:|---:|---:|---:|---:|
| **32K** (`32,768`) | 2.00 GiB | 1.00 GiB | 0.144 GiB | **2.14 GiB** | **~42 条**（实际平均半长可并发 **~80+ 条**） |
| **64K** (`65,536`, Repair-RL 目标) | 4.00 GiB | 2.00 GiB | 0.144 GiB | **4.14 GiB** | **~21 条**（平均半长可并发 **~40–50 条**） |
| **128K** (`131,072`) | 8.00 GiB | 4.00 GiB | 0.144 GiB | **8.14 GiB** | **~11 条**（开启前缀缓存+平均长度可并发 ~20+） |
| **256K** (`262,144`, Stage 4 RFT) | 16.00 GiB | 8.00 GiB | 0.144 GiB | **16.14 GiB** | **~5.5 条**（开启 FP8 KV 可翻倍至 ~11 条，但需配 Score Centering） |

#### 2. 多视角渲染图像 Token 预算与显存防爆四策
按 `Qwen3.8-27B` ViT 实测几何（`patch_size=16, spatial_merge_size=2` → **`32×32` 像素 = `1` token**）：

| 渲染模态与分辨率 | 单图视觉 Tokens | 单次多视角渲染总 Tokens | 8 轮修复全历史无裁剪累计视觉 Tokens | 工程建议 |
|---|---:|---:|---:|---|
| **Three.js 6 视角 @ `1280×720`** | 920 | **5,520** | **44,160**（单图就吃掉 69% 的 64K 窗口！） | **仅最终交 Kimi 裁判用高清**；策略回看严禁原尺寸塞 6 张 |
| **Three.js 6 视角 @ `768×512`** | 384 | **2,304** | 18,432 | 中间轮次建议拼为 1 张 `3×2` 网格图（如 `1536×1024` = `1,536` tok）或降至 `512×512` |
| **Three.js 6 视角 @ `512×512`** | 256 | **1,536** | 12,288 | **推荐策略回看档位**（或保留最近 2 轮视觉） |
| **Blender 4 视角 @ `768×768`** | 576 | **2,304** | 18,432 | 与现有 `hero.png` + `2×2 views.png`（2 张而非 5 张）契合，仅传 2 张合计 `1,152` tok |
| **Blender 4 视角 @ `512×512`** | 256 | **1,024** | 8,192 | 极佳性价比 |
| **2D 动画 4 关键帧 @ `1280×720`** | 920 | **3,680** | 29,440 | 中间轮缩放至 `640×360`（`240 tok × 4 = 960 tok`），`MAX_PIXELS=401408` 对齐现有约束 |

**配套显存防爆四策**：
1. **双分辨率解耦**：沙盒渲染高清原图（`1280×720`）落盘供确定性脚本（`MAD`/`SSIM`/文本重叠）与异族 `kimi-k3.1-pro` 裁判使用；回喂给策略模型 `Qwen3.8-27B` 的 `read_image` 观测图统一走**多视图拼版 + `MAX_PIXELS <= 401,408`（约 `≤392` tokens/图）**，将每轮视觉注入控制在 **`1,000–1,600` tokens** 以内；
2. **滑动视觉观测保留（Observation Eviction）**：在长多轮 Repair-RL（`6–12` 轮）中，策略轨迹仅保留“初始瑕疵截图 + 最近 2 轮自渲染图”，更早轮次的截图在后续轮次以简洁文本占位替代（注意：若做历史裁剪须按多段轨迹切分或保留完整前缀满足 TITO 契约，绝不可中途就地改写已采样的历史 token！）；
3. **vLLM 视觉编码并行优化**：当推理使用 `TP >= 2` 时启用 **`--mm-encoder-tp-mode data`**（对仅 `415.9M` 的 ViT 做批次级数据并行，彻底消除小 ViT 层间 TP All-Reduce 通信瓶颈）；
4. **训练端输出头与序列打包防 OOM**：强制开启 **TileLang/Liger 融合线性交叉熵**（`verl v0.10.0` 默认开启，`ms-swift` 使用 `gdn_t3_plugin.py` Chunked LM-head CE `16384`）+ **`use_remove_padding=True` / `use_dynamic_bsz=True`**，把 `vocab_size=248,320` 的 logits 峰值显存压在 `6.4 GiB` 以下。

---

## 五、面向我方精确栈的 MVP 与生产架构推荐（8× / 16× / 24× H100/H800）

### 5.1 端到端异步解耦拓扑图（适用于 8× / 16× / 24× 集群与离线隔离约束）

```mermaid
flowchart LR
    subgraph GPU_Rollout["Rollout GPU 池 (vLLM >= 0.31/0.34, TP=2 x DP=K, FP32 GDN State & LM Head)"]
        R1["Replica 0 (GPU 0-1, TP2)<br/>Qwen3.8-27B Base + Hot-Swap LoRA"]
        R2["Replica 1..K-1 (TP2)<br/>Sticky Session Routing (Prefix Hit >80%)"]
    end

    subgraph Sandbox_CPU["隔离 CPU / Docker 沙盒渲染池 (allow_network=false, 32-64 并发)"]
        S1["Three.js r180<br/>Playwright Chromium 6-View"]
        S2["Blender 4.2/5.0 bpy<br/>Headless Cycles 4-View"]
        S3["CadQuery 2.6.1 (--no-render<br/>L0-L2 <0.8s) & 2D check_2d_v3"]
    end

    subgraph Reward_Async["两级异步奖励流水线"]
        G1["L0-L2 确定性硬门禁<br/>(0 次 VLM 调用, 秒级短路)"]
        G2["仅 L3 幸存样本 -> 异步队列<br/>kimi-k3.1-pro (8-16 并发)<br/>VLM-RULER / HBA 居中秩"]
    end

    subgraph GPU_Train["LoRA Trainer GPU 池 (FSDP2 / Megatron-Bridge, Freeze ViT+Merger)"]
        T1["Replay Buffer (丢弃零方差组<br/>+ Staleness<=1-2 门禁)"]
        T2["LoRA r=8/16 All-Linear<br/>GSPO-token + Score Centering + TIS<br/>+ 10% SWE SFT Anchor"]
    end

    R1 & R2 -- "Tool Call (写代码/Edit)" --> S1 & S2 & S3
    S1 & S2 & S3 -- "渲染低分拼版图 (<=1.5K tok)<br/>返回同一 Sticky DP Rank" --> R1 & R2
    S1 & S2 & S3 -- "终态高清渲染产物" --> G1
    G1 -- "L0/L1/L2 直接定分" --> T1
    G1 -- "仅 L3 幸存组" --> G2
    G2 -- "组相对优势 A_i" --> T1
    T1 --> T2
    T2 -. "热更新 LoRA 适配器<br/>104-208 MiB via NCCL/IPC (<150ms)<br/>+ cache_salt 步级失效" .-> R1 & R2
```

### 5.2 三档硬件精确分卡方案与吞吐/步时估算（`≤64K`、`≤12` 轮 Repair-RL，`16 题 × G=8 = 128 轨迹/步`）

> 算力基准锚定：① `PrimeIntellect-ai/prime-rl v0.12.0` 实测 `Qwen3.8-27B` `TP=2 × DP=4` 单 8 卡节点解码 `~5.7k tok/s`（保守折算含多模态 prefill 与渲染开销按 `~4.0k tok/s` 计）；② `ms-swift 4.6.1` 现网 `16×H100` 全参 128K 训练速度 `15,411 tok/s`（LoRA 反向仅更少梯度通信、无全参优化器状态，8 卡 FSDP2 `64K` 训练速度轻松达 **`~8,000–12,000 tok/s`**）；③ 每步有效生成约 `128 轨迹 × 4,000 生成 tok ≈ 512K` 生成 tok（总上下文含前缀约 `128 × 28K ≈ 3.6M` 处理 tok）。

| 集群规模 | 推荐框架与模式 | GPU 物理分卡布局 | CPU 沙盒与 Kimi 裁判配比 | 单卡峰值显存预算（80GB H100/H800） | 预计单步墙钟耗时与瓶颈分析 | 适用阶段 |
|---|---|---|---|---|---|---|
| **1 节点 `8×H100`**<br>（如单台 `node-h100-a` 或 `node-h100-b`） | **MVP 首周**：`ms-swift v4.6.1` HF/FSDP2 `--vllm_mode server --vllm_enable_lora true --async_generate true`<br>**进阶**：`verl v0.10.0` `separate_async` + `enable_switch=True` | **`4` 卡 Rollout** (`vLLM TP=2 × DP=2`)<br>+ **`4` 卡 LoRA Trainer** (`FSDP2`, `CP=2/4`, `r=8/16`, `freeze_vit+merger`) | `32–48` CPU 核（24–32 并发离线渲染容器）<br>+ `kimi-k3.1-pro` `8` 并发（每步约 `50–70` 条 L3 样本 → `~60–90s` 与下步重叠） | • **Rollout 卡**：底座 `27.4 GB` + LoRA `0.2 GB` + KV/GDN 池 `~44 GB` (`88 GB/副本`，支持 `~40` 条并发 64K 轨迹)<br>• **Train 卡（4 卡 FSDP2 LoRA）**：分片底座 `13.7 GB` + LoRA 梯度/优化器 `<1.2 GB` + 激活检查点/融合 CE `~30–42 GB` ≈ **`48–58 GiB`**（极宽裕！） | • Rollout 解码 `512K / ~2.0k tok/s ≈ 4.3 min`<br>• 渲染+Kimi 异步隐藏，长尾缓冲 `+2–3 min`<br>• 4 卡 LoRA 训练 `~3.6M tok` 约 **`5–7 min`**<br>• **端到端异步步时：`~7–10 min/步`**（**30 步 Probe P3 仅需 `~3.5–5 小时`**，远低于原计划 `<=25 min/步` 门禁！） | **Probe P3（30 步稳定性验证）& LoRA Rank/超参消融** |
| **2 节点 `16×H100/H800`**<br>（如 `node-h100-a` + `node-h100-b`） | **`verl v0.10.0`** 统一 V1 训练器 | **方案 A（推荐，整节点隔离）**：<br>• 节点 0（`8` 卡）：纯 Rollout（`vLLM TP=2 × DP=4`）<br>• 节点 1（`8` 卡）：Trainer（FSDP2 `CP=4/8`）开启 **`separate_async.enable_switch=True`**（池未满时临时借调做 Rollout）<br>**方案 B（纯异构不切换）**：`12` 卡 Rollout（`TP=2 × DP=6`）+ `4` 卡 LoRA FSDP2 Trainer | `64–96` CPU 核（48–64 并发容器，含专用 Blender/Playwright 池）<br>+ `kimi-k3.1-pro` `12–16` 并发（或 `L3` 组内 RULER 合并单次调用，8 条/组仅 `1` 次 VLM 请求！） | • **Rollout 节点**：`4` 个 `TP=2` 副本，总 KV 池 **`~350 GB`**，轻松支撑 **`128–180` 条并发在途轨迹**<br>• **Train 节点（8 卡 FSDP2 LoRA）**：分片底座 `6.9 GB` + LoRA `<0.6 GB` + 激活 `~28–38 GB` ≈ **`38–46 GiB`**（无需任何 CPU offload，吞吐拉满！） | • 若批大小升至 `32 题 × G=8 = 256 轨迹/步`（`~1M` 生成 tok）：<br>• Rollout `~4–5 min`（开启 `enable_switch` 可压至 `~3.5 min`）<br>• 8 卡训练 `~5–6 min`（与下步 Rollout 重叠）<br>• **端到端步时：`~5–7 min/步`**；**220 步正式 Stage 3 Repair-RL 仅需 `~18–26 小时`（约 1 天，比原全参 `32×H100` 方案省一半卡且快 3×！）** | **Stage 3 正式多轨 Repair-RL 主力配置** |
| **3 节点 `24×H100/H800`**<br>（如 `node-h100-a` + `node-h100-b` + `node-h800`） | **`verl v0.10.0`** `separate_async`（`hybrid_engine=False` 纯解耦 2:1 配比） | • 节点 0 & 1（`16` 卡）：纯 Rollout（`vLLM TP=2 × DP=8`）<br>• 节点 2（`8` 卡）：纯 LoRA Trainer（FSDP2 `CP=4/8` 或 Megatron `TP=2·CP=4`） | `96–128` CPU 核（64–96 并发渲染容器）<br>+ `kimi-k3.1-pro` `16+` 并发 | 与 2 节点一致，单卡留有充裕余量，可顺滑切换至 **Stage 4 `128K–256K` 在策略采样 / 异步多模态 OPD** | • Rollout 吞吐 `~8–11k tok/s`，可跑大批量 `64 题 × G=8 = 512 轨迹/步`，单步 **`~5–6 min`**；或支持 `256K` 长程在策略采样 | **高通量多轨 RL / 256K 扩展 / 多模态 OPD** |

### 5.3 从 `ms-swift 4.6.1` 到 `verl v0.10.0` 的最小落地路径与关键配置护栏

1. **第 1 周（零新镜像摩擦）：在单机 `8×H100` 上用现有 `swift:4.6.1` 跑通 Probe P3（30 步）**
   - **明确路径**：使用 **`swift rlhf --rl_type grpo`**（FSDP2 + LoRA `r=8/16`，冻结 ViT 与 `visual.merger`），绝不使用 `megatron rlhf`（避开 `# TODO: async generate`）。
   - **关键参数清单**：
     - 推理端（GPU 0–3，2 组 `TP=2` `swift rollout`）：`--vllm_tensor_parallel_size 2 --vllm_data_parallel_size 2 --vllm_enable_lora true --vllm_max_model_len 65536 --enable_prefix_caching true --mamba_cache_mode align` + `mamba_cache_dtype=float32` + `enable_fp32_lm_head=true` + 挂载 `chat_template.qwen38-compat.jinja`（SHA `b2a7d59117167f60`）。
     - 训练端（GPU 4–7，FSDP2）：`--vllm_mode server --async_generate true --tuner_type lora --lora_rank 16 --lora_alpha 32 --target_modules q_proj k_proj v_proj o_proj in_proj_qkv in_proj_z out_proj gate_proj up_proj down_proj --freeze_vit true --freeze_aligner true --importance_sampling_level sequence_token`（GSPO-token）`--rollout_importance_sampling_mode token_mask`（TIS/IcePop）`--beta 0.01`（low-var KL）。
   - **30 步 P3 必验四项系统探针**：
     1. 核查 `p99 |Δlogp| < 0.1`（验证 `MultiTurnScheduler` 多图 TITO 零漂移）；
     2. 实测单步 LoRA 同步耗时 `< 1s`（确认走 `_move_adapter_to_vllm` 而非 54.7 GB 全量同步）；
     3. 实测当前镜像 `vLLM` 是否支持把 `in_proj_a`/`in_proj_b` 加入 `target_modules`（验证 `vllm#47639` 兼容性与 `01` B6 的 GDN 门控收益）；
     4. 核验 Blender 多轮自修复 `read_image` 频次上升且 `mf_eval_20` 掉点 `< 1 pp`（验证冻结 `visual.merger` + LoRA 打破 B1/B2 遗忘墙）。

2. **第 2–3 周（规模化生产）：在内网镜像仓打包离线 `verl v0.10.0` 镜像跑 2 节点 `16×H100` Stage 3 Repair-RL**
   - **离线镜像构建**：基于 `verl-project/verl@v0.10.0` 提交的 `uv.lock`（`vLLM 0.34.0 + Transformers 5.18.0 + TransferQueue >= 0.1.12`）在联网构建机预构建并推送至内网镜像仓 `<internal-registry>/verl:0.10.0-qwen38`；推理容器与沙盒容器物理分离（沙盒容器维持 `allow_network=false`，仅通过受控本地 Unix Socket / 内网 HTTP 网关与 `AgentLoopWorker` 通信，严防宿主路径泄漏；任务结束自动落盘 `gpu_release_receipt.json`）。
   - **升级获得的核心生产增益**：开启 **`VLContinuousTokenBuilder`**（多轮多图零重编码）、**Score Centering**（长跑不塌缩）、**`separate_async.enable_switch=True`**（彻底消灭训练卡空转）、**粘性 DP 会话路由**（前缀缓存命中 `>80%`）、**`save_lora_only`**（单步检查点 `<210 MiB`）与**多模态异步 OPD 备用通道**。
   - **与 `ai-employees/rsi/` 闭环衔接**：每 `25` 步由 `verl` 的 `CheckpointCallback`（`#7513`）触发轻量 `208 MiB` LoRA 导出，直接挂入 `ai-employees/rsi/` 的双门禁评测（Gate A `mf_eval_20` 经 `deepseek-v4.1-flash-1017` + Gate B `bench-3d-multiturn-v1` + `27B` 影子共谋差 `< 0.15` 熔断器），实现“低存储、零合并灾难、可秒级回滚”的持续 Post-SFT 迭代。

---

## 六、一级信源与版本核验清单（2026-12-05 实测）

| 类别 | 项目 / 论文 / PR | 核验版本 / 日期 | 一级原始链接 |
|---|---|---|---|
| **核心框架** | `verl-project/verl` (`v0.10.0`, `v0.9.1`, `v0.9.0`, `v0.8.0`) | `v0.10.0` (`2026-12-03`) | [github.com/verl-project/verl/releases](https://github.com/verl-project/verl/releases) · [run_qwen3_8_27b_megatron.sh](https://github.com/verl-project/verl/blob/v0.10.0/examples/grpo_trainer/run_qwen3_8_27b_megatron.sh) |
| **核心框架** | `modelscope/ms-swift` (`v4.6.1`, `v4.6.0`, `v4.5.3`, `v4.5.0`) | `v4.6.1` (`2026-11-13`) | [github.com/modelscope/ms-swift/releases](https://github.com/modelscope/ms-swift/releases) · [rollout_mixin.py](https://github.com/modelscope/ms-swift/blob/v4.6.1/swift/rlhf_trainers/rollout_mixin.py) · [megatron/grpo_trainer.py](https://github.com/modelscope/ms-swift/blob/v4.6.1/swift/megatron/trainers/grpo_trainer.py) |
| **核心框架** | `OpenPipe/ART` (`openpipe-art` `v0.5.24`) | `v0.5.24` (`2026-11-04`) | [github.com/OpenPipe/ART/releases](https://github.com/OpenPipe/ART/releases) · [ruler.py](https://github.com/OpenPipe/ART/blob/main/src/art/rewards/ruler.py) · [tokenize.py](https://github.com/OpenPipe/ART/blob/main/src/art/preprocessing/tokenize.py) · [megatron/registry.py](https://github.com/OpenPipe/ART/blob/main/src/art/megatron/model_support/registry.py) |
| **新兴框架** | `skyrl-project/SkyRL` (`skyrl-v0.5.0`, `v0.4.0`, `v0.3.0`) | `v0.5.0` (`2026-11-17`) | [github.com/skyrl-project/SkyRL/releases](https://github.com/skyrl-project/SkyRL/releases) |
| **新兴框架** | `areal-project/AReaL` (`v2.1.2`, `v2.1.1`, `v2.1.0`, `v2.0.0`) | `v2.1.2` (`2026-12-05`) | [github.com/areal-project/AReaL/releases](https://github.com/areal-project/AReaL/releases) |
| **新兴框架** | `PrimeIntellect-ai/prime-rl` + `verifiers` | `v0.12.0` (`2026-12-04`) / `v0.5.0` (`2026-12-05`) | [prime-rl releases](https://github.com/PrimeIntellect-ai/prime-rl/releases) · [qwen3.8-27b/rl.toml](https://github.com/PrimeIntellect-ai/prime-rl/blob/v0.12.0/recipes/qwen3.8-27b/rl.toml) · [h200.toml](https://github.com/PrimeIntellect-ai/prime-rl/blob/v0.12.0/recipes/qwen3.8-27b/gpu/rl/h200.toml) · [verifiers releases](https://github.com/PrimeIntellect-ai/verifiers/releases) |
| **新兴框架** | `THUDM/slime` (`v0.4.0`, `v0.3.2`, `v0.3.1`) | `v0.4.0` (`2026-10-09`) | [github.com/THUDM/slime/releases](https://github.com/THUDM/slime/releases) |
| **新兴框架** | `microsoft/agent-lightning` (`v1.0.3`, `v1.0.2`) | `v1.0.3` (`2026-11-03`) | [github.com/microsoft/agent-lightning/releases](https://github.com/microsoft/agent-lightning/releases) |
| **新兴框架** | `thinking-machines-lab/tinker` & `tinker-cookbook` | SDK `0.42.0` (`2026-12-04`) / `v0.8.0` (`2026-12-05`) | [tinker-cookbook releases](https://github.com/thinking-machines-lab/tinker-cookbook/releases) · [tinker-docs](https://tinker-docs.thinkingmachines.ai/) |
| **新兴框架** | `huggingface/trl` (`v1.19.0`) | `v1.19.0` (`2026-11-25`) | [github.com/huggingface/trl/releases](https://github.com/huggingface/trl/releases) |
| **2026 H2 论文** | Marek & Ryabinin, *Score Centering Stabilizes Off-policy Reinforcement Learning* | **`2026-09-17`** | [arxiv.org/abs/2609.20807](https://arxiv.org/abs/2609.20807) |
| **2026 H2 Bug 核验** | `vllm-project/vllm#47639` (Qwen3.5/3.6 GDN Partial LoRA `expand_packed_lora` crash) | `2026-07-05` → closed `2026-08-19` | [github.com/vllm-project/vllm/issues/47639](https://github.com/vllm-project/vllm/issues/47639) |
| **模型架构核验** | `Qwen/Qwen3.8-27B` `config.json`（48 GDN + 16 Full-Attn, ViT patch=16, merge=2） | `2026-12-05` 实测读取 | [huggingface.co/Qwen/Qwen3.8-27B/raw/main/config.json](https://huggingface.co/Qwen/Qwen3.8-27B/raw/main/config.json) |
| **内部基线联动** | 内部 SFT 瓶颈与基线事实核查 | `2026-12-05` | [00_baseline_factcheck.md](00_baseline_factcheck.md) · [01_internal_sft_bottlenecks.md](01_internal_sft_bottlenecks.md) · [2026-11-27-post-sft-repair-rl-and-rft-plan.md](../../3d-animation-agent/docs/plans/2026-11-27-post-sft-repair-rl-and-rft-plan.md) |
