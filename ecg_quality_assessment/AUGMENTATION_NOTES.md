# 📊 数据增强策略说明

## 论文 vs 当前实现对比

### ✅ 当前实现符合论文的地方

#### 1. 噪声来源（主要来自数据集）

**论文方法**：
- 使用 **MIT-BIH Noise Stress Test Database (NSTDB)** 的真实噪声记录
- 包含3种噪声类型：
  - `ma` - Muscle artifacts（肌肉伪影）
  - `bw` - Baseline wander（基线漂移）
  - `em` - Electrode movement（电极移动）
- 生成工频干扰：50Hz 和 60Hz

**当前实现**：✅ 完全符合
```python
noise_signals = {
    'ma': [NSTDB噪声记录],
    'bw': [NSTDB噪声记录],
    'em': [NSTDB噪声记录]
}
```

---

#### 2. 噪声信号生成公式

**论文公式**：
```
NECG = NFECG + a × Xn

其中：
- NFECG: 干净的ECG信号（5秒，1800样本）
- a: 衰减因子 (0.3, 0.6, 0.9)
- Xn: 噪声片段（从NSTDB获取）
- NECG: 生成的噪声信号
```

**当前实现**：✅ 完全符合
```python
for attenuation in [0.3, 0.6, 0.9]:
    noisy_sig = add_noise_to_signal(clean_sig, noise_sig, attenuation)
    # add_noise_to_signal实现: clean + attenuation * noise
```

---

#### 3. 干净信号增强

**论文公式**：
```
NFECGb = NFECG + b × R1800

其中：
- NFECG: 干净的ECG信号
- b: 增强因子 (0.001, 0.002, 0.003, 0.004)
- R1800: MATLAB生成的随机信号，归一化到[-1, 1]
- NFECGb: 增强后的干净信号
```

**当前实现**：✅ 完全符合
```python
for factor in [0.001, 0.002, 0.003, 0.004]:
    random_noise = 2 * np.random.rand(1800) - 1  # 归一化到[-1, 1]
    augmented = clean_sig + factor * random_noise
```

---

### ⚠️ 需要注意的地方

#### 1. 噪声数据必须来自NSTDB（不能用合成噪声）

**论文要求**：
> "Baseline wander, muscle artifacts, and electrode movement noise 
> segments from the noise records of the MIT-BIH NSTDB"

**当前实现**：
- ✅ 提供了从NSTDB加载噪声的功能
- ⚠️ 但也提供了合成噪声作为fallback

**建议**：
- 在正式复现时，**必须使用真实NSTDB数据**
- 合成噪声仅用于快速测试，不能用于论文复现

**如何确保使用真实NSTDB**：
```python
# 准备数据时指定NSTDB路径
noise_paths = {
    'ma': './data/raw/nstdb/ma',
    'bw': './data/raw/nstdb/bw',
    'em': './data/raw/nstdb/em'
}
noise_signals = load_noise_database(noise_paths)

# 如果加载失败，报错而不是使用合成噪声
if not noise_signals:
    raise ValueError("必须使用MIT-BIH NSTDB真实噪声数据！")
```

---

#### 2. 噪声信号的后处理

**论文描述**：
> "The noisy ECGs are filtered using high-pass and low-pass 
> Chebyshev filters with cutoff frequencies of 0.8 Hz and 40 Hz"

**意味着**：
1. 生成噪声信号（干净信号 + 噪声）
2. 对噪声信号**再次滤波**
3. 归一化
4. 计算dECG

**当前实现顺序**：
```python
noisy_sig = clean_sig + attenuation * noise  # 1. 添加噪声
noisy_sig = normalize_signal(noisy_sig)      # 2. 归一化
# ⚠️ 缺少：对噪声信号的滤波步骤
```

**建议修改**：
```python
noisy_sig = clean_sig + attenuation * noise
# 添加滤波步骤
noisy_sig = apply_bandpass_filter(noisy_sig, fs=360)
noisy_sig = normalize_signal(noisy_sig)
```

---

#### 3. 数据量对比

**论文数据量**：
- 初始干净信号：11,006 (MIT-BIH) + 14,370 (PTB) = 25,376
- 用于生成噪声的基础信号：995个（500 MIT-BIH + 495 PTB）
- 生成的噪声信号：**77,610** 个
- 增强后的干净信号：**72,763** 个
- 总训练数据：120,299 个（训练集96,240 + 测试集24,059）

**计算验证**：

噪声信号生成：
```
995个干净信号 × 3种噪声类型 × 3个衰减因子 = 8,955
995个干净信号 × 2种工频(50/60Hz) × 3个衰减因子 = 5,970
总计：8,955 + 5,970 = 14,925

但论文说生成了77,610个？
```

**可能的原因**：
1. 论文可能使用了更多基础信号（不只995个）
2. 可能对每种组合生成了多个样本
3. 论文描述可能不够详细

**当前实现**：
- 使用所有干净信号（不只995个）
- 每个信号生成多个噪声版本
- 应该能达到论文的数据量

---

### 🔧 推荐的改进

#### 改进1：添加噪声信号的滤波步骤

