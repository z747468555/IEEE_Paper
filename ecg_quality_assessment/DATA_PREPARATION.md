# 📊 ECG数据集准备指南

本指南详细说明如何获取和导入论文中使用的ECG数据集。

---

## 📚 论文使用的数据集

论文使用了以下PhysioNet数据库：

### 训练数据
1. **MIT-BIH Arrhythmia Database (MIT-BIHA)**
   - 48条记录，2通道，360 Hz
   - 用于训练模型（提供干净的ECG信号）

2. **PTB Diagnostic ECG Database (PTB)**
   - 549条记录，15通道，1000 Hz
   - 用于训练模型（提供干净的ECG信号）

3. **MIT-BIH Noise Stress Test Database (MIT-BIH NSTDB)**
   - 3条30分钟的噪声记录
   - 包含：肌肉伪影(ma)、基线漂移(bw)、电极移动(em)

### 测试数据（Unseen，模型未见过）
4. **INCART 12-lead Arrhythmia Database**
   - 75条记录，12通道，257 Hz
   - 用于评估泛化能力

5. **PhysioNet/Computing in Cardiology Challenge 2011 (PCCC2011)**
   - 1000条记录，12通道，500 Hz
   - 每条10秒

---

## 🚀 方法一：使用wfdb库自动下载（推荐）

### 安装wfdb

```bash
pip install wfdb
```

### 下载数据集

创建一个下载脚本 `download_datasets.py`：

```python
import wfdb
import os

# 创建数据目录
data_dir = './data/raw/'
os.makedirs(data_dir, exist_ok=True)

print("="*70)
print("开始下载ECG数据库...")
print("="*70)

# 1. 下载MIT-BIH Arrhythmia Database
print("\n1. 下载 MIT-BIH Arrhythmia Database...")
try:
    wfdb.dl_database('mitdb', dl_dir=os.path.join(data_dir, 'mitdb'))
    print("✓ MIT-BIH Arrhythmia Database 下载完成")
except Exception as e:
    print(f"✗ 下载失败: {e}")

# 2. 下载PTB Diagnostic ECG Database
print("\n2. 下载 PTB Diagnostic ECG Database...")
try:
    wfdb.dl_database('ptbdb', dl_dir=os.path.join(data_dir, 'ptbdb'))
    print("✓ PTB Database 下载完成")
except Exception as e:
    print(f"✗ 下载失败: {e}")

# 3. 下载MIT-BIH Noise Stress Test Database
print("\n3. 下载 MIT-BIH Noise Stress Test Database...")
try:
    wfdb.dl_database('nstdb', dl_dir=os.path.join(data_dir, 'nstdb'))
    print("✓ Noise Stress Test Database 下载完成")
except Exception as e:
    print(f"✗ 下载失败: {e}")

# 4. 下载INCART Database
print("\n4. 下载 INCART Database...")
try:
    wfdb.dl_database('incartdb', dl_dir=os.path.join(data_dir, 'incartdb'))
    print("✓ INCART Database 下载完成")
except Exception as e:
    print(f"✗ 下载失败: {e}")

print("\n" + "="*70)
print("数据库下载完成！")
print(f"保存位置: {data_dir}")
print("="*70)
```

### 运行下载脚本

```bash
python download_datasets.py
```

**注意**：数据库较大（合计约几GB），下载可能需要一些时间。

---

## 📖 方法二：使用我提供的数据加载器

### 步骤1：确保数据已下载

```python
# 运行上面的下载脚本，或确认数据已存在于 ./data/raw/ 目录
```

### 步骤2：导入训练数据

创建 `prepare_training_data.py`：

```python
from data_loader import ECGDataLoader

# 创建数据加载器
loader = ECGDataLoader(data_dir='./data/raw/', fs=360)

print("="*70)
print("开始加载和预处理ECG数据...")
print("="*70)

# 1. 加载MIT-BIH数据库
print("\n1. 加载MIT-BIH数据库...")
mitdb_signals = loader.load_physionet_database('mitdb')

# 2. 加载PTB数据库
print("\n2. 加载PTB数据库...")
ptbdb_signals = loader.load_physionet_database('ptbdb')

# 3. 合并信号
print("\n3. 合并信号...")
all_signals = mitdb_signals + ptbdb_signals
print(f"总共加载了 {len(all_signals)} 条ECG记录")

# 4. 预处理信号（包括重采样、滤波、分割、归一化、计算dECG）
print("\n4. 预处理信号（这可能需要几分钟）...")
clean_segments = loader.preprocess_signals(
    all_signals, 
    apply_decg=True,  # 计算导数ECG
    verbose=True
)

print(f"\n✓ 得到 {len(clean_segments)} 个干净的5秒ECG片段")

# 5. 加载噪声数据库
print("\n5. 加载噪声数据...")
from utils.data_augmentation import load_noise_database

noise_paths = {
    'ma': './data/raw/nstdb/em',      # muscle artifacts
    'bw': './data/raw/nstdb/bw',      # baseline wander  
    'em': './data/raw/nstdb/ma'       # electrode movement
}

noise_signals = load_noise_database(noise_paths, fs=360)

# 6. 创建训练和测试数据集
print("\n6. 创建训练和测试数据集...")
(X_train, y_train), (X_test, y_test) = loader.create_dataset(
    clean_segments,
    noise_signals_dict=noise_signals,
    train_ratio=0.8,
    use_augmentation=True
)

# 7. 保存数据集
print("\n7. 保存处理好的数据集...")
loader.save_dataset('./data/processed/training_dataset.pkl')

print("\n" + "="*70)
print("数据准备完成！")
print(f"训练集: {len(X_train)} 个样本")
print(f"测试集: {len(X_test)} 个样本")
print("数据保存在: ./data/processed/training_dataset.pkl")
print("="*70)
```

