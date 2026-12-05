# Qwen4-35B-A3B 多模态 MoE Post-SFT 强化学习迁移执行蓝图（Phase 2 Pivot）

> 公开整理版 · 2026-12-05。返回总览：[README.md](README.md)。保留成文时点的核验边界与结论；环境路径、内部镜像/节点标识、原始提交编号与未发布本地附件已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或标注为“本地未发布”。

> **发布与交叉核验日期**：`2026-12-05`  
> **适用基座**：**`Qwen4-35B-A3B`**（Apache 2.0，2026-12-04 首发；本地已验证 BF16 权重 `${MODEL_ROOT}/Qwen4-35B-A3B`，`56.823B` 存储参数 / `105.842 GiB`，`~3.325B` 活跃参数/token，原生 `1M` 上下文）  
> **与原总纲关系**：本蓝图承接并迭代 [README.md](README.md)（稠密 `Qwen3.8-27B` 版）。所有架构参数、显存/内存预算、本地评测差距与框架 PR 均已通过 [06_qwen4_local_spec_and_delta.md](06_qwen4_local_spec_and_delta.md)、[07_qwen4_moe_rl_lora_antiforgetting.md](07_qwen4_moe_rl_lora_antiforgetting.md)、[08_qwen4_rl_infra_sglang_vs_vllm.md](08_qwen4_rl_infra_sglang_vs_vllm.md) 及本地真实 `config.json` / `safetensors` 头文件与 2026-12-05 一级信源独立核验（**0 捏造文献、0 架构臆测、0 凭据泄露**）。

---

## 一句话总决策（Executive Pivot Verdict）

**切换到 `Qwen4-35B-A3B` 后，我方直接跳过重型离策略 SFT 冷启动（彻底绕开 `B1` Epoch-2 遗忘墙与 `B2` WiSE-FT 死胡同），直入「Zero-SFT 在策略多轮 MoE RL」！**  
因为裸机 `Qwen4-35B-A3B`（`effort=high`）已在 32 题多轮 3D 沙盒盲测中拿到 **`32/32`（`100%` 干净通过、`6.93` VLM、速度比 `T3-ckpt200` 快 `1.67×`、零 Blender 巨石脚本塌陷）**，远超我方 180M-token SFT 冠军 `T3-ckpt200`（`26/32`, `5.40`）。RL 的全部火力只需精准打击 `Qwen4-35B-A3B` 的两大实证短板——**① Blender `aesthetic_lighting = 5.31`（L3 `4.75`、飞轮试点 `0/4`）** 与 **② `2.0×` 输出冗长（`62.5K` tok/题）**——同时补齐 **Week 1 未测基线（无上限 `MF300/MF20` GSB、CAD、2D）**。

四大核心迁移落点：
1. **反直觉内存与冻结红线**：`Qwen4-35B-A3B` 并非“~70 GB MoE”，真实 BF16 存储 **`105.842 GiB`（`56.823B`）**——含 **`38.187 GiB`（`20.501B`）Layer-2 N-gram PLE 查表** + **`60.000 GiB`（`32.212B`）256 融合 3D 路由专家** + `1.60 GiB` MTP。RL 训练与权重同步必须**永久冻结并剔除 `layers.1.ple.*`（`38.19 GiB`）、`mtp.*`、`visual.*`、`self_attn.indexer.*`（FP8 QSA）、`4-stream HC` 与 `mlp.shared_expert.*`（ESFT 抗遗忘）**。
2. **参数化大反转**：稠密 27B 禁用 `r=1`，而在 `256` 专家 top-8 MoE 上 **`r_e = 1`（消融 `2`）融合 3D 路由专家 + `r_a = 8`（30 GDN + 10 QSA）** 即可提供等效活跃秩 `8×1=8`（`65.8M / 125.5 MiB`），严禁 `r_e ≥ 16`（等效秩 128 撞 GRPO Rank Collapse）与 Unsloth 纯注意力 LoRA（`3.4M`）；同时准备 **Day-1 零风险双通道**：`verl` 训练侧跑 LoRA + 同步侧 `merge=True` 仅传非 PLE 权重（`~2–4s/步`），或直切 **ESFT-Subset MoE RL**（仅训 top-25% 64/256 专家 + GDN/QSA = `9.34B / 17.39 GiB`，`75%` 通用专家零漂移）。
3. **基础设施换轨**：放弃现网已阻塞的 `swift:4.6.1`（`transformers 5.19.0`）与 `vllm-openai:v0.25.1`（且官方 `vllm:qwen4` 绑 CUDA 13.2.1 冲突 Driver 575）；采用 **`verl`（`v0.10.0+`/`main` + 20 行 `qwen4_moe→qwen4_exp` 别名）+ `SGLang CUDA 13.0.3`**（直接复用已验证镜像 `qwen4-sglang:cu130-v1` 与离线 wheelhouse），严格开启 **R3 路由回放 + 关闭双端 FP4 K/V 往返（步 0 KL 降 97% 至 `3.8e-4`）+ `--mamba-ssm-dtype float32` + `router_aux_loss_coef=0.0` + `Score Centering` + `Qwen4Tokenizer` 原生 TITO**。
4. **不变的 2026 H2 护城河**：`02`（`PhyCAD HBA` + 离线预提交视觉锚点 + `ProRubric` + 35% `Rubric Dropout` + `FORK` + 仅 Top-3 双向 `Swap-Pair`）与 `04`（`CodingDINO` DINOv2+Depth 奖励、`RA-GRPO` 错段掩码、条件 `CovGPO`、`≤10%` `GCA`、`$0` `BlenderFORGE` 程序化扰动、`DEO`、`OC-GRPO`）**100% 完整复用**；且由于 `Qwen4-35B-A3B` 解码快 **3–4×**、64K BF16 KV 缩至 **`1.33–1.39 GiB/序列`**（缩小 `3.0×`），**瓶颈从 GPU 解码彻底转移至 CPU Playwright/Blender 渲染池（需 48–128 核）与 Kimi 并发（12–16）**。

