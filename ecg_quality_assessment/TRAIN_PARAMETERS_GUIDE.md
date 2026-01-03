# 🎓 train.py 参数详细说明

## 📋 所有参数概览

`train.py` 有 **7 个可选参数**，分为3类：

| 类别 | 参数数量 | 参数名称 |
|-----|---------|---------|
| 数据参数 | 3 | `--data-path`, `--use-demo-data`, `--demo-size` |
| 模型参数 | 2 | `--model-config`, `--config` |
| 训练参数 | 2 | `--use-gpu`, `--seed` |

---

## 📊 数据参数

### 1. `--data-path`

**作用**：指定训练数据集文件的路径

**类型**：字符串（文件路径）

**默认值**：`None`（未指定）

**说明**：
- 用于加载预先准备好的数据集文件（`.pkl` 格式）
- 必须是通过 `prepare_training_data.py` 生成的文件
- 包含预处理好的训练和测试数据

**使用示例**：

```bash
# 基本用法
python train.py --data-path ./data/processed/training_dataset.pkl

# 使用特定版本的数据
python train.py --data-path ./data/processed/training_dataset_20260102_143022.pkl

# 使用自定义位置的数据
python train.py --data-path /path/to/my_custom_dataset.pkl
```

**数据文件内容**：
```python
{
    'X_train': (96240, 1800, 1),  # 训练数据
    'y_train': (96240,),           # 训练标签
    'X_test': (24059, 1800, 1),    # 测试数据
    'y_test': (24059,),            # 测试标签
    'fs': 360,                     # 采样率
    'segment_duration': 5          # 片段长度
}
```

**⚠️ 注意**：
- 不能与 `--use-demo-data` 同时使用
- 必须二选一

---

### 2. `--use-demo-data`

**作用**：使用自动生成的演示数据（无需真实数据）

**类型**：开关参数（flag）

**默认值**：`False`（不使用）

**说明**：
- 快速生成合成的ECG信号用于测试
- 不需要下载PhysioNet数据库
- 适合快速验证代码功能
- **不适合论文复现**（结果不准确）

**使用示例**：

```bash
# 使用演示数据训练
python train.py --use-demo-data

# 指定演示数据大小
python train.py --use-demo-data --demo-size 500

# 快速测试（小数据 + 小模型）
python train.py --use-demo-data --demo-size 200 --model-config small
```

**适用场景**：
- ✅ 测试代码是否正常运行
- ✅ 快速原型开发
- ✅ 调试模型架构
- ✅ 验证训练流程
- ❌ 不适合论文复现
- ❌ 不适合正式实验

---

### 3. `--demo-size`

**作用**：指定演示数据的样本数量

**类型**：整数

**默认值**：`1000`

**说明**：
- 仅在使用 `--use-demo-data` 时有效
- 指定生成多少个干净信号和噪声信号
- 实际样本数 = `demo_size × 2`（干净 + 噪声）

**使用示例**：

```bash
# 生成2000个样本（1000干净 + 1000噪声）
python train.py --use-demo-data --demo-size 1000

# 快速测试（400个样本）
python train.py --use-demo-data --demo-size 200

# 大规模测试（10000个样本）
python train.py --use-demo-data --demo-size 5000
```

**样本数量 vs 训练时间**：

| demo_size | 总样本 | 训练时间（约） | 用途 |
|-----------|--------|---------------|------|
| 100 | 200 | 1-2分钟 | 快速代码测试 |
| 500 | 1000 | 3-5分钟 | 功能验证 |
| 1000 | 2000 | 5-10分钟 | 默认测试 |
| 5000 | 10000 | 30-60分钟 | 大规模测试 |

---

## 🧠 模型参数

### 4. `--model-config`

**作用**：选择预定义的模型配置

**类型**：字符串（选项）

**默认值**：`'optimal'`

**可选值**：
- `'optimal'` - 最优配置（论文结果最好）
- `'small'` - 小模型（快速训练）
- `'medium'` - 中等模型
- `'large'` - 大模型（参数多）

**说明**：
不同配置对应不同的网络架构

