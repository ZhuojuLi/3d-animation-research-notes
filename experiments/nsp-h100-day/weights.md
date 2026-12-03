# 从同一底模训练 24 个配对适配器

需要一个公开的 Qwen/Qwen3-8B BF16 底模（约 15.3 GiB），以及五个项目私有 JSONL。四个训练输入已完成离线改写，另一个是统一使用的 15 条验证轨迹。正式训练无需外部教师权重和历史 LoRA。每个组从同一底模启动六次，rank 16、alpha 32，保存末轮适配器和原始训练诊断。[逐文件 SHA-256 与源路径](training/assets.json) · [官方底模](https://modelscope.cn/models/Qwen/Qwen3-8B)

| 输入 | 内容 |
|---|---|
| `v2_projection.jsonl` | 40 条 v2 改写，加共用编辑示范 |
| `raw_teacher.jsonl` | 同一批教师原文，所有组也用它计算 slot-matched 参考系数 |
| `redist_projection.jsonl` | 相同动作下 ReDiST 的思考 |
| `legacy_projection.jsonl` | 相同动作下旧 NSP 的思考 |
| `validation.jsonl` | 验证损失记录，训练固定运行至第 51 步 |

本机已用实际 tokenizer 和训练编码器逐轮核验四组。每轮各 68 条轨迹、380 个原始助手轮、268 个受监督轮、23,794 个动作 token。按轨迹、轮次、顺序编码的动作 token ID 摘要均为 `eec7cdbf012fc15fcce71928760c7e10c6490cac5efb9be2ec70771d3242066e`。训练器每个 epoch 对齐目标和参考，校验写入凭据。旧版两轮适配器不能满足这套训练条件。[训练与校验代码](training/weights.py)

## 已发布的启动权重

项目私有仓 `lzhzju/nsp-v2-h100-qwen3-8b-base` 已完成发布，固定提交为 `a36a3869cd8c7f8e68dac21e31e8b1ba12950f28`。远端核对 16 个文件，共 16,397,462,118 字节。使用获权账号 `ms-hub login` 后，`modelscope_weights.py` 默认下载这个提交；有需要时用 `--source official` 读取哈希相同的公开底模。正式 LoRA 由本次配对训练生成。[项目权重仓](https://modelscope.cn/models/lzhzju/nsp-v2-h100-qwen3-8b-base) · [逐文件远端核验回执](modelscope-base.json)

## 准备私有输入

源机器在本实验目录执行下面命令，产物存到 Git 仓库外。将 `corpora/` 经项目私有渠道送到 H100 的 `$H100_BUNDLE/corpora/`。也可省略 `--corpora-only` 一次导出底模及全部语料；同一文件系统可加 `--hardlink`。导出目录应是新路径。

```bash
python training/weights.py export --workspace /data3/lzh/workspace/Reasoning_Distillation \
  --corpora-only --bundle /path/to/new-private-inputs
```

H100 端若单独获取底模，使用 ModelScope 官方快照 `26028140be3ee69b82b1d1450179ab71bb1121b9`。包装脚本验证全部 12 个模型和 tokenizer 文件。完成后直接训练 24 个适配器；同一次运行中断可用同一命令恢复。新实验使用新的 bundle 路径。

```bash
python -m pip install 'modelscope-hub==0.7.2'
python modelscope_weights.py --bundle "$H100_BUNDLE"
python training/weights.py check --bundle "$H100_BUNDLE"
python training/weights.py fit-missing --bundle "$H100_BUNDLE" --devices 0,1,2,3,4,5,6,7
python training/weights.py check --bundle "$H100_BUNDLE" --complete
```

复用项目已跑通的训练软件组合：Python 3.10、torch 2.10.0+cu128、transformers 5.20.2、peft 0.21.3、accelerate 1.15.0、tokenizers 0.23.3 和 safetensors 0.8.0。推理可使用单独的 vLLM 0.19.1 环境。各模型的输出位于 `adapters/<arm>_s<seed>/`，内含 PEFT 权重、配置、训练诊断与 `receipt.json`。校验核对底模和语料哈希、训练代码身份、51 次更新和三轮动作 token 序列。正式服务拒绝没有新训练凭据的适配器。

## 归档到项目 ModelScope

在带有 ModelScope 写权限的发布环境中使用 `modelscope-hub==0.7.2`。下面的发布命令分别面向两个专用私有仓。底模上传权重、tokenizer、配置、原始模型卡、许可证与摘要；适配器发布检查全部 24 份训练凭据，只传权重、可移植配置、模型卡和清单。两者都在服务端对固定提交逐文件核验并写回执，私有语料在工作组内交接。

```bash
python publish_weights.py base --source "$H100_BUNDLE/base" --owner lzhzju \
  --staging-parent "$WORK" --receipt "$WORK/modelscope-base.json"
python publish_weights.py adapters --source "$H100_BUNDLE" --owner lzhzju \
  --staging-parent "$WORK" --receipt "$WORK/modelscope-adapters.json"
```
