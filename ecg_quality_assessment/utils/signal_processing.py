"""
ECG信号处理模块
实现导数ECG (dECG) 计算和其他信号处理功能
"""

import numpy as np


def compute_derivative_ecg(ecg_signal):
    """
    计算ECG信号的一阶导数 (dECG)
    论文公式: d[n] = y[n+1] - y[n]
    
    导数增强了高频成分（噪声），使CNN更容易识别信号质量
    
    参数:
        ecg_signal: ECG信号数组 (可以是1D或2D)
    
    返回:
        导数ECG信号
    """
    if len(ecg_signal.shape) == 1:
        # 1D信号
        decg = np.diff(ecg_signal, n=1)
        # 为了保持长度一致，在末尾补0
        decg = np.append(decg, 0)
    else:
        # 2D信号 (batch)
        decg = np.diff(ecg_signal, n=1, axis=1)
        # 在末尾补0保持形状
        zeros = np.zeros((decg.shape[0], 1))
        decg = np.concatenate([decg, zeros], axis=1)
    
    return decg


def compute_second_derivative_ecg(ecg_signal):
    """
    计算ECG信号的二阶导数
    
    参数:
        ecg_signal: ECG信号数组
    
    返回:
        二阶导数ECG信号
    """
    first_deriv = compute_derivative_ecg(ecg_signal)
    second_deriv = compute_derivative_ecg(first_deriv)
    
    return second_deriv


def add_noise_to_signal(clean_signal, noise_signal, attenuation_factor=0.5):
    """
    向干净信号添加噪声
    论文公式: NECG = NFECG + a × Xn
    
    参数:
        clean_signal: 干净的ECG信号
        noise_signal: 噪声信号
        attenuation_factor: 衰减因子 (论文使用0.3, 0.6, 0.9)
    
    返回:
        含噪声的ECG信号
    """
    # 确保噪声信号长度匹配
    if len(noise_signal) != len(clean_signal):
        if len(noise_signal) > len(clean_signal):
            noise_signal = noise_signal[:len(clean_signal)]
        else:
            # 循环复制噪声信号
            repeats = int(np.ceil(len(clean_signal) / len(noise_signal)))
            noise_signal = np.tile(noise_signal, repeats)[:len(clean_signal)]
    
    noisy_signal = clean_signal + attenuation_factor * noise_signal
    
    return noisy_signal


def augment_clean_signal(clean_signal, random_noise_factor=0.001):
    """
    增强干净信号（数据增强）
    论文公式: NFECGb = NFECG + b × R1800
    
    参数:
        clean_signal: 干净的ECG信号
        random_noise_factor: 随机噪声因子 (论文使用0.001, 0.002, 0.003, 0.004)
    
    返回:
        增强后的ECG信号
    """
    # 生成随机噪声
    random_noise = np.random.rand(len(clean_signal))
    # 归一化到[-1, 1]
    random_noise = 2 * random_noise - 1
    
    # 添加微小随机噪声
    augmented_signal = clean_signal + random_noise_factor * random_noise
    
    return augmented_signal


def generate_powerline_interference(length, fs=360, frequency=50):
    """
    生成工频干扰信号
    
    参数:
        length: 信号长度（样本数）
        fs: 采样频率
        frequency: 工频频率 (50Hz或60Hz)
    
    返回:
        工频干扰信号
    """
    t = np.arange(length) / fs
    powerline = np.sin(2 * np.pi * frequency * t)
    
    return powerline


def calculate_signal_quality_index(ecg_signal):
    """
    计算简单的信号质量指数（SQI）
    可用于初步评估信号质量
    
    参数:
        ecg_signal: ECG信号
    
    返回:
        质量指数 (0-1，越高越好)
    """
    # 计算信号的统计特征
    signal_std = np.std(ecg_signal)
    signal_range = np.ptp(ecg_signal)  # peak-to-peak
    
    # 简单的质量评分（基于变异系数）
    if signal_range > 0:
        quality = 1 - min(signal_std / signal_range, 1)
    else:
        quality = 0
    
    return quality


