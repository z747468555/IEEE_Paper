# ECG信号质量评估系统

基于论文《Automatic ECG signal quality assessment using convolutional neural networks and derivative ECG signal》(Mondal et al., 2025) 的完整实现。

## 📋 项目简介

这是一个用于自动评估ECG（心电图）信号质量的深度学习系统，可以区分**干净信号**和**噪声信号**，从而减少医疗监测设备中的误报警。

### 主要特点

✅ **基于dECG**：使用导数ECG增强噪声特征，提高识别准确率  
✅ **轻量级CNN**：适合在资源受限的可穿戴设备上运行  
✅ **高性能**：准确率97.59%，灵敏度98.78%，特异性89.23%  
✅ **实时处理**：在树莓派上处理5秒信号仅需130ms  
✅ **60种模型配置**：支持探索不同的网络架构  
✅ **完整流程**：从数据预处理到模型训练评估一应俱全  

---

## 🔔 最新更新 (2026-01-02)

### ✅ 模型格式更新 & Windows兼容性修复

**更新内容**：
- ✅ 模型保存格式从 `.h5` 更新为 `.keras`（推荐格式）
- ✅ 修复 Windows 系统上的文件权限错误 (`PermissionError: [WinError 32]`)
- ✅ 消除 TensorFlow 关于旧格式的警告信息
- ✅ 向后兼容：仍支持加载旧的 `.h5` 模型

**详细说明**: 参见 [`MODEL_FORMAT_UPDATE.md`](MODEL_FORMAT_UPDATE.md)

**影响**：
- 🎉 **无需改变使用方式**，所有命令保持不变
- 🎉 新训练的模型自动使用 `.keras` 格式
- 🎉 在 Windows 上运行更稳定

---

## 🏗️ 项目结构

```
ecg_quality_assessment/
├── configs/                    # 配置文件
│   └── config.yaml            # 主配置文件
├── data/                      # 数据目录
│   ├── raw/                   # 原始数据
│   ├── processed/             # 处理后的数据
│   └── noise/                 # 噪声数据
├── models/                    # 模型模块
│   ├── __init__.py
│   ├── ecg_cnn.py            # CNN模型定义
│   └── model_builder.py      # 模型构建器
├── utils/                     # 工具模块
│   ├── __init__.py
│   ├── preprocessing.py       # 预处理
│   ├── signal_processing.py   # 信号处理（dECG）
│   ├── data_augmentation.py   # 数据增强
│   └── metrics.py             # 评估指标
├── checkpoints/               # 模型检查点
├── results/                   # 结果保存
├── data_loader.py            # 数据加载器
├── train.py                  # 训练脚本
├── evaluate.py               # 评估脚本
├── requirements.txt          # 依赖库
└── README.md                 # 本文件
```

---

## 🚀 快速开始

### 1. 环境安装

```bash
# 克隆或进入项目目录
cd ecg_quality_assessment

# 安装依赖
pip install -r requirements.txt
```

**主要依赖**：
- TensorFlow >= 2.10.0
- NumPy, SciPy, Pandas
- wfdb (用于读取PhysioNet数据库)
- Matplotlib, Seaborn (可视化)

### 2. 快速训练（使用演示数据）

如果您没有ECG数据，可以使用合成的演示数据快速体验：

```bash
python train.py --use-demo-data --demo-size 1000
```

这将：
- 生成1000个干净信号和1000个噪声信号
- 训练最优配置的CNN模型
- 保存训练结果和模型

### 3. 评估模型

```bash
python evaluate.py \
    --model-path checkpoints/最新模型/best_model.keras \
    --use-demo-data \
    --benchmark
```

---

## 📚 详细使用指南

### 方法一：使用真实ECG数据

#### 步骤1：准备数据

如果您有PhysioNet数据库（如MIT-BIH, PTB等）：

```python
from data_loader import ECGDataLoader

# 创建数据加载器
loader = ECGDataLoader(data_dir='./data/', fs=360)

# 加载MIT-BIH数据库
mitdb_signals = loader.load_physionet_database('mitdb')

# 加载PTB数据库
ptbdb_signals = loader.load_physionet_database('ptbdb')

# 预处理并创建数据集
clean_segments = loader.preprocess_signals(mitdb_signals, apply_decg=True)

# 创建训练和测试数据
(X_train, y_train), (X_test, y_test) = loader.create_dataset(
    clean_segments, 
    train_ratio=0.8
)

# 保存数据集
loader.save_dataset('./data/processed/dataset.pkl')
```

#### 步骤2：训练模型

```bash
python train.py \
    --data-path ./data/processed/dataset.pkl \
    --model-config optimal \
    --use-gpu
```

**可选参数**：
- `--model-config`: 模型配置 (optimal, small, medium, large)
- `--config`: 配置文件路径
- `--seed`: 随机种子（默认42）

#### 步骤3：评估模型

```bash
python evaluate.py \
    --model-path checkpoints/xxx/best_model.keras \
    --data-path ./data/processed/test_dataset.pkl \
    --benchmark \
    --compare-thresholds \
    --save-dir ./results/evaluation
```