---

## 1. `Qwen4-35B-A3B` 真实本地规格与相对 `Qwen3.8-27B` 的实证差距（源自 `06` + 一级核验）

### 1.1 官方发布谱系与本地真实权重解剖（`${MODEL_ROOT}/Qwen4-35B-A3B`）
- **官方谱系现状（截至 `2026-12-05`）**：`Qwen4-Max`（~2.4T / 71–95B active，1M 上下文）于 `2026-11-16` 仅以闭源 API 发布；**`Qwen4-35B-A3B`**（Apache 2.0）于 **`2026-12-04`** 首发，是截至目前**唯一开源权重**的 Qwen4 模型（官方卡指标：DeepSWE v1.1 `61.8%`、AIME25 `88.33%`、GPQA Diamond `86.9%`、MMMU-Pro `76.0%`、NL2Repo `51.7%`）。
- **本地权重精确盘点**（`33` 分片、`55/55` SHA-256 核验、`1,466` 张量、**`105.842 GiB` BF16 / `56.823B` 参数**，`model_type="qwen4_moe"`，`transformers_version="5.26.0.dev0"`）：

| 模块组 | 参数量 / BF16 体积 | 真实张量结构与工程要点 | Stage 1 RL 策略 |
|---|---:|---|---|
| **256 路由专家（40 层，top-8）** | `32.212B` / **`60.000 GiB`** | **融合 3D 张量**（80 个：`gate_up_proj [256,1024,2048]`、`down_proj [256,2048,512]`），非 256 个 `nn.Linear`！ | **主训目标**（`r_e=1–2` Grouped-GEMM LoRA 或 ESFT top-25% 64 专家） |
| **Layer-2 N-gram PLE 查表** | `20.501B` / **`38.187 GiB`** | `layers.1.ple.*`（128 片 `[1250028,128]` BF16 查表，10M 词表）；SGLang 默认 CPU 卸载（占 ~97 GiB Host RAM） | **永久冻结 + 剔除权重广播** |
| **30 层 GDN（线性注意）** | `1.012B` / `1.884 GiB` | 16 QK / 32 V 头，dim=128，`mamba_ssm_dtype="float32"` | **主训目标**（`r_a=8` LoRA 或全参） |
| **10 层 QSA（稀疏全注意）** | `0.273B` / `0.508 GiB` | 16 Q / **`2` KV 头**（**`TP=2` 完美 1:1 KV 分片**），dim=256，sigmoid 门控 `q_proj [8192,2048]` | **主训目标**（`r_a=8` LoRA 或全参） |
| **QSA MQA 稀疏索引器** | `0.013B` / `0.024 GiB` | 4 Q / 1 KV 头，4× 块压缩，`indexer_budget=2048`；SGLang 跑 **`fp8_e4m3`** | **严格冻结**（防 FP8/BF16 选块失配） |
| **4-流 Hyper-Connections** | `0.343B` / `0.639 GiB` | 40 层 attn+mlp 双子块（`hc_count=4, hc_lowrank=256`） | **严格冻结**（保全局残差流 + 避 `vllm#71918`） |
| **共享专家 + 路由器** | `0.126B` + `0.021B` | `mlp.shared_expert.{gate,up,down}`（`nn.Linear`）+ `mlp.gate [256,2048]` | **Stage 1 双冻结**（ESFT 防遗忘 + 消策略路由漂移；`router_aux_loss_coef=0.0`） |
| **ViT (27L) + `visual.merger`** | `0.416B` + `0.031B` | 与 27B 同款 27 层 1152-dim ViT（`patch=16, merge=2`），`merger` 投至 2048 维 | **Stage 1 双冻结**（仅在 `$S^2$VOPD` 解冻 `merger`） |
| **MTP (1L) + Embed/LM Head** | `0.859B` + `1.017B` | 1 层混合 MTP（`1.60 GiB`）+ 非绑定词表 `248,320`（**33 个特殊 token ID 与 `Qwen3.8-27B` 100% 相同**） | **冻结**；严守 **`Qwen4Tokenizer` 原生 ID 级 TITO**（禁 Jinja 复分词） |

