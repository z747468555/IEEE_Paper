"""
数据增强模块
实现论文中的数据增强策略：生成噪声ECG和增强干净ECG
"""

import numpy as np
from .signal_processing import add_noise_to_signal, augment_clean_signal, generate_powerline_interference
from .preprocessing import normalize_signal, apply_bandpass_filter


class ECGDataAugmenter:
    """
    ECG数据增强器
    根据论文方法生成训练数据
    """
    
    def __init__(self, 
                 noise_attenuation_factors=[0.3, 0.6, 0.9],
                 clean_augmentation_factors=[0.001, 0.002, 0.003, 0.004],
                 fs=360):
        """
        初始化数据增强器
        
        参数:
            noise_attenuation_factors: 噪声衰减因子列表
            clean_augmentation_factors: 干净信号增强因子列表
            fs: 采样频率
        """
        self.noise_factors = noise_attenuation_factors
        self.clean_factors = clean_augmentation_factors
        self.fs = fs
    
    def generate_noisy_signals(self, clean_signals, noise_signals, noise_types=None, 
                              apply_filter=True):
        """
        生成噪声ECG信号
        论文方法：使用不同的噪声类型和衰减因子，并对生成的噪声信号进行滤波
        
        参数:
            clean_signals: 干净ECG信号数组 (n_signals, signal_length)
            noise_signals: 噪声信号字典 {'ma': [...], 'bw': [...], 'em': [...]}
                         ma: muscle artifacts
                         bw: baseline wander
                         em: electrode movement
            noise_types: 要使用的噪声类型列表（默认使用所有）
            apply_filter: 是否对生成的噪声信号进行滤波（论文方法，默认True）
        
        返回:
            noisy_signals: 噪声信号数组
            labels: 标签数组 (1表示噪声)
        """
        if noise_types is None:
            noise_types = list(noise_signals.keys())
        
        noisy_signals = []
        
        for clean_sig in clean_signals:
            for noise_type in noise_types:
                if noise_type not in noise_signals:
                    continue
                
                # 随机选择一个噪声样本
                noise_samples = noise_signals[noise_type]
                noise_idx = np.random.randint(0, len(noise_samples))
                noise_sig = noise_samples[noise_idx]
                
                # 使用不同的衰减因子
                for attenuation in self.noise_factors:
                    # 步骤1: 添加噪声 (NECG = NFECG + a × Xn)
                    noisy_sig = add_noise_to_signal(clean_sig, noise_sig, attenuation)
                    
                    # 步骤2: 滤波（论文方法：对噪声信号进行带通滤波）
                    if apply_filter:
                        noisy_sig = apply_bandpass_filter(
                            noisy_sig, 
                            fs=self.fs,
                            low_cutoff=0.8,   # 高通：去除基线漂移
                            high_cutoff=40,   # 低通：去除高频噪声
                            low_order=2,
                            high_order=4,
                            filter_type='cheby2'
                        )
                    
                    # 步骤3: 归一化
                    noisy_sig = normalize_signal(noisy_sig, method='zero_mean')
                    noisy_signals.append(noisy_sig)
        
        # 添加工频干扰
        for clean_sig in clean_signals:
            # 50Hz和60Hz工频干扰
            for freq in [50, 60]:
                powerline = generate_powerline_interference(len(clean_sig), self.fs, freq)
                for attenuation in self.noise_factors:
                    # 步骤1: 添加工频干扰
                    noisy_sig = add_noise_to_signal(clean_sig, powerline, attenuation)
                    
                    # 步骤2: 滤波（论文方法）
                    if apply_filter:
                        noisy_sig = apply_bandpass_filter(
                            noisy_sig,
                            fs=self.fs,
                            low_cutoff=0.8,
                            high_cutoff=40,
                            low_order=2,
                            high_order=4,
                            filter_type='cheby2'
                        )
                    
                    # 步骤3: 归一化
                    noisy_sig = normalize_signal(noisy_sig, method='zero_mean')
                    noisy_signals.append(noisy_sig)
        
        noisy_signals = np.array(noisy_signals)
        # 标签：1表示噪声信号
        labels = np.ones(len(noisy_signals))
        
        return noisy_signals, labels
    
    def augment_clean_signals(self, clean_signals):
        """
        增强干净ECG信号（数据增强）
        论文方法：添加微小随机噪声
        
        参数:
            clean_signals: 干净ECG信号数组
        
        返回:
            augmented_signals: 增强后的信号数组
            labels: 标签数组 (0表示干净)
        """
        augmented_signals = []
        
        for clean_sig in clean_signals:
            # 原始信号也保留
            augmented_signals.append(clean_sig)
            
            # 使用不同的增强因子
            for factor in self.clean_factors:
                aug_sig = augment_clean_signal(clean_sig, factor)
                # 归一化
                aug_sig = normalize_signal(aug_sig, method='zero_mean')
                augmented_signals.append(aug_sig)
        
        augmented_signals = np.array(augmented_signals)
        # 标签：0表示干净信号
        labels = np.zeros(len(augmented_signals))
        
        return augmented_signals, labels
    
    def create_balanced_dataset(self, clean_signals, noise_signals, 
                               noise_types=None, balance=True, apply_filter=True):
        """
        创建平衡的数据集
        
        参数:
            clean_signals: 干净信号
            noise_signals: 噪声信号字典
            noise_types: 噪声类型
            balance: 是否平衡类别数量
            apply_filter: 是否对噪声信号进行滤波（论文方法，默认True）
        
        返回:
            X: 所有信号
            y: 所有标签
        """
        print("生成噪声信号...")
        noisy_sigs, noisy_labels = self.generate_noisy_signals(
            clean_signals, noise_signals, noise_types, apply_filter=apply_filter
        )
        
        print("增强干净信号...")
        clean_sigs, clean_labels = self.augment_clean_signals(clean_signals)
        
        # 合并
        X = np.concatenate([clean_sigs, noisy_sigs], axis=0)
        y = np.concatenate([clean_labels, noisy_labels], axis=0)
        
        print(f"干净信号数量: {len(clean_sigs)}")
        print(f"噪声信号数量: {len(noisy_sigs)}")
        
        # 如果需要平衡，进行下采样或上采样
        if balance:
            X, y = self._balance_dataset(X, y)
            print(f"平衡后 - 干净: {np.sum(y==0)}, 噪声: {np.sum(y==1)}")
        
        # 打乱数据
        indices = np.random.permutation(len(X))
        X = X[indices]
        y = y[indices]
        
        return X, y
    
    def _balance_dataset(self, X, y):
        """
        平衡数据集（使两类数量相近）
        """
        clean_indices = np.where(y == 0)[0]
        noisy_indices = np.where(y == 1)[0]
        
        n_clean = len(clean_indices)
        n_noisy = len(noisy_indices)
        
        # 使数量相等
        if n_clean > n_noisy:
            # 下采样干净信号
            selected_clean = np.random.choice(clean_indices, n_noisy, replace=False)
            selected_indices = np.concatenate([selected_clean, noisy_indices])
        elif n_noisy > n_clean:
            # 下采样噪声信号
            selected_noisy = np.random.choice(noisy_indices, n_clean, replace=False)
            selected_indices = np.concatenate([clean_indices, selected_noisy])
        else:
            selected_indices = np.arange(len(X))
        
        return X[selected_indices], y[selected_indices]