### 运行数据准备脚本

```bash
python prepare_training_data.py
```

---

## 🔬 详细说明

### MIT-BIH数据库结构

```
data/raw/mitdb/
├── 100.hea          # 头文件（包含元数据）
├── 100.dat          # 数据文件
├── 100.atr          # 标注文件
├── 101.hea
├── 101.dat
...
```

### 读取单个记录示例

```python
import wfdb

# 读取MIT-BIH数据库的100号记录
record = wfdb.rdrecord('data/raw/mitdb/100')

# 获取信号数据
ecg_signal = record.p_signal[:, 0]  # 第一个通道
sampling_rate = record.fs            # 采样率

print(f"信号长度: {len(ecg_signal)}")
print(f"采样率: {sampling_rate} Hz")
print(f"通道数: {record.n_sig}")

# 可视化
import matplotlib.pyplot as plt
plt.plot(ecg_signal[:3600])  # 前10秒
plt.title('MIT-BIH Record 100')
plt.xlabel('Samples')
plt.ylabel('Amplitude')
plt.show()
```

### 噪声数据说明

MIT-BIH NSTDB包含3条噪声记录：

```python
# em: electrode motion noise (电极移动噪声)
# bw: baseline wander (基线漂移)
# ma: muscle artifact (肌肉伪影)

# 读取噪声
noise_record = wfdb.rdrecord('data/raw/nstdb/em')
noise_signal = noise_record.p_signal[:, 0]
```

---

## 🎯 完整数据处理流程

### 一步到位的脚本

我已经在项目中提供了完整的脚本，您只需要：

```bash
# 1. 下载数据（首次运行）
python download_datasets.py

# 2. 准备训练数据
python prepare_training_data.py

# 3. 开始训练
python train.py --data-path ./data/processed/training_dataset.pkl
```

---

## 🌐 从PhysioNet网站手动下载

如果自动下载失败，可以手动下载：

### 步骤1: 访问PhysioNet

- MIT-BIH: https://physionet.org/content/mitdb/1.0.0/
- PTB: https://physionet.org/content/ptbdb/1.0.0/
- NSTDB: https://physionet.org/content/nstdb/1.0.0/
- INCART: https://physionet.org/content/incartdb/1.0.0/

### 步骤2: 下载并解压

点击"Files"标签，下载所有文件到相应目录：

```
data/raw/
├── mitdb/
│   ├── 100.hea
│   ├── 100.dat
│   └── ...
├── ptbdb/
│   └── ...
├── nstdb/
│   └── ...
└── incartdb/
    └── ...
```

### 步骤3: 使用数据加载器读取

数据下载后，运行上面的 `prepare_training_data.py` 即可。

---

## 🧪 测试数据是否正确加载

创建 `test_data_loading.py`：

```python
import wfdb
import matplotlib.pyplot as plt

# 测试MIT-BIH数据库
print("测试MIT-BIH数据库加载...")
try:
    record = wfdb.rdrecord('data/raw/mitdb/100')
    print(f"✓ 成功加载记录100")
    print(f"  采样率: {record.fs} Hz")
    print(f"  信号长度: {len(record.p_signal)} 样本")
    print(f"  通道数: {record.n_sig}")
    
    # 可视化前5秒
    signal = record.p_signal[:record.fs*5, 0]
    plt.figure(figsize=(12, 4))
    plt.plot(signal)
    plt.title('MIT-BIH Record 100 - First 5 seconds')
    plt.xlabel('Samples')
    plt.ylabel('Amplitude')
    plt.grid(True)
    plt.savefig('test_ecg_signal.png')
    print(f"  已保存测试图像: test_ecg_signal.png")
    
except Exception as e:
    print(f"✗ 加载失败: {e}")
    print("  请确认数据已正确下载到 data/raw/mitdb/ 目录")

# 测试噪声数据库
print("\n测试噪声数据库加载...")
try:
    noise_record = wfdb.rdrecord('data/raw/nstdb/em')
    print(f"✓ 成功加载噪声记录")
    print(f"  采样率: {noise_record.fs} Hz")
    print(f"  信号长度: {len(noise_record.p_signal)} 样本")
except Exception as e:
    print(f"✗ 加载失败: {e}")
    print("  请确认噪声数据已下载到 data/raw/nstdb/ 目录")
```