**详细配置对比**：

| 配置 | 卷积层 | 全连接层 | 卷积核 | 激活函数 | 参数量 | 模型大小 |
|-----|--------|---------|--------|---------|--------|---------|
| `small` | 2 | 3 | 3×1 | ReLU | ~100K | ~1.4 MB |
| `medium` | 3 | 3 | 4×1 | ReLU | ~200K | ~2.0 MB |
| `large` | 4 | 4 | 5×1 | ELU | ~240K | ~2.9 MB |
| **`optimal`** | **4** | **4** | **5×1** | **ELU** | **~240K** | **~2.9 MB** |

**使用示例**：

```bash
# 使用最优配置（论文推荐）
python train.py --use-demo-data --model-config optimal

# 使用小模型快速测试
python train.py --use-demo-data --model-config small

# 使用大模型（更多参数）
python train.py --use-demo-data --model-config large
```

**选择建议**：
- 🎯 **论文复现**: 必须用 `optimal`
- 🚀 **快速测试**: 用 `small`
- ⚖️ **平衡性能**: 用 `medium`
- 💪 **追求性能**: 用 `large`（但可能过拟合）

---

### 5. `--config`

**作用**：指定配置文件路径

**类型**：字符串（文件路径）

**默认值**：`'configs/config.yaml'`

**说明**：
- 配置文件包含所有超参数设置
- 可以创建多个配置文件用于不同实验
- YAML格式，易于修改

**配置文件包含的内容**：

```yaml
# configs/config.yaml
data:
  target_sampling_rate: 360
  segment_duration: 5

model:
  optimal:
    conv_layers: 4
    dense_layers: 4
    activation: 'elu'
    kernel_size: [5, 1]

training:
  batch_size: 10
  learning_rate: 0.001
  epochs: 100
  optimizer: 'adam'

experiment:
  name: 'ecg_sqa_decg_cnn'
  random_seed: 42
```

**使用示例**：

```bash
# 使用默认配置
python train.py --use-demo-data

# 使用自定义配置
python train.py --use-demo-data --config my_config.yaml

# 创建不同实验配置
cp configs/config.yaml configs/experiment1.yaml
# 修改 experiment1.yaml 中的参数
python train.py --use-demo-data --config configs/experiment1.yaml
```

**创建自定义配置**：

```bash
# 复制默认配置
cp configs/config.yaml configs/my_experiment.yaml

# 修改参数（例如改batch_size）
# 编辑 my_experiment.yaml:
#   training:
#     batch_size: 32  # 改为32
#     epochs: 50      # 减少轮数

# 使用新配置训练
python train.py --data-path ./data/dataset.pkl --config configs/my_experiment.yaml
```

---

## ⚙️ 训练参数

### 6. `--use-gpu`

**作用**：是否使用GPU训练

**类型**：开关参数（flag）

**默认值**：`True`（自动使用GPU）

**说明**：
- 检测系统是否有可用GPU
- 有GPU：自动使用，训练速度快10-50倍
- 无GPU：自动切换到CPU，训练较慢但也能运行

**使用示例**：

```bash
# 使用GPU（默认，推荐）
python train.py --use-demo-data

# 或明确指定
python train.py --use-demo-data --use-gpu

# 强制使用CPU（测试或GPU有问题时）
# 需要修改代码，当前版本默认启用GPU
```

**GPU vs CPU训练时间对比**：

| 数据量 | GPU（RTX 3090） | CPU（i7） |
|-------|----------------|----------|
| 1000样本 | 2-3分钟 | 15-20分钟 |
| 10000样本 | 10-15分钟 | 2-3小时 |
| 120K样本（完整） | 1-2小时 | 10-20小时 |

**GPU配置检查**：
```python
import tensorflow as tf
print("GPU可用:", tf.config.list_physical_devices('GPU'))
```

---

### 7. `--seed`

**作用**：设置随机种子，保证实验可重复

**类型**：整数

**默认值**：`42`

**说明**：
- 控制所有随机操作（数据打乱、权重初始化等）
- 使用相同seed会得到完全相同的结果
- 重要用于论文复现和对比实验

