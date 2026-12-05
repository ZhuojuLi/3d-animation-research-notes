# 08 · Qwen4-35B-A3B 多模态 MoE RL 基础设施选型、SGLang vs vLLM 深度对比与集群部署方案

> 公开整理版 · 2026-12-05。返回总览：[README.md](README.md) · [QWEN4_MIGRATION_BLUEPRINT.md](QWEN4_MIGRATION_BLUEPRINT.md)。环境路径、内部镜像/节点标识与未发布本地附件已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或标注为“本地未发布”。

> **研究日期**：2026-12-05  
> **研究角色**：`rl-infra`（Phase 2 Qwen4 迁移基础设施与框架架构专项）  
> **真实本地基座锚定**（严格对齐 [06_qwen4_local_spec_and_delta.md](06_qwen4_local_spec_and_delta.md) 与 `qwen4-sglang-deploy/SKILL.md`（本地未发布））：`${MODEL_ROOT}/Qwen4-35B-A3B`（`Qwen4MoeForConditionalGeneration`, `model_type="qwen4_moe"`, `transformers_version="5.26.0.dev0"`），实测 **`56.823B` 存储参数 / `105.842 GiB` BF16**（非“~70 GB”）：其中 **`60.000 GiB` 融合 3D 路由专家**（`40L × 256E`, top-8）、**`38.187 GiB`（`20.501B`）Layer-2 N-gram PLE 查表**、**`1.599 GiB` MTP**、**`6.055 GiB` 稠密核心（30L GDN + 10L QSA `num_kv_heads=2` + 4-流 Hyper-Connections + Embed/LM Head + 27L ViT/Merger）**；推理活跃参数仅 **`~3.325B`/token**（不含 `lm_head` 为 `~2.816B`），原生 **`1M`（`1,048,576`）上下文**。  
> **集群约束**：`8–24× H100/H800 (80GB)` 离线/半离线集群（**NVIDIA Driver `575.57.08`**，原生兼容 **CUDA `13.0.3`**，不兼容需要 CUDA `13.2.1` 的 `vllm/vllm-openai:qwen4` 官方镜像）；已有验证通过的本地离线镜像 `sglang-qwen4-cu130:local`（`node-h800`）、`<internal-registry>/qwen4-sglang:cu130-v1` 及离线 wheelhouse `${MODEL_ROOT}/runtime-qwen4/`；多轮渲染沙盒 `bench-3d-sandbox:local`（Playwright/Blender 10–120s）+ 异族裁判 `kimi-k3.1-pro`（`8+` 并发）。  
> **核验纪律**：所有框架 PR、合并时间、源码行为、SGLang/vLLM 内核限制与显存账本均于 **`2026-12-05`** 通过 GitHub API、上游源码直读与本地 safetensors 头文件实测核验，零臆测。

---

## 核心执行结论（Executive Summary）

`Qwen4-35B-A3B`（`qwen4_moe`）刚刚在 **2026 年 12 月初**发布，架构与先前的 `Qwen3.8-Flash-Next`（`qwen4_exp`）完全同源（**30L GDN + 10L QSA 稀疏注意 + 4-流 Hyper-Connections + 20.5B PLE N-gram 表 + 256E top-8 融合 3D MoE**）。由于其依赖 **`transformers >= 5.26.0.dev0`**，**截至 `2026-12-05`，我方现网缓存的 `swift:4.6.1`（`transformers 5.19.0`）、`swift:4.5.2.muon`、`vllm-openai:v0.25.1` 全部不可直接运行 Qwen4，且没有任何一个 RL 框架的旧版稳定 tag 开箱支持 `qwen4_moe`**——所有 Qwen4 RL 支持均位于 `2026-12-04/05` 刚合入或开放的 PR 中。

基于全网 8 大 RL 框架源码/PR 与 SGLang/vLLM 底层内核核验，结论非常清晰：

1. **推理引擎胜出者：`SGLang`（CUDA `13.0.3`，直接复用我方已验证的 `sglang-qwen4-cu130` 镜像与离线 wheelhouse）**
   - **Driver 575 硬门槛**：官方 `vllm/vllm-openai:qwen4` 及 `vLLM 0.35 nightly`（`#71659`, 12-04 合入）依赖 CUDA `13.2.1`（在 Driver `575.57.08` 节点上需折腾 `cuda-compat-13-2`），且 `vLLM` 存在针对 Qwen4 Hyper-Connections LoRA 的未修 Bug（**`vllm#71918`**，`1<=num_tokens<=48` 批静默丢弃 HC LoRA 增量）。
   - **R3（Rollout Routing Replay）压倒性成熟度**：`SGLang` 已合入完整 R3 链路（`#48123`, `#49409`, `#53355`, `#55172`）并在 `radixark/miles#5141`（`2026-12-04`）完成了 **`Qwen4-35B-A3B` 端到端 95 步 RL 实测**——证明在 256 专家 top-8 下**开启 R3 可将步 0 训推 KL 骤降 `5.2×`（`0.013 → 0.0025`），关闭双端 FP4 K/V 往返更可降至 `3.8e-4`（降幅 `97%`）**！
   - **MoE LoRA 热更新现实与零风险兜底**：虽然 SGLang 已有 `FusedMoEWithLoRA`（`lora/layers.py:L1009`）与 `LoRAManager.load_lora_adapter()`，但源码直读 `qwen4_exp.py:L2570` 证实其仅继承 `Qwen3_5ForCausalLM` 的 `packed_modules_mapping`，**尚未把 `gate_up_proj_moe`（256 路由专家）注册进 `Qwen4ExpForConditionalGeneration` 的原生热更新路径**！**但这绝不阻塞迁移**：因为冻结 `38.19 GiB` PLE + `1.60 GiB` MTP + `0.83 GiB` ViT 后，可训底座仅 `65.2 GiB`——采用 **`verl` 的 `merge=True`（训练侧合并 LoRA + 选择性过滤 `ple_embedding.`/`visual.` 同步非 PLE 权重，或 `delta_sharded` 增量同步）**，在 400 Gbps IB / NVLink 上单步权重广播仅 **`~2–4 秒`**（占 4–7 分钟多轮渲染步时 `< 1%`），**Day-1 即可 100% 稳定运行，同时完整保留 LoRA 训练侧的显存、防遗忘与 `153–610 MiB` 轻量检查点红利**；待 P0 验证原生 `merge=False` 后再切至 `<150 ms` 纯适配器热更新。

