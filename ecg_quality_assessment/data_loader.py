"""
ECG数据加载器
用于加载、预处理和管理ECG数据集
"""

import numpy as np
import os
from pathlib import Path
import pickle

from utils.preprocessing import preprocess_ecg_pipeline
from utils.signal_processing import compute_derivative_ecg
from utils.data_augmentation import ECGDataAugmenter, generate_synthetic_noise


class ECGDataLoader:
    """
    ECG数据加载器
    支持加载PhysioNet数据库（MIT-BIH, PTB, INCART, PCCC2011等）
    """
    
    def __init__(self, data_dir='./data/', fs=360, segment_duration=5):
        """
        初始化数据加载器
        
        参数:
            data_dir: 数据目录
            fs: 采样频率
            segment_duration: 信号片段长度（秒）
        """
        self.data_dir = Path(data_dir)
        self.fs = fs
        self.segment_duration = segment_duration
        self.segment_samples = int(fs * segment_duration)
        
        # 数据缓存
        self.train_data = None
        self.test_data = None
    
    def load_physionet_database(self, database_name, record_list=None, exclude_old=True):
        """
        加载PhysioNet数据库
        
        参数:
            database_name: 数据库名称 ('mitdb', 'ptbdb', 'incartdb', etc.)
            record_list: 记录列表（可选）
            exclude_old: 是否排除"old"标记的旧数据（默认True）
        
        返回:
            ECG信号列表
        """
        try:
            import wfdb
            
            signals = []
            
            if record_list is None:
                # 获取数据库中所有记录（递归搜索，包括子目录）
                db_dir = self.data_dir / database_name
                
                # 递归查找所有.hea文件
                all_hea_files = list(db_dir.rglob('*.hea'))
                
                # 过滤：排除old目录和包含"old"的文件
                filtered_hea_files = []
                excluded_count = 0
                
                for hea_file in all_hea_files:
                    # 检查路径中是否包含"old"
                    path_str = str(hea_file).lower()
                    if exclude_old and 'old' in path_str:
                        excluded_count += 1
                        continue
                    filtered_hea_files.append(hea_file)
                
                if excluded_count > 0:
                    print(f"  已排除 {excluded_count} 个'old'标记的文件")
                
                # 构建记录列表（相对路径）
                record_list = []
                for hea_file in filtered_hea_files:
                    # 获取相对于数据库目录的路径
                    rel_path = hea_file.relative_to(db_dir)
                    record_path = str(rel_path.parent / rel_path.stem) if rel_path.parent != Path('.') else rel_path.stem
                    record_list.append(record_path)
            
            print(f"加载 {database_name} 数据库...")
            print(f"  找到 {len(record_list)} 条记录")
            
            for i, record_name in enumerate(record_list):
                try:
                    # 构建完整路径
                    record_path = str(self.data_dir / database_name / record_name)
                    record = wfdb.rdrecord(record_path)
                    
                    # 获取ECG信号（第一个通道）
                    ecg_signal = record.p_signal[:, 0]
                    signals.append({
                        'signal': ecg_signal,
                        'fs': record.fs,
                        'record_name': record_name
                    })
                    
                    if (i + 1) % 10 == 0:
                        print(f"  已加载 {i + 1}/{len(record_list)} 条记录")
                
                except Exception as e:
                    print(f"  ⚠ 跳过记录 {record_name}: {e}")
            
            print(f"✓ 成功加载 {len(signals)} 条ECG记录\n")
            return signals
            
        except ImportError:
            print("需要安装 wfdb 库: pip install wfdb")
            return []
    
    def load_from_files(self, file_paths, file_format='npy'):
        """
        从文件加载ECG信号
        
        参数:
            file_paths: 文件路径列表
            file_format: 文件格式 ('npy', 'mat', 'csv')
        
        返回:
            信号列表
        """
        signals = []
        
        for file_path in file_paths:
            try:
                if file_format == 'npy':
                    signal = np.load(file_path)
                elif file_format == 'mat':
                    import scipy.io
                    data = scipy.io.loadmat(file_path)
                    signal = data['ecg']  # 假设变量名为'ecg'
                elif file_format == 'csv':
                    signal = np.loadtxt(file_path, delimiter=',')
                else:
                    raise ValueError(f"不支持的文件格式: {file_format}")
                
                signals.append(signal)
                
            except Exception as e:
                print(f"加载文件 {file_path} 时出错: {e}")
        
        return signals
    
    def preprocess_signals(self, signals, apply_decg=True, verbose=True):
        """
        预处理信号列表
        
        参数:
            signals: 信号列表（字典格式，包含'signal'和'fs'）
            apply_decg: 是否计算导数ECG
            verbose: 是否显示进度
        
        返回:
            处理后的信号数组
        """
        all_segments = []
        
        if verbose:
            print("开始预处理ECG信号...")
        
        for i, sig_data in enumerate(signals):
            signal = sig_data['signal']
            original_fs = sig_data.get('fs', self.fs)
            
            # 预处理流程
            segments = preprocess_ecg_pipeline(
                signal, original_fs, self.fs,
                self.segment_duration,
                apply_filter=True,
                normalize=True
            )
            
            all_segments.extend(segments)
            
            if verbose and (i + 1) % 10 == 0:
                print(f"已处理 {i + 1}/{len(signals)} 个信号")
        
        all_segments = np.array(all_segments)
        
        # 计算导数ECG
        if apply_decg:
            if verbose:
                print("计算导数ECG (dECG)...")
            all_segments = np.array([compute_derivative_ecg(seg) for seg in all_segments])
        
        if verbose:
            print(f"预处理完成！共得到 {len(all_segments)} 个片段\n")
        
        return all_segments
    
    def create_dataset(self, clean_signals, noise_signals_dict=None,
                      train_ratio=0.8, use_augmentation=True):
        """
        创建训练和测试数据集
        
        参数:
            clean_signals: 干净信号数组
            noise_signals_dict: 噪声信号字典 {'ma': [...], 'bw': [...], 'em': [...]}
            train_ratio: 训练集比例
            use_augmentation: 是否使用数据增强
        
        返回:
            (X_train, y_train), (X_test, y_test)
        """
        print("创建数据集...")
        
        # 如果没有提供噪声信号，生成合成噪声
        if noise_signals_dict is None:
            print("生成合成噪声信号...")
            noise_signals_dict = {
                'ma': generate_synthetic_noise('ma', self.segment_samples, 100),
                'bw': generate_synthetic_noise('bw', self.segment_samples, 100),
                'em': generate_synthetic_noise('em', self.segment_samples, 100),
            }
        
        # 数据增强
        if use_augmentation:
            augmenter = ECGDataAugmenter(fs=self.fs)
            X, y = augmenter.create_balanced_dataset(
                clean_signals, noise_signals_dict,
                balance=True
            )
        else:
            X = clean_signals
            y = np.zeros(len(clean_signals))
        
        # 划分训练和测试集
        n_train = int(len(X) * train_ratio)
        indices = np.random.permutation(len(X))
        
        train_indices = indices[:n_train]
        test_indices = indices[n_train:]
        
        X_train, y_train = X[train_indices], y[train_indices]
        X_test, y_test = X[test_indices], y[test_indices]
        
        # 添加通道维度（用于CNN输入）
        X_train = np.expand_dims(X_train, axis=-1)
        X_test = np.expand_dims(X_test, axis=-1)
        
        print(f"\n数据集创建完成:")
        print(f"训练集: {len(X_train)} 个样本 (干净: {np.sum(y_train==0)}, 噪声: {np.sum(y_train==1)})")
        print(f"测试集: {len(X_test)} 个样本 (干净: {np.sum(y_test==0)}, 噪声: {np.sum(y_test==1)})")
        print()
        
        self.train_data = (X_train, y_train)
        self.test_data = (X_test, y_test)
        
        return (X_train, y_train), (X_test, y_test)
    
    def save_dataset(self, save_path, train_data=None, test_data=None):
        """
        保存数据集到文件
        
        参数:
            save_path: 保存路径
            train_data: 训练数据（可选，使用缓存的）
            test_data: 测试数据（可选，使用缓存的）
        """
        if train_data is None:
            train_data = self.train_data
        if test_data is None:
            test_data = self.test_data
        
        if train_data is None or test_data is None:
            raise ValueError("没有可保存的数据")
        
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        data_dict = {
            'X_train': train_data[0],
            'y_train': train_data[1],
            'X_test': test_data[0],
            'y_test': test_data[1],
            'fs': self.fs,
            'segment_duration': self.segment_duration
        }
        
        with open(save_path, 'wb') as f:
            pickle.dump(data_dict, f)
        
        print(f"数据集已保存到: {save_path}")
    
    def load_dataset(self, load_path):
        """
        从文件加载数据集
        
        参数:
            load_path: 文件路径
        
        返回:
            (X_train, y_train), (X_test, y_test)
        """
        with open(load_path, 'rb') as f:
            data_dict = pickle.load(f)
        
        X_train = data_dict['X_train']
        y_train = data_dict['y_train']
        X_test = data_dict['X_test']
        y_test = data_dict['y_test']
        
        self.train_data = (X_train, y_train)
        self.test_data = (X_test, y_test)
        
        print(f"数据集已加载: {load_path}")
        print(f"训练集: {len(X_train)} 个样本")
        print(f"测试集: {len(X_test)} 个样本\n")
        
        return (X_train, y_train), (X_test, y_test)
    
    def get_data_statistics(self, X, y):
        """
        获取数据统计信息
        
        参数:
            X: 数据
            y: 标签
        """
        print("数据集统计信息:")
        print(f"  样本数量: {len(X)}")
        print(f"  样本形状: {X.shape}")
        print(f"  干净信号: {np.sum(y==0)} ({np.sum(y==0)/len(y)*100:.2f}%)")
        print(f"  噪声信号: {np.sum(y==1)} ({np.sum(y==1)/len(y)*100:.2f}%)")
        print(f"  信号范围: [{np.min(X):.3f}, {np.max(X):.3f}]")
        print(f"  信号均值: {np.mean(X):.3f}")
        print(f"  信号标准差: {np.std(X):.3f}")
        print()


