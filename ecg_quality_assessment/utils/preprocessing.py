"""
ECG信号预处理模块
实现论文中的预处理步骤：重采样、分割、滤波、归一化
"""

import numpy as np
from scipy import signal
from scipy.interpolate import interp1d


def resample_signal(ecg_signal, original_fs, target_fs):
    """
    重采样ECG信号到目标采样频率
    
    参数:
        ecg_signal: ECG信号数组
        original_fs: 原始采样频率 (Hz)
        target_fs: 目标采样频率 (Hz)
    
    返回:
        重采样后的信号
    """
    if original_fs == target_fs:
        return ecg_signal
    
    # 计算新的样本数
    num_samples = len(ecg_signal)
    duration = num_samples / original_fs
    new_num_samples = int(duration * target_fs)
    
    # 使用线性插值重采样
    original_time = np.linspace(0, duration, num_samples)
    new_time = np.linspace(0, duration, new_num_samples)
    
    interpolator = interp1d(original_time, ecg_signal, kind='linear')
    resampled_signal = interpolator(new_time)
    
    return resampled_signal


def segment_signal(ecg_signal, fs, segment_duration=5, overlap=0):
    """
    将ECG信号分割成固定长度的片段
    
    参数:
        ecg_signal: ECG信号数组
        fs: 采样频率 (Hz)
        segment_duration: 片段长度 (秒)
        overlap: 重叠比例 (0-1)，论文中使用非重叠分割，所以默认为0
    
    返回:
        分割后的信号列表
    """
    segment_samples = int(segment_duration * fs)
    step = int(segment_samples * (1 - overlap))
    
    segments = []
    for start in range(0, len(ecg_signal) - segment_samples + 1, step):
        end = start + segment_samples
        segments.append(ecg_signal[start:end])
    
    return np.array(segments)


def apply_highpass_filter(ecg_signal, fs, cutoff=0.8, order=2, filter_type='cheby2'):
    """
    应用高通滤波器去除基线漂移
    
    参数:
        ecg_signal: ECG信号
        fs: 采样频率
        cutoff: 截止频率 (Hz)
        order: 滤波器阶数
        filter_type: 滤波器类型 ('cheby2', 'butter', 'cheby1')
    
    返回:
        滤波后的信号
    """
    nyquist = fs / 2
    normalized_cutoff = cutoff / nyquist
    
    if filter_type == 'cheby2':
        # Chebyshev Type II 滤波器（论文中使用）
        b, a = signal.cheby2(order, 20, normalized_cutoff, btype='high')
    elif filter_type == 'butter':
        b, a = signal.butter(order, normalized_cutoff, btype='high')
    else:
        raise ValueError(f"不支持的滤波器类型: {filter_type}")
    
    # 前向后向滤波避免相位失真
    filtered_signal = signal.filtfilt(b, a, ecg_signal)
    
    return filtered_signal


def apply_lowpass_filter(ecg_signal, fs, cutoff=40, order=4, filter_type='cheby2'):
    """
    应用低通滤波器去除高频噪声
    
    参数:
        ecg_signal: ECG信号
        fs: 采样频率
        cutoff: 截止频率 (Hz)
        order: 滤波器阶数
        filter_type: 滤波器类型
    
    返回:
        滤波后的信号
    """
    nyquist = fs / 2
    normalized_cutoff = cutoff / nyquist
    
    if filter_type == 'cheby2':
        b, a = signal.cheby2(order, 20, normalized_cutoff, btype='low')
    elif filter_type == 'butter':
        b, a = signal.butter(order, normalized_cutoff, btype='low')
    else:
        raise ValueError(f"不支持的滤波器类型: {filter_type}")
    
    # 前向后向滤波避免相位失真
    filtered_signal = signal.filtfilt(b, a, ecg_signal)
    
    return filtered_signal