2. **主力 RL 框架胜出者：`verl`（`v0.10.0+` / `main` + 20 行 `qwen4_moe → qwen4_exp` 别名补丁，配 `SGLang` 推理后端）**
   - **为什么 `verl` 胜出（而非 `Miles`、`ms-swift` 或 `SkyRL`）**：
     - **`verl`** 已原生内置同架构 **`examples/grpo_trainer/run_qwen3_8_flash_next_veomni.sh`**（含 `VeOmni` `EP=8`、`freeze_ple_embeddings=True`、Safetensors 冻结 PLE 流式加载 `#8825`、`mRoPE` 布局修复 `#8583` [12-04]、**R3 + Score Centering + TIS**），并且是 **全网唯一同时具备“多模态 VLM 连续词元 TITO (`VLContinuousTokenBuilder #6804`) + `AgentLoopBase` 慢沙盒协程 + SGLang 推理后端 + R3 多轮保持 (`#8721`) + V1 `separate_async.enable_switch` 借卡异步 + 多模态异步 OPD”** 的框架！
     - **`radixark/miles`（PR `#5141`/`#5142`, 12-04）**：虽是全网首个跑通 `Qwen4-35B-A3B` 95 步 RL 的开源引擎（Megatron `TP=1/EP=4` + SGLang `TP=2/EP=2` + R3 + FP4 K/V 对齐），但 **① 丢弃视觉塔（`--check-weight-update-skip-list visual. ple_embedding.`，纯文本 RL，无法做多视角视觉修复）**、**② 仅全参训练（无 MoE LoRA）**、**③ 禁用 Radix Cache**。定位：**SGLang+R3+FP4-KV 对齐的黄金参考实现（以及纯文本 CadQuery/MF20 轨备选），而非我方多模态主框架**。
     - **`modelscope/ms-swift`（`main` PR `#10680`/`#10684`, 12-04）**：已最快合并 `qwen4_moe` 原生模板与 FSDP2 `NGRAM_EMBEDDING_CPU_OFFLOAD=1`（实测 8 卡 LoRA r=8 仅占 `21.2 GiB/GPU` @ 2K），**但存在 4 个 RL 级硬伤**：① 缓存的 `swift:4.6.1` 不可用，必须重做镜像并打 12-05 未合入补丁 `#10693/#10695/#10697`（`Qwen4VLProcessor` 多进程 pickle 崩溃、`exclude_router` 漏掉 `shared_expert_gate`）；② Megatron GRPO 仍无异步（`# TODO`）；③ HF/FSDP2 GRPO 缺 **R3 路由回放**（无 R3 时 Qwen4 KL 暴涨 `5.2×`！）且默认走 vLLM 而非 SGLang；④ 缺 Score Centering。定位：**仅适合快速验证单机 FSDP2 LoRA 冒烟或极小规模 SFT 种子，不宜作为 Qwen4 MoE 多轮异步 RL 主框架**。
     - **`SkyRL`（PR `#2855` Megatron / `#2857` FSDP2, 12-04）**：技术极强（`#2857` 用 `Shard(0)` DTensor 常驻行分片将 38.19 GiB PLE 压至 `4.77 GiB/GPU` 解决 8×H100 FSDP2 OOM；默认开启 Score Centering + VLM Agent RL），列为 **最强第二备选（若集群升级 Driver 580+ 或启用 CUDA 13.2 compat 走 vLLM 0.35 路线时的首选）**。
     - **`THUDM/slime`、`AReaL`、`prime-rl`、`alibaba/ROLL`**：截至 `2026-12-05` 均**尚未合入 `qwen4_moe` PR**（`slime` 的 Qwen4 路线已转由 `radixark/miles` 承接；`ROLL` 甚至无 `qwen4_exp` 支持），暂不列入近期落地候选。

3. **35B-A3B 相比稠密 27B 的系统级红利与推荐拓扑**
   - **吞吐与并发暴涨**：活跃参数减少 `8.1×`（`~3.3B vs 26.9B`），实测端到端 32 题提速 `1.49×–1.67×` 的同时吐出 `2.0×` token（**原始解码速度 ~`3.0×–3.3×`**）；`num_kv_heads=2` 使 **64K 单序列 KV+GDN+Indexer 显存仅 `1.39 GiB`（BF16 KV）或 `0.49 GiB`（NVFP4 KV）**，比 `Qwen3.8-27B`（`4.14 GiB`）缩小 **`3.0×–8.4×`**——单 `TP=2` 副本（PLE 卸载至宿主机 RAM 后权重仅 `~33.8 GiB/GPU`）即可轻松并发 **`55–100+` 条 64K 视觉轨迹**，甚至直接解锁 **`128K` 在线多轮 RL**（`2.72 GiB/seq`）！
   - **精确分卡方案**：
     - **1 节点 `8×H100`（P0/P3 验证）**：`4` 卡 SGLang Rollout（`DP=2 × TP=2`）+ `4` 卡 `verl` Trainer（FSDP2/VeOmni `EP=4`, host-pinned PLE, LoRA `r=1/4/8`）→ **`~5–7 min/步`**（30 步 P3 仅 **`~2.5–3.5 小时`**）；
     - **2 节点 `16×H100/H800`（Stage 1 正式 Repair-RL）**：节点 0（`8` 卡）纯 SGLang Rollout（`DP=4 × TP=2`，`~20–28k tok/s`，`~310 GiB` KV 池）+ 节点 1（`8` 卡）`verl` VeOmni/FSDP2 Trainer（`EP=8, SP=2`，`freeze_ple_embeddings=True`，可选 `enable_switch=True`）→ **`~4–6 min/步`**（220 步 `< 1 天`）；
     - **3 节点 `24×H100/H800`（满血多轨 / 128K / 同词表白盒 OPD）**：2 节点（`16` 卡）SGLang `DP=8 × TP=2` + 1 节点（`8` 卡）Trainer（或划出 2–4 卡常驻同词表 Qwen4 白盒教师跑 COPD/S2VOPD）。

---

## 一、2026-12-05 八大 RL 框架对 `Qwen4-35B-A3B` 就绪度全景审计

> 本表完全基于 `2026-12-05` 实时拉取的 GitHub PR / Releases / 源码核验，明确区分**已合入 `main`**、**开放中 PR** 与 **尚未支持**。