### 1.2 本地实测基准对比（`bench-3d-multiturn-v1` 32 题 Docker + 飞轮试点）：哪些已解决 vs. 哪些留给 RL？

| 指标维度 | `27B-Base` (`med`) | `T3-v4pbr-ckpt200` (27B SFT) | **`Qwen4-35B-A3B` (`high`, Zero-SFT)** | Qwen4 迁移诊断 |
|---|---:|---:|---:|---|
| **32 题干净通过率 / 超时数** | `31/32` (`96.9%`) / `8` | `26/32` (`81.2%`) / `14` | **`32/32` (`100.0%`) / `1`** | ✅ **彻底解决** 崩溃与超时问题 |
| **总均 VLM / 硬缺陷率** | `6.07` / `31%` | `5.40` / `47%` | **`6.93` / `9.4%` (`3/32`)** | ✅ **无需重型 SFT 冷启动** |
| **Three.js (16) / Blender (16)** | `6.34` / `5.81` | `6.81` / `4.00` (`10/16` 崩) | **`7.16` / `6.71` (`16/16`)** | ✅ Blender 脚本保持精简 **`19.6 KB / 491 LOC`**（`8.3` 次看图） |
| **端到端耗时 / 均输出 Token** | `903.7s` / `54.2K` | `1015.5s` / `31.0K` | **`608.3s` (`1.67×` 快)** / **`62.5K` (`2.0×` 冗长)** | ⚠️ **RL 目标 #2**：用 `COPD` / 长度惩罚压低 `2×` 输出冗余 |
| **`aesthetic_lighting` 子分** | `5.61` (`BLD 4.94`) | `5.96` (`BLD 5.00`) | **`6.03` (`TJS 6.75` / `BLD 5.31`, `L3 4.75`)** | 🔴 **RL 头号目标 #1**：`12/32` 题 `≤5.0`，Dec 5 飞轮试点 **Blender `0/4` 过门**（Three.js `3/4`），`agentic-judge-v2` Blender `6.90 < 27B-Base 7.40`！ |
| **`MF300/MF20` GSB · CAD · 2D** | 已测（`champ-opta-a025` #1） | Gate A `-25%` 崩 | **⚠️ 未测（仅 `36/36` `max_tokens=256` 协议 HTTP 200 冒烟；CAD/2D `0` 跑）** | 🔴 **Week 1 首要门禁**：未跑通无上限 MF20/MF300 与 CAD/2D 基线绝不盲训！ |

---

## 2. 迁移差异总表：相对 `Qwen3.8-27B` 蓝图，哪些改变 vs. 哪些完全不变