修改 `data_augmentation.py`：

```python
def generate_noisy_signals(self, clean_signals, noise_signals, 
                          noise_types=None, apply_filter=True):
    """
    生成噪声ECG信号
    
    参数:
        apply_filter: 是否对生成的噪声信号进行滤波（论文方法）
    """
    from ..utils.preprocessing import apply_bandpass_filter
    
    noisy_signals = []
    
    for clean_sig in clean_signals:
        for noise_type in noise_types:
            for attenuation in self.noise_factors:
                # 1. 添加噪声
                noisy_sig = add_noise_to_signal(clean_sig, noise_sig, attenuation)
                
                # 2. 滤波（论文方法）
                if apply_filter:
                    noisy_sig = apply_bandpass_filter(
                        noisy_sig, self.fs,
                        low_cutoff=0.8, high_cutoff=40
                    )
                
                # 3. 归一化
                noisy_sig = normalize_signal(noisy_sig, method='zero_mean')
                noisy_signals.append(noisy_sig)
    
    return noisy_signals, labels
```

---

#### 改进2：强制使用真实NSTDB数据

修改 `prepare_training_data.py`：

```python
def load_noise_data(data_dir, use_real_nstdb=True):
    """加载噪声数据"""
    noise_dir = Path(data_dir) / 'nstdb'
    
    noise_paths = {
        'em': str(noise_dir / 'em'),
        'bw': str(noise_dir / 'bw'),
        'ma': str(noise_dir / 'ma'),
    }
    
    try:
        noise_signals = load_noise_database(noise_paths, fs=360)
        if not noise_signals:
            raise ValueError("NSTDB数据加载失败")
        return noise_signals
    except Exception as e:
        if use_real_nstdb:
            # 论文复现必须使用真实NSTDB
            raise ValueError(
                "论文复现需要真实MIT-BIH NSTDB数据！\n"
                "请运行: python download_datasets.py\n"
                f"错误: {e}"
            )
        else:
            # 仅用于测试
            print("⚠️  使用合成噪声（不适用于论文复现）")
            return {
                'ma': generate_synthetic_noise('ma', 1800, 100),
                'bw': generate_synthetic_noise('bw', 1800, 100),
                'em': generate_synthetic_noise('em', 1800, 100),
            }
```

---

#### 改进3：添加数据量验证

添加统计信息：

```python
def create_balanced_dataset(self, clean_signals, noise_signals, ...):
    """创建平衡的数据集"""
    
    print("\n数据增强统计:")
    print(f"输入干净信号数量: {len(clean_signals)}")
    
    # 生成噪声信号
    noisy_sigs, noisy_labels = self.generate_noisy_signals(...)
    print(f"生成噪声信号: {len(noisy_sigs)}")
    
    # 增强干净信号
    clean_sigs, clean_labels = self.augment_clean_signals(clean_signals)
    print(f"增强后干净信号: {len(clean_sigs)}")
    
    print(f"\n论文参考数据量:")
    print(f"  噪声信号: 77,610")
    print(f"  干净信号: 72,763")
    print(f"  总计: 150,373")
    
    # 验证
    if abs(len(noisy_sigs) - 77610) > 10000:
        print("⚠️  噪声信号数量与论文差异较大")
    if abs(len(clean_sigs) - 72763) > 10000:
        print("⚠️  干净信号数量与论文差异较大")
```

---

## 📋 总结

### ✅ 符合论文的地方

| 项目 | 论文要求 | 当前实现 | 状态 |
|-----|---------|---------|------|
| 噪声来源 | MIT-BIH NSTDB | ✓ 支持 | ✅ |
| 噪声类型 | ma, bw, em | ✓ 完全一致 | ✅ |
| 工频干扰 | 50Hz, 60Hz | ✓ 完全一致 | ✅ |
| 噪声衰减因子 | 0.3, 0.6, 0.9 | ✓ 完全一致 | ✅ |
| 干净信号增强因子 | 0.001-0.004 | ✓ 完全一致 | ✅ |
| 增强公式 | 论文公式 | ✓ 完全一致 | ✅ |

### ⚠️ 需要改进的地方

| 项目 | 问题 | 建议 |
|-----|------|------|
| 噪声信号滤波 | 缺少后处理滤波步骤 | 添加滤波 |
| Fallback机制 | 可能使用合成噪声 | 强制真实NSTDB |
| 数据量验证 | 未验证数量一致性 | 添加统计 |

### 🎯 论文复现要点

**必须做到**：
1. ✅ 使用真实MIT-BIH NSTDB噪声数据
2. ✅ 使用正确的衰减因子(0.3, 0.6, 0.9)
3. ✅ 使用正确的增强因子(0.001, 0.002, 0.003, 0.004)
4. ⚠️ 对生成的噪声信号进行滤波
5. ⚠️ 验证最终数据量接近论文

**可以灵活的**：
- 数据平衡策略
- 训练/测试分割比例
- 具体使用哪些ECG信号作为基础

---

**结论：当前实现基本符合论文，但建议添加噪声信号的滤波步骤以完全符合论文描述。**



