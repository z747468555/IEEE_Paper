# 🔄 模型保存格式更新说明

## 📋 更新概要

已将模型保存格式从旧的 `.h5` (HDF5) 格式更新为新的 `.keras` 格式。

**更新日期**: 2026-01-02

---

## ❓ 为什么要更新？

### 1. TensorFlow/Keras 官方建议

TensorFlow 2.x 推荐使用新的 `.keras` 格式，旧的 `.h5` 格式已被标记为"遗留格式"：

```
WARNING:absl:You are saving your model as an HDF5 file via `model.save()`.
This file format is considered legacy. We recommend using instead the 
native Keras format, e.g. `model.save('my_model.keras')`.
```

### 2. 修复 Windows 文件权限问题

在 Windows 系统上，旧代码会遇到文件删除错误：

```
PermissionError: [WinError 32] 另一个程序正在使用此文件，进程无法访问。
```

**原因**：
- Windows 对文件锁定更严格
- `.h5` 格式可能没有立即释放文件句柄
- 临时文件删除时文件仍被占用

**解决方案**：
- ✅ 改用 `.keras` 格式
- ✅ 添加延迟确保文件完全释放
- ✅ 添加错误重试机制

---

## 🔧 具体更改

### 更改的文件

| 文件 | 更改内容 | 影响 |
|-----|---------|------|
| `train.py` | `.h5` → `.keras` | 训练时保存的模型 |
| `models/ecg_cnn.py` | 修复临时文件删除 | 模型信息显示 |
| `utils/metrics.py` | 修复临时文件删除 | 模型大小计算 |
| `configs/config.yaml` | 更新默认路径 | 配置文件 |
| `evaluate.py` | 更新参数说明 | 文档 |

---

## 📝 代码更改详情

### 1. train.py

#### ✏️ 更改前

```python
# 保存检查点
checkpoint_path = os.path.join(checkpoint_dir, 'best_model.h5')

# 保存最终模型
final_model_path = checkpoint_dir / 'final_model.h5'
```

#### ✅ 更改后

```python
# 保存检查点
checkpoint_path = os.path.join(checkpoint_dir, 'best_model.keras')

# 保存最终模型（使用新的.keras格式）
final_model_path = checkpoint_dir / 'final_model.keras'
```

---

### 2. models/ecg_cnn.py

#### ✏️ 更改前

```python
# 估算模型大小
import tempfile
import os
with tempfile.NamedTemporaryFile(suffix='.h5', delete=False) as tmp:
    model.save(tmp.name)
    size_kb = os.path.getsize(tmp.name) / 1024
    os.remove(tmp.name)  # ❌ Windows上会出错
```

#### ✅ 更改后

```python
# 估算模型大小
import tempfile
import os
import time

# 使用新的.keras格式，并确保文件正确关闭
with tempfile.NamedTemporaryFile(suffix='.keras', delete=False) as tmp:
    tmp_path = tmp.name

try:
    model.save(tmp_path)
    size_kb = os.path.getsize(tmp_path) / 1024
finally:
    # Windows需要短暂延迟确保文件完全释放
    time.sleep(0.1)
    try:
        os.remove(tmp_path)
    except PermissionError:
        # 如果仍然无法删除，延迟更长时间再试
        time.sleep(0.5)
        try:
            os.remove(tmp_path)
        except:
            pass  # 忽略清理失败（临时文件会被系统自动清理）
```

**关键改进**：
- ✅ 使用 `.keras` 格式
- ✅ 在 `with` 块外保存文件（确保完全关闭）
- ✅ 添加延迟（0.1秒）让 Windows 释放文件
- ✅ 添加重试机制（延迟0.5秒再试）
- ✅ 使用 `try-except` 优雅处理失败

---

### 3. utils/metrics.py

#### ✏️ 更改前

```python
# 保存到临时文件
with tempfile.NamedTemporaryFile(suffix='.h5', delete=False) as tmp_file:
    tmp_path = tmp_file.name

try:
    model.save(tmp_path)
    size_bytes = os.path.getsize(tmp_path)
    size_kb = size_bytes / 1024
    return size_kb
finally:
    if os.path.exists(tmp_path):
        os.remove(tmp_path)  # ❌ Windows上会出错
```

#### ✅ 更改后

```python
# 保存到临时文件（使用新的.keras格式）
with tempfile.NamedTemporaryFile(suffix='.keras', delete=False) as tmp_file:
    tmp_path = tmp_file.name

try:
    model.save(tmp_path)
    size_bytes = os.path.getsize(tmp_path)
    size_kb = size_bytes / 1024
    return size_kb
finally:
    # Windows兼容的文件删除
    if os.path.exists(tmp_path):
        time.sleep(0.1)  # 短暂延迟确保文件完全释放
        try:
            os.remove(tmp_path)
        except PermissionError:
            time.sleep(0.5)
            try:
                os.remove(tmp_path)
            except:
                pass  # 忽略清理失败
```

---

## 🔄 向后兼容性

### ✅ 仍然支持旧的 .h5 模型

**加载模型**时，TensorFlow 会自动识别格式：

```python
import tensorflow as tf

# 自动识别格式（.h5 或 .keras 都可以）
model = tf.keras.models.load_model('best_model.h5')    # ✓ 仍然支持
model = tf.keras.models.load_model('best_model.keras')  # ✓ 新格式
```

**evaluate.py** 已更新参数说明：

```python
parser.add_argument('--model-path', type=str, required=True,
                   help='模型文件路径 (.keras 或 .h5)')  # 两种都支持
```

---

## 📦 迁移指南

### 如果您有旧的 .h5 模型

#### 选项1: 直接使用（推荐）

```bash
# 旧模型仍然可以直接使用
python evaluate.py \
    --model-path checkpoints/old/best_model.h5 \
    --data-path data.pkl
```