| 设计维度 | 原 `Qwen3.8-27B` 稠密蓝图（[README.md](README.md)） | **新 `Qwen4-35B-A3B` MoE 迁移蓝图** | 变更性质 |
|---|---|---|---|
| **起点与冷启动** | 从预悬崖 SFT `ckpt160` 或 `champ-opta-a025` 起步 | **100% Zero-SFT 直接进在策略 MoE RL**（仅当 Week 1 CAD/2D 零样本 `pass@8 < 15%` 时加 `<500` 条 `FEST` `2605.15012` 极小种子） | **重大简化** |
| **LoRA 秩与目标层** | 禁用 `r=1`；均匀全线性 `r=8`（消融 `r=16` DoRA），`104–208 MiB` | **启用 `r_e=1`（消融 `2`）融合 3D 路由专家 + `r_a=8`（30 GDN + 10 QSA）**（`65.8M / 125.5 MiB`，等效活跃秩 `8`）；**严禁 `r_e≥16`（等效秩 128 塌陷）与 Unsloth 纯注意力 LoRA**；冻结 `PLE`、`MTP`、`ViT/merger`、`FP8 QSA indexer`、`HC`、`shared_expert`、`mlp.gate` | **核心反转** |
| **SGLang 无法热切 3D MoE LoRA 的兜底** | vLLM `lora_as_adapter` 直接热切 2D 线性 LoRA | **双轨零阻塞**：① **Track A (`merge=True` 跳过 PLE/ViT 仅传 `≤65.2 GiB` 约 `2–4s/步`)**；② **Track B1 `ESFT-Subset`（只训 top-25% 64/256 专家+GDN/QSA = `9.34B / 17.39 GiB`，零 LoRA 内核依赖、`75%` 通用专家零漂移）** | **新增护栏** |
| **MoE 稳定性与 TIM** | 无需 R3（稠密免疫路由漂移）；`GSPO/SAPO + Score Centering + IcePop + FP32 GDN` | **必须覆盖 `router_aux_loss_coef = 0.0`（从 `0.001`）+ `freeze_router=True`（Stage 1）+ 启用 `R3`（`verl#8721` 多轮保持，KL 降 `5.2×`）+ 双端关闭 FP4 K/V（KL 再降 `97%` 至 `3.8e-4`）+ `--mamba-ssm-dtype float32` + `Score Centering` + `CIS`/`IcePop` + Stage 2 解冻路由配 `RDC` (`2610.21682`) + 严格 `Qwen4Tokenizer` TITO** | **重大升级** |
| **同词表白盒 OPD** | 无更强同族教师；用 `COPD`/`$S^2$VOPD`/`TS-OPD` | **同词表 `248,320` 成立，但 `Qwen4-Max` 仅闭源 API、且严禁跨代用 `Qwen3.8` 蒸馏 `Qwen4`（XML 工具协议不同）**：用 **`COPD`（`effort=low` vs `high`）专治 `62.5K` 冗余**、`$S^2$VOPD` 专治 Blender 视觉盲区、`TS-OPD` 保底合模（待开源 `Qwen4-122B+` 即插即用） | **精准聚焦** |
| **奖励、防 Hacking 与多轮环境（`02` + `04`）** | `PhyCAD HBA` 4 层硬门控 + 预提交锚点 + `ProRubric` + 35% `Rubric Dropout` + `FORK` + 仅 Top-3 `Swap-Pair` + `CodingDINO` DINOv2/Depth + `RA-GRPO` 错段掩码 + 条件 `CovGPO` + `≤10%` `GCA` + `BlenderFORGE` `$0` 扰动 + `DEO` + `OC-GRPO` + `ReMind 15%` | **100% 原样保留、无缝迁移！**（唯一适配：按 `qwen4` XML 解析器与 `bench-3d-sandbox:local` 接入；且由于 Qwen4 128K BF16 KV 仅 `2.60–2.72 GiB/序列`，可在 Stage 1 后期直接从 `64K` 放宽至 `96K–128K`！） | **完全不变** |
| **推理与 RL 框架栈** | Week 1 `ms-swift 4.6.1`（HF/FSDP2）→ Week 2 `verl v0.10.0` + `vLLM 0.34` | **直接主攻 `verl`（`v0.10.0+`/`main` + 20 行 `qwen4_moe→qwen4_exp` 别名）+ `SGLang CUDA 13.0.3`**（复用已验证 `qwen4-sglang:cu130-v1` 与离线 wheelhouse）；**`swift:4.6.1` 与 `vllm-openai:v0.25.1` 均已淘汰不可用**；`Miles#5141` 作纯文本/R3 对齐蓝本；`SkyRL#2855/#2857` 作 vLLM 0.35 第二备选 | **重大切换** |

---

## 3. 推荐的 `Qwen4-35B-A3B` MoE RL 系统架构与 `8× / 16× / 24×` 拓扑