# 便捷函数
def create_demo_dataset(n_clean=1000, n_noisy=1000, 
                       segment_samples=1800, apply_decg=True):
    """
    创建演示/测试用的合成数据集
    
    参数:
        n_clean: 干净信号数量
        n_noisy: 噪声信号数量
        segment_samples: 每个片段的样本数
        apply_decg: 是否应用导数ECG
    
    返回:
        (X_train, y_train), (X_test, y_test)
    """
    print("创建演示数据集...")
    
    # 生成合成干净信号（模拟ECG）
    clean_signals = []
    for _ in range(n_clean):
        t = np.linspace(0, 5, segment_samples)
        # 简单的QRS模拟
        ecg = np.sin(2 * np.pi * 1.2 * t) + \
              0.3 * np.sin(2 * np.pi * 2.4 * t) + \
              0.1 * np.random.randn(segment_samples)
        clean_signals.append(ecg)
    
    clean_signals = np.array(clean_signals)
    
    # 生成噪声信号字典
    noise_dict = {
        'ma': generate_synthetic_noise('ma', segment_samples, n_noisy//3),
        'bw': generate_synthetic_noise('bw', segment_samples, n_noisy//3),
        'em': generate_synthetic_noise('em', segment_samples, n_noisy//3),
    }
    
    # 创建数据集
    augmenter = ECGDataAugmenter()
    X, y = augmenter.create_balanced_dataset(clean_signals, noise_dict, balance=True)
    
    # 应用dECG
    if apply_decg:
        print("计算导数ECG...")
        X = np.array([compute_derivative_ecg(sig) for sig in X])
    
    # 划分训练和测试集
    n_train = int(len(X) * 0.8)
    indices = np.random.permutation(len(X))
    
    X_train = X[indices[:n_train]]
    y_train = y[indices[:n_train]]
    X_test = X[indices[n_train:]]
    y_test = y[indices[n_train:]]
    
    # 添加通道维度
    X_train = np.expand_dims(X_train, axis=-1)
    X_test = np.expand_dims(X_test, axis=-1)
    
    print(f"演示数据集创建完成:")
    print(f"训练集: {len(X_train)} 个样本")
    print(f"测试集: {len(X_test)} 个样本\n")
    
    return (X_train, y_train), (X_test, y_test)