def detect_signal_saturation(ecg_signal, threshold=0.95):
    """
    检测信号饱和（信号幅值接近最大值）
    
    参数:
        ecg_signal: ECG信号（归一化后）
        threshold: 饱和阈值
    
    返回:
        是否饱和 (True/False)
    """
    max_val = np.max(np.abs(ecg_signal))
    return max_val >= threshold


def extract_signal_features(ecg_signal):
    """
    提取ECG信号的统计特征
    
    参数:
        ecg_signal: ECG信号
    
    返回:
        特征字典
    """
    features = {
        'mean': np.mean(ecg_signal),
        'std': np.std(ecg_signal),
        'variance': np.var(ecg_signal),
        'min': np.min(ecg_signal),
        'max': np.max(ecg_signal),
        'range': np.ptp(ecg_signal),
        'median': np.median(ecg_signal),
        'rms': np.sqrt(np.mean(ecg_signal**2)),
        'kurtosis': calculate_kurtosis(ecg_signal),
        'skewness': calculate_skewness(ecg_signal),
    }
    
    return features


def calculate_kurtosis(signal):
    """计算峰度"""
    mean = np.mean(signal)
    std = np.std(signal)
    if std == 0:
        return 0
    return np.mean(((signal - mean) / std) ** 4) - 3


def calculate_skewness(signal):
    """计算偏度"""
    mean = np.mean(signal)
    std = np.std(signal)
    if std == 0:
        return 0
    return np.mean(((signal - mean) / std) ** 3)


# 批量处理函数
def batch_compute_derivative(signals):
    """
    批量计算dECG
    
    参数:
        signals: ECG信号数组 (n_samples, signal_length)
    
    返回:
        dECG信号数组
    """
    if len(signals.shape) == 2:
        return np.array([compute_derivative_ecg(sig) for sig in signals])
    else:
        return compute_derivative_ecg(signals)


def visualize_signal_comparison(clean_signal, noisy_signal, decg_signal=None,
                                fs=360, title="ECG Signal Comparison"):
    """
    可视化信号对比（需要matplotlib）
    
    参数:
        clean_signal: 干净信号
        noisy_signal: 噪声信号
        decg_signal: 导数信号（可选）
        fs: 采样频率
        title: 图表标题
    """
    try:
        import matplotlib.pyplot as plt
        
        time = np.arange(len(clean_signal)) / fs
        
        if decg_signal is not None:
            fig, axes = plt.subplots(3, 1, figsize=(12, 9))
            
            axes[0].plot(time, clean_signal)
            axes[0].set_title('干净的ECG信号')
            axes[0].set_ylabel('幅值')
            axes[0].grid(True)
            
            axes[1].plot(time, noisy_signal)
            axes[1].set_title('含噪声的ECG信号')
            axes[1].set_ylabel('幅值')
            axes[1].grid(True)
            
            axes[2].plot(time, decg_signal)
            axes[2].set_title('导数ECG (dECG)')
            axes[2].set_xlabel('时间 (秒)')
            axes[2].set_ylabel('幅值')
            axes[2].grid(True)
        else:
            fig, axes = plt.subplots(2, 1, figsize=(12, 6))
            
            axes[0].plot(time, clean_signal)
            axes[0].set_title('干净的ECG信号')
            axes[0].set_ylabel('幅值')
            axes[0].grid(True)
            
            axes[1].plot(time, noisy_signal)
            axes[1].set_title('含噪声的ECG信号')
            axes[1].set_xlabel('时间 (秒)')
            axes[1].set_ylabel('幅值')
            axes[1].grid(True)
        
        plt.suptitle(title)
        plt.tight_layout()
        plt.show()
        
    except ImportError:
        print("需要安装matplotlib来可视化信号")



