# 🎯 常见工作流程示例

## 场景示例：如何使用数据管理功能

### 场景1: 第一次准备数据

**情况**：首次运行，没有已存在的数据文件

```bash
# 直接运行即可
python prepare_training_data.py

# 结果：生成 ./data/processed/training_dataset.pkl
```

**预期输出**：
```
======================================================================
   ECG训练数据准备工具
======================================================================

检查数据...
✓ 数据检查通过

加载 MIT-BIH Arrhythmia Database...
✓ 成功加载 48 条MIT-BIH记录

...

✓ 数据准备完成！

数据集信息:
  训练集: 96240 个样本
  测试集: 24059 个样本

保存位置: D:\...\data\processed\training_dataset.pkl
```

---

### 场景2: 调整参数，想保留旧数据对比

**情况**：已有数据，想尝试不同参数并对比效果

```bash
# 第一次：基线版本
python prepare_training_data.py
# 生成: training_dataset.pkl

# 第二次：使用时间戳保留对比
python prepare_training_data.py --timestamp
# 生成: training_dataset_20260102_143022.pkl

# 第三次：再次调整参数
python prepare_training_data.py --timestamp
# 生成: training_dataset_20260102_153045.pkl
```

**对比训练效果**：
```bash
# 训练基线版本
python train.py --data-path ./data/processed/training_dataset.pkl

# 训练优化版本1
python train.py --data-path ./data/processed/training_dataset_20260102_143022.pkl

# 训练优化版本2
python train.py --data-path ./data/processed/training_dataset_20260102_153045.pkl

# 对比结果，选择最优版本
```

---

### 场景3: 文件已存在，运行时询问

**情况**：数据文件已存在，使用默认模式

```bash
python prepare_training_data.py
```

**交互过程**：
```
...
⚠️  文件已存在: ./data/processed/training_dataset.pkl

请选择操作:
  [1] 覆盖现有文件
  [2] 备份后覆盖
  [3] 保存为带时间戳的新文件
  [4] 取消

请输入选择 (1-4): 3

✓ 已保存到: ./data/processed/training_dataset_20260102_143022.pkl
```

---

### 场景4: 快速调试，不关心旧数据

**情况**：测试代码，快速迭代

```bash
# 快速测试 + 强制覆盖
python prepare_training_data.py --quick-test --force-overwrite

# 直接覆盖，不询问
```

**适用于**：
- 测试新功能
- 调试代码
- 验证流程

---

### 场景5: 自动化脚本/批处理

**情况**：在脚本中自动运行，不能等待用户输入

```bash
#!/bin/bash
# experiment.sh - 批量实验脚本

# 实验1: 基线
python prepare_training_data.py --timestamp --output-name exp1_baseline.pkl
python train.py --data-path ./data/processed/exp1_baseline*.pkl

# 实验2: 优化参数
python prepare_training_data.py --timestamp --output-name exp2_optimized.pkl
python train.py --data-path ./data/processed/exp2_optimized*.pkl

# 实验3: 不同数据源
python prepare_training_data.py --timestamp --output-name exp3_mitdb_only.pkl
python train.py --data-path ./data/processed/exp3_mitdb_only*.pkl
```

---

### 场景6: 定期更新数据，需要备份

**情况**：定期重新准备数据，但要保留上一版本

```bash
# 自动备份模式
python prepare_training_data.py --auto-backup
```

**结果**：
```
✓ 已备份到: training_dataset_backup_20260102_143022.pkl
✓ 已保存新数据到: training_dataset.pkl
```

**每次运行都会**：
1. 备份旧的 `training_dataset.pkl` 为 `training_dataset_backup_TIMESTAMP.pkl`
2. 保存新数据为 `training_dataset.pkl`

---

### 场景7: 多人协作，需要版本管理

**情况**：团队协作，需要清晰的版本记录