```bash
python test_data_loading.py
```

---

## 🔄 数据预处理详解

### 论文中的预处理步骤

1. **重采样** → 统一到360 Hz
2. **分割** → 切成5秒片段（1800个样本）
3. **滤波** → 高通0.8Hz + 低通40Hz（Chebyshev II滤波器）
4. **归一化** → 零均值归一化到[-1, 1]
5. **计算dECG** → 一阶导数

### 在代码中的实现

```python
from utils.preprocessing import preprocess_ecg_pipeline
from utils.signal_processing import compute_derivative_ecg

# 单个信号预处理
ecg_signal = record.p_signal[:, 0]
original_fs = record.fs

# 完整预处理流程
segments = preprocess_ecg_pipeline(
    ecg_signal,
    original_fs=original_fs,
    target_fs=360,
    segment_duration=5,
    apply_filter=True,
    normalize=True
)

# 计算导数ECG
decg_segments = [compute_derivative_ecg(seg) for seg in segments]
```

---

## 📊 数据集统计

### 论文中的数据量

| 数据库 | 用途 | 记录数 | 采样率 | 片段数（约） |
|-------|------|--------|--------|-------------|
| MIT-BIH | 训练（干净） | 48 | 360 Hz | 11,006 |
| PTB | 训练（干净） | 549 | 1000 Hz | 14,370 |
| NSTDB | 噪声源 | 3 | 360 Hz | - |
| 总训练数据 | - | - | - | 120,299 |
| INCART | 测试 | 75 | 257 Hz | 28,800 |
| PCCC2011 | 测试 | 1000 | 500 Hz | 21,178 |

### 数据增强后

- **干净信号**: 72,763个（通过添加微小随机噪声）
- **噪声信号**: 77,610个（通过添加各种噪声）
- **训练集**: 96,240个（80%）
- **测试集**: 24,059个（20%）

---

## ❓ 常见问题

### Q1: 下载太慢怎么办？

**答**: 
1. 使用镜像站点（如果有）
2. 使用下载工具（如wget）
3. 只下载必要的记录

```python
# 只下载部分记录进行测试
records = ['100', '101', '102', '103', '104']
for record in records:
    wfdb.rdrecord(f'mitdb/{record}', pn_dir='mitdb')
```

### Q2: 内存不足怎么办？

**答**: 分批处理数据

```python
# 分批加载和处理
batch_size = 10
for i in range(0, len(record_list), batch_size):
    batch_records = record_list[i:i+batch_size]
    # 处理这一批...
```

### Q3: 没有PhysioNet数据怎么办？

**答**: 使用演示数据

```python
from data_loader import create_demo_dataset

# 创建合成数据进行测试
(X_train, y_train), (X_test, y_test) = create_demo_dataset(
    n_clean=1000,
    n_noisy=1000
)
```

### Q4: 如何验证数据正确性？

**答**: 查看信号统计和可视化

```python
import numpy as np
import matplotlib.pyplot as plt

# 统计信息
print(f"信号形状: {X_train.shape}")
print(f"标签分布: 干净={np.sum(y_train==0)}, 噪声={np.sum(y_train==1)}")
print(f"信号范围: [{X_train.min():.3f}, {X_train.max():.3f}]")

# 可视化样本
fig, axes = plt.subplots(2, 2, figsize=(12, 8))
axes[0, 0].plot(X_train[0].flatten())
axes[0, 0].set_title(f'样本1 (标签: {y_train[0]})')
axes[0, 1].plot(X_train[1].flatten())
axes[0, 1].set_title(f'样本2 (标签: {y_train[1]})')
axes[1, 0].plot(X_train[2].flatten())
axes[1, 0].set_title(f'样本3 (标签: {y_train[2]})')
axes[1, 1].plot(X_train[3].flatten())
axes[1, 1].set_title(f'样本4 (标签: {y_train[3]})')
plt.tight_layout()
plt.show()
```

---

## 📝 总结

数据导入流程：

1. ✅ 安装wfdb库
2. ✅ 下载PhysioNet数据库
3. ✅ 使用数据加载器读取和预处理
4. ✅ 创建训练和测试数据集
5. ✅ 保存处理好的数据
6. ✅ 开始训练模型

**推荐的最简单方式**：

```bash
# 一行命令完成所有数据准备
python download_datasets.py && python prepare_training_data.py
```

然后就可以开始训练了！🎉