```mermaid
flowchart LR
    subgraph Rollout["Rollout 池: SGLang CUDA 13.0.3 (DP=K x TP=2, Host-Pinned PLE, 33.8 GiB 权重/卡)"]
        R["Qwen4-35B-A3B (1M 原生, num_kv_heads=2)<br/>--mamba-ssm-dtype float32 | 关 FP4 K/V 往返 | 开 R3 路由捕获<br/>--reasoning-parser qwen4 --tool-call-parser qwen4 | Sticky DP"]
    end
    subgraph Sandbox["独立 CPU/Docker 渲染池 (bench-3d-sandbox:local, allow_network=false, 48-128 核!)"]
        S["Three.js r180 (6-View + Object-ID)<br/>Blender 5.0/4.2 (4-View + bpy JSON + best_snapshot)<br/>CadQuery (--no-render <0.8s + --probe) / 2D v3 / MF20 微桶"]
    end
    subgraph Reward["两级异步奖励微服务 (完全复用 02/04 架构)"]
        J1["L0-L2 确定性硬门控 (0 VLM 短路)<br/>+ 扰动/重建题 $0 DINOv2 + Depth Anything V2"]
        J2["仅 L3 幸存 -> kimi-k3.1-pro (12-16 并发, 62.7% Cache)<br/>预提交锚点 + ProRubric + 35% Dropout + FORK + Top-3 Swap-Pair"]
    end
    subgraph Train["verl v0.10.0+ Trainer 池: VeOmni/FSDP2 (EP=4/8, Freeze 38.19 GiB PLE + ViT/Merger/HC/Shared/Indexer)"]
        T["VLContinuousTokenBuilder (Qwen4Tokenizer TITO) + R3 多轮保持 (#8721)<br/>Track A: MoE LoRA r_e=1/2 + r_a=8 (125-235 MiB) 或 Track B1: ESFT 64/256 专家 (17.4 GiB)<br/>GSPO-token/SAPO + Dr.GRPO + Score Centering + CIS/IcePop + RDC + ReMind 15% + β_KL=0.01"]
    end
    R -- "qwen4 XML Tool Call" --> S
    S -- "低分拼版回看 (<=1.5K tok, 最近3图)" --> R
    S -- "高清终态图 + 状态" --> J1
    J1 -- "L0-L2 定分" --> T
    J1 -- "仅 L3" --> J2 --> T
    T -. "Day-1: merge=True 跳过 PLE/ViT 仅传 <=65.2 GiB (或 ESFT 17.4 GiB), ~2-4s via NCCL<br/>Phase-2: merge=False 纯 MoE LoRA (~125 MiB, <150ms)" .-> R
```

| 集群规模 | 框架与精确分卡 | Host RAM / CPU 沙盒 / Kimi 并发（**关键瓶颈转移！**） | 单卡显存与单步步时（`≤64K–96K` Repair-RL） |
|---|---|---|---|
| **1 节点 `8×H100`**（`node-h100-a`/`node-h100-b`） | `verl v0.10.0+`（`separate_async` + `enable_switch=True`）<br>**`4` 卡 Rollout（`DP2×TP2`）+ `4` 卡 Trainer（`EP4`）** | Host RAM `≥256 GiB`（SGLang PLE ~76–97G + Trainer ~38G）；CPU 沙盒 **`48–64` 核**（32–48 容器）；Kimi `8–12` 并发 | Rollout 权重 `33.8G` + KV `39G`（并发 ~56–100 条 64K）；Train **`44–54 GiB`**；**`~5–7 min/步`**（**30 步 P3 仅 `~2.5–3.5h`**） |
| **2 节点 `16×H100/H800`**（主力生产） | `verl v0.10.0+` 整节点边界<br>**节点 0（`8` 卡）SGLang `DP4×TP2` + 节点 1（`8` 卡）Trainer `EP8/SP2`** | 每节点 Host RAM `≥384 GiB`；CPU 沙盒 **`96–128` 核**（64–96 容器）；Kimi `12–16` 并发 | Rollout KV 池 `~312 GiB`（并发 220+ 条 64K / 110+ 条 128K）；Train **`32–42 GiB`**；**`~4–6 min/步`**（**220 步 `<1` 天**） |
| **3 节点 `24×H100/H800`**（满血/OPD） | **2 节点（`16` 卡）SGLang `DP8×TP2` + 1 节点（`8` 卡）Trainer**（或 `12R + 8T + 4` 卡常驻 Qwen4 白盒 COPD 教师） | CPU 沙盒 `128+` 核（96–128 容器）；Kimi `16–24` 并发 | 支持 **`512` 轨迹/步（`~4.5–6 min`）**、**`128K–256K` 在线 RL** 或同步白盒 OPD |

> **离线镜像 4 层构建路径（不破坏 Driver 575.57.08）**：基于已验证 `<internal-registry>/qwen4-sglang:cu130-v1`（及 `${MODEL_ROOT}/runtime-qwen4/` wheelhouse）→ 叠加纯 Python SGLang 补丁（`#55220` FP4 K/V 开关 + `#55172/#53355` R3 透传，不动 5 个编译 Rust `.so`）→ 安装 `transformers >= 5.26.0` + `tiktoken` + `qwen_vl_utils` + `peft` → 安装 `verl@main` + 20 行 `qwen4_moe→qwen4_exp` 别名 + 可写 `HF_MODULES_CACHE=/tmp/hf_modules` → 推送 `<internal-registry>/verl-qwen4-sglang:cu130-v1`。渲染沙盒 `bench-3d-sandbox:local` 保持物理独立 `--network none`。

---

## 4. 三阶段 Qwen4 迁移与最小实验路线图（可证伪门禁 + 成本/时间估算）

