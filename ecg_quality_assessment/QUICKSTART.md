# 🚀 ECG质量评估系统 - 快速开始指南

这是一个5分钟快速上手指南，让您立即体验ECG信号质量评估系统！

---

## ⚡ 3步快速开始

### 步骤1: 安装依赖（1分钟）

```bash
cd ecg_quality_assessment
pip install -r requirements.txt
```

### 步骤2: 训练模型（2分钟）

使用演示数据训练一个快速模型：

```bash
python train.py --use-demo-data --demo-size 500
```

**这会做什么？**
- ✅ 自动生成500个干净ECG信号
- ✅ 自动生成500个噪声ECG信号
- ✅ 训练一个CNN模型（大约100个epochs）
- ✅ 保存训练好的模型到 `checkpoints/`

**预期输出**：
```
找到 1 个GPU，已启用内存增长
演示数据集创建完成...
训练集: 2000 个样本
测试集: 500 个样本

模型架构信息
...
开始训练模型
Epoch 1/100
...
训练完成!
```

### 步骤3: 评估模型（1分钟）

```bash
python evaluate.py \
    --model-path checkpoints/最新目录/best_model.h5 \
    --use-demo-data \
    --benchmark
```

**结果示例**：
```
=================================================================
测试集 数据集评估结果
=================================================================
准确率 (AC):     95.20%
灵敏度 (SE):     96.40%
特异性 (SP):     94.00%
精确率 (Prec):   94.12%
F1分数:          95.25%
=================================================================

平均推理时间: 12.45 ± 2.31 ms
模型大小: 2989.23 KB
```

---

## 🎓 接下来做什么？

### 选项1: 使用真实ECG数据

如果您有PhysioNet数据库：

```python
from data_loader import ECGDataLoader

# 1. 加载数据
loader = ECGDataLoader()
signals = loader.load_physionet_database('mitdb')

# 2. 预处理
segments = loader.preprocess_signals(signals, apply_decg=True)

# 3. 创建数据集
(X_train, y_train), (X_test, y_test) = loader.create_dataset(
    segments, train_ratio=0.8
)

# 4. 保存
loader.save_dataset('./data/my_dataset.pkl')
```

然后训练：

```bash
python train.py --data-path ./data/my_dataset.pkl
```

### 选项2: 自定义模型配置

尝试不同的模型架构：

```python
from models.model_builder import ModelBuilder

builder = ModelBuilder()

# 创建自定义模型
model = builder.get_model_by_params(
    conv_layers=4,      # 4个卷积层
    dense_layers=4,     # 4个全连接层
    activation='elu',   # ELU激活函数
    kernel_size=5       # 5x1卷积核
)
```

### 选项3: 批量实验（测试60种配置）

```python
from models.model_builder import ModelBuilder

builder = ModelBuilder()

# 获取所有配置
configs = builder.get_all_configurations()
print(f"共有 {len(configs)} 种配置")

# 构建所有模型
all_models = builder.build_all_models(compile_models=True)
```

---

## 📊 理解输出

### 训练输出目录结构

```
checkpoints/ecg_sqa_decg_cnn_20260102_162230/
├── best_model.h5           # 最佳模型
└── final_model.h5          # 最终模型

results/ecg_sqa_decg_cnn_20260102_162230/
├── training_history.npy    # 训练历史
├── metrics.yaml            # 评估指标
└── training_curves.png     # 训练曲线图
```

### 评估输出

```
results/evaluation/
├── evaluation_results.yaml     # 评估结果
├── Test_confusion_matrix.png   # 混淆矩阵
├── Test_roc_curve.png          # ROC曲线
└── Test_classification_report.txt  # 分类报告
```

---

## 🔍 代码示例

### 示例1: 完整训练流程

```python
from data_loader import create_demo_dataset
from models.ecg_cnn import get_optimal_model, compile_model
from utils.metrics import print_metrics

# 创建数据
(X_train, y_train), (X_test, y_test) = create_demo_dataset(
    n_clean=1000, n_noisy=1000
)

# 创建模型
model = get_optimal_model()
model = compile_model(model)

# 训练
history = model.fit(
    X_train, y_train,
    batch_size=10,
    epochs=50,
    validation_split=0.2
)

# 评估
y_pred = (model.predict(X_test) > 0.5).astype(int).flatten()
metrics = print_metrics(y_test, y_pred)

# 保存
model.save('my_model.h5')
```

### 示例2: 信号预处理

