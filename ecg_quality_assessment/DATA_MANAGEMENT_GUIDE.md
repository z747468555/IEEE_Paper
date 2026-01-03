# 📦 数据管理指南

## 数据保存策略说明

### ❓ 问题：多次运行会覆盖数据吗？

**简答**：现在**不会无条件覆盖**了！我们提供了多种保护机制。

---

## 🛡️ 数据保护机制

### 1. **交互模式（默认）**

**行为**：文件存在时会询问您

```bash
python prepare_training_data.py
```

**运行示例**：
```
⚠️  文件已存在: ./data/processed/training_dataset.pkl

请选择操作:
  [1] 覆盖现有文件
  [2] 备份后覆盖
  [3] 保存为带时间戳的新文件
  [4] 取消

请输入选择 (1-4): 
```

**适用场景**：
- ✅ 手动运行脚本
- ✅ 需要灵活控制
- ✅ 不确定要不要覆盖

---

### 2. **时间戳模式（推荐）**

**行为**：每次生成都保存新版本

```bash
python prepare_training_data.py --timestamp
```

**结果**：
```
./data/processed/
├── training_dataset_20260102_143022.pkl  ← 第一次
├── training_dataset_20260102_153045.pkl  ← 第二次
└── training_dataset_20260103_091234.pkl  ← 第三次
```

**适用场景**：
- ✅ 对比不同参数的效果
- ✅ 保留完整历史记录
- ✅ 重要的实验数据
- ✅ 论文复现（需要记录每次实验）

**优点**：
- 永不丢失数据
- 可以追踪变化
- 方便对比实验

**缺点**：
- 占用更多磁盘空间
- 需要手动清理旧文件

---

### 3. **自动备份模式**

**行为**：覆盖前自动备份

```bash
python prepare_training_data.py --auto-backup
```

**结果**：
```
✓ 已备份到: training_dataset_backup_20260102_143022.pkl
✓ 已保存新数据到: training_dataset.pkl
```

**适用场景**：
- ✅ 只需保留最近两个版本
- ✅ 磁盘空间有限
- ✅ 主要用最新数据

---

### 4. **强制覆盖模式**

**行为**：不询问直接覆盖

```bash
python prepare_training_data.py --force-overwrite
```

**适用场景**：
- ✅ 自动化脚本
- ✅ CI/CD流程
- ✅ 确定要覆盖时

**⚠️ 警告**：会直接覆盖，无法恢复！

---

## 📊 数据文件大小参考

### 不同数据集的磁盘占用

| 数据集大小 | 文件大小（约） | 生成时间（约） |
|-----------|---------------|---------------|
| 快速测试（100样本） | ~5 MB | 1-2 分钟 |
| 小规模（1000样本） | ~50 MB | 5-10 分钟 |
| 中规模（10000样本） | ~500 MB | 30-60 分钟 |
| **完整数据集（120K样本）** | **~5-6 GB** | **1-2 小时** |

**重要**：完整数据集准备时间长、文件大，强烈建议：
- ✅ 使用 `--timestamp` 保存
- ✅ 或者 `--auto-backup` 备份
- ❌ 避免意外覆盖丢失

---

## 💡 推荐使用策略

### 场景1：第一次生成数据

```bash
# 直接生成，无需考虑覆盖
python prepare_training_data.py
```

---

### 场景2：调整参数重新生成

```bash
# 使用时间戳保存，保留对比
python prepare_training_data.py --timestamp
```

**然后可以对比不同版本**：
```bash
# 使用版本1训练
python train.py --data-path ./data/processed/training_dataset_20260102_143022.pkl

# 使用版本2训练
python train.py --data-path ./data/processed/training_dataset_20260102_153045.pkl
```

---

### 场景3：快速测试/调试

```bash
# 强制覆盖，不询问
python prepare_training_data.py --quick-test --force-overwrite
```

---

### 场景4：论文复现（重要实验）

```bash
# 使用时间戳，记录所有版本
python prepare_training_data.py --timestamp

# 重命名为有意义的名字
mv training_dataset_20260102_143022.pkl dataset_v1_baseline.pkl
mv training_dataset_20260102_153045.pkl dataset_v2_optimized.pkl
```

---

## 🔧 数据管理最佳实践

### 1. **命名规范**

**推荐的命名方式**：
```bash
# 方法1：时间戳（自动）
training_dataset_20260102_143022.pkl

# 方法2：版本号 + 描述
python prepare_training_data.py --output-name dataset_v1.0_baseline.pkl
python prepare_training_data.py --output-name dataset_v2.0_filtered.pkl

# 方法3：参数描述
python prepare_training_data.py --output-name dataset_mitdb_only.pkl
python prepare_training_data.py --output-name dataset_full.pkl
```

---

### 2. **清理旧文件**

当磁盘空间不足时：