**使用示例**：

```bash
# 使用默认种子（42）
python train.py --use-demo-data

# 使用自定义种子
python train.py --use-demo-data --seed 123

# 运行多次实验（不同随机初始化）
python train.py --use-demo-data --seed 1
python train.py --use-demo-data --seed 2
python train.py --use-demo-data --seed 3
# 然后对比结果，验证模型稳定性
```

**为什么需要设置seed？**

1. **可重复性**：
   ```bash
   # 运行1
   python train.py --use-demo-data --seed 42
   # 准确率: 95.23%
   
   # 运行2（相同seed）
   python train.py --use-demo-data --seed 42
   # 准确率: 95.23%  ← 完全相同！
   ```

2. **对比实验**：
   ```bash
   # 实验A（模型配置不同，但seed相同）
   python train.py --use-demo-data --model-config small --seed 42
   
   # 实验B
   python train.py --use-demo-data --model-config optimal --seed 42
   
   # 因为seed相同，数据划分相同，可以公平对比
   ```

3. **论文复现**：
   ```bash
   # 论文使用的seed（如果有说明）
   python train.py --data-path ./data/dataset.pkl --seed 42
   ```

---

## 🎯 常用参数组合

### 组合1: 快速测试（最快）

```bash
python train.py \
    --use-demo-data \
    --demo-size 200 \
    --model-config small
```

**用途**：验证代码能否正常运行  
**时间**：1-2分钟  
**适合**：调试、快速原型

---

### 组合2: 演示训练（中等）

```bash
python train.py \
    --use-demo-data \
    --demo-size 1000 \
    --model-config optimal
```

**用途**：体验完整训练流程  
**时间**：5-10分钟  
**适合**：学习、演示、功能测试

---

### 组合3: 论文复现（最严格）

```bash
python train.py \
    --data-path ./data/processed/training_dataset.pkl \
    --model-config optimal \
    --config configs/config.yaml \
    --seed 42
```

**用途**：严格复现论文结果  
**时间**：1-2小时（完整数据集）  
**适合**：论文复现、正式实验

---

### 组合4: 对比不同模型

```bash
# 测试小模型
python train.py --use-demo-data --model-config small --seed 42

# 测试中等模型
python train.py --use-demo-data --model-config medium --seed 42

# 测试大模型
python train.py --use-demo-data --model-config large --seed 42

# 测试最优模型
python train.py --use-demo-data --model-config optimal --seed 42
```

**用途**：找出最适合您数据的模型配置

---

### 组合5: 多次实验验证稳定性

```bash
# 运行5次，使用不同seed
for seed in 1 2 3 4 5; do
    python train.py \
        --data-path ./data/dataset.pkl \
        --model-config optimal \
        --seed $seed
done

# 然后分析5次结果的均值和标准差
```

**用途**：验证模型稳定性，计算置信区间

---

## 📖 参数详细说明

### 数据参数详解

#### `--data-path` 详解

**什么时候用**：
- ✅ 有真实ECG数据
- ✅ 已经运行过 `prepare_training_data.py`
- ✅ 需要高质量结果
- ✅ 论文复现

**什么时候不用**：
- ❌ 没有真实数据
- ❌ 只想快速测试
- ❌ 数据还没准备好

**文件要求**：
```python
# 必须是pickle文件，包含：
import pickle
data = pickle.load(open('dataset.pkl', 'rb'))

# 必需的key：
assert 'X_train' in data
assert 'y_train' in data
assert 'X_test' in data
assert 'y_test' in data
```

**错误示例**：
```bash
# ❌ 文件不存在
python train.py --data-path ./data/nonexistent.pkl
# 错误: 文件不存在

# ❌ 文件格式错误
python train.py --data-path ./data/raw_ecg.csv
# 错误: 不支持的文件格式

# ❌ 同时使用两种数据源
python train.py --data-path ./data/dataset.pkl --use-demo-data
# 错误: 只能选择一种数据源
```

---

#### `--use-demo-data` 详解