| 阶段与周期 | 核心执行动作 | 算力与 API 预算 | 可证伪 Go / No-Go 硬门禁 |
|---|---|---|---|
| **Stage 0 · Week 1 基线补齐 + 镜像搭建 + `P0–P3` 探针**<br>*(第 1 周，5–7 天)* | 1. **补齐三大未测零样本基线**（用现成 `sglang-qwen4-cu130` 立即跑）：① 无上限 **`mf_eval_20` Gate A（DeepSeek）与 `MF300`**；② **CadQuery** 与 **2D Web** 零样本 `pass@8` 基线（触发条件：若某轨 `pass@8 < 15%` 才备 `<500` 条 `FEST` 极小种子）。<br>2. **推送离线镜像 `verl-qwen4-sglang:cu130-v1` 并通过 48h `P0-1..P0-4` 硬件门禁**（`<6h`）：非 PLE 权重比特一致、Step-0 Parity（R3 + 关 FP4 K/V + `mamba_ssm_dtype=float32` + `Qwen4Tokenizer` TITO）、128 轨迹渲染压测、断网与 `gpu_release_receipt.json` 归零。<br>3. **执行 `P1/P2-Plus`（含 `Image-Only vs AST-Stripped IPR` A/B）与 30 步 4 臂 `P3` 微型 MoE RL 消融**（单机 `8×H100`，`~2.5–3.5h/臂`）：<br>   • **Arm A1**：Track A `r_e=1`（256 专家）+ `r_a=8`（GDN/QSA），`merge=True` 非 PLE 同步；<br>   • **Arm A2**：`r_e=2` + `r_a=8` 容量对照；<br>   • **Arm B1**：**ESFT-Subset**（top-25% 64/256 专家 + GDN/QSA = `17.39 GiB`）；<br>   • **Arm C**：Unsloth 式纯注意力/GDN LoRA（负面对照，验证冻死专家的掉分）。 | • **GPU**：`1×8×H100` 共约 **`20–30` 节点小时**（基线 `~4h` + P0 `~6h` + 4 臂 P3 `~12–16h`）<br>• **API**：Kimi+DeepSeek 约 **`$40–$80`** | ① `P0-2` Step-0 Parity：**`mean \|Δlogp\| < 0.015`、`KL < 0.001`、`p99 \|Δlogp\| < 0.08`**、`Qwen4Tokenizer` ID 100% 逐位一致；<br>② `P0-1` 权重同步 `<5s/步`（`merge=True`）、Host RAM `<75%` 稳态；<br>③ `P2-Plus` 6 类对抗最大 `Exposure < 0.02`、注入漂移 `= 0`；<br>④ `P3` 30 步：**Blender `aesthetic_lighting` `+0.5+`（`5.31 → ≥5.8`）**、脚本中位数 `≤22 KB`、**无上限 `MF20` 掉点 `<2 pp`**、`0` XML 工具报错、`RDC` 拒收 `<15%`。 |
| **Stage 1 · 正式五轨 Zero-SFT MoE Repair-RL（`≤64K→96K`, 200–220 步）**<br>*(第 2–3 周)* | 1. 选 P3 胜出臂（Track A `r_e=1/2` 或 Track B1 `ESFT-Subset`）在 **2 节点 `16×H100/H800`** 跑满 200–220 步：`GSPO-token/SAPO + Dr.GRPO + DAPO + GEPO + Score Centering + CIS/IcePop + R3 + ReMind 15% + β_KL=0.01`。<br>2. **无教师高性价比题池（`3,000–5,000` 零泄漏）**：重点倾斜 **35% Blender**（`$0` `BlenderFORGE` 材质/打光/相机扰动修复 + L1–L4 暗光/PBR 重建，重建题用 `$0` `CodingDINO` DINOv2+Depth 奖）+ **25% Three.js**（`DEO` 变异）+ **15% CadQuery**（难题 `OC-GRPO`）+ **10% 2D** + **15% `MF20` 通用保底微桶**。<br>3. **在线 6 道 Reward-Hacking 熔断**（每 25 步人工目检 20 组困难题跃迁渲染图、Swap-Pair 反转率 `>40%` 告警、盲测集剪刀差 `>0.15` 熔断、三角面降 `>30%` 或 Blender 脚本 `>25 KB` 收紧 `L2`、`judge_error` 剔除不赋 0）。<br>4. **触发式同族白盒 `COPD`（`2607.19046`）**：若 Stage 1 结束后均输出仍 `>50K` tok/题，追加 `100` 步 `effort=low` vs `high` 对比 OPD 砍掉冗余思考；若 Blender 视觉挑刺仍卡，追加短程 `$S^2$VOPD`（解冻 `visual.merger` `0.1×` LR）。 | • **GPU**：`2×8×H100/H800` 约 **`16–24` 节点小时**（`<1` 天完训 220 步）+ 可选 `COPD` `~4h`<br>• **API**：Kimi+DeepSeek 约 **`$150–$350`**<br>• **存储**：LoRA 总计 `<2.5 GiB`（ESFT 约 `17.4 GiB/档`） | ① `bench-3d-multiturn-v1` 保持 **`32/32` (`100%`)**，**Blender `aesthetic_lighting` 从 `5.31 → ≥7.0`（L3 `4.75 → ≥6.5`）、总 VLM `6.93 → ≥7.6+`**、飞轮 Blender 严门从 `0/4 → ≥3/4`；<br>② 均输出 token 从 `62.5K` 压降至 **`≤40K`** 且不降 `32/32`；<br>③ **`MF20` / `MF300` 相对 Week 1 基线净不降（掉点 `<1.0 pp`）**、`frozen_blind_holdout` 同步正增益；<br>④ 仅达标后才走 `D/approvals/` 人工审批提榜 ModelForge。 |
| **Stage 2 · `128K` 长程拓展 + 接入 `ai-employees/rsi/` 红蓝飞轮**<br>*(第 4 周起，持续迭代)* | 1. 利用 Qwen4 `128K` BF16 KV 仅 `2.60–2.72 GiB/序列` 的天然红利，将 RL 窗口扩至 **`128K`** 并按需解冻 `mlp.gate`（`0.1×` LR + **`RDC` `2610.21682`** / `PR²` `2606.00395`）与接入 `CompactionRL` / `RECAP`。<br>2. 接入 `ai-employees/rsi/`：每 25 步导出权重触发 `eval_runner.py`（SGLang CUDA 13.0.3 + 强制 `gpu_release_receipt.json`）→ `eval_compare.py` → `blue.py`；红方用 `EvoProbe` + `DEO` + `$0` Blender 扰动消费 `confirmed (n>=3)` 缺陷；严格三层隔离题库 + 定期换模板防 Eval-Awareness；若多轨跷跷板 `>2 pp`，触发同族 **`TS-OPD` (`2610.05974`)** 无损合模；一旦阿里开源 `Qwen4-122B+`，直接即插即用白盒 `TS-OPD`。 | • **GPU**：每轮增量 `16×H100` `~12–16h`<br>• **API**：约 **`$100–$200/轮`** | ① 连续 3 轮 RSI 对 `Qwen4-35B-A3B-Base` 通用/VL/安全 **0 累计退化**；<br>② `128K` 长程任务无轮数爆炸与思考失控；<br>③ 困难题跃迁抽检 0 假阳性 Reward Hacking。 |

