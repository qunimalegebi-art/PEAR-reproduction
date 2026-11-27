# PEAR 复现包

本仓库收录《Training Reasoning Models in Simulation to Natively Use Real Robots》的官方实现、论文 v2、中文复现审查和三个模型的版本锁。官方源码固定在 `31fd1cf2052c6fc989579ee77c8046d47fc0a5eb`，完整目录在 [upstream](upstream/)。本包完成了源码和资料校验。论文中的成功率为作者报告值，GPU 安装、权重加载和任务评价仍待实际运行。

| 从这里开始 | 内容 |
|---|---|
| [中文论文笔记](repro/文献/PEAR.md) | 模型、动作协议和实验结果 |
| [复现审查](repro/复现审查_PEAR与历史问题_20261126.md) | 训练脚本和论文的差异、历史复现问题、评价口径 |
| [来源索引](repro/来源/PEAR_复现审查_20261126/来源索引.md) | 论文 PDF、历史版本对照、作者回复和模型元数据 |
| [官方安装指南](upstream/docs/getting_started/installation.md) | Linux、CUDA 13、GPU、共享磁盘及系统依赖 |
| [三阶段训练](upstream/examples/models/qwen3_8_27b_pear/train/README.md) · [评价](upstream/examples/eval/README.md) · [部署](upstream/examples/models/qwen3_8_27b_pear/deploy/README.md) | 对应源码和命令 |

### 拉取后先校验

在仓库根目录运行以下命令。只需 Python 3.8+，可在离线机器运行。

```bash
python repro/verify.py
```

### 下载需要的权重

模型的三个版本分别为基础模型 `base`、论文 Table 2 使用的 `libero`、加入 RoboDojo 训练的 `final`。每份 BF16 权重约 56 GB，Git 只传输源码和审查资料。在满足官方要求的 Linux 机器上，从本仓库根目录开始。请给 `WORK_DIR` 填写本次专用的新目录，官方脚本遇到模型记录与已有文件不一致时会重新下载。

```bash
cd upstream
export WORK_DIR=/path/to/new/shared/pear_work
MODEL_FILE="$PWD/../repro/models/libero.sh" bash scripts/download_model.sh
python ../repro/verify.py --weights libero "$WORK_DIR/models/Qwen3.8-27B-PEAR-LIBERO_only"
```

若下载其他版本，把 `libero.sh` 改成 `base.sh` 或 `final.sh`。校验命令的两个参数分别是对应的模型别名和实际下载目录。校验会读取全部权重分片并比对固定 SHA-256。

### LIBERO 发布权重复评

在 `upstream/` 下按官方安装指南运行 `bash scripts/install.sh libero_run`。安装会下载基础模型、执行 GPU 测试和一次仿真动作。官方集群配方支持 H100、H200 和 GB300。请先确认各节点能读到同一代码与工作目录，并核对每卡显存、主机内存和节点数。

先在头节点前台运行 `bash scripts/start_ray_node.sh rollout`。其他节点分别运行 `bash scripts/start_ray_node.sh rollout <头节点IP>:6379`。随后在头节点另开终端，从 `upstream/` 执行下列命令。节点数量取实际加入的 rollout 节点数，H200 使用 h100 配方。评价沿用官方完整模型配方；上节的两行模型身份文件仅供下载脚本读取。

```bash
export WORK_DIR=/path/to/new/shared/pear_work
export GPU=h100
export RAY_ADDRESS="实际头节点IP:6379"
export ROLLOUT_NNODES="实际节点数"
export MODEL="$WORK_DIR/models/Qwen3.8-27B-PEAR-LIBERO_only"
export RUN="$WORK_DIR/runs/libero_only_eval_01"
EVAL_STEP=225 N=1 MAX_PROMPT=4096 MAX_RESPONSE=256000 bash examples/eval/eval_libero.sh
```

这条评价命令默认运行 4 个套件、40 个任务、每个任务 50 个初态，共 2,000 回合。小规模技术检查可通过 `EPISODES` 指向自选的固定子集。结果与逐回合记录位于 `$RUN/val_dumps/`。三阶段 RL 重训的论文步数、上下文预算和第三阶段数据混合问题见中文复现审查。
