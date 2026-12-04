# NSP 实验权重与训练语料

正式实验用同一份 Qwen3-8B BF16 底模和本仓库中的四份 JSONL，从头训练 24 个 LoRA。另有 12 个已归档的 Round 3 LoRA，可用于在开发面板复核历史结果与工具接口。两类适配器分别存放在 `$H100_BUNDLE/adapters/` 和 `$H100_BUNDLE/reference/adapters/`。[训练清单](runner/training/assets.json) · [冻结设计](runner/design.json)

第一轮权重均可从私有项目仓 `lzhzju/nsp-exp` 下载。`rounds/01/v1/` 下的 `base/` 为底模，`reference/` 为 12 个历史参考 LoRA，`adapters/` 为合作者发布的 24 个正式 LoRA。底模和历史参考的下载命令使用仓内保留的原始提交。[第一轮合并收据与逐文件 SHA-256](rounds/01-h100-confirmation/receipts/modelscope-v1.json)

## 复用第一轮已训练的 24 个 LoRA

使用有项目仓读取权限的 ModelScope 账号下载第一轮正式适配器。命令只选取这一组件，下载量约 4.19 GB。[项目仓发布收据与逐文件 SHA-256](rounds/01-h100-confirmation/receipts/modelscope-adapters-v1.json)

```bash
python -m pip install 'modelscope-hub==0.7.2'
ms-hub login
ms-hub download lzhzju/nsp-exp --revision 28c537d026cda9463f95733024c261d8a61f53c3 \
  --include 'rounds/01/v1/adapters/*' --local-dir ./nsp-release
```

下载后可在 `./nsp-release/rounds/01/v1/adapters/weights.json` 查找各臂。以 v2 的种子 42 为例，PEFT 配置与权重位于该清单旁的 `adapters/v2_projection_s42/adapter/`。

在原运行节点继续实验时，使用当时完整的 `H100_BUNDLE`。换机并沿用 `serve.py` 时，需一并交接所用训练臂的原始 `adapter_config.json`、`train_diagnostics.json` 和 `receipt.json`，再按运行手册校验底模与适配器。GitHub 已归档 24 份训练收据。

按两份归档清单逐项比对，私有 ModelScope 发布包中的 24 份权重均与训练收据的 SHA-256 一致。发布流程为了便携改写了配置中的底模路径，24 份发布配置的哈希均与原训练配置不同，发布包也未列入逐臂训练诊断。若要直接使用冻结运行器复测，可由节点持有人提供完整 bundle，或交接上述配套文件及匹配的权重。[发布包清单](runner/modelscope-adapters.json) · [训练收据](results/h100-r3-20261204/training-receipts/) · [启动校验](runner/serve.py)

## 下载底模并导入正式训练语料

在目标节点克隆本公开仓库后，执行 `cd nsp-exp/runner`。使用 ModelScope 客户端下载底模。`--corpora` 从当前仓库副本读取随附的压缩包，核对整包及四份 JSONL 的 SHA-256，再将文件安装到 `$H100_BUNDLE/corpora/`。该步骤可离线运行。[语料压缩包](h100-round3-corpora.tar.gz) · [固定提交与整包摘要](github-corpora.json) · [逐文件摘要](runner/training/assets.json)

```bash
python -m pip install 'modelscope-hub==0.7.2'
ms-hub login
python modelscope_weights.py --bundle "$H100_BUNDLE"
python modelscope_weights.py --bundle "$H100_BUNDLE" --corpora
python training/weights.py check --bundle "$H100_BUNDLE"
```