---

## 5. 跨报告显式分歧裁决、基础设施高危门禁与 Phase 2 分报告导航

### 5.1 跨报告显式分歧与 Verifier 裁决

| 编号 | 冲突来源 | 分歧焦点 | 最终裁决与验证机制 |
|---|---|---|---|
| **Q1** | `07` vs `08` | **共享专家 `mlp.shared_expert` 冻还是训？** `07` 按 `ESFT`（`2407.01906`）主张冻结以守住通用 `MF300`；`08` 在 Backbone-Only 算账中将其纳入（20.2 MiB @ r=8）。 | **采纳 `07` 抗遗忘默认**：Stage 1 **冻结 `mlp.shared_expert`**（并同冻 `PLE/MTP/ViT/merger/qsa_indexer/HC/mlp.gate`），主训 `256` 路由专家 + `30` GDN + `10` QSA；仅在 P3 发现容量不足时作为次级消融解冻。 |
| **Q2** | `07` vs `08` | **MoE LoRA 秩口径差异**：`07` 给出融合 3D 张量 `r_e=1`（`57.67M / 110 MiB`）+ `r_a=8`（总 `125.5 MiB`）；`08` 同时列出了分拆 `gate/up/down` `r=1`（`79.97M / 152.5 MiB`）与 `r=4`（`610.1 MiB`）。 | **口径统一（均已 Python 复算核实）**：二者对应融合 vs 分拆投影，**P3 锁定 `r_e=1`（主）vs `r_e=2`（容）+ `r_a=8`**（等效活跃秩 `8–16`），严禁 `r_e ≥ 16`（等效秩 128 撞 `2611.27148` 塌陷崖）。 |
| **Q3** | `07` vs `08` | **异步 MoE 下用 `R3` 还是 `RDC`？** `08` 强调 `R3`（`Miles#5141` 步 0 KL 降 `5.2×` + `verl#8721` 多轮保持）；`07` 引 `RDC`（`2610.21682`）指出异步陈旧策略下朴素 R3 引入梯度偏置。 | **按阶段组合互补**：Stage 1 **`freeze_router=True` + 低陈旧（`staleness≤1–2`）** 时，**同时开 `R3`（消除跨引擎 BF16 边界翻转）+ `Score Centering` + `CIS`/`IcePop`**；Stage 2 解冻路由后**强制叠加 `RDC` 序列级路由分歧过滤**消除陈旧偏置。 |
| **Q4** | `06/SKILL` vs `08` | **现网 SGLang 服务脚本与 RL 参数冲突**：`serve_qwen4_35b.sh` 传了 `--mamba-ssm-dtype bfloat16` 且默认开 FP4 K/V；`config.json` 与 `Miles#5141` 要求 FP32 GDN + 双端关闭 FP4 K/V。 | **服务与 RL 显式分档**：线上推理可沿用现网脚本，但 **所有 RL Rollout 必须强制 `--mamba-ssm-dtype float32` + 关闭 FP4 K/V 往返 + `router_aux_loss_coef=0.0`**，以 `P0-2` `KL < 0.001` 为硬门禁。 |