```python
import numpy as np
from utils.preprocessing import preprocess_ecg_pipeline
from utils.signal_processing import compute_derivative_ecg

# 假设您有一个ECG信号
ecg_signal = np.random.randn(10000)  # 替换为真实信号

# 预处理（重采样、滤波、分割、归一化）
segments = preprocess_ecg_pipeline(
    ecg_signal, 
    original_fs=1000,  # 原始采样率
    target_fs=360,     # 目标采样率
    segment_duration=5  # 5秒片段
)

# 计算导数ECG
decg_segments = [compute_derivative_ecg(seg) for seg in segments]

print(f"得到 {len(decg_segments)} 个预处理后的片段")
```

### 示例3: 使用训练好的模型

```python
import numpy as np
import tensorflow as tf

# 加载模型
model = tf.keras.models.load_model('best_model.h5')

# 准备单个ECG片段（1800个样本）
ecg_segment = np.random.randn(1800)  # 替换为真实信号

# 预处理（归一化和dECG）
from utils.preprocessing import normalize_signal
from utils.signal_processing import compute_derivative_ecg

ecg_norm = normalize_signal(ecg_segment)
decg = compute_derivative_ecg(ecg_norm)

# 准备输入（添加batch和channel维度）
input_data = decg.reshape(1, 1800, 1)

# 预测
prediction = model.predict(input_data)[0][0]

if prediction > 0.5:
    print(f"⚠️  噪声信号 (置信度: {prediction:.2%})")
else:
    print(f"✅ 干净信号 (置信度: {1-prediction:.2%})")
```

---

## 🎯 性能基准

### 在不同硬件上的表现

| 硬件 | 推理时间 | 吞吐量 |
|-----|---------|--------|
| NVIDIA RTX 3090 | ~2ms | 500 samples/s |
| Intel i7 CPU | ~15ms | 66 samples/s |
| 树莓派4 (4GB) | ~130ms | 7 samples/s |

### 模型大小对比

| 配置 | 参数数量 | 模型大小 |
|-----|---------|----------|
| Small (2C-3D) | ~100K | ~1.4 MB |
| Medium (3C-3D) | ~200K | ~2.0 MB |
| Optimal (4C-4D) | ~240K | ~2.9 MB |
| Large (5C-5D) | ~500K | ~6.0 MB |

---

## 💡 常用命令速查

### 训练

```bash
# 使用演示数据
python train.py --use-demo-data

# 使用真实数据
python train.py --data-path ./data/dataset.pkl

# 自定义配置
python train.py --use-demo-data --model-config medium
```

### 评估

```bash
# 基本评估
python evaluate.py --model-path model.h5 --use-demo-data

# 带性能测试
python evaluate.py --model-path model.h5 --use-demo-data --benchmark

# 阈值对比
python evaluate.py --model-path model.h5 --data-path data.pkl --compare-thresholds
```

### 数据处理

```python
# 加载PhysioNet数据
from data_loader import ECGDataLoader
loader = ECGDataLoader()
signals = loader.load_physionet_database('mitdb')

# 创建演示数据
from data_loader import create_demo_dataset
(X_train, y_train), (X_test, y_test) = create_demo_dataset()

# 保存/加载数据集
loader.save_dataset('dataset.pkl')
loader.load_dataset('dataset.pkl')
```

---

## 🐛 遇到问题？

### 错误1: "No module named 'tensorflow'"
```bash
pip install tensorflow
```

### 错误2: "CUDA out of memory"
减小batch_size或使用CPU：
```bash
python train.py --use-demo-data
# 修改 configs/config.yaml 中的 batch_size: 5
```

### 错误3: "Cannot find model file"
确保模型路径正确：
```bash
ls checkpoints/
# 找到最新的目录，使用其中的 best_model.h5
```

---

## 📚 深入学习

1. **完整文档**: 查看 [README.md](README.md)
2. **论文**: 阅读原始论文了解理论基础
3. **代码**: 浏览 `utils/` 和 `models/` 目录的代码
4. **配置**: 修改 `configs/config.yaml` 尝试不同参数

---

## ✅ 检查清单

完成快速开始后，您应该：

- [x] 成功安装所有依赖
- [x] 训练了第一个模型
- [x] 评估了模型性能
- [x] 理解了基本工作流程
- [x] 知道如何加载和预处理ECG数据
- [x] 能够使用训练好的模型进行预测

---

**恭喜！您已经掌握了ECG质量评估系统的基本使用！** 🎉

接下来，尝试使用真实的ECG数据，或者探索不同的模型配置来优化性能。

有问题？查看 [README.md](README.md) 获取更多帮助！