| 框架（仓库） | `2026-12-05` Qwen4 (`qwen4_moe` / `qwen4_exp`) 精确支持状态 | 推理引擎支持（SGLang vs vLLM） | MoE R3（路由回放）支持 | MoE LoRA 热更新状态 | 多模态 VL 多轮 TITO（`Qwen4Tokenizer`） | 38.19 GiB PLE 查表处理 | 关键版本缺口 / 阻塞项 | 对我方栈综合评级 |
|---|---|---|---|---|---|---|---|---|
| **[verl](https://github.com/verl-project/verl)** (`v0.10.0` 12-03 + `main`) | **架构同源已就绪（差 20 行别名）**：内置 `run_qwen3_8_flash_next_veomni.sh`（`qwen4_exp`），`#8825`（11-26 合入）支持冻结 PLE/Engram 流式加载，`#8583`（12-04 合入）修 mRoPE 布局 | **双支持（SGLang + vLLM）**：天然可对接我方 **SGLang CUDA 13.0.3**（PR `#55182`） | **原生一级支持**：VeOmni/Megatron R3（`#6325`）+ **`#8721` 跨多轮工具调用保持 R3 路由（降 K3 KL 61–70%）** | **双路径齐备**：SGLang LoRA `merge=True/False`（`#5564`, `#7413`）+ MoE LoRA 同步（`#7483` open）；Day-1 用 `merge=True` + 跳过 PLE 仅 2–4s | **全网最强**：**`VLContinuousTokenBuilder` (`#6804`)** + `AgentLoopBase` + `Qwen4Tokenizer` TITO 直通 | **原生最优**：`freeze_ple_embeddings=True` + safetensors 流式免同步（`#8825`） | 需升级镜像内 `transformers>=5.26`（或 20 行 `qwen4_moe→qwen4_exp` 别名）+ 补齐 FP4 K/V 开关（参考 `Miles#5141`） | **★★★★★（多模态 MoE RL 主力首选）** |
| **[Miles](https://github.com/radixark/miles)** (`v0.2.0` 11-12 + PR `#5141`/`#5142`) | **Day-0 首个实测跑通 Qwen4 RL**：`#5142`（12-04 合入）发布 `docs/models/qwen/qwen4.md`；`#5141`（12-04 open）在 4×H200 跑通 95 步 DAPO（`0.48→0.82`） | **原生 SGLang**（依赖 `sglang#55220` `sglang-miles` 分支，12-04 open） | **实测验证**：强制开启 R3，实证 Qwen4 step-0 KL `0.013 → 0.0025`（关闭 FP4 K/V 达 `3.8e-4`） | **不支持**：全参 Megatron（`TP=1/EP=4` + `--optimizer-cpu-offload`），非 LoRA | **❌ 仅纯文本**：转换跳过 `visual.`，且配方启用 `--sglang-disable-radix-cache` | **已解决**：主机常驻冻结 + `--check-weight-update-skip-list visual. ple_embedding.` | **无多模态 VLM 支持、无 MoE LoRA、需依赖 `sglang-miles` 专用分支** | **★★★☆☆（SGLang/R3/FP4-KV 黄金蓝本；仅限纯文本轨）** |
| **[SkyRL](https://github.com/skyrl-project/SkyRL)** (`v0.5.0` 11-17 + PR `#2855`/`#2857`) | **Day-0 双后端 PR 齐发**：`#2857`（12-04 open）支持 8×H100 **FSDP2**；`#2855`（12-04 open）支持 **Megatron + vLLM 0.35 + transformers 5.26** | **主攻 vLLM `0.35 nightly`**（也支持 SGLang，但 Qwen4 PR 绑 vLLM 0.35） | **原生支持**：R3 + Top-P Sampler Replay + **Score Centering 默认开启** | 支持 LoRA + Delta Weight Sync + `skyrl-tx`（离线 Tinker 服务端） | **支持**：`v0.5.0` 上线 VLM 序列打包 + CP + 图像 Agent RL；`#2857` 专门修复了 `trust_remote_code` Ray 序列化 | **极佳（FSDP2 创新）**：`#2857` 永久行分片 `Shard(0)` DTensor（`4.77 GiB/GPU`）防 FSDP2 76.3 GiB unshard OOM | PR 绑定 **vLLM `0.35.0rc1`（需 CUDA 13.2 compat shim 或升级 Driver 580+）**，且 `#2855/#2857` 仍在审核合并中 | **★★★★☆（第二强备选；若切 vLLM 0.35 则并列第一）** |
| **[ms-swift](https://github.com/modelscope/ms-swift)** (`main` post-12-04; **非 `v4.6.1`**) | **已合入 `main`**：`#10680` & `#10684`（12-04 合入）原生支持 `qwen4_moe`、模板与 PLE 卸载；但 **12-05 有 3 个待合入修复 PR（`#10693/#10695/#10697`）** | 默认 **vLLM**（HF GRPO）；SGLang 仅推理部署非主力 RL 同步路径 | **❌ HF/FSDP2 GRPO 缺 R3**（仅 Megatron 侧有部分 router replay，但 Megatron GRPO 无异步！） | HF 路径支持 vLLM `FlattenedTensorBucket` LoRA 同步；但 **3D 融合专家 LoRA 热更新未经 Qwen4 验证** | 原生支持 `Qwen4VLProcessor` 与 `MultiTurnScheduler`（**需打 `#10695` 修 `num_proc>1` pickle 崩溃**） | **已解决**：FSDP2 LoRA 自动主机钉死 PLE；Megatron 用 `NGRAM_EMBEDDING_CPU_OFFLOAD=1`（显存 `59.9→21.8 GiB`） | ① 现网 `swift:4.6.1` 不可用；② Megatron GRPO 无异步 (`# TODO`)；③ HF GRPO 无 R3（KL 涨 5.2×）无 Score Centering；④ `#10697` 漏排除 `shared_expert_gate` | **★★★☆☆（仅适合 FSDP2 LoRA 快速 SFT/冒烟，不宜作 Qwen4 MoE RL 主力）** |
| **[AReaL](https://github.com/areal-project/AReaL)** (`v2.1.2` 12-05) | **暂无 `qwen4_moe` PR**：仅有 `Qwen3.8-Flash-Next` 多模态 RL 稳定化（`#1774`, 10-13 合入） | **双支持（SGLang + vLLM）**，微服务解耦 | **支持**：`#1808`（11-14）优化 R3 内存占用 + Megatron Score Centering（`#1884`） | 支持 PEFT 磁盘 LoRA 键（`#1579`）与 AWEX CUDA IPC | 支持多模态 Agent 轨迹（`#1606`）与 VLM 传输去重（`#1671`） | 继承自 Flash-Next 路径，需手工补 `qwen4_moe` 适配 | **尚无 `qwen4_moe` / `transformers 5.26` / FP4 K/V 往返适配 PR**，自改成本高于 `verl` | **★★★☆☆（观望跟进，待其合入 Qwen4 PR 后再评）** |
| **[THUDM/slime](https://github.com/THUDM/slime)** (`v0.4.0` 10-09) | **0 个 `qwen4_moe` PR**：Qwen4 生态已由企业分支 **`radixark/miles`** 承接（`v0.3.1` 移除了 Megatron-Bridge） | 原生 SGLang | 原生 R3 + Score Centering（`v0.4.0`） | 无一等 PEFT LoRA 热更新 | 支持 `--multimodal-keys` 但无 Qwen4 插件 | 仅在 `Miles` 中实现 | 已由 `Miles` 替代 Qwen4 路线 | **★★☆☆☆（已被 `Miles` 替代）** |
| **[prime-rl](https://github.com/PrimeIntellect-ai/prime-rl)** (`v0.12.0` 12-04) | **暂无 `qwen4_moe` 配方**：仍停留在 `Qwen3.8-Flash-Next`（`#4826`, 11-30 open, 锁定 vLLM `0.34.0`） | 仅 vLLM | 支持（自定义 FSDP2 模型） | **不支持 NCCL LoRA 广播**（回退文件系统）且关融合内核 | `qwen3.8-flash-next` 与 `qwen3.8-27b` 均需自定义模型实现 | 支持 host offload，但需手写 `qwen4_moe` 自定义类 | 无 `qwen4_moe` 注册、强绑 vLLM、LoRA 限制多 | **★★☆☆☆（不适合 Day-1 Qwen4 VL）** |
| **[alibaba/ROLL](https://github.com/alibaba/ROLL)** (`v0.4.0` 09-29) | **0 个 `qwen4` / `qwen4_exp` / `qwen4_moe` PR**（仅 `#500` 修复了通用 `hf_to_vllm_mapper`） | vLLM / SGLang | 基础支持 | 基础支持 | 无 Qwen4 适配 | 无 PLE 特殊处理 | **完全未适配 Qwen4 架构** | **★☆☆☆☆（排除）** |

---

## 二、SGLang vs vLLM 深度对决：Driver 575、R3、FP4 K/V 与 MoE LoRA 热更新

针对我方离线集群（**Driver `575.57.08`、H800/H100 80GB**）和 `Qwen4-35B-A3B` 的五大独特结构（**QSA + GDN + 4-流 HC + 256 融合 3D 专家 + 38.19 GiB PLE**），源码级实测对比 SGLang 与 vLLM：

### 2.1 四大核心维度源码级核验

| 评估维度 | **SGLang（PR `#55182` `b69214f35e86` / `#55220`，CUDA `13.0.3`）** | **vLLM（`v0.35 nightly` post-`#71659`，CUDA `13.2.1`）** | 胜出方与我方结论 |
|---|---|---|---|
| **1. Driver `575.57.08` 离线可用性** | **✅ 开箱即用**：CUDA `13.0.3` 原生要求 `driver>=575,<576`；我方已在 `node-h800` 构建 `sglang-qwen4-cu130:local` 及内网镜像仓镜像 `qwen4-sglang:cu130-v1`，并完成 32 题 3D 实测（`32/32`）与 ModelForge 36/36 冒烟；9 个核心 wheel 已离线落盘 `${MODEL_ROOT}/runtime-qwen4/`。 | **❌ 有驱动摩擦**：官方 `vllm/vllm-openai:qwen4` 与 `vLLM 0.35` 依赖 CUDA `13.2.1`（Driver 575 上必须额外挂 `cuda-compat-13-2` 动态库且未在集群内网验证）；现网 `vllm-openai:v0.25.1` 完全不支持 Qwen4。 | **SGLang 完胜**（省去 1–2 周内网升级驱动/重新编译 CUDA 13.2 算子风险） |
| **2. 38.19 GiB PLE N-gram 表卸载** | **✅ 默认自动卸载至 Pinned Host RAM**：源码 `arg_groups/model_overrides/qwen4_exp.py` 在 BF16 CUDA 下自动开启 `ple_offload_embedding=True`（`Qwen4ExpPinnedHostEmbedding`，`qwen4_exp.py:L719-747`），使 GPU 权重从 `105.84 GiB` 骤降至 **`~67.65 GiB`**（`TP=2` 每卡仅 `~33.8 GiB`！）。注意在 `<=128 GiB` 内存容器中需加 `--no-ple-offload-embedding` 防 Host OOM（已在 `modelforge_qwen4_serve.py` 中处理）。 | **✅ 同样原生支持**：`vllm/models/qwen4_exp/common/ngram_embedding.py:L697-890` 提供 `Qwen4ExpPLEPinnedHostEmbedding` / `Qwen4ExpPLESharedHostEmbedding`（自动启用 Engram 机制）。 | **平手**（大内存训练机均能释放 **~38.2 GiB** 显存！） |
| **3. MoE R3（路由回放）与 Qwen4 FP4 K/V 失配控制** | **✅ 已完成 `Qwen4-35B-A3B` 端到端 RL 实证**：SGLang 原生支持 `routed_experts` 捕获（`#48123/#49409/#53355/#55172`），在 `Miles#5141`（`2026-12-04`）实测：**无 R3 时步 0 KL=`0.013` / `abs_diff=0.050`；开 R3 骤降至 KL=`0.0025` / `abs_diff=0.022`；关闭双端 FP4 K/V 往返更压至 KL=`3.8e-4` / `abs_diff=0.0076`**。 | **⚠️ 尚在对齐期**：vLLM 具备 R3 aux-output（`#71296`）但 PP 下仍在开发（`#69835` open），且 `Qwen4-35B-A3B` + R3 + NVFP4/BF16 K/V 端到端 RL 对齐仅见于开放 PR `SkyRL#2855`（B200 测试）。 | **SGLang 胜出**（已有精确量化 TIM 基线） |
| **4. 动态 MoE LoRA 热更新（256 融合 3D 专家 + GDN + HC）** | **⚠️ 源码核验存在明确缺口**：SGLang 虽具备 `FusedMoEWithLoRA`（`lora/layers.py:L1009`）与 `LoRAManager.load_lora_adapter()`（`lora_manager.py:L273`），但 `qwen4_exp.py:L2570` 直接复用了 `Qwen3_5ForCausalLM.packed_modules_mapping`，其 `supported_lora_modules`（`qwen3_5.py:L1715`）**仅含 `qkv_proj, o_proj, out_proj, in_proj_qkvz, gate_up_proj, down_proj, lm_head`，未注册 `gate_up_proj_moe`（256 路由专家）与 HC 模块**，且尚无 Qwen4 MoE 动态 LoRA + R3 的 CI 实测。 | **⚠️ 声明支持但有 Day-1 静默错误**：`vllm/models/qwen4_exp/nvidia/model.py:L810` 声明 `SupportsLoRA` 并注册完整 `packed_modules_mapping`（含 `in_proj_qkvz/ba` 与 HC），**但 12-04 刚暴露致命 Bug `vllm#71918`**：当 LoRA 目标包含 Hyper-Connections（`input_mix_weight_down`/`block_inject_weight`）时，所有 `1 <= num_tokens <= 48` 的 decode 批会**静默走基座权重、完全丢弃 LoRA 增量**！ | **双端均存在 Day-1 MoE LoRA 锐角 → 必须采用“双模同步策略”（见 §2.2）** |

### 2.2 化解 MoE LoRA 热更新风险的“双模权重同步策略”与两大 Qwen4 专属 TIM 铁律

1. **双模权重同步策略（Day-1 零阻塞 + 未来平滑提速）**：
   - **Day-1 必保稳态方案（`merge=True` 选择性非 PLE 权重同步）**：
     - 训练端依然跑 **MoE LoRA（如 `r=1/4/8` 覆盖全线性/256 路由专家，或先挂 Backbone+Shared Expert，冻结 `38.19 GiB` PLE + `0.83 GiB` ViT/Merger + `1.60 GiB` MTP）**——完整保住 LoRA 的三大核心价值（低秩防遗忘、训练侧免存 35B 全参 FP32 优化器状态省下 `~420 GiB` 显存/主存、JuiceFS 每步仅存 `153–610 MiB` LoRA 检查点）。
     - 每步同步进 SGLang 时，在训练卡原地合并 LoRA 权重后，**跳过 `ple_embedding.` / `visual.` / `mtp.`（跳过总重的 38.4%）**，通过 `verl` 的 NCCL / `delta_sharded`（`#7227`）或 `update_weights_from_distributed` 仅广播 `~65.2 GiB`（实际有改动权重若不含未更新专家甚至更少）：在 400 Gbps IB / 900 GB/s NVLink 上耗时仅 **`~2–4 秒/步`**！相比单步 **`4–7 分钟`** 的多轮 Playwright/Blender 渲染+训练周期，同步占比 **`< 1%`**，且**100% 绕开 SGLang MoE LoRA 内核的 Day-1 兼容性雷区**！
   - **Phase 2 极速升级路径（`merge=False` 纯适配器热更新）**：待 SGLang 为 `Qwen4ExpForConditionalGeneration` 补齐 `FusedMoEWithLoRA` 映射或集群升级至合入 `#71918` 的 vLLM 0.35 后，再无缝切换 `actor_rollout_ref.model.lora.merge=False`，把广播体积进一步压至 `20.2 MiB`（Backbone-only `r=8`）或 `152.5 MiB`（All-256-Experts `r=1`，`<150 ms`）。

2. **Qwen4 专属 TIM（训推失配）三大铁律**：
   - **铁律 ①（FP4 K/V 往返对齐）**：SGLang 对 `qwen4_moe` 默认开启 10 层 QSA 的 **FP4 K/V 往返量化**（`fake_quant_compressed_kv`，每 16 元素 1 个 E4M3 缩放因子）。在 RL 中**必须二选一严格对称**：要么（**推荐**）在 Rollout 与训练双端均**关闭 FP4 K/V 往返**（在 BF16 KV 仅 `1.39 GiB/seq @ 64K` 的超大显存余量下毫无必要用 FP4 KV 冒险，可将 KL 压至 **`3.8e-4`**），要么在训练端 QSA 核心注意中施加完全相同的 `fake_quant_compressed_kv` STE（`Miles#5141` 方案）。
   - **铁律 ②（GDN 循环状态精度警告）**：注意我方 `serve_qwen4_35b.sh`（本地未发布） L78 当前服务脚本传了 `--mamba-ssm-dtype bfloat16`，但 `config.json` 明确声明 `"mamba_ssm_dtype": "float32"`，且 `Miles` 文档 §7 警告在 H200/Hopper 开启 MTP 时传 `bfloat16` 会直接导致 CUDA Graph 捕获崩溃。**在 RL Rollout 中应改用 `--mamba-ssm-dtype float32`**（每序列 30 层 GDN 状态仅多占 **`0.029 GiB`**, `0.031 → 0.060 GiB`，微不足道，却可杜绝 64K–128K 长程循环状态漂移！）。
   - **铁律 ③（严禁 Jinja 复分词，强制 `Qwen4Tokenizer` + TITO）**：如 [06_qwen4_local_spec_and_delta.md](06_qwen4_local_spec_and_delta.md) §2.4 实证，`Qwen4Tokenizer`（`tiktoken` + `encoding_qwen4.py`）在 token-ID 层级区分协议控制符与用户文本（且拒绝 `thinking_mode` 参数、须传 `enable_thinking=True` 与 `reasoning_effort="high"`）。RL 必须全链路以 `trust_remote_code=True` 加载 `Qwen4Tokenizer` 并走 **`VLContinuousTokenBuilder` 原始 `token_ids` 直通**，严禁经 `tokenizer-compat/chat_template.jinja` 字符串往返；同时注意只读 `HF_HOME` 挂载下须显式设置可写 `HF_MODULES_CACHE` 防止远程代码加载报 `Read-only file system`！

---

## 三、`Qwen4-35B-A3B` 精确系统算账（基于本地 Safetensors 头文件实测）

### 3.1 为什么“Rank-1 LoRA 用于 MoE、Rank-8 用于稠密 27B”？精确 LoRA 体积对比

直读本地 `${MODEL_ROOT}/Qwen4-35B-A3B` 全部 33 个分片头文件精确计算（冻结 `38.19 GiB` PLE + `1.60 GiB` MTP + `0.83 GiB` ViT/Merger，避开 `vllm#71918` 缺陷不挂 Hyper-Connections）：
- **Backbone-Only（全部非路由专家线性层）**：10L QSA（`q_proj [8192,2048], k/v [512,2048], o_proj [2048,4096]`）+ 30L GDN（`in_proj_qkv [8192,2048], in_proj_z [4096,2048], out_proj [2048,4096], in_proj_a/b [32,2048]`）+ 40L Shared Expert（`gate/up/down [512,2048]`）。
- **All-256-Experts MoE LoRA**：上述 Backbone + 40L × 256 路由专家的融合 3D 张量（`gate_up_proj [256, 1024, 2048]`, `down_proj [256, 2048, 512]`）。

| LoRA Rank `r` | Backbone-Only 参数 / BF16 体积 | **+ 256 路由专家（分拆 `gate/up/down`）参数 / BF16 体积** | + 256 路由专家（融合 `gate_up + down`）参数 / BF16 体积 | 对比 `Qwen3.8-27B` 稠密全线性（参考） | 工程解读 |
|---|---:|---:|---:|---:|---|
| **`r = 1`** | 1.32M / `2.5 MiB` | **79.97M / `152.5 MiB`** | 58.99M / `112.5 MiB` | `6.80M / 13.0 MiB` | **CoreWeave 35B-A3B MoE 锁定默认档！** 单 `r=1` 跨 10,240 个专家总参数已超稠密 27B `r=8`（54.4M） |
| **`r = 2`** | 2.65M / `5.0 MiB` | **159.93M / `305.0 MiB`** | 117.99M / `225.0 MiB` | — | 轻量视觉风格微调甜点区 |
| **`r = 4`** | 5.29M / `10.1 MiB` | **319.86M / `610.1 MiB`** | 235.98M / `450.1 MiB` | `27.20M / 51.9 MiB` | **多轮 3D/Blender `aesthetic_lighting` 修复推荐消融上限之一** |
| **`r = 8`** | 10.58M / **`20.2 MiB`** | **639.73M / `1,220.2 MiB` (1.19 GiB)** | 471.96M / `900.2 MiB` | `54.39M / 103.8 MiB` | 若仅训 Backbone-Only，`r=8–16` 仅 `20–40 MiB`；若含 256 专家，`r=8` 已达 `1.2 GiB` |
| **`r = 16`** | 21.17M / **`40.4 MiB`** | **1,279.46M / `2,440.4 MiB` (2.38 GiB)** | 943.91M / `1,800.4 MiB` | `108.79M / 207.5 MiB` | 256 专家挂 `r=16` 优化器状态近 `10–15 GiB`，边际收益递减且增大过拟合风险 |
| **全参（35.0B 非 PLE）** | — | **`35.02B` / `65.2 GiB` BF16** | — | `26.90B` / `50.1 GiB` | FP32 主权重 + Adam 状态需 **`~420–560 GiB`**，4 卡须 CPU Offload（`Miles#5141`），8 卡才勉强驻留显存 |

### 3.2 KV Cache + QSA 稀疏索引 + GDN 状态精确显存账本（对比 `Qwen3.8-27B`）

- QSA 10 层 Full-Attention（`num_kv_heads=2, head_dim=256`）：BF16 KV = **`20.00 KiB/token`**（NVFP4 KV 含每 16 元素 1B E4M3 scale = **`5.625 KiB/token`**）；
- QSA 10 层 MQA 稀疏索引器（`1` KV head × `128` dim × `fp8_e4m3`）：**`1.25 KiB/token`**；
- GDN 30 层循环状态（`32` V heads × `128 × 128` × `4B` FP32 + conv1d 缓冲）：**`0.060 GiB`/序列（常数）**。

| 上下文长度 | `Qwen4-35B-A3B` 单序列总显存（**BF16 KV** + FP8 Idx + FP32 GDN） | `Qwen4-35B-A3B` 单序列总显存（**NVFP4 KV** + FP8 Idx + FP32 GDN） | 对比 `Qwen3.8-27B`（BF16 KV + FP32 GDN） | **`DP=1 × TP=2` 单副本（PLE 卸载 CPU 后可用 KV 池 `~78 GiB`）并发满长轨迹数（BF16 KV）** |
|---|---:|---:|---:|---:|
| **32K** (`32,768`) | **`0.72 GiB`** | `0.28 GiB` | `2.14 GiB` (`3.0×` 更大) | **~108 条** |
| **64K** (`65,536`, Repair-RL) | **`1.39 GiB`** | `0.49 GiB` | `4.14 GiB` (`3.0×` 更大) | **~56 条满长（平均半长 `~100+` 条！）** |
| **128K** (`131,072`, 全程多轮) | **`2.72 GiB`** | `0.92 GiB` | `8.14 GiB` (`3.0×` 更大) | **~28 条满长（平均半长 `~50+` 条！128K 在线 RL 直接可行！）** |
| **256K** (`262,144`, 长程探索) | **`5.37 GiB`** | `1.78 GiB` | `16.14 GiB` (`3.0×` 更大) | **~14 条满长（开启 NVFP4 KV 可达 ~43 条）** |
| **1M** (`1,048,576`, 原生上限) | **`21.31 GiB`** | `6.94 GiB` | 不支持（原生 256K） | 单 `TP=2` 副本即可直接服务 `3+` 条 1M 满长会话 |

### 3.3 推理吞吐红利与慢渲染并发配比（Little's Law）
- 根据 [06_qwen4_local_spec_and_delta.md](06_qwen4_local_spec_and_delta.md) §3.1 实测：在 32 题 `bench-3d-multiturn-v1` 上，`Qwen4-35B-A3B` 输出 `62,467` tok（是 `T3-ckpt200` `31,049` tok 的 `2.01×`），端到端墙钟时间却从 `1,015.5s` 缩至 **`608.3s`（快 `1.67×`）**——对应单副本有效解码速率是稠密 27B 的 **`~3.0×–3.3×`**！
- 在 `8×H100/H800` 上部署 SGLang **`DP=4 × TP=2`**（exact 1:1 KV 分片，每卡权重 `~33.8 GiB` + KV 池 `~39 GiB`，整机 KV 池 `~312 GiB`），多模态 Agent 持续解码吞吐预计达 **`18,000–26,000 tok/s`**（约为 `Qwen3.8-27B` `~4,000–5,700 tok/s` 的 **4×**！）。
- **关键瓶颈转移警告（与 `05` 报告的重要区别！）**：在 `Qwen3.8-27B` 上 Rollout GPU 解码往往是瓶颈；但在 **`Qwen4-35B-A3B` 上，GPU 解码快了 3–4×，真正的瓶颈会立刻转移到 CPU Playwright/Blender 渲染池与 Kimi K3.1 Pro 裁判并发！**
  - 按 Little's Law 估算：若单条 Repair-RL 轨迹生成 `5,000` tok、渲染+裁判墙钟耗时 `60s`，喂饱 4 卡 SGLang（`DP=2 × TP=2`, `~10k tok/s`）需要 **`~120` 条并发在途轨迹**，要求独立 CPU 沙盒池至少 **`48–64` 核并发渲染**；喂饱 8 卡 SGLang（`DP=4 × TP=2`, `~20k tok/s`）需要 **`~240` 条在途轨迹 + `96–128` 核 CPU 渲染池 + `12–16` 并发 Kimi 裁判（且强烈建议启用 02 报告的 L0–L2 零 VLM 短路 + `CodingDINO` 本地免费 DINOv2/Depth 预筛）**！

---

## 四、具体 GPU 拓扑与离线 Docker 镜像构建方案（8× / 16× / 24× H100/H800）

### 4.1 推荐异步解耦架构图（`verl` + `SGLang CUDA 13.0.3` + `R3` + Host-Pinned PLE）

```mermaid
flowchart LR
    subgraph Rollout_Pool["Rollout GPU 池: SGLang CUDA 13.0.3 (DP=K x TP=2, PLE 自动卸载至 Host RAM)"]
        SGL1["Replica 0 (2x H100/H800, TP=2)<br/>33.8 GiB 权重/卡 + 39 GiB KV/卡<br/>FP32 GDN + 关闭 FP4 K/V 往返 + 开启 R3 捕获"]
        SGL2["Replica 1..K-1 (TP=2)<br/>Sticky Session 路由 + Qwen4Tokenizer TITO"]
    end

    subgraph Sandbox_Pool["隔离 CPU/Docker 渲染池 (bench-3d-sandbox:local, allow_network=false)"]
        SB1["Three.js r180 Playwright (6-View)"]
        SB2["Blender 5.0/4.2 bpy Cycles (4-View)"]
        SB3["CadQuery 2.6.1 (--no-render <0.8s) & 2D v3"]
    end

    subgraph Reward_Pipe["分层异步奖励管线 (对齐 02/04 报告)"]
        RW1["L0-L2 硬门禁 (0 VLM 调用, 秒级短路)"]
        RW2["L3 幸存组 -> 异步 Kimi K3.1 Pro (12-16 并发)<br/>ProRubric + 35% Dropout + Top-3 Swap-Pair"]
    end

    subgraph Train_Pool["verl Trainer 池: VeOmni / FSDP2 (EP=4/8, Freeze 38.19 GiB PLE + ViT/Merger + MTP)"]
        TR1["VLContinuousTokenBuilder + ReplayBuffer<br/>(保留 R3 routed_experts + 过滤死组)"]
        TR2["MoE LoRA r=1/4 (或 Backbone r=8)<br/>GSPO-token + R3 + Score Centering + TIS"]
    end

    SGL1 & SGL2 -- "XML Tool Call (--tool-call-parser qwen4)" --> SB1 & SB2 & SB3
    SB1 & SB2 & SB3 -- "低分拼版观测 (<=1.5K tok) 回同一 DP Rank" --> SGL1 & SGL2
    SB1 & SB2 & SB3 -- "高清终态图" --> RW1
    RW1 -- "L0-L2 直接定分" --> TR1
    RW1 -- "L3 幸存样本" --> RW2 --> TR1
    TR1 --> TR2
    TR2 -. "Day-1: merge=True 跳过 PLE/ViT 仅同步 65.2 GiB (~2-4s via NCCL/delta)<br/>Phase-2: merge=False 纯 LoRA 153 MiB (<150ms)" .-> SGL1 & SGL2
```

### 4.2 三档硬件精确分卡、显存/内存预算与步时对比（`≤64K–96K` Repair-RL）

| 集群配置 | 框架与执行模式 | GPU 物理分卡布局 | Host RAM 与 CPU 渲染池硬要求 | 单卡 VRAM 精确预算（80GB H100/H800） | 预计单步墙钟耗时与里程碑周期 | 适用阶段 |
|---|---|---|---|---|---|---|
| **1 节点 `8×H100`**<br>（如 `node-h100-a` 或 `node-h100-b`） | **`verl v0.10.0+`**（`separate_async` + `enable_switch=True`，SGLang 推理后端） | **`4` 卡 Rollout**（SGLang `DP=2 × TP=2`）<br>+ **`4` 卡 Trainer**（VeOmni/FSDP2 `EP=4`, MoE LoRA `r=1/4` 或 Backbone `r=8`, Host-Pinned PLE） | • **Host RAM ≥ `256 GiB`**（SGLang PLE 卸载 `~76–97 GiB` + Trainer 共享/只读 PLE `~38 GiB`）<br>• **CPU 渲染池**：`48–64` 核（32–48 并发容器）+ Kimi `8–12` 并发 | • **Rollout 卡（4 卡）**：核心权重 `33.8 GiB` + KV/GDN 池 **`~39 GiB`**（`~78 GiB/副本`，支持 `~56` 条 64K 满长或 `~100` 条半长并发）<br>• **Train 卡（4 卡 EP4/FSDP4 LoRA）**：分片核心权重 `16.5 GiB` + Host-Pinned PLE **`0 GiB`** + LoRA 梯度/优化器 `0.5–2.5 GiB` + 激活检查点/TileLang 融合 CE `~25–35 GiB` ≈ **`44–54 GiB`**（稳不 OOM！） | `16 题 × G=8 = 128 轨迹`（`~640K` 生成 tok）：<br>• SGLang 解码 `~1.0–1.5 min`（**比 27B 快 3×+**）<br>• 渲染+Kimi 异步隐藏，长尾缓冲 `+2.5–3.5 min`<br>• 4 卡 EP4 LoRA 训练 `~3–4 min`（与下步重叠）<br>• **端到端异步步时：`~5–7 min/步`**（**30 步 Probe P3 仅 `~2.5–3.5 小时`**！） | **Week 1–2：P0 Parity 门禁 + P3（30 步）+ Rank-1 vs Rank-4 消融** |
| **2 节点 `16×H100/H800`**<br>（如 `node-h100-a` + `node-h100-b`） | **`verl v0.10.0+`**（`separate_async` + 整节点边界 + 可选 `enable_switch=True`） | • **节点 0（`8` 卡）**：纯 SGLang Rollout（`DP=4 × TP=2`）<br>• **节点 1（`8` 卡）**：纯 `verl` Trainer（VeOmni/FSDP2 `EP=8, SP=2`, `freeze_ple_embeddings=True`, `freeze_vit+merger=True`） | • 每节点 **Host RAM ≥ `384 GiB`**<br>• **CPU 渲染池**：`96–128` 核（64–96 并发 `bench-3d-sandbox:local`）+ Kimi `12–16` 并发 | • **Rollout 节点**：4 个 `TP=2` 副本，总 KV 池 **`~312 GiB`**，轻松并发 **`220+` 条 64K 轨迹**（或 **`110+` 条 128K 轨迹**！）<br>• **Train 节点（8 卡 EP8 LoRA）**：分片核心权重 **`8.3 GiB`** + PLE `0 GiB`（若改用 `SkyRL#2857` 行分片亦仅 `4.77 GiB`）+ 激活 `~22–32 GiB` ≈ **`32–42 GiB`**（甚至有余量跑 `128K` 或短跑全参消融！） | `32 题 × G=8 = 256 轨迹`（`~1.28M` 生成 tok）：<br>• Rollout 解码 `~1.0–1.5 min` + 渲染/裁判长尾 `~3 min`<br>• 8 卡训练 `~3.5–4.5 min`（重叠隐藏）<br>• **端到端步时：`~4–6 min/步`**；**220 步 Stage 1 仅需 `~15–22 小时`（< 1 天）** | **Stage 1 正式多轨 Repair-RL（攻克 Blender `aesthetic_lighting = 5.31`）主力配置** |
| **3 节点 `24×H100/H800`**<br>（`node-h100-a` + `node-h100-b` + `node-h800`） | **`verl v0.10.0+`**（`hybrid_engine=False` 异步全解耦 + 可选同词表白盒 OPD） | • **节点 0–1（`16` 卡）**：SGLang Rollout（`DP=8 × TP=2`）<br>• **节点 2（`8` 卡）**：Trainer（`EP=8, SP=2`）；*或 12 卡 Rollout + 8 卡 Trainer + 4 卡同词表 Qwen4 白盒教师（COPD 压缩 `62.5K` 冗余输出）* | • **CPU 渲染池**：`128+` 核（96–128 并发容器）+ Kimi `16–24` 并发 | 与 2 节点一致，额外支持 **`128K–256K` 长多轮在线 RL** 或同步挂接白盒教师 logprob 服务 | `64 题 × G=8 = 512 轨迹/步` 仅 **`~4.5–6 min/步`**；或 128K 长程在线训练 | **Stage 2 多轨扩展 / 128K 在线 RL / 同词表白盒 OPD** |

> **关键运维提示（针对 `node-h800` / `node-h100-b` / ModelForge 内存边界）**：如果任何推理节点物理可用内存受限（如 `< 200 GiB`），必须为 SGLang 显式开启 `--no-ple-offload-embedding` 并改用 **`TP=4`**（`105.84 GiB / 4 = 26.5 GiB` 权重/卡，已在 [06_qwen4_local_spec_and_delta.md](06_qwen4_local_spec_and_delta.md) §4 `qwen4-sglang:cu130-v1` 中实测通过：`27.01 GiB/GPU`，`2.02M` KV tokens @ `262K`、`19.28 GiB` Host RAM）。在大内存 H100/H800 训练节点上则保持默认 PLE 卸载 + `DP×TP=2` 以最大化解码吞吐与 KV 池。

### 4.3 离线 Docker 镜像构建计划（最大化复用已有 `SGLang CUDA 13.0.3` 资产）

为在离线/半离线集群（**Driver `575.57.08`**）实现零外网依赖、可复现的 Qwen4 RL 环境，建议在联网构建机按以下 **4 层增量构建法** 打包并推送至内网镜像仓 `<internal-registry>/verl-qwen4-sglang:cu130-v1`：

1. **Base Layer（100% 复用已验证的 CUDA `13.0.3` + SGLang Qwen4 镜像）**：
   - `FROM <internal-registry>/qwen4-sglang:cu130-v1`（已内置 CUDA `13.0.3`、`sglang 1.0.0` + PR `#55182` `b69214f35e86`、5 个编译好的 Rust `.so`、`flashinfer 0.7.4`、`sgl_deep_ep 0.1.3`、`sgl_deep_gemm 0.2.9`、`sgl_fa3 0.1.0`；离线 wheelhouse 存于 `${MODEL_ROOT}/runtime-qwen4/`）。
   - **叠加 SGLang RL 关键补丁**：合入 **`sgl-project/sglang#55220`** 中关于 `qwen4_moe` 的配置/聊天归一化与 **FP4 K/V 开关控制**，以及 **`#55172` / `#53355`** 的 R3 `routed_experts` 透传补丁（仅纯 Python overlay，不动任何已编译 `.so` 扩展！）；保留环境变量 `SGLANG_UNIFIED_RADIX_TREE_CORE_BACKEND=python` 与持久化挂载 `${LOCAL_NVME}/sglang-cache:/root/.cache/sglang`。
2. **Transformers & PEFT Layer**：
   - 安装 **`transformers >= 5.26.0`**（含原生 `qwen4_moe` 与 `Qwen4Tokenizer`）、`tiktoken`、`qwen_vl_utils >= 0.0.14`、`peft` 最新版（支持 3D 融合专家或分组 GEMM LoRA）与 `flash-linear-attention >= 0.6.1`。
3. **Trainer Layer（`verl` post-`v0.10.0` + `VeOmni`）**：
   - 安装 **`verl-project/verl@main`**（包含 `v0.10.0` Score Centering / `VLContinuousTokenBuilder` / `#8825` 冻结 PLE 流式加载 / `#8583` mRoPE 修复 / `#8721` 多轮 R3 路由保持），并打上 ~20 行 **`qwen4_moe → qwen4_exp` 配置别名补丁**（与 `Miles#5141` / `SkyRL#2855` 相同机制）及 `HF_MODULES_CACHE=/tmp/hf_modules` 可写目录默认配置。
   - **可选双轨备用镜像**：同步构建轻量 `<internal-registry>/swift-qwen4:main-20261205`（`ms-swift@main` + `#10693/#10695/#10697` 修复 + `transformers >= 5.26.0`），仅供单机快速 FSDP2 SFT/LoRA 消融或数据校验使用。
4. **物理隔离与集群卫生（严守现网红线）**：
   - **渲染沙盒绝不合入训练镜像**：保持 `bench-3d-sandbox:local`（`841 MB`）独立部署并强制 `--network none`（`allow_network=false`），由 `verl` 的 `AgentLoopWorker` 通过受控临时卷 / 本地受限接口投递代码并取回 PNG 截图，杜绝任何宿主路径泄漏；
   - **GPU 释放回执**：所有 RL 启动脚本集成 `trap` 钩子，停止 Ray + SGLang 进程组后核验 `nvidia-smi` 显存归 `0 MiB` 并写入 `gpu_release_receipt.json`。

### 4.4 上线前 48 小时 P0 基础设施冒烟门禁（Go / No-Go Gates）

在正式启动任何 Qwen4 多轮 RL 之前，必须在 **1 节点 `8×H100`** 上先通过以下 4 项零成本/低成本硬件探针（总耗时 `< 6 小时`）：

| 探针 | 验收动作 | 硬性通过门禁（Go） | 失败回退预案（No-Go） |
|---|---|---|---|
| **P0-1 · 权重同步与 PLE 冻结校验** | 跑 2 步假数据，核验 `--check-weight-update-equal`（仅 `visual.` / `ple_embedding.` / `mtp.` 跳过）+ 单步同步耗时 | 非 PLE 权重 100% 比特一致；`merge=True` 选择性同步 `< 5s/步`（若测试 `merge=False` 纯 LoRA 须 `< 0.5s/步` 且前向与 `merge=True` 误差 `< 1e-4`）；Host RAM 稳定不涨 | 若 `merge=False` 在 SGLang MoE 上有数值差或崩溃，**立刻锁定 `merge=True` 非 PLE 选择性同步**（`<1%` 步时开销，零阻塞） |
| **P0-2 · Step-0 训推 Parity（R3 + FP4 K/V + TITO）** | 用 16 条带多视角截图的 3D 多轮轨迹同时过 SGLang 与 `verl` Trainer，测 `|Δlogp|` 与 `KL` | 开启 R3 + `mamba_ssm_dtype=float32` + 双端关闭 FP4 K/V 时：**mean `|Δlogp| < 0.015`、`KL < 0.001`、`p99 |Δlogp| < 0.08`**；`Qwen4Tokenizer` TITO token ID 100% 逐位一致 | 若 `KL > 0.005`，按顺序排查：① 是否误用 Jinja 复分词；② SGLang 是否仍隐式触发了 FP4 K/V 往返；③ R3 路由索引是否在多轮拼接时错位 |
| **P0-3 · 多轮渲染并发压测** | 4 卡 SGLang（`DP=2×TP=2`）对接 32–48 并发 `bench-3d-sandbox:local` + 8 并发 Kimi 跑 128 条轨迹 | `infra_error < 3%`；SGLang GPU 利用率 `>= 70%`；单步 `<= 8 min`；Host RAM `< 75%` 物理上限 | 若 CPU 渲染打满导致 GPU 空转，优先限制 Blender Cycles 采样步数（训练中间轮降采样/终轮高清）或横向扩容至独立 CPU 宿主机 |
| **P0-4 · 离线环境完整性与收尾** | 断网环境变量下完整起停一轮，检查 `gpu_release_receipt.json` | 0 外网请求、0 只读 `HF_MODULES_CACHE` 报错、停机后 8 卡显存全部归 `0 MiB` | 补齐缺失本地 wheel 或 `HF_MODULES_CACHE` 挂载 |

---

## 五、一级信源与代码核验清单（2026-12-05 实测）

| 类别 | 项目 / PR / 本地资产 | 核验日期与状态 | 原始链接 / 路径 |
|---|---|---|---|
| **本地真值** | `Qwen4-35B-A3B` 权重与 `config.json` / `README.md` | `2026-12-05` 实测（`56.823B / 105.842 GiB`） | `config.json`（本地未发布） · [06_qwen4_local_spec_and_delta.md](06_qwen4_local_spec_and_delta.md) |
| **本地部署** | SGLang CUDA 13.0.3 Qwen4 运维技能与启动脚本 | `2026-12-05` 实测 | `SKILL.md`（本地未发布） · `serve_qwen4_35b.sh`（本地未发布） |
| **verl** | `verl v0.10.0` Qwen3.8-Flash-Next (`qwen4_exp`) 配方、PLE 流式加载 `#8825`、mRoPE `#8583`、SGLang LoRA `#5564/#7413/#7483`、多轮 R3 `#8721` | `#8825` (`11-26` merged) · `#8583` (`12-04` merged) | [run_qwen3_8_flash_next_veomni.sh](https://github.com/verl-project/verl/blob/v0.10.0/examples/grpo_trainer/run_qwen3_8_flash_next_veomni.sh) · [verl#8825](https://github.com/verl-project/verl/pull/8825) · [verl#8583](https://github.com/verl-project/verl/pull/8583) · [verl#7483](https://github.com/verl-project/verl/pull/7483) |
| **Miles** | `radixark/miles` Qwen4-35B-A3B RL 实测（R3 + FP4 K/V 对比表）与 Cookbook | `#5142` (`12-04` merged) · `#5141` (`12-04` open) | [miles#5141](https://github.com/radixark/miles/pull/5141) · [miles#5142](https://github.com/radixark/miles/pull/5142) · [docs/models/qwen/qwen4.md](https://github.com/radixark/miles/blob/main/docs/models/qwen/qwen4.md) |
| **SkyRL** | `skyrl-project/SkyRL` Qwen4-35B-A3B FSDP2（行分片 PLE）与 Megatron+vLLM 0.35 | `#2855` & `#2857` (`12-04` open) | [SkyRL#2855](https://github.com/skyrl-project/SkyRL/pull/2855) · [SkyRL#2857](https://github.com/skyrl-project/SkyRL/pull/2857) |
| **ms-swift** | `modelscope/ms-swift` Qwen4-MoE 支持、PLE 卸载文档与 12-05 待修 Bug | `#10680/#10684` (`12-04` merged) · `#10693/#10695/#10697` (`12-05` open) | [ms-swift#10680](https://github.com/modelscope/ms-swift/pull/10680) · [ms-swift#10684](https://github.com/modelscope/ms-swift/pull/10684) · [Qwen4-MoE-Best-Practice.md](https://github.com/modelscope/ms-swift/blob/main/docs/source_en/BestPractices/Qwen4-MoE-Best-Practice.md) · [ms-swift#10694](https://github.com/modelscope/ms-swift/issues/10694) |
| **SGLang** | Day-0 Qwen4 PR `#55182`、`sglang-miles` `#55220`、R3 PR `#55172/#53355/#49409`、MoE LoRA 源码核验 | `#55182/#55220` (`12-04` open) · `#55172` (`12-04` merged) | [sglang#55182](https://github.com/sgl-project/sglang/pull/55182) · [sglang#55220](https://github.com/sgl-project/sglang/pull/55220) · [qwen4_exp.py](https://github.com/sgl-project/sglang/blob/b69214f35e86/python/sglang/srt/models/qwen4_exp.py) · [lora/layers.py](https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/lora/layers.py) |
| **vLLM** | Qwen4 MoE 合入 `#71659`、Hyper-Connection LoRA 静默丢弃 Bug `#71918`、Engram 文档、R3 `#71296/#69835` | `#71659` (`12-04` merged) · `#71918` (`12-04` open) | [vllm#71659](https://github.com/vllm-project/vllm/pull/71659) · [vllm#71918](https://github.com/vllm-project/vllm/pull/71918) · [engram.md](https://github.com/vllm-project/vllm/blob/main/docs/features/engram.md) |
| **其余框架** | `AReaL` (`#1774/#1808`), `THUDM/slime` (`v0.4.0`), `prime-rl` (`#4826`), `alibaba/ROLL` (`v0.4.0`) | `2026-12-05` 核验无 `qwen4_moe` PR | [AReaL#1774](https://github.com/areal-project/AReaL/pull/1774) · [prime-rl#4826](https://github.com/PrimeIntellect-ai/prime-rl/pull/4826) · [ROLL releases](https://github.com/alibaba/ROLL/releases) |