**无需转换！** TensorFlow 会自动处理。

---

#### 选项2: 转换为新格式（可选）

如果想统一格式，可以手动转换：

```python
import tensorflow as tf

# 加载旧模型
model = tf.keras.models.load_model('best_model.h5')

# 保存为新格式
model.save('best_model.keras')

print("✓ 转换完成！")
```

或使用命令行脚本：

```bash
python -c "
import tensorflow as tf
model = tf.keras.models.load_model('best_model.h5')
model.save('best_model.keras')
print('✓ 转换完成')
"
```

---

### 批量转换脚本

如果有多个旧模型需要转换：

```python
# convert_models.py
import tensorflow as tf
from pathlib import Path
import sys

def convert_h5_to_keras(h5_path):
    """将.h5模型转换为.keras格式"""
    h5_path = Path(h5_path)
    keras_path = h5_path.with_suffix('.keras')
    
    print(f"正在转换: {h5_path}")
    model = tf.keras.models.load_model(h5_path)
    model.save(keras_path)
    print(f"✓ 已保存到: {keras_path}")
    
    return keras_path

# 批量转换
checkpoint_dir = Path('checkpoints')
for h5_file in checkpoint_dir.rglob('*.h5'):
    try:
        convert_h5_to_keras(h5_file)
    except Exception as e:
        print(f"✗ 转换失败 {h5_file}: {e}")

print("\n转换完成！")
```

使用方法：

```bash
python convert_models.py
```

---

## 🎯 新模型保存位置

从现在开始，训练产生的模型文件：

```
checkpoints/
└── ecg_sqa_decg_cnn_20260102_143022/
    ├── best_model.keras      ← 最佳模型（新格式）
    └── final_model.keras     ← 最终模型（新格式）
```

---

## 📊 格式对比

### .h5 vs .keras

| 特性 | .h5 (旧) | .keras (新) |
|-----|---------|------------|
| 格式名称 | HDF5 | Keras 原生格式 |
| TensorFlow支持 | ✅ 支持（遗留） | ✅ 推荐 |
| 文件大小 | ~2.9 MB | ~2.9 MB（相近） |
| 加载速度 | 正常 | 更快 |
| 兼容性 | 广泛 | TF 2.x+ |
| Windows兼容 | ⚠️ 有时出问题 | ✅ 更好 |
| 官方状态 | 遗留格式 | 推荐格式 |

---

## 🛠️ 故障排除

### Q1: 仍然看到 .h5 警告？

**答**: 检查是否有自定义代码仍在使用 `.h5`：

```bash
# 搜索项目中的.h5引用
grep -r "\.h5" --include="*.py" .
```

---

### Q2: 旧模型无法加载？

**答**: TensorFlow 会自动处理，如果报错：

```python
# 尝试明确指定格式
model = tf.keras.models.load_model('model.h5', compile=False)
model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
```

---

### Q3: 仍然遇到 PermissionError？

**答**: 可能是其他程序占用文件。尝试：

1. 关闭所有查看器/编辑器
2. 重启 Python 进程
3. 检查防病毒软件是否扫描文件

如果问题持续，代码中的重试机制会自动处理。

---

### Q4: 如何检查模型格式？

```python
from pathlib import Path

model_path = Path('best_model.keras')
print(f"文件格式: {model_path.suffix}")
print(f"文件大小: {model_path.stat().st_size / 1024:.2f} KB")

# 加载并验证
import tensorflow as tf
model = tf.keras.models.load_model(model_path)
print(f"✓ 模型加载成功")
model.summary()
```

---

## 📚 相关资源

### TensorFlow 官方文档

- [Save and load models](https://www.tensorflow.org/tutorials/keras/save_and_load)
- [Keras format specification](https://keras.io/guides/serialization_and_saving/)

### 为什么推荐 .keras 格式？

1. **原生支持**: Keras 团队维护的标准格式
2. **更好的兼容性**: 在不同平台上更一致
3. **未来保障**: TensorFlow 3.x 可能移除 HDF5 支持
4. **更快的I/O**: 优化的序列化机制

---

## ✅ 验证更新

运行以下命令验证更新是否成功：

```bash
# 1. 快速测试
python train.py --use-demo-data --demo-size 100

# 检查是否生成 .keras 文件
ls checkpoints/*/best_model.keras

# 2. 验证可以加载
python evaluate.py \
    --model-path checkpoints/最新/best_model.keras \
    --use-demo-data
```

**预期结果**：
- ✅ 无警告信息
- ✅ 无 PermissionError
- ✅ 生成 `.keras` 文件
- ✅ 模型可正常加载和评估

---

## 📝 总结

### 主要改进

1. ✅ **使用现代格式**: `.h5` → `.keras`
2. ✅ **修复Windows问题**: 添加延迟和重试机制
3. ✅ **向后兼容**: 旧模型仍可使用
4. ✅ **消除警告**: 符合TensorFlow最佳实践

### 对用户的影响

- ✅ **无需改变工作流程**: 命令完全相同
- ✅ **自动使用新格式**: 新训练的模型自动为 `.keras`
- ✅ **旧模型仍可用**: 可以继续评估旧的 `.h5` 模型
- ✅ **更稳定**: 在 Windows 上不会出错

### 行动建议

**必须做**：
- ❌ 无！所有更改已自动生效

**建议做**：
- 📖 阅读本文档了解更改
- 🔄 可选：将旧模型转换为新格式（非必需）

**不用做**：
- ❌ 不需要修改现有代码
- ❌ 不需要重新训练模型
- ❌ 不需要转换旧模型（除非想统一格式）

---

**更新完成！** 🎉

如有问题，请参考本文档或查看代码注释。