**演示数据是什么**：
- 合成的ECG信号（模拟QRS波形）
- 合成的噪声信号（模拟ma, bw, em）
- 快速生成，不需要下载

**生成过程**：
```python
# 干净信号生成（模拟ECG）
t = np.linspace(0, 5, 1800)
ecg = sin(2π × 1.2 × t) + 0.3×sin(2π × 2.4 × t) + 噪声

# 噪声信号生成
noise = synthetic_noise(type='ma/bw/em')
```

**与真实数据的区别**：

| 特征 | 演示数据 | 真实数据 |
|-----|---------|---------|
| QRS形态 | 简化的正弦波 | 真实心跳波形 |
| 噪声特性 | 合成噪声 | MIT-BIH NSTDB真实噪声 |
| 多样性 | 有限 | 丰富（不同病人、心律） |
| 准确率 | 通常较高 | 更真实 |
| 训练时间 | 很快 | 较慢 |
| 用途 | 测试 | 论文复现 |

---

### 模型参数详解

#### `--model-config` 详解

**各配置的详细架构**：

##### `optimal` 配置（默认，推荐）
```python
{
    'conv_layers': 4,        # 4个卷积层
    'dense_layers': 4,       # 4个全连接层
    'kernel_size': (5, 1),   # 5×1卷积核
    'activation': 'elu',     # ELU激活函数
    'filters': [8, 16, 32, 64],
    'neurons': [64, 32, 16, 8, 1]
}

参数量: ~240,337
模型大小: ~2.9 MB
论文准确率: 97.59%
推理时间: 130ms (树莓派)
```

##### `small` 配置
```python
{
    'conv_layers': 2,
    'dense_layers': 3,
    'kernel_size': (3, 1),
    'activation': 'relu',
    'filters': [8, 16],
    'neurons': [64, 32, 16, 1]
}

参数量: ~115,793
模型大小: ~1.4 MB
优点: 快速训练，轻量级
缺点: 准确率可能略低
```

##### `medium` 配置
```python
{
    'conv_layers': 3,
    'dense_layers': 3,
    'kernel_size': (4, 1),
    'activation': 'relu',
    'filters': [8, 16, 32],
    'neurons': [64, 32, 16, 1]
}

参数量: ~118,009
模型大小: ~1.4 MB
优点: 性能与速度平衡
```

##### `large` 配置
```python
{
    'conv_layers': 4,
    'dense_layers': 4,
    'kernel_size': (5, 1),
    'activation': 'elu',
    'filters': [8, 16, 32, 64],
    'neurons': [64, 32, 16, 8, 1]
}

参数量: ~240,337
模型大小: ~2.9 MB
优点: 与optimal相同（实际上是同一配置）
```

**如何选择**：

```bash
# 场景1: 资源受限（树莓派、手机）
python train.py --data-path data.pkl --model-config small

# 场景2: 追求准确率（论文复现）
python train.py --data-path data.pkl --model-config optimal

# 场景3: 平衡性能和速度
python train.py --data-path data.pkl --model-config medium
```

---

#### `--config` 详解

**配置文件结构**：

```yaml
# config.yaml 包含5个主要部分

1. data:           # 数据相关配置
   - 采样率、片段长度
   - 训练/测试分割比例
   - 数据路径

2. preprocessing:  # 预处理配置
   - 滤波器参数
   - 归一化方法

3. model:          # 模型配置
   - 网络架构参数
   - 激活函数
   - Dropout率

4. training:       # 训练配置
   - batch_size, learning_rate
   - epochs, optimizer
   - 早停、检查点

5. evaluation:     # 评估配置
   - 评估指标
   - 可视化选项
```

**自定义配置示例**：

```yaml
# configs/fast_training.yaml
training:
  batch_size: 32           # 增大batch_size加速
  learning_rate: 0.002     # 提高学习率
  epochs: 50               # 减少epochs
  early_stopping:
    enabled: true
    patience: 5            # 早停更激进
```

**使用自定义配置**：
```bash
python train.py \
    --data-path ./data/dataset.pkl \
    --config configs/fast_training.yaml
```

---