**评估功能**：
- 计算准确率、灵敏度、特异性等指标
- 生成混淆矩阵和ROC曲线
- 测量推理时间和模型大小
- 比较不同分类阈值的性能

---

### 方法二：使用Python API

#### 完整训练流程

```python
import numpy as np
from data_loader import create_demo_dataset
from models.ecg_cnn import get_optimal_model, compile_model
from utils.metrics import print_metrics

# 1. 创建数据集
(X_train, y_train), (X_test, y_test) = create_demo_dataset(
    n_clean=1000, 
    n_noisy=1000
)

# 2. 创建模型
model = get_optimal_model(input_shape=(1800, 1))
model = compile_model(model, learning_rate=0.001)

# 3. 训练
history = model.fit(
    X_train, y_train,
    batch_size=10,
    epochs=50,
    validation_split=0.2,
    verbose=1
)

# 4. 评估
y_pred_proba = model.predict(X_test)
y_pred = (y_pred_proba > 0.5).astype(int).flatten()

metrics = print_metrics(y_test, y_pred, "测试集")

# 5. 保存模型（推荐使用新的.keras格式）
model.save('./my_ecg_model.keras')
```

#### 自定义模型配置

```python
from models.model_builder import ModelBuilder

# 创建模型构建器
builder = ModelBuilder(input_shape=(1800, 1))

# 创建特定配置的模型
model = builder.get_model_by_params(
    conv_layers=4,
    dense_layers=4,
    activation='elu',
    kernel_size=5
)

# 获取所有配置
all_configs = builder.get_all_configurations()
print(f"共有 {len(all_configs)} 种模型配置")

# 构建所有模型（用于对比实验）
all_models = builder.build_all_models(compile_models=True)
```

---

## 🔬 论文复现

### 实验配置

论文测试了**60种不同的CNN配置**：

| 参数 | 选项 |
|-----|-----|
| 卷积层数 | 2, 3, 4, 5 |
| 全连接层数 | 3, 4, 5 |
| 激活函数 | ReLU, Leaky ReLU, ELU |
| 卷积核大小 | 3×1, 4×1, 5×1, 6×1, 7×1 |

### 最优配置（论文结果）

- **激活函数**: ELU
- **卷积核**: 5×1 或 6×1
- **网络结构**: 4个卷积层 + 4个全连接层
- **模型大小**: ~3 MB
- **推理时间**: 130ms（树莓派4）

### 复现论文实验

```python
from models.model_builder import ModelBuilder

builder = ModelBuilder()

# 获取最优配置
optimal_configs = builder.get_optimal_configurations()

# 对每个配置进行实验
for config in optimal_configs:
    model = builder.create_model_from_config(config)
    # ... 训练和评估
```

---

## 📊 数据预处理流程

### 1. 重采样

将不同采样率的ECG信号统一到360 Hz：

```python
from utils.preprocessing import resample_signal

resampled_signal = resample_signal(
    ecg_signal, 
    original_fs=1000,  # 原始1000Hz
    target_fs=360      # 目标360Hz
)
```

### 2. 滤波

使用Chebyshev II滤波器去除噪声：

```python
from utils.preprocessing import apply_bandpass_filter

filtered_signal = apply_bandpass_filter(
    ecg_signal, 
    fs=360,
    low_cutoff=0.8,   # 高通：去除基线漂移
    high_cutoff=40,   # 低通：去除高频噪声
    filter_type='cheby2'
)
```

### 3. 分割和归一化

```python
from utils.preprocessing import segment_signal, normalize_signal

# 分割成5秒片段
segments = segment_signal(filtered_signal, fs=360, segment_duration=5)

# 归一化到[-1, 1]
normalized_segments = [normalize_signal(seg, method='zero_mean') 
                       for seg in segments]
```

### 4. 计算导数ECG (dECG)

```python
from utils.signal_processing import compute_derivative_ecg

decg_signal = compute_derivative_ecg(normalized_signal)
```

**为什么使用dECG？**  
导数增强了高频成分（噪声），使CNN更容易识别信号中的噪声。

---

## 🎯 数据增强策略

### 生成噪声信号

论文方法：向干净信号添加不同类型和强度的噪声

```python
from utils.data_augmentation import ECGDataAugmenter

augmenter = ECGDataAugmenter(
    noise_attenuation_factors=[0.3, 0.6, 0.9],
    clean_augmentation_factors=[0.001, 0.002, 0.003, 0.004]
)

# 生成噪声信号
noisy_signals, labels = augmenter.generate_noisy_signals(
    clean_signals, 
    noise_signals_dict
)

# 增强干净信号
augmented_clean, labels = augmenter.augment_clean_signals(clean_signals)
```

### 噪声类型

1. **肌肉伪影 (MA)**: 高频噪声
2. **基线漂移 (BW)**: 低频噪声
3. **电极移动 (EM)**: 突发噪声
4. **工频干扰 (PL)**: 50/60 Hz