```bash
# 创建版本化的数据集
python prepare_training_data.py --output-name dataset_v1.0_baseline.pkl
python prepare_training_data.py --output-name dataset_v1.1_filtered.pkl
python prepare_training_data.py --output-name dataset_v2.0_augmented.pkl

# 记录元信息
cat > datasets_log.txt << EOF
dataset_v1.0_baseline.pkl
  - Date: 2026-01-02
  - Clean: 72,763
  - Noisy: 77,610
  - Features: Basic preprocessing only
  - Notes: Baseline for comparison

dataset_v1.1_filtered.pkl
  - Date: 2026-01-02
  - Clean: 72,763
  - Noisy: 77,610
  - Features: Added noise filtering
  - Notes: 5% accuracy improvement

dataset_v2.0_augmented.pkl
  - Date: 2026-01-03
  - Clean: 145,526
  - Noisy: 155,220
  - Features: Enhanced augmentation
  - Notes: Final production version
EOF
```

---

### 场景8: 磁盘空间有限

**情况**：保留最新版本，定期清理旧文件

```bash
# 使用自动备份（只保留2个版本）
python prepare_training_data.py --auto-backup

# 或定期清理旧时间戳文件
# 只保留最新3个
ls -t ./data/processed/training_dataset*.pkl | tail -n +4 | xargs rm -f

# 压缩归档旧数据
tar -czf archive_202601.tar.gz ./data/processed/training_dataset_202601*.pkl
rm ./data/processed/training_dataset_202601*.pkl
```

---

## 🎓 最佳实践总结

### 推荐的工作流程

#### 研究/实验阶段
```bash
# 1. 生成基线数据
python prepare_training_data.py --output-name baseline.pkl

# 2. 尝试不同配置（使用时间戳）
python prepare_training_data.py --timestamp  # 配置A
python prepare_training_data.py --timestamp  # 配置B
python prepare_training_data.py --timestamp  # 配置C

# 3. 对比结果，选择最优

# 4. 保存最优版本
cp training_dataset_BEST_TIMESTAMP.pkl final_dataset.pkl
```

#### 生产/部署阶段
```bash
# 定期更新数据（自动备份）
python prepare_training_data.py --auto-backup

# 或使用固定命名
python prepare_training_data.py --output-name production_dataset.pkl --force-overwrite
```

#### 快速开发阶段
```bash
# 快速迭代（不保留历史）
python prepare_training_data.py --quick-test --force-overwrite
```

---

## 🛡️ 数据安全建议

### ✅ 推荐做法

1. **重要实验使用时间戳**
   ```bash
   python prepare_training_data.py --timestamp
   ```

2. **定期备份到其他位置**
   ```bash
   cp ./data/processed/final_dataset.pkl ~/backup/
   ```

3. **清晰的命名和文档**
   ```bash
   # 好的命名
   dataset_v1.0_baseline.pkl
   dataset_v2.0_filtered_augmented.pkl
   
   # 不好的命名
   data.pkl
   test.pkl
   ```

4. **保留元信息**
   ```bash
   # 为每个数据集创建说明文件
   echo "Created: 2026-01-02, Samples: 120299, Notes: Final version" > dataset_v2.0.txt
   ```

### ❌ 避免的做法

1. **不备份就用 `--force-overwrite`**
   ```bash
   # 危险！可能丢失2小时工作
   python prepare_training_data.py --force-overwrite
   ```

2. **磁盘空间不足时继续**
   ```bash
   # 先检查空间
   df -h
   # 确保有至少 10 GB
   ```

3. **在循环中使用交互模式**
   ```bash
   # 错误：会卡住等待输入
   for i in {1..10}; do
       python prepare_training_data.py  # ❌
   done
   
   # 正确
   for i in {1..10}; do
       python prepare_training_data.py --timestamp  # ✅
   done
   ```

---

## 📋 命令速查卡

打印或保存这个表格作为快速参考：

```
┌─────────────────────────────────────────────────────────────────┐
│              ECG 数据准备命令速查                                │
├─────────────────────────────────────────────────────────────────┤
│ 场景                        │ 命令                               │
├────────────────────────────┼───────────────────────────────────┤
│ 首次生成                    │ python prepare_training_data.py   │
│ 保留所有版本（推荐）         │ ... --timestamp                   │
│ 自动备份                    │ ... --auto-backup                 │
│ 强制覆盖                    │ ... --force-overwrite             │
│ 快速测试                    │ ... --quick-test                  │
│ 自定义文件名                 │ ... --output-name my_data.pkl     │
│ 自定义目录                   │ ... --output-dir ./my_dir/        │
└─────────────────────────────────────────────────────────────────┘
```

---

**选择适合您的工作流程，保护您的数据！** 🎯



