# Round 3 八卡实验的权重与私有语料

正式实验用同一份 Qwen3-8B BF16 底模和四份私有 JSONL，从头训练 24 个 LoRA。另有 12 个已归档的 Round 3 LoRA，可用于在开发面板复核历史结果与工具接口。两类适配器分别存放在 `$H100_BUNDLE/adapters/` 和 `$H100_BUNDLE/reference/adapters/`。[训练清单](training/assets.json) · [冻结设计](design.json)

## 下载底模并导入正式训练语料

在 H100 节点安装 GitHub CLI（`gh`）和 ModelScope 客户端。用具有私有语料仓读取权限的 GitHub 账号运行 `gh auth login`。两条下载命令分别从 ModelScope 获取 Qwen3-8B 底模，从私有 GitHub 仓的固定提交获取 `h100-round3-corpora.tar.gz`。脚本核对压缩包和每份 JSONL 的 SHA-256，再将四份文件安装到 `$H100_BUNDLE/corpora/`。[私有 GitHub 语料仓](https://github.com/lzhzju/nsp-h100-round3-corpora) · [固定提交与整包摘要](github-corpora.json) · [逐文件摘要](training/assets.json)

```bash
python -m pip install 'modelscope-hub==0.7.2'
ms-hub login
gh auth login --hostname github.com
python modelscope_weights.py --bundle "$H100_BUNDLE"
python modelscope_weights.py --bundle "$H100_BUNDLE" --corpora
python training/weights.py check --bundle "$H100_BUNDLE"
```

默认的底模下载需要项目私有底模仓的读取权限。选择 Qwen 官方公开底模时，在底模下载命令末尾加 `--source official`。项目底模固定提交为 `a36a3869cd8c7f8e68dac21e31e8b1ba12950f28`，官方版本为 `26028140be3ee69b82b1d1450179ab71bb1121b9`，两份模型及 tokenizer 的 12 个文件哈希一致。[项目底模](https://modelscope.cn/models/lzhzju/nsp-v2-h100-qwen3-8b-base) · [官方底模](https://modelscope.cn/models/Qwen/Qwen3-8B) · [底模收据](modelscope-base.json)

## 复核历史结果时下载参考 LoRA

如要复核已做完的四臂分叉实验，使用有参考权重仓读取权限的账号，可另行获取四种方法各自的 42、123、777 三个种子，共 12 个原始 LoRA。命令从固定提交 `4e807ce0d3f6dead72340ac10cad11329f577c51` 下载，检查 12 对 PEFT 权重和配置，以及模型卡和清单，共 26 个文件，校验通过后才写入 `reference/`。正式训练从 `base/` 启动，正式服务按新训练收据从 `adapters/` 加载。[Round 3 参考权重私有仓](https://modelscope.cn/models/lzhzju/nsp-round3-qwen3-8b-reference-lora) · [逐文件收据与固定提交](modelscope-round3-reference.json)

```bash
python modelscope_weights.py --bundle "$H100_BUNDLE" --reference-adapters
```

## 私有语料

| 文件 | 内容与用途 |
|---|---|
| `v2_projection.jsonl` | 40 条冻结的 Adaptive-NSP v2 轨迹，加 28 条共用的后期编辑示范 |
| `raw_teacher.jsonl` | 相同训练轨迹的教师原文，供两个 Raw 臂训练，也用来计算四臂的槽位参考权重 |
| `redist_projection.jsonl` | 相同动作下的 ReDiST 轨迹，加 28 条共用的后期编辑示范 |
| `validation.jsonl` | 15 条验证轨迹，用于记录各轮损失 |

离线节点也可以使用同一压缩包。在联网的交接机上从私有 GitHub 仓检出收据列明的提交，校验 574,766 字节的压缩包后传入目标节点。以下示例使用 Git 的 HTTPS 凭据访问私有仓。已配置 SSH 密钥的账号可换用 `git@github.com:lzhzju/nsp-h100-round3-corpora.git`。论文工作区根目录中已有相同压缩包。[固定版本收据](github-corpora.json)

```bash
set -e
git clone https://github.com/lzhzju/nsp-h100-round3-corpora.git "$WORK/nsp-h100-round3-corpora"
CORPORA_REV=$(python -c 'import json; print(json.load(open("github-corpora.json"))["revision"])')
git -C "$WORK/nsp-h100-round3-corpora" checkout --detach "$CORPORA_REV"
(cd "$WORK/nsp-h100-round3-corpora" && echo 'a33c39f42e8613458c5b2e3c278e5b703e88485df331b15ad5f84959f0d0979f  h100-round3-corpora.tar.gz' | sha256sum -c -)
```

在目标节点将下例中的路径替换为实际收到的文件位置。导入命令会核对整包大小、摘要和解包后的四份文件。

```bash
python modelscope_weights.py --bundle "$H100_BUNDLE" --corpora-archive /path/to/h100-round3-corpora.tar.gz
```

如需再次导出，将 `PAPER_WORKSPACE` 指向包含 `adaptive-nsp/` 和 `models/` 的论文工作区，目的地使用新路径。去掉 `--corpora-only` 可同时导出底模。[导出及校验代码](training/weights.py)

```bash
python training/weights.py export --workspace "$PAPER_WORKSPACE" \
  --corpora-only --bundle /path/to/new-private-inputs
```

## 训练 24 个正式适配器

四个臂分别使用种子 42、123、777、2027、4099、8191。每次训练从基础权重初始化，LoRA 的 rank 为 16、alpha 为 32，使用末轮适配器。每轮 68 条轨迹的监督动作均为 23,794 个 token。[训练入口与收据检查](training/weights.py)

| 臂 | 训练语料 | 历史与动作、结束符权重 | 更新步数 | 累计动作 token |
|---|---|---|---:|---:|
| `v2_projection` | v2 | 分轮重采样混合历史，1.5 / 1.5 | 3 轮 × 17 = 51 | 71,382 |
| `raw_teacher` | Raw | 同上 | 51 | 71,382 |
| `redist_projection` | ReDiST | 同上 | 51 | 71,382 |
| `legacy_raw` | Raw | 保留整条原始历史，1.0 / 1.0 | 2 轮 × 17 = 34 | 47,588 |

前三臂的混合历史概率为 0.5，每轮分成 268 个受监督样本。强 Raw 沿用 `late_raw_edit` 的 0.0 删历史概率，每轮编码为 68 个整轨迹样本。收据按各臂实际的样本边界核对每轮动作 ID，并检查三个等配方臂在同一种子下各步的槽位权重。使用历史三个种子做 CPU 复核时，从语料重算的强 Raw 槽位权重与归档日志的 102 个优化步逐值相符。[两种编码的动作摘要](training/assets.json)

```bash
python training/weights.py check --bundle "$H100_BUNDLE"
python training/weights.py fit-missing --bundle "$H100_BUNDLE" --devices 0,1,2,3,4,5,6,7
python training/weights.py check --bundle "$H100_BUNDLE" --complete
```

训练环境使用 Python 3.10、torch 2.10.0+cu128、transformers 5.20.2、peft 0.21.3、accelerate 1.15.0、tokenizers 0.23.3 和 safetensors 0.8.0。推理可用单独的 vLLM 0.19.1 环境。每次训练产物位于 `adapters/<arm>_s<seed>/`，包括 PEFT 权重、配置、训练诊断和训练收据。训练中断后对同一 bundle 重跑 `fit-missing`。[八卡运行顺序](RUN.md)

## 归档新训练结果

24 份正式训练收据全部校验通过后，在有写权限的发布端运行以下命令。目标私有仓名为 `lzhzju/nsp-h100-r3-qwen3-8b-confirmation-lora`。工具上传可移植 PEFT 配置、权重、模型卡和清单，并将固定提交与逐文件核验结果写回本地收据。[发布代码](publish_weights.py)

```bash
python publish_weights.py adapters --source "$H100_BUNDLE" --owner lzhzju \
  --staging-parent "$WORK" --receipt "$WORK/modelscope-adapters.json"
```