```python
# 列出所有数据集文件
import os
from pathlib import Path

data_dir = Path('./data/processed/')
datasets = sorted(data_dir.glob('training_dataset*.pkl'))

print("现有数据集:")
for i, ds in enumerate(datasets, 1):
    size_mb = ds.stat().st_size / (1024 * 1024)
    print(f"  [{i}] {ds.name} ({size_mb:.1f} MB)")

# 删除旧文件（保留最新的3个）
if len(datasets) > 3:
    for old_ds in datasets[:-3]:
        print(f"删除: {old_ds}")
        old_ds.unlink()
```

或使用脚本：

```bash
# 只保留最新的3个数据集
ls -t ./data/processed/training_dataset*.pkl | tail -n +4 | xargs rm
```

---

### 3. **备份重要数据**

对于重要的实验数据：

```bash
# 压缩备份
tar -czf backup_datasets_20260102.tar.gz ./data/processed/

# 或者复制到其他位置
cp ./data/processed/training_dataset_final.pkl ~/backup/
```

---

### 4. **版本控制（高级）**

创建元数据文件记录每个数据集的信息：

```yaml
# datasets_metadata.yaml
datasets:
  - filename: training_dataset_20260102_143022.pkl
    created: 2026-01-02 14:30:22
    size_mb: 5432
    parameters:
      clean_signals: 25376
      noisy_signals: 77610
      augmentation: true
      filter: true
    notes: "基线版本，使用完整NSTDB"
    
  - filename: training_dataset_20260102_153045.pkl
    created: 2026-01-02 15:30:45
    size_mb: 5456
    parameters:
      clean_signals: 25376
      noisy_signals: 77610
      augmentation: true
      filter: true
      noise_factors: [0.3, 0.6, 0.9]
    notes: "优化版本，调整了噪声衰减因子"
```

---

## 🚨 数据安全注意事项

### ⚠️ 避免的操作

1. **在自动化脚本中使用默认模式**
   ```bash
   # ❌ 错误：会等待用户输入
   for param in params:
       python prepare_training_data.py
   ```
   
   ```bash
   # ✅ 正确：使用明确的模式
   for param in params:
       python prepare_training_data.py --timestamp
   ```

2. **不备份就覆盖大文件**
   ```bash
   # ❌ 危险：2小时的工作可能丢失
   python prepare_training_data.py --force-overwrite
   ```
   
   ```bash
   # ✅ 安全：保留备份
   python prepare_training_data.py --auto-backup
   ```

3. **磁盘空间不足时继续运行**
   ```bash
   # 运行前检查空间
   df -h ./data/processed/
   # 确保至少有 10 GB 可用空间
   ```

---

## 📝 快速参考

### 命令速查表

| 场景 | 命令 | 说明 |
|-----|------|------|
| 首次生成 | `python prepare_training_data.py` | 交互模式 |
| 保留所有版本 | `python prepare_training_data.py --timestamp` | 推荐用于实验 |
| 自动备份 | `python prepare_training_data.py --auto-backup` | 保护数据 |
| 快速测试 | `python prepare_training_data.py --quick-test --force-overwrite` | 调试用 |
| 自动化脚本 | `python prepare_training_data.py --timestamp` | CI/CD |

---

### 文件存在时的行为

| 模式 | 文件存在时 | 是否询问 | 是否备份 |
|-----|-----------|---------|---------|
| 默认（交互） | 询问用户 | ✅ | 可选 |
| `--timestamp` | 创建新文件 | ❌ | N/A |
| `--auto-backup` | 自动备份 | ❌ | ✅ |
| `--force-overwrite` | 直接覆盖 | ❌ | ❌ |

---

## 💾 磁盘空间管理

### 估算所需空间

```python
# 计算单个样本大小
sample_size = 1800 * 8 / (1024 * 1024)  # 约 0.014 MB

# 完整数据集
n_samples = 120299
total_size = n_samples * sample_size  # 约 1.6 GB (信号数据)
# 加上元数据和标签，总共约 5-6 GB
```

### 清理策略

```bash
# 查看数据目录大小
du -sh ./data/processed/

# 列出大文件
ls -lh ./data/processed/ | sort -k5 -rh

# 删除除最新外的所有文件
find ./data/processed/ -name "training_dataset*.pkl" -type f -printf '%T@ %p\n' | sort -rn | tail -n +2 | cut -d' ' -f2- | xargs rm
```

---

## ✅ 总结

### 建议使用的策略

1. **论文复现/重要实验**：使用 `--timestamp`
2. **日常开发**：使用默认交互模式或 `--auto-backup`
3. **快速测试**：使用 `--quick-test --force-overwrite`
4. **自动化流程**：使用 `--timestamp` 或 `--force-overwrite`

### 关键原则

✅ **有价值的数据必须备份**  
✅ **使用有意义的文件名**  
✅ **定期清理旧文件**  
✅ **记录数据集元信息**  
✅ **检查磁盘空间**  

---

**保护您的数据，保护您的时间！** 🛡️