项目自有权重统一由私有仓 `lzhzju/nsp-exp` 提供。默认底模下载需要该仓的读取权限。选择 Qwen 官方公开底模时，在底模下载命令末尾加 `--source official`。项目底模固定提交为 `a36a3869cd8c7f8e68dac21e31e8b1ba12950f28`，官方版本为 `26028140be3ee69b82b1d1450179ab71bb1121b9`，两份模型及 tokenizer 的 12 个文件哈希一致。[项目底模](https://modelscope.cn/models/lzhzju/nsp-exp) · [官方底模](https://modelscope.cn/models/Qwen/Qwen3-8B) · [底模收据](runner/modelscope-base.json)

## 复核历史结果时下载参考 LoRA

如要复核已做完的四臂分叉实验，使用有项目仓读取权限的账号，可另行获取四种方法各自的 42、123、777 三个种子，共 12 个原始 LoRA。命令从固定提交 `4e807ce0d3f6dead72340ac10cad11329f577c51` 下载，检查 12 对 PEFT 权重和配置，以及模型卡和清单，共 26 个文件，校验通过后才写入 `reference/`。正式训练从 `base/` 启动，正式服务按新训练收据从 `adapters/` 加载。[项目权重仓](https://modelscope.cn/models/lzhzju/nsp-exp) · [逐文件收据与固定提交](runner/modelscope-round3-reference.json)

```bash
python modelscope_weights.py --bundle "$H100_BUNDLE" --reference-adapters
```

## 训练与验证语料

| 文件 | 内容与用途 |
|---|---|
| `v2_projection.jsonl` | 40 条冻结的 Adaptive-NSP v2 轨迹，加 28 条共用的后期编辑示范 |
| `raw_teacher.jsonl` | 相同训练轨迹的教师原文，供两个 Raw 臂训练，也用来计算四臂的槽位参考权重 |
| `redist_projection.jsonl` | 相同动作下的 ReDiST 轨迹，加 28 条共用的后期编辑示范 |
| `validation.jsonl` | 15 条验证轨迹，用于记录各轮损失 |

压缩包大小为 574,766 字节。只收到压缩包的节点可通过 `--corpora-archive` 指定本地路径，使用同一组哈希完成校验和导入。[语料压缩包](h100-round3-corpora.tar.gz) · [公开仓固定版本收据](github-corpora.json)

```bash
python modelscope_weights.py --bundle "$H100_BUNDLE" --corpora-archive /path/to/h100-round3-corpora.tar.gz
```

如需再次导出，将 `PAPER_WORKSPACE` 指向包含 `adaptive-nsp/` 和 `models/` 的论文工作区，目的地使用新路径。去掉 `--corpora-only` 可同时导出底模。[导出及校验代码](runner/training/weights.py)

```bash
python training/weights.py export --workspace "$PAPER_WORKSPACE" \
  --corpora-only --bundle /path/to/new-inputs
```

## 训练 24 个正式适配器

四个臂分别使用种子 42、123、777、2027、4099、8191。每次训练从基础权重初始化，LoRA 的 rank 为 16、alpha 为 32，使用末轮适配器。每轮 68 条轨迹的监督动作均为 23,794 个 token。[训练入口与收据检查](runner/training/weights.py)

| 臂 | 训练语料 | 历史与动作、结束符权重 | 更新步数 | 累计动作 token |
|---|---|---|---:|---:|
| `v2_projection` | v2 | 分轮重采样混合历史，1.5 / 1.5 | 3 轮 × 17 = 51 | 71,382 |
| `raw_teacher` | Raw | 同上 | 51 | 71,382 |
| `redist_projection` | ReDiST | 同上 | 51 | 71,382 |
| `legacy_raw` | Raw | 保留整条原始历史，1.0 / 1.0 | 2 轮 × 17 = 34 | 47,588 |

前三臂的混合历史概率为 0.5，每轮分成 268 个受监督样本。强 Raw 沿用 `late_raw_edit` 的 0.0 删历史概率，每轮编码为 68 个整轨迹样本。收据按各臂实际的样本边界核对每轮动作 ID，并检查三个等配方臂在同一种子下各步的槽位权重。使用历史三个种子做 CPU 复核时，从语料重算的强 Raw 槽位权重与归档日志的 102 个优化步逐值相符。[两种编码的动作摘要](runner/training/assets.json)

```bash
python training/weights.py check --bundle "$H100_BUNDLE"
python training/weights.py fit-missing --bundle "$H100_BUNDLE" --devices 0,1,2,3,4,5,6,7
python training/weights.py check --bundle "$H100_BUNDLE" --complete
```

训练环境使用 Python 3.10、torch 2.10.0+cu128、transformers 5.20.2、peft 0.21.3、accelerate 1.15.0、tokenizers 0.23.3 和 safetensors 0.8.0。推理可用单独的 vLLM 0.19.1 环境。每次训练产物位于 `adapters/<arm>_s<seed>/`，包括 PEFT 权重、配置、训练诊断和训练收据。训练中断后对同一 bundle 重跑 `fit-missing`。[八卡运行顺序](runner/RUN.md)

## 归档新训练结果

项目自有的新权重统一发布到 `lzhzju/nsp-exp`，采用 `rounds/NN/vK/组件/`。沿用四臂六种子配方时，工具先校验 24 份训练收据，再上传可移植 PEFT 配置、权重、模型卡和清单。发布人把生成的收据登记在 GitHub 对应轮次的交接页。[按轮发布与复核规范](COLLABORATION.md#modelscope-权重怎样按轮次交接) · [发布代码](runner/publish_weights.py)

第一轮 2026-12-04 远端 8×H100 正式重训的 24 个 LoRA 已校验并发布至私有仓 [`GeorgeLee02/nsp-h100-r3-qwen3-8b-confirmation-lora`](https://modelscope.cn/models/GeorgeLee02/nsp-h100-r3-qwen3-8b-confirmation-lora)（固定提交 `00fdafdb94dbbeb640655df35abda7e851788389`，50 个文件 SHA-256 核验通过），已按该冻结版本复制到项目仓第一轮目录。[原始发布收据](runner/modelscope-adapters.json) · [项目仓副本收据](rounds/01-h100-confirmation/receipts/modelscope-adapters-v1.json) · [实测结果报告](RESULTS.md)

```bash
# 示例：第二轮确有新的自有适配器时，从 nsp-exp/runner 执行
mkdir -p ../rounds/02-follow-up/receipts
python publish_weights.py adapters --source "$H100_BUNDLE" --owner lzhzju --round 02 --version 1 \
  --staging-parent "$WORK" --receipt ../rounds/02-follow-up/receipts/adapters-v1.json
```
