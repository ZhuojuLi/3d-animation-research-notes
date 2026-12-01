# Qwen3-8B 权重与训练交接

一次完整实验使用一个共享的 Qwen/Qwen3-8B BF16 底模及 30 个独立的 PEFT LoRA。每个 LoRA 约 167 MiB，秩 16、alpha 32、dropout 0.05。六个数字均指训练种子，同一模型服务于两种测试历史。模型架构为 Qwen3ForCausalLM；训练和推理使用项目规定的带工具渲染模板。[逐文件 SHA-256 与原机相对路径](training/assets.json)

| 实验 arm ID | 输入语料（原始 40 条加相同 28 个编辑示范） | 可复用训练种子 | 需补训种子 |
|---|---|---|---|
| `weighted_nsp_edits` | NSP 改写的普通历史 | 42, 123, 777 | 2027, 4099, 8191 |
| `short_edits` | 短解释的普通历史 | 42, 123, 777 | 2027, 4099, 8191 |
| `raw_edits` | 教师原文的普通历史 | 42, 123, 777 | 2027, 4099, 8191 |
| `nsp_mixedaug_edits` | 同一 NSP 语料，在训练时在线混合历史 | — | 42, 123, 777, 2027, 4099, 8191 |
| `raw_mixedaug_edits` | 同一教师原文语料，在训练时在线混合历史 | — | 42, 123, 777, 2027, 4099, 8191 |

现有同名历史增强基线只看过 40 条轨迹、各 20 次更新；本次设计要求含 28 个编辑示范的 68 条输入和 34 次更新。九份可复用模型均以同一 68 条原文为损失权重参考。本轮使用已投影的训练语料，无需额外教师权重。机器可读清单把三份训练 JSONL、15 条验证 JSONL、九个旧模型的权重、训练配置诊断以及底模分片绑定到精确 SHA-256。九组归档诊断记录了旧机器的工作区路径。请显式加载包中的底模，再按本说明加载其上的 LoRA。

## 从 ModelScope 下载并固定权重