def load_noise_database(noise_file_paths, fs=360, segment_duration=5):
    """
    加载噪声数据库
    论文使用MIT-BIH Noise Stress Test Database
    
    参数:
        noise_file_paths: 噪声文件路径字典
            {'ma': 'path/to/ma', 'bw': 'path/to/bw', 'em': 'path/to/em'}
        fs: 采样频率
        segment_duration: 片段长度
    
    返回:
        噪声信号字典
    """
    from .preprocessing import segment_signal, normalize_signal
    
    noise_signals = {}
    segment_samples = int(fs * segment_duration)
    
    for noise_type, file_path in noise_file_paths.items():
        try:
            # 这里需要根据实际文件格式加载
            # 假设使用wfdb库加载
            import wfdb
            record = wfdb.rdrecord(file_path)
            noise_data = record.p_signal[:, 0]  # 取第一个通道
            
            # 分割成片段
            segments = segment_signal(noise_data, fs, segment_duration, overlap=0)
            
            # 归一化
            normalized_segments = []
            for seg in segments:
                norm_seg = normalize_signal(seg, method='zero_mean')
                normalized_segments.append(norm_seg)
            
            noise_signals[noise_type] = np.array(normalized_segments)
            print(f"加载 {noise_type} 噪声: {len(normalized_segments)} 个片段")
            
        except Exception as e:
            print(f"加载 {noise_type} 噪声时出错: {e}")
            # 如果加载失败，生成合成噪声
            noise_signals[noise_type] = generate_synthetic_noise(
                noise_type, segment_samples, num_segments=100
            )
    
    return noise_signals


def generate_synthetic_noise(noise_type, length, num_segments=100, fs=360):
    """
    生成合成噪声（用于测试或噪声数据不可用时）
    
    参数:
        noise_type: 噪声类型 ('ma', 'bw', 'em', 'pl')
        length: 每个片段的长度
        num_segments: 生成片段数量
        fs: 采样频率
    
    返回:
        噪声信号数组
    """
    noise_segments = []
    
    for _ in range(num_segments):
        if noise_type == 'ma':  # Muscle Artifacts - 高频
            # 高频随机噪声
            noise = np.random.randn(length) * 0.5
            # 添加高频成分
            from scipy import signal
            b, a = signal.butter(4, 0.4, btype='high')
            noise = signal.filtfilt(b, a, noise)
            
        elif noise_type == 'bw':  # Baseline Wander - 低频
            # 低频正弦波
            t = np.arange(length) / fs
            freq = np.random.uniform(0.1, 0.5)  # 0.1-0.5 Hz
            noise = np.sin(2 * np.pi * freq * t) * np.random.uniform(0.5, 1.0)
            
        elif noise_type == 'em':  # Electrode Movement - 突变
            # 随机突变
            noise = np.zeros(length)
            num_spikes = np.random.randint(1, 5)
            spike_positions = np.random.randint(0, length, num_spikes)
            for pos in spike_positions:
                spike_width = np.random.randint(10, 50)
                end_pos = min(pos + spike_width, length)
                noise[pos:end_pos] = np.random.randn() * 2
            
        elif noise_type == 'pl':  # Powerline - 工频
            noise = generate_powerline_interference(length, fs, frequency=50)
            
        else:
            # 默认白噪声
            noise = np.random.randn(length) * 0.3
        
        # 归一化
        noise = normalize_signal(noise, method='zero_mean')
        noise_segments.append(noise)
    
    return np.array(noise_segments)

