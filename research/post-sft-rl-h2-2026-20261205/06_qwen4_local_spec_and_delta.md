# 06 · Qwen4-35B-A3B Local Checkpoint Specification, Cluster Runtime Audit & Delta vs. Qwen3.8-27B

> Public sanitized edition · 2026-12-05. Index: [README.md](README.md) · [QWEN4_MIGRATION_BLUEPRINT.md](QWEN4_MIGRATION_BLUEPRINT.md). Local cluster paths, private registry/node names, raw submission IDs, and unpublished local artifacts have been redacted or marked as unpublished per [PROVENANCE.md](../../PROVENANCE.md).

- **Date**: `2026-12-05`
- **Role**: `bottleneck-analyst` (Read-only audit of real local Qwen4 weights, tokenizer/processor code, SGLang deployment assets, Docker images, and local benchmarks)
- **Purpose**: Provide ground-truth local architecture specs, exact parameter/memory accounting, benchmark deltas against `Qwen3.8-27B` (Base & `T3-v4pbr-ckpt200`), and cluster image constraints so Tracks `07` (`lora-forgetting`), `08` (`rl-infra`), and `QWEN4_MIGRATION_BLUEPRINT.md` (`verifier`) engineer directly against the real weights on disk rather than generic MoE assumptions.
- **Safety & Integrity**: Strictly read-only audit; zero credentials or secrets included.

---

## 1. Executive Summary: Five Ground-Truth Surprises from the Real Checkpoint

Inspecting the actual weights and configs at `${MODEL_ROOT}/Qwen4-35B-A3B` reveals **five critical facts** that invalidate naive "35B-A3B (~70 GB) MoE" assumptions:

1. **Actual BF16 Disk/Weight Size Is `105.84 GiB` (`56.823B` Stored Params), NOT `~70 GB`**:
   - Beyond the **`35.463B`** core LLM+Vision parameters (`35.016B` LLM + `0.447B` Vision, `~3.325B` active LLM params/token incl. `lm_head` or `~2.816B` excl. `lm_head`), the checkpoint contains a **`20.501B` (`38.187 GiB`) Per-Layer N-gram Embedding (PLE) lookup table** at 0-indexed `layers.1.ple.*` (128 sharded BF16 tables) plus **`0.859B` (`1.599 GiB`)** 1-layer hybrid MTP weights.
   - **Direct RL Impact**: PLE (`38.19 GiB`) MUST stay frozen (`requires_grad=False`) and excluded from per-step RL weight broadcasts; SGLang defaults to CPU-offloading PLE (`~97 GiB` pinned host RAM), which OOM-kills `64 GB` ModelForge pods unless `--no-ple-offload-embedding` is passed.
2. **All 256 Routed Experts Are Stored as Fused 3D Tensors (`[256, 1024, 2048]` / `[256, 2048, 512]`), NOT Separate `nn.Linear` Modules**:
   - `model.language_model.layers.{0..39}.mlp.experts.{gate_up_proj, down_proj}` (`80` fused 3D tensors, `32.212B` params = `60.000 GiB`). Standard `nn.Linear`-only PEFT/LoRA cannot target routed experts without grouped-GEMM / 3D-parameter MoE LoRA support.
3. **Novel Hybrid Architecture Requires `transformers >= 5.26.0.dev0` & Custom `Qwen4Tokenizer`**:
   - Combines **`30` GDN (`linear_attention`) + `10` QSA (`full_attention` with `num_key_value_heads=2`, sigmoid output gate, and MQA sparse indexer) + `4`-stream Gated Residual Hyper-Connections (`hc_count=4, hc_lowrank=256`) + `20.5B` PLE + native `1M` (`1,048,576`) context**.
   - **Immediate Infra Blocker**: Our cached `swift:4.6.1` image only has `transformers 5.19.0`, and ModelForge's `vllm-openai:v0.25.1` lacks `qwen4_moe`. Meanwhile, our local SGLang CUDA `13.0.3` image (`sglang-qwen4-cu130:local`, PR `#55182`) already runs `Qwen4-35B-A3B` natively on Driver `575.57.08` (whereas official `vllm/vllm-openai:qwen4` requires CUDA `13.2.1`).
   - **Tokenizer Parity + TITO Trap**: `Qwen4-35B-A3B` shares the **exact same `248,320` BPE vocabulary and all 33 special token IDs** as `Qwen3.8-27B` (enabling same-tokenizer white-box OPD across Qwen4/Qwen3.8!), **but** its Python `Qwen4Tokenizer` (`tiktoken` + `encoding_qwen4.py`) enforces ID-level separation of control tokens vs. user text — `tokenizer-compat/chat_template.jinja` produces mismatched token IDs on user control tokens, making strict `Qwen4Tokenizer` + TITO passthrough mandatory in RL.