已上传 9 个适配器，合计 1,571,914,220 字节（含 9 个配置、模型卡与清单）。私有仓固定版本为 `6139ee5174eab99c0e4ab7366d0322345c13e1b3`。发布后已按该提交核对 20 个远端文件的大小和 SHA-256。五个底模分片、配置和分词器与官方 Qwen3-8B 版本 `26028140be3ee69b82b1d1450179ab71bb1121b9` 的 12 个文件哈希一致。[项目私有适配器](https://modelscope.cn/models/lzhzju/nsp-h100-qwen3-8b-lora) · [官方底模](https://modelscope.cn/models/Qwen/Qwen3-8B)

在 H100 服务器用有该私有仓读取权限的账号登录。以下命令从本实验目录运行，`H100_BUNDLE` 设为共享存储中的绝对路径。

```bash
python -m pip install 'modelscope-hub==0.7.2'
ms-hub login
ms-hub download Qwen/Qwen3-8B --revision 26028140be3ee69b82b1d1450179ab71bb1121b9 --local-dir "$H100_BUNDLE/base"
python modelscope_weights.py download --repo lzhzju/nsp-h100-qwen3-8b-lora --revision 6139ee5174eab99c0e4ab7366d0322345c13e1b3 --bundle "$H100_BUNDLE"
```

完成这两次下载即可加载开发组的九份 LoRA。补训另外 21 份时，从源机器私有包拷贝 `corpora/` 的四个 JSONL 到同一个 `$H100_BUNDLE/corpora/`，再执行下文的 `fit-missing`。GPU 节点拿到私有仓读取权限即可下载，训练数据仍通过项目私有渠道转移。

## 从源机器准备传输

工作区根目录下应有 `models/Qwen3-8B` 和 `adaptive-nsp/` 两个子目录。以下命令在本实验目录运行。把两个变量设为本机实际路径。导出目录须是一个新路径，放在 Git 工作区以外。

```bash
python training/weights.py export --workspace "$RD_WORKSPACE" --bundle "$H100_BUNDLE"
python training/weights.py check --bundle "$H100_BUNDLE"
```

默认复制文件。同一文件系统上可在 `export` 后加 `--hardlink`，将生成的包和归档输入视为只读。首包约 16.74 GiB，含底模五个分片及分词器（15.27 GiB）、9 个适配器（1.46 GiB）和 4 个小语料文件。将整个导出目录经工组私有渠道复制到 H100 的共享存储，保留以下布局。公共 Git 仓库提供代码及校验和；训练文本和模型二进制通过该私有包移交。

```text
$H100_BUNDLE/
  base/                                     # Qwen3-8B 模型、索引、tokenizer
  corpora/{raw,nsp,short,validation}.jsonl
  adapters/weighted_nsp_edits_s42/
    adapter/{adapter_config.json,adapter_model.safetensors}
    train_diagnostics.json
    receipt.json
```

也可以分别获取底模、LoRA 和语料。将 Qwen/Qwen3-8B 底模放到 `base/`，把 ModelScope 的九份适配器下载至 `adapters/<arm>_s<seed>/adapter/`。权重包中的每个目录包含原始 `adapter_model.safetensors` 和基座名改为 `Qwen/Qwen3-8B` 的 `adapter_config.json`。服务启动会核对固定的权重 SHA-256 和 PEFT 配置；推理只需底模和所选适配器。九份已下载的模型同样能由 `fit-missing` 原样复用。补训时另将四个匹配 SHA-256 的项目 JSONL 放在 `corpora/`。也可使用 `export --skip-adapters` 并完整重训 30 个。全量训练后的 30 份 LoRA 张量合计约 4.88 GiB。

## 在 H100 上补训和校验

训练环境实测的软件版本为 Python 3.10、PyTorch 2.10.0+cu128、Transformers 5.20.2、PEFT 0.21.3、Accelerate 1.15.0、Tokenizers 0.23.3、Safetensors 0.8.0。使用 CUDA 12.8 兼容的 PyTorch 环境。训练与 vLLM 服务可使用独立虚拟环境。

```bash
python -m pip install 'torch==2.10.0' --index-url https://download.pytorch.org/whl/cu128
python -m pip install 'transformers==5.20.2' 'peft==0.21.3' 'accelerate==1.15.0' 'tokenizers==0.23.3' 'safetensors==0.8.0'
python training/weights.py fit-missing --bundle "$H100_BUNDLE" --devices 0,1,2,3,4,5,6,7
python training/weights.py check --bundle "$H100_BUNDLE" --complete
```

训练器按每张卡一个 LoRA 分配缺失单元。上次已完成且校验成功的模型自动跳过；失败的进程保留 `logs/<arm>_s<seed>.log`，重复同一命令即可补齐。可单独在当前 GPU 上训练一个配置：

```bash
CUDA_VISIBLE_DEVICES=0 python training/weights.py fit \
    --bundle "$H100_BUNDLE" --arm nsp_mixedaug_edits --seed 2027
```

所有模型复用同一末轮检查点规则、34 个优化步（2 epochs × 17）、grad accumulation 4、学习率 1.5e−4、最大长度 10,240、LoRA 配置及打乱顺序。思考/动作/闭合权重为 0.5/1/1，按每批次三类监督总权重与原文参考对齐。混合组使用现有 per-turn 渲染，在有先前受监督 assistant 轮次时，按同一配对随机数选择保留、去除或置空先前思考（概率 0.5、0.25、0.25），保留当轮金标动作。晚期示范每条只监督最后的编辑轮，现有训练渲染器保留这 28 条的已有历史。其余可复用组使用整轨迹训练。本地逐轨迹分词检查确认三组均有 268 个受监督轮次，每轮训练的动作 token 总数为 23,794；新训练器每个 epoch 重新核对动作 token 的顺序和值，将分轨迹摘要写入诊断文件。[训练器](training/train_lora_sft.py)

推理时将 `$H100_BUNDLE/base` 设为底模，将 `$H100_BUNDLE/adapters/<arm>_s<seed>/adapter` 设为 LoRA 路径。vLLM 服务名需与上层 worker 配置一致。加载样例可见本实验目录的运行说明。
