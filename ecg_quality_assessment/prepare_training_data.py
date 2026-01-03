"""
准备训练数据
加载、预处理PhysioNet数据库并创建训练数据集
"""

import os
import sys
import argparse
from pathlib import Path

from data_loader import ECGDataLoader
from utils.data_augmentation import load_noise_database, generate_synthetic_noise


def check_data_exists(data_dir):
    """检查数据是否存在"""
    data_dir = Path(data_dir)
    
    required_dbs = ['mitdb', 'ptbdb', 'nstdb']
    missing_dbs = []
    
    for db in required_dbs:
        db_path = data_dir / db
        
        # 检查目录是否存在
        if not db_path.exists():
            print(f"  ✗ {db}: 目录不存在 ({db_path})")
            missing_dbs.append(db)
            continue
        
        # 检查是否有.hea文件（可能在子目录中）
        hea_files = list(db_path.rglob('*.hea'))  # 递归搜索
        
        if len(hea_files) == 0:
            print(f"  ✗ {db}: 目录存在但未找到.hea文件 ({db_path})")
            missing_dbs.append(db)
        else:
            print(f"  ✓ {db}: 找到 {len(hea_files)} 个记录文件")
    
    return missing_dbs


def load_ecg_databases(data_dir, use_full_dataset=True):
    """
    加载ECG数据库
    
    参数:
        data_dir: 数据目录
        use_full_dataset: 是否使用完整数据集（False则只用部分数据快速测试）
    """
    loader = ECGDataLoader(data_dir=data_dir, fs=360)
    
    all_signals = []
    
    # 1. 加载MIT-BIH数据库
    print("\n" + "="*70)
    print("1. 加载MIT-BIH Arrhythmia Database...")
    print("="*70)
    
    try:
        if use_full_dataset:
            mitdb_signals = loader.load_physionet_database('mitdb')
        else:
            # 测试模式：只加载前5条记录
            test_records = [str(i) for i in range(100, 105)]
            mitdb_signals = loader.load_physionet_database('mitdb', test_records)
        
        print(f"✓ 成功加载 {len(mitdb_signals)} 条MIT-BIH记录")
        all_signals.extend(mitdb_signals)
    except Exception as e:
        print(f"✗ 加载MIT-BIH失败: {e}")
    
    # 2. 加载PTB数据库
    print("\n" + "="*70)
    print("2. 加载PTB Diagnostic ECG Database...")
    print("="*70)
    
    try:
        if use_full_dataset:
            ptbdb_signals = loader.load_physionet_database('ptbdb')
        else:
            # 测试模式：只加载前5条记录
            ptb_dir = Path(data_dir) / 'ptbdb'
            test_records = [f.stem for f in list(ptb_dir.glob('*.hea'))[:5]]
            ptbdb_signals = loader.load_physionet_database('ptbdb', test_records)
        
        print(f"✓ 成功加载 {len(ptbdb_signals)} 条PTB记录")
        all_signals.extend(ptbdb_signals)
    except Exception as e:
        print(f"✗ 加载PTB失败: {e}")
    
    if len(all_signals) == 0:
        raise ValueError("没有成功加载任何ECG记录！")
    
    print(f"\n✓ 总共加载了 {len(all_signals)} 条ECG记录")
    
    return loader, all_signals


def load_noise_data(data_dir):
    """加载噪声数据"""
    print("\n" + "="*70)
    print("3. 加载噪声数据...")
    print("="*70)
    
    noise_dir = Path(data_dir) / 'nstdb'
    
    # MIT-BIH NSTDB的噪声记录
    noise_paths = {
        'em': str(noise_dir / 'em'),    # electrode motion
        'bw': str(noise_dir / 'bw'),    # baseline wander
        'ma': str(noise_dir / 'ma'),    # muscle artifact
    }
    
    try:
        noise_signals = load_noise_database(noise_paths, fs=360, segment_duration=5)
        print(f"✓ 成功加载噪声数据")
        return noise_signals
    except Exception as e:
        print(f"⚠ 加载噪声数据失败: {e}")
        print("将使用合成噪声代替...")
        
        # 生成合成噪声
        noise_signals = {
            'ma': generate_synthetic_noise('ma', 1800, num_segments=100),
            'bw': generate_synthetic_noise('bw', 1800, num_segments=100),
            'em': generate_synthetic_noise('em', 1800, num_segments=100),
        }
        print(f"✓ 生成了合成噪声数据")
        return noise_signals