4. **Raw `Qwen4-35B-A3B` Already Crushes `27B-Base` AND Our Best `T3-v4pbr-ckpt200` on 32-Case Multi-Turn 3D — Eliminating Heavy SFT Cold-Start**:
   - On `bench-3d-multiturn-v1` (`32` cases, Docker sandbox, Kimi K3.1 Pro judge), raw `Qwen4-35B-A3B` (`effort=high`) scored **`32/32` (`100.0%` clean pass, `1` timeout, `6.93` mean VLM, `9.0` visual reads, `608.3s` — `1.49×` faster than `27B-Base` and `1.67×` faster than `ckpt200`)**, beating `27B-Base` (`31/32`, `6.07` VLM, `8` timeouts, `903.7s`) and `T3-v4pbr-ckpt200` (`26/32`, `5.40` VLM, `14` timeouts, `1015.5s`) — with **zero** Blender monolithic crashes (`19.6 KB / 491 LOC` lean scripts vs. `ckpt200` `39.1 KB / 965 LOC`).
5. **Exact Residual Bottleneck for Qwen4 RL Is Sharp and Clear — `aesthetic_lighting` (`5.31` on Blender / `6.03` Overall), Token Efficiency (`62.5K` tok/case), & Missing General/CAD/2D Baselines**:
   - Despite `8.12` multiview consistency and `100%` clean pass, Qwen4 stalls at **`aesthetic_lighting = 6.03`** (`5.31` on Blender; `4.75` on Blender L3; `12/32` cases `<= 5.0`), still has `3/32` hard defects, went **`0/4` strict-gate pass on Blender** in our Dec 5 visual-critique flywheel pilot (`3/4` passed on Three.js), spends **`2.0×` more output tokens** than `ckpt200` (`62,467` vs `31,049`), and still has **zero uncapped ModelForge GSB quality scores, zero CAD baselines, and zero 2D baselines** locally.

---

## 2. Exact Local Checkpoint Architecture & Tensor Breakdown

### 2.1 Local Checkpoint Locations
- **Primary verified BF16 checkpoint**: `${MODEL_ROOT}/Qwen4-35B-A3B` (`33` safetensors shards, `55/55` repo files SHA-256 verified, JuiceFS `0644`/`0755`, `105.842 GiB` tensors / `105.87 GiB` directory).
- **Colleague copy on shared JuiceFS**: `${SHARED_DATA}/<colleague>/models/Qwen4-35B-A3B` (same `Qwen4-35B-A3B` size; **no** other Qwen4 dense/larger checkpoints exist under `${MODEL_ROOT}/` or `${SHARED_DATA}/*/`).
- **No Qwen4 checkpoint in `${MODEL_ROOT}/`**: `${MODEL_ROOT}/` currently only contains older `Qwen3-Omni-30B-A3B-Instruct`, `Qwen3-TTS-*`, `Qwen-Image*`, and `Wan2.1-T2V-1.3B-Diffusers`.

### 2.2 Exact Architecture Parameters (`config.json` & Safetensors Header Audit)
Direct inspection of `config.json` *(local, unpublished)* and all 33 shard headers via `model.safetensors.index.json` *(local, unpublished)*:

| Specification | Exact Local Value (`Qwen4-35B-A3B`) | Comparison vs. `Qwen3.8-27B` (Dense) |
|---|---|---|
| **`architectures` / `model_type`** | `Qwen4MoeForConditionalGeneration` / `qwen4_moe` (`qwen4_moe_text` + `qwen4_moe_vision`) | `qwen3_8` / `qwen3_5` dense |
| **`transformers_version`** | **`5.26.0.dev0`** *(not in `swift:4.6.1`'s `5.19.0`!)* | Supported natively in `5.14.1` / `5.19.0` |
| **Total Stored Params / Size (BF16)** | **`56.823B`** (`1,466` tensors: `1,463` BF16 + `3` I64) / **`105.842 GiB`** (`113.65 GB`) | `27.357B` (`1,184` common + `15` MTP) / `54.71 GB` |
| **Core LLM + Vision (excl. PLE & MTP)** | **`35.463B`** (`35.016B` LLM + `0.447B` Vision) / **`66.055 GiB`** | `27.357B` / `~50.95 GiB` |
| **Active LLM Params / Token** | **`~3.325B`** incl. `lm_head` (`~2.816B` excl. `lm_head`; `+0.447B` on vision tokens) | `26.90B` (100% dense) |
| **Native Context & RoPE** | **`1,048,576` (1M native!)**, `rope_type="default"` (no YaRN), MRoPE `[11, 11, 10]`, `partial_rotary_factor=0.25` (64 dims), `rope_theta=10,000,000` | `262,144` (256K native; 384K required Static YaRN 1.5×) |
| **Hidden Dim / Layers** | `hidden_size=2048`, **`40` layers** = `10 × (3 × GDN + 1 × QSA)` (`30` `linear_attention` + `10` `full_attention`, `full_attention_interval=4`) | `64` layers = `48` GDN + `16` full-attn |
| **GDN (`linear_attention`, 30 layers)** | `16` QK heads × `128`, `32` V heads × `128`, `conv_kernel=4`, `mamba_ssm_dtype="float32"` | `48` GDN layers |
| **QSA (`full_attention`, 10 layers)** | **`16` Q / `2` KV heads**, `head_dim=256`, **`output_gate_type="sigmoid"`** (`q_proj` `[8192, 2048]`), **MQA Sparse Indexer** (`4` Q / `1` KV, `head_dim=128`, `compress_ratio=4`, **`indexer_budget=2048` tok / 512 blocks**) | Dense full attention (no sparse indexer) |
| **MoE (`40` layers)** | **`256` routed experts, top-`8` active** (`moe_intermediate_size=512`, `router_aux_loss_coef=0.001`) + **`1` shared expert** (`intermediate=512`) with scalar gate | Dense MLP (no MoE) |
| **Gated Residual / Hyper-Connections** | **`hc_count=4` streams, `hc_lowrank=256`** on BOTH attn & mlp sub-blocks of all 40 layers | Standard residual connections |
| **N-gram PLE Table** | **`ngram_size=3`, `ngram_vocab_size_base=10,000,000`, `heads_per_ngram=8`, `split_ngram_parts=128`**, `ple_embed_dim=2048`, `ple_conv_kernel_size=4`, at **`ple_layer_ids=[2]`** (0-indexed `layers.1.ple.*`) | None |
| **MTP** | `1` hybrid `full_attention` + 256-expert MoE layer (`0.859B` / `1.599 GiB` in safetensors; README prose cites "2B") | `1` layer (`15` tensors, disabled in SFT) |
| **Vision Encoder & Aligner** | `27`-layer ViT (`hidden=1152`, `intermediate=4304`, `heads=16`, `patch=16`, `spatial_merge=2`, `temporal_patch=2`, `deepstack=[]`) + `visual.merger` (`4608→4608→2048`); `Qwen4VLProcessor` (`longest_edge=16,777,216`, `shortest_edge=65,536`) | Identical 27-layer `1152`-dim ViT (`415.9M`); `merger` outputs to 27B hidden dim (`44.8M`) |

### 2.3 Exact Parameter & BF16 Memory Breakdown by Module (For Tracks `07` & `08`)

| Component Group | Tensors | Exact Params | Share | BF16 Size | Exact Module / Tensor Naming Pattern (for LoRA / Freeze / Sync) |
|---|---:|---:|---:|---:|---|
| **`moe_routed_experts`** | `80` | `32.212B` | `56.69%` | `60.000 GiB` | **Fused 3D**: `layers.{0..39}.mlp.experts.gate_up_proj [256, 1024, 2048]`, `down_proj [256, 2048, 512]` |
| **`ngram_ple`** | `137` | `20.501B` | `36.08%` | `38.187 GiB` | `layers.1.ple.ple_embedding.ngram_embedding.shard_{0..127}.weight [1250028, 128]` + `conv1d/key_proj/value_proj/norms` + 3 `I64` index tensors (**FREEZE**) |
| **`gdn_linear_attn`** | `270` | `1.012B` | `1.78%` | `1.884 GiB` | Linear: `linear_attn.{in_proj_qkv [8192,2048], in_proj_z [4096,2048], in_proj_a, in_proj_b, out_proj}`; 1D/Conv: `A_log, dt_bias, conv1d [8192,1,4], norm` |
| **`mtp`** | `31` | `0.859B` | `1.51%` | `1.599 GiB` | `mtp.layers.0.*`, `mtp.hyper_connection_mixer.*` (optional NEXTN draft in inference; **FREEZE** in RL) |
| **`embed_tokens` + `lm_head`** | `2` | `1.017B` | `1.79%` | `1.894 GiB` | Untied: `embed_tokens.weight [248320, 2048]`, `lm_head.weight [248320, 2048]` |
| **`visual_vit`** | `327` | `0.416B` | `0.73%` | `0.775 GiB` | `model.visual.blocks.{0..26}.*`, patch/pos embeddings (**FREEZE** in RL) |
| **`hyper_connections`** | `323` | `0.343B` | `0.60%` | `0.639 GiB` | `{attn,mlp}_hyper_connection.{hc_norm [8192], input_mix_weight_down [256,8192], input_mix_weight_up [8192,256], block_inject_weight [4,8192]}` |
| **`qsa_full_attn`** | `60` | `0.273B` | `0.48%` | `0.508 GiB` | `layers.{3,7,..,39}.self_attn.{q_proj [8192,2048], k_proj [512,2048], v_proj [512,2048], o_proj [2048,4096], q_norm, k_norm}` |
| **`moe_shared_expert`** | `160` | `0.126B` | `0.22%` | `0.235 GiB` | Standard `nn.Linear`: `mlp.shared_expert.{gate_proj [512,2048], up_proj [512,2048], down_proj [2048,512]}` + `mlp.shared_expert_gate.weight` |
| **`visual_merger`** | `6` | `0.031B` | `0.05%` | `0.057 GiB` | `model.visual.merger.{linear_fc1 [4608,4608], linear_fc2 [2048,4608], norm}` |
| **`moe_router`** | `40` | `0.021B` | `0.04%` | `0.039 GiB` | `layers.{0..39}.mlp.gate.weight [256, 2048]` |
| **`qsa_indexer`** | `30` | `0.013B` | `0.02%` | `0.024 GiB` | `layers.{3,7,..,39}.self_attn.indexer.{index_qk_proj [640,2048], q_layernorm, k_layernorm}` |

### 2.4 Tokenizer, Thinking & Tool-Call Format (`tokenizer_config.json`, `encoding_qwen4.py`, `qwen4_detector.py`)
- **Vocabulary Parity**: `vocab_size = 248,320` (`tiktoken.model`, same Qwen3.5/3.8 BPE vocabulary). Direct dict comparison against `qwen3.8-27b-base-servingfix/tokenizer_config.json` confirms **all 33 special token IDs are 100% identical** (`<|endoftext|>=248044`, `<|im_start|>=248045`, `<|im_end|>=248046`, `<|vision_start|>=248053`, `<|vision_end|>=248054`, `<|image_pad|>=248056`, `<|video_pad|>=248057`, `<tool_call>=248058`, `</tool_call>=248059`, `<tool_response>=248066`, `</tool_response>=248067`, `<think>=248068`, `</think>=248069`).
- **CRITICAL Train-Inference Tokenization Hazard (`README-tokenizer.md` *(local, unpublished)*)**:
  - Official `Qwen4Tokenizer` (`tokenization_qwen4.py` + `encoding_qwen4.py`, requires `tiktoken` + `trust_remote_code=True`) separates protocol delimiters from user text **at the token-ID level** (e.g., `<think>` inside a user prompt encodes as ordinary text tokens `[361, 26003, 29]`, while assistant `<think>` encodes as special ID `248068`).
  - The legacy Jinja fallback in `tokenizer-compat/chat_template.jinja` produces **different token IDs** on user-side control strings even with `sanitize_control_tokens=True` — **so RL frameworks MUST use `Qwen4Tokenizer` (`trust_remote_code=True`) and TITO token-ID passthrough, never string re-tokenization via Jinja!**
- **Thinking & Sampling Protocol**:
  - `SUPPORTED_REASONING_EFFORTS = ("xhigh", "high", "low", "off")` (default **`"high"`**, `preserve_thinking=True`). Note `"medium"` is **not** native (mapped to `"high"` by SGLang/ModelForge shim).
  - System effort prompt is ultra-compact: `"Reasoning effort is set to {effort}."` (eliminating Qwen3.8's 42-token `xhigh` verbosity prefix that aggravated MF20 thinking spirals).
  - Recommended sampling (`generation_config.json` *(local, unpublished)* & `README.md` *(local, unpublished)*): Thinking `temperature=1.0, top_p=0.95, top_k=20`, `eos_token_id=[248046, 248044]`.
- **Tool-Call Wire Format (`qwen4_detector.py` *(local, unpublished)*)**:
  - XML syntax: `<tool_call>\n<function=NAME>\n<parameter=KEY>\nVALUE\n</parameter>\n</function>\n</tool_call>` parsed via `--reasoning-parser qwen4 --tool-call-parser qwen4` (**never** `qwen3`/`qwen3_coder`). Supports JSON-Schema-aware typed parameter decoding and explicit `tool_call_id` result sorting.

---

## 3. Local Benchmark Delta: `Qwen4-35B-A3B` vs. `Qwen3.8-27B` (Base & SFT Champion)

### 3.1 `bench-3d-multiturn-v1` (32-Case Docker Sandbox A/B, Kimi K3.1 Pro Judge)
Aggregated directly from `bench-3d-v1-qwen4-vs-27b/report_data.json` *(local, unpublished)*, `bench-3d-v1-qwen4-35b-high/summary_all.json` *(local, unpublished)*, `bench-3d-v1-t3-v4pbr-ckpt200-medium/report_data.json` *(local, unpublished)*, and `bench-3d-v1-27b-base-high/report_data.json` *(local, unpublished)*:

| Metric (`bench-3d-multiturn-v1`, 32 cases) | `27B-Base` (`medium`) | `27B-Base` (`high`, partial `n=11` TJS) | `T3-v4pbr-ckpt200` (`medium`) | **`Qwen4-35B-A3B` (`high`, Zero SFT)** | Delta (`Qwen4` vs `27B-Base` / `ckpt200`) |
|---|---:|---:|---:|---:|---|
| **Overall Clean Pass (`n=32`)** | `31/32` (`96.9%`) | `8/11` (`72.7%`) | `26/32` (`81.2%`) | **`32/32` (`100.0%`)** | **`+3.1 pp` / `+18.8 pp`** |
| **Timeouts (`1200s` cap)** | `8/32` (`25.0%`) | `4/11` (`36.4%`) | `14/32` (`43.8%`) | **`1/32` (`3.1%`)** | **`-21.9 pp` / `-40.7 pp`** |
| **Overall Mean VLM (`0–10`)** | `6.07` *(pass `6.24`)* | `5.59` *(pass `7.31`)* | `5.40` *(pass `6.42`)* | **`6.93`** | **`+0.86` / `+1.53`** *(pass `+0.51`)* |
| **Three.js (`16` cases): Pass / VLM** | `15/16` · `6.34` | `8/11` · `5.59` | `16/16` · `6.81` | **`16/16` · `7.16`** | **`+0.82` / `+0.35`** *(L4 `6.50` vs `5.00`/`4.08`; ckpt200 edged L1 `7.97` & L2 `7.75`!)* |
| **Blender (`16` cases): Pass / VLM** | `16/16` · `5.81` | — | `10/16` · `4.00` *(pass `5.80`)* | **`16/16` · `6.71`** | **`+0.90` / `+2.71`** *(zero monolith crashes!)* |
| **Hard Defect Rate (`judge.hard_defect`)** | `31%` | `36%` | `47%` | **`9.4%` (`3/32`)** | **`-21.6 pp` / `-37.6 pp`** |
| **Mean Turns / Visual Reads / Edits** | `29.9` / `7.2` / `16.4` | `21.0` / `4.0` / `10.5` | `28.7` / `4.7` / `20.8` | **`35.4` / `9.0` / `21.2`** | Strongest self-render loop (`9.6` TJS / `8.3` BLD reads) |
| **Blender `scene.py` Mean Size** | `17.6 KB` (`447` LOC) | — | `39.1 KB` (`965` LOC) ❌ | **`19.6 KB` (`491` LOC)** | Clean modular incremental scripts |
| **Mean Output Tokens / Wall Time** | `54,195` / `903.7s` | `43,249` / `957.5s` | `31,049` / `1015.5s` | **`62,467` / `608.3s`** | **`1.49×` faster** than Base (`1.67×` vs `ckpt200`), **but `2.0×` output tokens vs `ckpt200`** |

#### Exact Subscore Breakdown (`Qwen4-35B-A3B` vs `27B-Base` vs `T3-v4pbr-ckpt200`)
| VLM Subscore (`0–10`) | `27B-Base` (All / TJS / BLD) | `T3-ckpt200` (All / TJS / BLD) | **`Qwen4-35B-A3B` (All / TJS / BLD)** | Diagnosis for Qwen4 RL |
|---|---:|---:|---:|---|
| `multiview_consistency` | `6.94` / — / `6.94` | `7.60` / — / `7.60` | **`8.12` / — / `8.12`** | **Already strong** (L1 `8.50`, L3 `8.50`) |
| `subject_visibility` | `7.45` / `7.80` / `7.12` | `7.50` / `7.81` / `7.00` | **`8.03` / `7.94` / `8.12`** | **Already strong** |
| `geometry_physics` | `6.13` / `6.60` / `5.69` | `6.27` / `6.75` / `5.50` | **`7.06` / `7.31` / `6.81`** | Solid baseline; weak on L3/L4 (`6.25–6.75`) |
| `animation_quality` | `6.40` / `6.40` / — | `6.50` / `6.50` / — | **`7.06` / `7.06` / —** | Solid, dips on Three.js L3 (`6.00`) |
| `prompt_alignment` | `6.23` / `6.80` / `5.69` | `6.69` / `7.06` / `6.10` | **`6.91` / `7.25` / `6.56`** | Moderate headroom on Blender L3 (`6.00`) / L4 (`6.25`) |
| **`aesthetic_lighting` ⚠️** | `5.61` / `6.33` / `4.94` | `5.96` / `6.56` / `5.00` | **`6.03` / `6.75` / `5.31`** | **#1 RL TARGET**: Blender L3 = **`4.75`**, L4 = **`5.25`**; **`12/32` cases `<= 5.0`**! |

- **3 Remaining Qwen4 `hard_defect` Cases**: `bl_l3_01_gothic_rose_window_arch` (`5.0`, aes `4`, geo `4`), `js_l3_04_canal_drawbridge_village` (`5.1`, aes `6`, geo `5`), `js_l4_04_clockwork_astronomical_tower` (`4.6`, aes `5`, geo `5`).
- **`agentic-judge-v2` 4-Case Active 13-View Inspection** (`Qwen4 summary` *(local, unpublished)* vs `27B-Base summary` *(local, unpublished)*): Qwen4 `7.68` vs `27B-Base` `7.58` overall — Qwen4 led Three.js (`8.45 vs 7.75`) but **trailed `27B-Base` on Blender (`6.90 vs 7.40`)**, notably scoring `6.2 vs 7.4` on `bl_l4_02_snowy_alpine_cabin_dusk` with 6 concrete lighting/material defects (`planar_roof_snow`, `bead_smoke`, `plain_chimney`, `illegible_stone_path`, `minimal_tree_snow`, `weak_blue_hour_contrast`, `cropped_hero_framing`).
- **Dec 5 `Visual Critique → Surgical Repair` Flywheel Pilot** (`PILOT_REPORT.md` *(local, unpublished)*): On 8 zero-leak tasks (`effort=high`), strict-gate acceptance was **`3/8` (`37.5%`)** — **`3/4` Three.js passed** (mean accepted `Δaesthetic = +1.33`, `Δoverall = +1.17`, reaching `7.7–8.4`), while **`0/4` Blender passed** (`2` retained `hard_defect`, `1` missing artifact, `1` jumped `+5.3` overall `1.2→6.5` yet missed quality floor). Confirms Blender visual-to-code surgical repair is Qwen4's highest-ROI RL frontier.

### 3.2 ModelForge / MF20, CAD & 2D Local Status (Explicit Unmeasured Gaps)
- **ModelForge Compatibility Probe (`36/36 PASS`, NOT Quality GSB)** (`WHITELIST_HANDOFF.md` *(local, unpublished)* & `probe_matrix_report.json` *(local, unpublished)*):
  - Verified **`16/16` synthetic protocol cases** (`0` `"(no content)"` leaks, vision `image_url`, tools auto/required, all 6 `reasoning_effort` levels, mid-conversation `system`/`developer`) + **`20/20` real `run-t2-40to60` MF20 replay HTTP 200** (avg `1.96s` latency; note this smoke probe capped `max_tokens=256`, which caused `4/20` expected cap hits at 256 tokens — **not** thinking spirals).
  - **CRITICAL GAP**: Uncapped `mf_eval_20` DeepSeek Gate A GSB and full **ModelForge 300** baseline have **NOT** been run yet (waiting for `sglang-qwen4:cu130-v1` whitelist sync on ModelForge).
- **CadQuery (CAD) & 2D Web Animation**: **`0` local Qwen4 evaluation runs exist on disk**. Both tracks need a Week 1 zero-shot baseline run on `Qwen4-35B-A3B` before launching RL.

### 3.3 Bottleneck Mapping: Which of `01`'s `B1–B6` Does Qwen4 Solve vs. Still Exhibit?

| `01` Bottleneck | Status on `Qwen4-35B-A3B` | Concrete Evidence & Strategic Implication for Tracks `07` & `08` |
|---|---|---|
| **B1 · General Forgetting vs 3D Gain (Epoch-2 Cliff)** | **Reset / Avoidable (NOT yet triggered; still an RL guardrail)** | Because raw `Qwen4-35B-A3B` already achieves `32/32` (`6.93` VLM) out-of-the-box — beating our 27B SFT champion — we can **skip heavy off-policy full-param SFT** and go straight to **Zero-SFT or tiny-seed MoE RL**! However, preserving general/MF300 discipline during MoE RL (router stability, PLE freeze, KL/ReMind) remains mandatory. |
| **B2 · WiSE-FT Ceiling** | **Obsoleted as SFT rescue; Low-Rank MoE RL replaces SFT+WiSE** | Eliminating multi-epoch full-param SFT removes the broken `SFT → WiSE-FT` loop. Track `07` must evaluate **MoE LoRA (Rank 1 vs 4/8/16)** vs **Full-Param MoE RL** + **Same-Tokenizer White-Box OPD** (`vocab=248,320` shared!). |
| **B3 · Multi-Turn Self-Repair, Monoliths & Compaction** | **HALF SOLVED (Monoliths/128K solved; `aesthetic_lighting` & Blender surgical repair STILL OPEN)** | **Solved**: `100%` clean pass, `9.0` visual reads (`8.3` BLD), lean `19.6 KB` Blender scripts, `3.1%` timeouts, native `1M` context (`QSA` 2048-tok sparse budget). **Still Open**: Blender `aesthetic_lighting = 5.31` (L3 `4.75`), `12/32` cases `<=5.0`, `0/4` Blender flywheel pass, `62.5K` output tokens/case (`2×` `ckpt200`) needing token-efficiency RL. |
| **B4 · MF20 / MF300 Tool & Overthinking Gaps** | **UNVERIFIED (Protocol 36/36 clean; quality GSB missing)** | Compact effort prompt + native `"high"` fixes Qwen3.8's `high→xhigh` 42-token bloat & `"(no content)"` leaks, but **uncapped `mf_eval_20` & `MF300` GSB scores are unmeasured** — mandatory Week 1 Gate A baseline! |
| **B5 · SFT Data Exhaustion & Synthesis Cost** | **STILL HOLDS (Even stronger case for On-Policy RL)** | Disk still has `0M` remaining clean multi-turn 3D SFT trajectories. Qwen4's `100%` clean pass + `1.49×` faster rollouts make **on-policy multi-turn RL + visual-critique flywheel** vastly cheaper and higher-ceiling than buying Kimi SFT trajectories. |
| **B6 · Optimization, Storage & Hybrid-GDN LoRA Gap** | **TRANSFORMED INTO NEW QWEN4 MoE/PLE/INFRA CONSTRAINTS** | Dense 27B's `402.6 GiB` full-optim ckpt & GDN LoRA gap evolve into 4 harder Qwen4 specifics: (1) **`105.84 GiB` weights (`38.19 GiB` PLE + `60.00 GiB` fused 3D experts)**; (2) **MoE router drift / TIM (R3, GSPO)** across 256 experts (top-8); (3) **`transformers 5.26.0.dev0` + Driver 575 / CUDA 13.0.3** image gap; (4) **`Qwen4Tokenizer` ID-level control-token TITO requirement**. |

---

## 4. Read-Only Audit of Cluster & Local Docker Images / Offline Assets for Qwen4

| Image / Offline Asset | Location & Digest / Version | Qwen4-35B-A3B Readiness | Key Constraints / Notes for Track `08` |
|---|---|---|---|
| **`sglang-qwen4-cu130:local`** | `node-h800` local Docker (built from `<internal-registry>/sglang:v0.5.23-reasoning-base` + 9 wheels + SGLang PR `#55182` `b69214f35e86`) | **✅ VERIFIED PRODUCTION SERVING** | CUDA `13.0.3` (native Driver `575.57.08`), `sglang 1.0.0`, `flashinfer 0.7.4`, `sglang_kernel 0.4.11`, `sgl_deep_ep 0.1.3`, `sgl_deep_gemm 0.2.9`, `sgl_fa3 0.1.0`, `sgl_flash_mla 1.0.5`, `tml_renderers 0.4.2`. Native Anthropic `/v1/messages`, vision, `qwen4` parsers, `DP×TP=2`. Needs `SGLANG_UNIFIED_RADIX_TREE_CORE_BACKEND=python`. |
| **`<internal-registry>/qwen4-sglang:cu130-v1`** | Private registry (`16.665 GiB`, 75 layers; source in `docker/modelforge-qwen4/` *(local, unpublished)*) | **✅ VERIFIED SERVING (SM80 + SM90 + 64 GB RAM)** | Adds `modelforge_qwen4_serve.py`: auto `--no-ple-offload-embedding` when host RAM `<=128 GiB` (`19.28 GiB/64 GiB` RAM, `27.01 GB`/GPU on `TP=4`, `2.02M` KV tokens @ `262K`), auto A100 SM80 fallback (`--qsa-indexer-dtype bfloat16` + Triton GDN). Awaiting ModelForge whitelist sync. |
| **Offline Wheelhouse & Source** | `${MODEL_ROOT}/runtime-qwen4/` *(local, unpublished)* (`src/sglang-qwen4.tar.gz` + `wheelhouse-sglang/` 9 `.whl`s) | **✅ READY FOR OFFLINE DOCKER BUILDS** | Reusable directly inside offline cluster RL image builds (no external internet download needed for SGLang/FlashInfer/DeepEP/DeepGEMM kernels). |
| **`<internal-registry>/swift:4.6.1`** | Cached on `node-h100-b`, `node-h100-a` | **❌ BLOCKED FOR QWEN4 AS-IS** | Ships `transformers 5.19.0`, `ms-swift 4.6.1`, `mcore 0.19.2`, `mcore-bridge 1.6.5` — predates `transformers 5.26.0.dev0` & `qwen4_moe` architecture. |
| **`<internal-registry>/swift:4.5.2.muon`** | Local + `node-h800 / node-h100-a/b` (`46.5 GB`) | **❌ BLOCKED FOR QWEN4** | Older `transformers 5.14.1` / `ms-swift 4.5.2`. |
| **`<internal-registry>/vllm-openai:v0.25.1`** | Local + ModelForge (`27.8 GB`) | **❌ BLOCKED FOR QWEN4** | No `Qwen4MoeForConditionalGeneration` / QSA / PLE / `qwen4` tokenizer support. Official `vllm/vllm-openai:qwen4` requires CUDA `13.2.1` (incompatible with Driver `575.57.08` without compat shim). |
| **`bench-3d-sandbox:local`** | Local Docker (`841 MB`, built `2026-12-04`) | **✅ READY (ROLLOUT SANDBOX)** | Offline Three.js r180 + Playwright Chromium + Blender 5.0.0 multi-view render sandbox already validated with `Qwen4-35B-A3B` on all 32 cases. |
| **`verl` / `slime` / `AReaL` / `SkyRL` images** | **None pre-cached locally** | **🔨 MUST BUILD/PULL OFFLINE** | Track `08` must specify an exact offline build path (ideally layering `transformers >= 5.26` + training engine onto our verified CUDA `13.0.3` SGLang image or wheelhouse). |

---

## 5. Immediate Handoff Priorities for Tracks `07` & `08`

- **For `@lora-forgetting` (`07_qwen4_moe_rl_lora_antiforgetting.md`)**:
  1. Target the **real** module layout: `30` GDN + `10` QSA (`index_qk_proj` + gated `q_proj`) + `40` Hyper-Connections (`hc_count=4`) + `40` **fused 3D** routed expert tensors (`[256, 1024, 2048]` / `[256, 2048, 512]`) + `40` shared experts + frozen `20.5B` PLE (`layers.1.ple.*`) & `0.86B` MTP.
  2. Re-evaluate **Rank-1 vs Rank-4/8/16 MoE LoRA** (including whether `mlp.shared_expert` + GDN/QSA/HC `nn.Linear` LoRA alone suffices vs. requiring grouped-GEMM LoRA on the fused 3D `experts.{gate_up_proj, down_proj}` tensors, and how `freeze_router` + `R3` + `GSPO` behave on 256 experts top-8).
  3. Capitalize on **exact `248,320` vocab parity** (`Qwen4-35B-A3B` ↔ `Qwen4-Max` / `Qwen4` siblings / `Qwen3.8-27B`) for white-box OPD (e.g., `COPD` to trim Qwen4's `62.5K` output tokens without losing `100%` pass, or zero-SFT direct RL on Blender `aesthetic_lighting = 5.31`).
- **For `@rl-infra` (`08_qwen4_rl_infra_sglang_vs_vllm.md`)**:
  1. Compute exact VRAM/RAM/sync math using **`105.84 GiB` total BF16 (`66.06 GiB` core + `38.19 GiB` frozen PLE + `1.60 GiB` MTP)**, **`num_key_value_heads=2` (`TP=2` optimal 1:1 KV sharding, `DP×TP=2`)**, and **Driver `575.57.08` / CUDA `13.0.3`** (already running `sglang-qwen4-cu130:local`).
  2. Verify which H2 2026 RL frameworks (`verl`, `slime`, `AReaL`, `SkyRL`, `ms-swift`, `Miles`, `Roll`) actually support **`qwen4_moe` (`transformers >= 5.26` + PLE + QSA + 4-stream HC) + SGLang CUDA 13.0.3 rollout + R3 + MoE LoRA hot-swap (or selective non-PLE weight sync) + `Qwen4Tokenizer` TITO** as of `2026-12-05`.