### 训练参数详解

#### `--use-gpu` 详解

**GPU检测和配置**：

脚本会自动：
1. 检测系统GPU
2. 启用内存增长（避免占满显存）
3. 设置为TensorFlow首选设备

**输出示例**：
```
✓ 找到 1 个GPU，已启用内存增长
GPU设备: NVIDIA GeForce RTX 3090
```

或：
```
⚠ 未检测到GPU，将使用CPU训练
```

**GPU相关设置**：

在 `config.yaml` 中：
```yaml
experiment:
  gpu:
    enabled: true
    memory_growth: true  # 动态分配显存
```

**手动控制GPU**（高级）：
```python
# 只使用第一个GPU
os.environ["CUDA_VISIBLE_DEVICES"] = "0"

# 限制GPU内存使用
gpus = tf.config.list_physical_devices('GPU')
tf.config.set_logical_device_configuration(
    gpus[0],
    [tf.config.LogicalDeviceConfiguration(memory_limit=4096)]  # 4GB
)
```

---

#### `--seed` 详解

**随机种子控制的范围**：

1. **NumPy随机数**：
   - 数据打乱
   - 训练/验证分割
   - 数据增强中的随机选择

2. **TensorFlow随机数**：
   - 权重初始化
   - Dropout随机丢弃
   - BatchNormalization（如果使用）

3. **Python随机数**：
   - 其他随机操作

**实现代码**：
```python
def set_seeds(seed=42):
    """设置随机种子"""
    np.random.seed(seed)
    tf.random.set_seed(seed)
    os.environ['PYTHONHASHSEED'] = str(seed)
```

**验证可重复性**：
```bash
# 第一次运行
python train.py --use-demo-data --seed 42 > run1.log

# 第二次运行
python train.py --use-demo-data --seed 42 > run2.log

# 对比结果
diff run1.log run2.log
# 应该完全相同！
```

**多次实验平均**：
```bash
# 运行10次取平均（评估模型稳定性）
for seed in {1..10}; do
    python train.py \
        --data-path ./data/dataset.pkl \
        --seed $seed \
        > results/seed_$seed.log
done

# 分析结果
python analyze_multiple_runs.py results/seed_*.log
```

---

## 🔧 组合使用技巧

### 技巧1: 快速迭代开发

```bash
# 小数据 + 小模型 + 少轮次
python train.py \
    --use-demo-data \
    --demo-size 200 \
    --model-config small

# 修改config.yaml: epochs: 20
```

**适合**：开发阶段快速验证代码

---

### 技巧2: 完整论文复现

```bash
# 步骤1: 准备数据
python prepare_training_data.py --timestamp

# 步骤2: 训练（使用论文参数）
python train.py \
    --data-path ./data/processed/training_dataset_TIMESTAMP.pkl \
    --model-config optimal \
    --config configs/config.yaml \
    --seed 42
```

**适合**：严格复现论文结果

---

### 技巧3: 超参数搜索

```bash
# 创建多个配置文件
cp configs/config.yaml configs/lr_0.0001.yaml  # learning_rate: 0.0001
cp configs/config.yaml configs/lr_0.001.yaml   # learning_rate: 0.001
cp configs/config.yaml configs/lr_0.01.yaml    # learning_rate: 0.01

# 批量训练
for config in configs/lr_*.yaml; do
    python train.py \
        --data-path ./data/dataset.pkl \
        --config $config \
        --seed 42
done
```

---

### 技巧4: CPU vs GPU 对比

```bash
# GPU训练
time python train.py --use-demo-data --demo-size 1000
# 记录时间

# CPU训练（需要修改代码或配置）
# 在config.yaml中设置: gpu.enabled: false
time python train.py --use-demo-data --demo-size 1000 --config configs/cpu_config.yaml
# 记录时间
```

---

## 📝 参数速查表

### 快速参考