### 5.2 五项高危基础设施风险门禁（Infra Risk Gates）
1. **SGLang 融合 3D MoE LoRA 热更新未注册风险**：`qwen4_exp.py:L2570` 尚未注册 `gate_up_proj_moe`；**切忌死磕自写 CUDA 核拖延上线**，Day-1 直接走 `merge=True` 选择性非 PLE 同步（`~2–4s/步`，`<1%` 步时）或 Track B1 `ESFT-Subset`（`17.39 GiB`）。
2. **PLE 卸载引发宿主机 OOM 风险**：SGLang 默认 CPU 卸载 `38.19 GiB` PLE 会吃 `~76–97 GiB` Host RAM；训练节点须核验物理内存 `≥256–384 GiB`，受限节点（`<200 GiB`）或 ModelForge 64 GB Pod 必须切 `--no-ple-offload-embedding` + `TP=4`（已验证 `19.28 GiB` RAM / `27.01 GiB/GPU`）。
3. **CPU 渲染池反成新瓶颈风险**：Qwen4 解码提速 `3–4×` 后，若渲染池不足 `48–128` 核或 Kimi 并发不足 `12–16`，会反向拖死 GPU 利用率——务必通过 `P0-3` 压测校准，并在中间修复轮降低 Blender Cycles 采样数（仅终轮高清送判）。
4. **`Qwen4Tokenizer` 控制符 ID 漂移与只读 `HF_MODULES_CACHE` 风险**：严禁经 `tokenizer-compat/chat_template.jinja` 复分词，且所有容器显式设 `HF_MODULES_CACHE=/tmp/hf_modules` + `trust_remote_code=True`。
5. **vLLM 0.35 / CUDA 13.2.1 兼容风险**：在集群升级至 Driver 580+ 且 `vllm#71918`（Hyper-Connections LoRA 静默丢弃）修复合入前，**不切 vLLM 路线**，坚定走已验证的 `SGLang CUDA 13.0.3` 栈。

### 5.3 Phase 2 分报告导航（`06`–`08` 及基线衔接）

| 报告 | 负责角色 | 核心内容与核验状态 | 链接 |
|---|---|---|---|
| **06** | `bottleneck-analyst` | `Qwen4-35B-A3B` 本地权重全量解剖（`105.842 GiB` / `38.19 GiB` PLE / 融合 3D 专家 / `Qwen4Tokenizer`）、32 题 3D 与飞轮基准对比、集群镜像只读审计（17/17 路径核验通过） | [06_qwen4_local_spec_and_delta.md](06_qwen4_local_spec_and_delta.md) |
| **07** | `lora-forgetting` | `Qwen4-35B-A3B` MoE RL 算法、Rank-1/2 vs ESFT-Subset vs Full-FT 精算、5 类冻结子系统、R3/RDC/CIS/Score Centering 稳态栈、同词表白盒 OPD（`COPD`/`$S^2$VOPD`/`TS-OPD`）与 4 臂 P3 消融 | [07_qwen4_moe_rl_lora_antiforgetting.md](07_qwen4_moe_rl_lora_antiforgetting.md) |
| **08** | `rl-infra` | 2026-12-05 八大 RL 框架 Qwen4 PR 源码级审计（`verl` 胜出、`Miles` 蓝本、`SkyRL` 备选）、SGLang CUDA 13.0.3 vs vLLM 0.35 对决、精确 KV/LoRA/RAM 账本、`8×/16×/24×` 拓扑与 4 层离线镜像构建 | [08_qwen4_rl_infra_sglang_vs_vllm.md](08_qwen4_rl_infra_sglang_vs_vllm.md) |
| **总纲（27B 基线 & 复用 `00`–`05`）** | `verifier` | 基线事实核查（`00`）、SFT 六大瓶颈（`01`）、完全复用的 2026 H2 Rubric/VLM 奖励（`02`）与多轮 3D Agent RL 信用分配/课程（`04`） | [README.md](README.md) |