def apply_bandpass_filter(ecg_signal, fs, 
                          low_cutoff=0.8, high_cutoff=40,
                          low_order=2, high_order=4,
                          filter_type='cheby2'):
    """
    应用带通滤波器（组合高通和低通）
    
    参数:
        ecg_signal: ECG信号
        fs: 采样频率
        low_cutoff: 高通截止频率
        high_cutoff: 低通截止频率
        low_order: 高通滤波器阶数
        high_order: 低通滤波器阶数
        filter_type: 滤波器类型
    
    返回:
        滤波后的信号
    """
    # 先应用高通滤波
    signal_hp = apply_highpass_filter(ecg_signal, fs, low_cutoff, low_order, filter_type)
    
    # 再应用低通滤波
    signal_bp = apply_lowpass_filter(signal_hp, fs, high_cutoff, high_order, filter_type)
    
    return signal_bp


def normalize_signal(ecg_signal, method='zero_mean'):
    """
    归一化ECG信号
    论文使用的归一化方法：y[n] = (x[n] - μ) / max(|x[n] - μ|)
    
    参数:
        ecg_signal: ECG信号
        method: 归一化方法
            - 'zero_mean': 零均值归一化到[-1, 1] (论文方法)
            - 'minmax': 最小-最大归一化到[0, 1]
            - 'standardize': 标准化 (均值0, 方差1)
    
    返回:
        归一化后的信号
    """
    if method == 'zero_mean':
        # 论文中的方法
        mean_val = np.mean(ecg_signal)
        centered = ecg_signal - mean_val
        max_abs = np.max(np.abs(centered))
        
        if max_abs > 0:
            normalized = centered / max_abs
        else:
            normalized = centered
            
    elif method == 'minmax':
        min_val = np.min(ecg_signal)
        max_val = np.max(ecg_signal)
        
        if max_val > min_val:
            normalized = (ecg_signal - min_val) / (max_val - min_val)
        else:
            normalized = ecg_signal
            
    elif method == 'standardize':
        mean_val = np.mean(ecg_signal)
        std_val = np.std(ecg_signal)
        
        if std_val > 0:
            normalized = (ecg_signal - mean_val) / std_val
        else:
            normalized = ecg_signal - mean_val
            
    else:
        raise ValueError(f"不支持的归一化方法: {method}")
    
    return normalized


def preprocess_ecg_pipeline(ecg_signal, original_fs, target_fs=360,
                            segment_duration=5, apply_filter=True,
                            normalize=True):
    """
    完整的ECG预处理流程
    
    参数:
        ecg_signal: 原始ECG信号
        original_fs: 原始采样频率
        target_fs: 目标采样频率
        segment_duration: 分割片段长度（秒）
        apply_filter: 是否应用滤波
        normalize: 是否归一化
    
    返回:
        处理后的信号片段数组
    """
    # 1. 重采样
    if original_fs != target_fs:
        signal_resampled = resample_signal(ecg_signal, original_fs, target_fs)
    else:
        signal_resampled = ecg_signal
    
    # 2. 滤波
    if apply_filter:
        signal_filtered = apply_bandpass_filter(
            signal_resampled, target_fs,
            low_cutoff=0.8, high_cutoff=40,
            low_order=2, high_order=4,
            filter_type='cheby2'
        )
    else:
        signal_filtered = signal_resampled
    
    # 3. 分割
    segments = segment_signal(signal_filtered, target_fs, segment_duration, overlap=0)
    
    # 4. 归一化每个片段
    if normalize:
        normalized_segments = []
        for seg in segments:
            norm_seg = normalize_signal(seg, method='zero_mean')
            normalized_segments.append(norm_seg)
        segments = np.array(normalized_segments)
    
    return segments


# 批量处理函数
def batch_preprocess_signals(signals, original_fs, target_fs=360,
                             segment_duration=5, apply_filter=True,
                             normalize=True, verbose=True):
    """
    批量预处理多个ECG信号
    
    参数:
        signals: ECG信号列表
        其他参数同preprocess_ecg_pipeline
    
    返回:
        所有处理后的信号片段
    """
    all_segments = []
    
    for i, signal_data in enumerate(signals):
        if verbose and (i + 1) % 10 == 0:
            print(f"已处理 {i + 1}/{len(signals)} 个信号...")
        
        segments = preprocess_ecg_pipeline(
            signal_data, original_fs, target_fs,
            segment_duration, apply_filter, normalize
        )
        all_segments.extend(segments)
    
    return np.array(all_segments)