```bash
# 查看所有参数
python train.py --help

# 输出：
usage: train.py [-h] [--data-path DATA_PATH] [--use-demo-data]
                [--demo-size DEMO_SIZE] [--model-config {optimal,small,medium,large}]
                [--config CONFIG] [--use-gpu] [--seed SEED]

参数说明:
  --data-path DATA_PATH                数据集文件路径
  --use-demo-data                      使用演示数据集
  --demo-size DEMO_SIZE                演示数据集大小 (默认: 1000)
  --model-config {optimal,small,medium,large}
                                       模型配置 (默认: optimal)
  --config CONFIG                      配置文件路径 (默认: configs/config.yaml)
  --use-gpu                            使用GPU训练 (默认: True)
  --seed SEED                          随机种子 (默认: 42)
```

---

### 参数优先级

当参数冲突时的优先级：

1. **命令行参数** > 配置文件
   ```bash
   # config.yaml 中: batch_size: 10
   # 命令行无法直接改batch_size，需要修改配置文件
   ```

2. **--use-demo-data** vs **--data-path**
   ```bash
   # 只能选一个，否则报错
   python train.py --use-demo-data --data-path data.pkl  # ❌ 错误
   ```

3. **配置文件覆盖**
   ```bash
   # 使用自定义配置覆盖默认配置
   python train.py --config my_config.yaml
   ```

---

## 🎓 实战示例

### 示例1: 从零开始的完整流程

```bash
# 1. 准备数据
python prepare_training_data.py --timestamp

# 2. 训练模型（使用默认参数）
python train.py --data-path ./data/processed/training_dataset_*.pkl

# 3. 评估模型
python evaluate.py \
    --model-path ./checkpoints/最新目录/best_model.h5 \
    --data-path ./data/processed/training_dataset_*.pkl
```

---

### 示例2: 快速验证想法

```bash
# 想法：测试ELU是否比ReLU好

# 实验A: ReLU
python train.py --use-demo-data --model-config medium --seed 42

# 实验B: ELU
python train.py --use-demo-data --model-config optimal --seed 42

# 对比结果
```

---

### 示例3: 批量实验

```bash
#!/bin/bash
# batch_experiments.sh

seeds=(1 2 3 4 5)
configs=("small" "medium" "optimal")

for seed in "${seeds[@]}"; do
    for config in "${configs[@]}"; do
        echo "实验: seed=$seed, config=$config"
        python train.py \
            --data-path ./data/dataset.pkl \
            --model-config $config \
            --seed $seed \
            > logs/seed${seed}_${config}.log 2>&1
    done
done

echo "所有实验完成！"
```

---

## 💡 常见问题

### Q1: 必须指定哪些参数？

**答**：只需指定**数据来源**（二选一）

```bash
# 选项1: 真实数据
python train.py --data-path ./data/dataset.pkl

# 选项2: 演示数据
python train.py --use-demo-data

# 其他参数都有默认值
```

---

### Q2: 如何修改epochs、batch_size等？

**答**：修改配置文件

```bash
# 编辑 configs/config.yaml
training:
  batch_size: 32    # 改为32
  epochs: 50        # 改为50
  learning_rate: 0.002

# 使用修改后的配置
python train.py --data-path data.pkl --config configs/config.yaml
```

---

### Q3: 如何使用多GPU训练？

**答**：TensorFlow会自动使用所有可用GPU

```python
# 如果想限制使用特定GPU
export CUDA_VISIBLE_DEVICES=0,1  # 只使用GPU 0和1

python train.py --data-path data.pkl
```

---

### Q4: seed设置为多少合适？

**答**：
- 论文复现：使用 `42`（约定俗成）
- 多次实验：使用 `1, 2, 3, 4, 5...`
- 随机选择：使用任意数字

**无所谓具体数字，重要的是一致性**

---

## 🎯 推荐配置

### 初学者

```bash
python train.py --use-demo-data
```
简单，无需准备数据

### 研究者

```bash
python train.py \
    --data-path ./data/processed/training_dataset.pkl \
    --model-config optimal \
    --seed 42
```
严格复现论文

### 开发者

```bash
python train.py \
    --use-demo-data \
    --demo-size 500 \
    --model-config small
```
快速迭代开发

---

**希望这份详细说明对您有帮助！** 📖



