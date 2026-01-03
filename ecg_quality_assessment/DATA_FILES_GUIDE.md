# 📁 ECG数据文件说明

这份指南帮助您理解数据目录中的各种文件，以及哪些是需要的。

---

## 🎯 需要的文件类型

### 基本文件扩展名

| 扩展名 | 说明 | 是否必需 |
|-------|------|---------|
| `.hea` | 头文件（Header），包含元数据 | ✅ **必需** |
| `.dat` | 数据文件，包含实际ECG信号 | ✅ **必需** |
| `.atr` | 标注文件（Annotation），心跳标注等 | ⚠️ 可选（本项目不需要） |
| `.xyz` | 3D向量心电图 | ❌ 不需要 |

### 最小需求

只要有 `.hea` 和 `.dat` 文件就可以运行项目！

---

## 🗑️ 可以删除的文件/目录

### 1. "old" 标记的数据

**识别方式**：
- 文件名包含 "old"，如：`100old.hea`
- 目录名包含 "old"，如：`patient-old/`
- 路径中包含 "old"，如：`data/old-format/`

**为什么可以删除？**
- 这些是**旧版本**的数据格式
- PhysioNet在更新数据时保留了旧版本用于兼容性
- 新代码应该使用新版本的数据

**如何删除？**
```bash
# 查看有哪些old文件
python clean_old_data.py

# 实际删除
python clean_old_data.py --confirm
```

**影响**：✅ 无影响，代码会自动排除这些文件

---

### 2. 重复的文件

有些数据库可能在多个位置有相同的记录。

**识别方式**：
- 相同的记录号在不同目录中出现
- 例如：`100.hea` 同时在根目录和子目录中

**处理方式**：代码会自动去重

---

### 3. README和说明文件

**可以保留但不影响训练**：
- `README`
- `RECORDS`
- `ANNOTATORS`
- `.txt` 说明文件

这些文件很小，可以保留用于参考。

---

## 📊 各数据库文件结构

### MIT-BIH Arrhythmia Database

```
data/raw/mitdb/
├── 100.hea          ← 需要
├── 100.dat          ← 需要
├── 100.atr          ← 可选
├── 101.hea          ← 需要
├── 101.dat          ← 需要
├── ...
├── old/             ← 可以删除
│   └── 100old.hea
└── README           ← 说明文件，可保留
```

**简化后**：只保留 `*.hea` 和 `*.dat`

---

### PTB Diagnostic ECG Database

PTB数据库有**子目录结构**：

```
data/raw/ptbdb/
├── patient001/
│   ├── s0010_re.hea     ← 需要
│   ├── s0010_re.dat     ← 需要
│   └── s0010_re.xyz     ← 不需要（3D向量）
├── patient002/
│   └── ...
├── old-format/          ← 可以删除
│   └── ...
└── RECORDS              ← 记录列表，可保留
```

**注意**：
- PTB数据按患者分组在子目录中
- 每个患者可能有多条记录
- 代码会自动递归搜索所有子目录

---

### MIT-BIH Noise Stress Test Database

```
data/raw/nstdb/
├── em.hea              ← 需要（电极移动噪声）
├── em.dat              ← 需要
├── bw.hea              ← 需要（基线漂移）
├── bw.dat              ← 需要
├── ma.hea              ← 需要（肌肉伪影）
├── ma.dat              ← 需要
└── em_old.hea          ← 可以删除
```

**说明**：只需要3条噪声记录（em, bw, ma）

---

## 🔍 如何检查数据是否正确

### 方法1：运行诊断工具

```bash
python check_data.py
```

会显示：
- ✅ 每个数据库的文件统计
- 📊 目录结构预览
- 🔍 是否有问题

---

### 方法2：手动检查

#### 检查MIT-BIH（应该有48对文件）

```bash
# Windows PowerShell
(Get-ChildItem ./data/raw/mitdb/*.hea).Count

# 应该显示约48（如果有old文件可能更多）
```

#### 检查PTB（应该有数百个文件）

```bash
# 递归统计
(Get-ChildItem ./data/raw/ptbdb/ -Recurse -Filter *.hea).Count

# 应该显示约549（不含old文件）
```

---

## 💡 推荐的清理步骤

### 步骤1：备份（可选但推荐）

如果不确定，先备份：

```bash
# 压缩备份
tar -czf data_backup.tar.gz ./data/raw/
```

### 步骤2：查看要清理的内容

```bash
python clean_old_data.py
```

### 步骤3：清理old文件

```bash
python clean_old_data.py --confirm
```

### 步骤4：验证数据

```bash
python check_data.py --test-loading
```

---

## 📏 磁盘空间参考

### 各数据库大小（不含old文件）

| 数据库 | 原始大小 | 说明 |
|-------|---------|------|
| MIT-BIH | ~25 MB | 48条记录 |
| PTB | ~550 MB | 549条记录 |
| NSTDB | ~7 MB | 3条噪声记录 |
| INCART | ~77 MB | 75条记录（可选） |
| **总计（必需）** | **~582 MB** | 不含INCART |

### 清理old文件可以节省多少空间？

通常可以节省 **10-50 MB**，取决于数据库版本。

---

## ⚙️ 代码自动处理

### 我修改的代码会自动：

✅ **排除old文件**：加载数据时自动跳过包含"old"的文件  
✅ **递归搜索**：自动在子目录中查找数据  
✅ **去重**：避免加载重复的记录  
✅ **错误处理**：跳过损坏的文件并继续  

### 在代码中的实现

```python
# 自动排除old数据
loader = ECGDataLoader()
signals = loader.load_physionet_database(
    'ptbdb', 
    exclude_old=True  # 默认True，自动排除
)
```

---

## 🚨 常见问题

### Q1: 删除old文件后数据还能用吗？

**答**：✅ 完全可以！old文件是旧版本，删除不影响训练。

---

### Q2: 我不确定哪些文件可以删，怎么办？

**答**：运行清理工具预览模式：

```bash
python clean_old_data.py  # 只预览，不删除
```

---

### Q3: 误删了文件怎么办？

**答**：重新下载该数据库：

```bash
python download_datasets.py
```

或从PhysioNet网站手动下载。

---

### Q4: PTB数据库为什么这么大？

**答**：PTB有15个通道的高分辨率数据。我们只用第一个通道，所以处理后的数据会小很多。

---

### Q5: 必须删除old文件吗？

**答**：❌ 不必须。代码会自动排除，但删除可以：
- 节省磁盘空间
- 减少混淆
- 加快目录扫描速度

---

## 📋 快速检查清单

运行以下命令验证数据：

```bash
# 1. 检查数据完整性
python check_data.py

# 2. 查看old文件
python clean_old_data.py

# 3. 测试加载（重要！）
python check_data.py --test-loading

# 4. 如果一切正常，准备数据
python prepare_training_data.py
```

---

## 🎉 总结

### 需要的文件
- ✅ `*.hea` 和 `*.dat` 文件
- ✅ 在所有子目录中（PTB数据库）

### 可以删除
- 🗑️ 包含"old"的文件和目录
- 🗑️ `.xyz` 3D向量文件
- 🗑️ 重复的记录

### 代码自动处理
- ✅ 自动排除old文件
- ✅ 自动递归搜索
- ✅ 自动错误处理

---

**有任何问题？运行诊断工具：**

```bash
python check_data.py --test-loading
```