def preprocess_and_create_dataset(loader, signals, noise_signals):
    """预处理信号并创建数据集"""
    
    # 4. 预处理信号
    print("\n" + "="*70)
    print("4. 预处理ECG信号...")
    print("   步骤: 重采样 → 滤波 → 分割 → 归一化 → 计算dECG")
    print("="*70)
    
    clean_segments = loader.preprocess_signals(
        signals,
        apply_decg=True,  # 计算导数ECG
        verbose=True
    )
    
    print(f"\n✓ 得到 {len(clean_segments)} 个预处理后的5秒ECG片段")
    
    # 5. 创建训练和测试数据集
    print("\n" + "="*70)
    print("5. 创建训练和测试数据集...")
    print("   包括数据增强: 添加噪声和微小随机扰动")
    print("="*70)
    
    (X_train, y_train), (X_test, y_test) = loader.create_dataset(
        clean_segments,
        noise_signals_dict=noise_signals,
        train_ratio=0.8,
        use_augmentation=True
    )
    
    return (X_train, y_train), (X_test, y_test)


def main(args):
    """主函数"""
    
    print("\n" + "="*70)
    print("   ECG训练数据准备工具")
    print("   基于论文: Automatic ECG Signal Quality Assessment")
    print("="*70)
    
    data_dir = Path(args.data_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 检查数据是否存在
    if not args.skip_check:
        print("\n检查数据...")
        missing_dbs = check_data_exists(data_dir)
        
        if missing_dbs:
            print(f"\n✗ 缺少以下数据库: {', '.join(missing_dbs)}")
            print("\n可能的解决方案:")
            print("  1. 运行下载脚本: python download_datasets.py")
            print("  2. 检查数据目录路径是否正确")
            print("  3. 如果数据确实存在，使用 --skip-check 跳过检查")
            
            response = input("\n是否继续运行? (y/n): ").lower()
            if response != 'y':
                sys.exit(1)
        else:
            print("\n✓ 数据检查通过")
    else:
        print("\n⚠ 跳过数据检查（使用 --skip-check）")
    
    # 加载ECG数据库
    try:
        loader, signals = load_ecg_databases(
            data_dir, 
            use_full_dataset=not args.quick_test
        )
    except Exception as e:
        print(f"\n✗ 加载数据失败: {e}")
        sys.exit(1)
    
    # 加载噪声数据
    noise_signals = load_noise_data(data_dir)
    
    # 预处理并创建数据集
    try:
        (X_train, y_train), (X_test, y_test) = preprocess_and_create_dataset(
            loader, signals, noise_signals
        )
    except Exception as e:
        print(f"\n✗ 数据预处理失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # 6. 保存数据集
    print("\n" + "="*70)
    print("6. 保存处理好的数据集...")
    print("="*70)
    
    output_path = output_dir / args.output_name
    
    # 检查文件是否已存在
    if output_path.exists() and not args.force_overwrite:
        print(f"\n⚠️  文件已存在: {output_path}")
        
        if args.auto_backup:
            # 自动备份模式
            import shutil
            from datetime import datetime
            backup_name = f"{output_path.stem}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}{output_path.suffix}"
            backup_path = output_path.parent / backup_name
            shutil.copy2(output_path, backup_path)
            print(f"✓ 已备份到: {backup_path}")
            loader.save_dataset(output_path)
        elif args.timestamp:
            # 时间戳模式
            from datetime import datetime
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            new_name = f"{output_path.stem}_{timestamp}{output_path.suffix}"
            output_path = output_path.parent / new_name
            print(f"✓ 使用新文件名: {output_path}")
            loader.save_dataset(output_path)
        else:
            # 交互模式：询问用户
            print("\n请选择操作:")
            print("  [1] 覆盖现有文件")
            print("  [2] 备份后覆盖")
            print("  [3] 保存为带时间戳的新文件")
            print("  [4] 取消")
            
            choice = input("\n请输入选择 (1-4): ").strip()
            
            if choice == '1':
                loader.save_dataset(output_path)
                print("✓ 已覆盖现有文件")
            elif choice == '2':
                import shutil
                from datetime import datetime
                backup_name = f"{output_path.stem}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}{output_path.suffix}"
                backup_path = output_path.parent / backup_name
                shutil.copy2(output_path, backup_path)
                print(f"✓ 已备份到: {backup_path}")
                loader.save_dataset(output_path)
                print("✓ 已保存新数据")
            elif choice == '3':
                from datetime import datetime
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                new_name = f"{output_path.stem}_{timestamp}{output_path.suffix}"
                output_path = output_path.parent / new_name
                loader.save_dataset(output_path)
                print(f"✓ 已保存到: {output_path}")
            else:
                print("已取消保存")
                sys.exit(0)
    else:
        # 文件不存在或强制覆盖
        loader.save_dataset(output_path)
    
    # 获取数据统计
    loader.get_data_statistics(X_train, y_train)
    
    # 完成
    print("\n" + "="*70)
    print("✓ 数据准备完成！")
    print("="*70)
    print(f"\n数据集信息:")
    print(f"  训练集: {len(X_train)} 个样本")
    print(f"  测试集: {len(X_test)} 个样本")
    print(f"  信号形状: {X_train.shape}")
    print(f"\n保存位置: {output_path.absolute()}")
    
    print("\n下一步:")
    print(f"  python train.py --data-path {output_path}")
    print("="*70 + "\n")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='准备ECG训练数据',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 准备完整数据集（交互模式：文件存在时询问）
  python prepare_training_data.py
  
  # 快速测试（只用少量数据）
  python prepare_training_data.py --quick-test
  
  # 使用时间戳保存（推荐：保留所有版本）
  python prepare_training_data.py --timestamp
  
  # 自动备份后覆盖
  python prepare_training_data.py --auto-backup
  
  # 强制覆盖（不询问，用于自动化脚本）
  python prepare_training_data.py --force-overwrite
  
  # 指定输出位置
  python prepare_training_data.py --output-dir ./my_data/ --output-name my_dataset.pkl
        """
    )
    
    parser.add_argument(
        '--data-dir',
        type=str,
        default='./data/raw/',
        help='原始数据目录 (默认: ./data/raw/)'
    )
    
    parser.add_argument(
        '--output-dir',
        type=str,
        default='./data/processed/',
        help='输出目录 (默认: ./data/processed/)'
    )
    
    parser.add_argument(
        '--output-name',
        type=str,
        default='training_dataset.pkl',
        help='输出文件名 (默认: training_dataset.pkl)'
    )
    
    parser.add_argument(
        '--quick-test',
        action='store_true',
        help='快速测试模式（只用少量数据）'
    )
    
    parser.add_argument(
        '--skip-check',
        action='store_true',
        help='跳过数据完整性检查（如果确认数据存在但检查失败时使用）'
    )
    
    parser.add_argument(
        '--force-overwrite',
        action='store_true',
        help='强制覆盖已存在的文件（不询问）'
    )
    
    parser.add_argument(
        '--auto-backup',
        action='store_true',
        help='自动备份已存在的文件后覆盖'
    )
    
    parser.add_argument(
        '--timestamp',
        action='store_true',
        help='使用时间戳保存（保留所有版本）'
    )
    
    args = parser.parse_args()
    
    main(args)