---

## 📈 模型架构

### CNN网络结构

```
Input (1800, 1)
    ↓
[Conv1D (8 filters) → ELU → MaxPool → Dropout]  ×4 层
    ↓
Flatten
    ↓
[Dense (64) → ELU → Dropout]
[Dense (32) → ELU → Dropout]
[Dense (16) → ELU → Dropout]
[Dense (8) → ELU → Dropout]
    ↓
Dense (1, sigmoid)
    ↓
Output (0=干净, 1=噪声)
```

### 关键参数

- **卷积核数量**: 8, 16, 32, 64, 128
- **池化窗口**: 3×1, 步长2
- **Dropout率**: 0.3
- **优化器**: Adam (lr=0.001)
- **损失函数**: Binary Cross-Entropy

---

## 🔧 配置文件说明

主配置文件 `configs/config.yaml` 包含所有参数设置：

```yaml
# 数据配置
data:
  target_sampling_rate: 360
  segment_duration: 5
  train_ratio: 0.8

# 模型配置
model:
  optimal:
    conv_layers: 4
    dense_layers: 4
    activation: 'elu'
    kernel_size: [5, 1]

# 训练配置
training:
  batch_size: 10
  learning_rate: 0.001
  epochs: 100
  optimizer: 'adam'
```

修改配置文件后，使用 `--config` 参数指定：

```bash
python train.py --config my_config.yaml --use-demo-data
```

---

## 📋 性能指标

### 评估指标说明

1. **准确率 (Accuracy)**
   ```
   AC = (TP + TN) / (TP + TN + FP + FN)
   ```

2. **灵敏度 (Sensitivity, Recall)**
   ```
   SE = TP / (TP + FN)
   ```
   衡量正确识别干净信号的能力

3. **特异性 (Specificity)**
   ```
   SP = TN / (TN + FP)
   ```
   衡量正确识别噪声信号的能力（减少误报）

4. **精确率 (Precision)**
   ```
   Prec = TP / (TP + FP)
   ```

5. **F1分数**
   ```
   F1 = 2 × (Precision × Recall) / (Precision + Recall)
   ```

### 论文结果

在unseen PCCC2011数据库上：
- **AC**: 97.59%
- **SE**: 98.78%
- **SP**: 89.23%

---

## 💻 树莓派部署

### 在树莓派上运行

1. **安装TensorFlow Lite**（更轻量）

```bash
pip install tflite-runtime
```

2. **转换模型**

```python
import tensorflow as tf

# 加载模型（支持 .keras 或 .h5 格式）
model = tf.keras.models.load_model('best_model.keras')

# 转换为TFLite
converter = tf.lite.TFLiteConverter.from_keras_model(model)
tflite_model = converter.convert()

# 保存
with open('model.tflite', 'wb') as f:
    f.write(tflite_model)
```

3. **推理**

```python
import numpy as np
import tflite_runtime.interpreter as tflite

# 加载TFLite模型
interpreter = tflite.Interpreter(model_path='model.tflite')
interpreter.allocate_tensors()

# 获取输入输出
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

# 推理
interpreter.set_tensor(input_details[0]['index'], test_data)
interpreter.invoke()
output = interpreter.get_tensor(output_details[0]['index'])
```

---

## 🐛 常见问题

### Q1: 如何获取PhysioNet数据库？

**答**: 使用wfdb库下载：

```python
import wfdb

# 下载MIT-BIH数据库
wfdb.dl_database('mitdb', dl_dir='./data/mitdb')

# 下载PTB数据库
wfdb.dl_database('ptbdb', dl_dir='./data/ptbdb')
```

### Q2: 内存不足怎么办？

**答**: 
- 减小batch_size
- 使用数据生成器而不是一次性加载所有数据
- 使用更小的模型配置

### Q3: 如何加速训练？

**答**:
- 使用GPU (确保安装tensorflow-gpu)
- 减少epochs数量
- 使用预训练模型fine-tune

### Q4: 如何处理不平衡数据？

**答**: 数据增强器自动平衡类别，也可以使用：
- 类别权重：`class_weight={0: 1.0, 1: 2.0}`
- 重采样
- SMOTE等技术

---

## 📖 引用

如果您使用本代码，请引用原论文：

```bibtex
@article{mondal2025automatic,
  title={Automatic ECG signal quality assessment using convolutional neural networks and derivative ECG signal for false alarm reduction in wearable vital signs monitoring devices},
  author={Mondal, Achinta and Manikandan, M Sabarimalai and Pachori, Ram Bilas},
  journal={Biomedical Signal Processing and Control},
  volume={108},
  pages={107876},
  year={2025},
  publisher={Elsevier}
}
```

---

## 📝 许可证

本项目仅用于学术研究和教育目的。

---

## 🤝 贡献

欢迎提交Issue和Pull Request！

---

## 📧 联系

如有问题，请提交GitHub Issue或联系项目维护者。

---

**祝您使用愉快！** 🎉



