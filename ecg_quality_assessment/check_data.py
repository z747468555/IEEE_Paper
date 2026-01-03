"""
数据目录诊断工具
帮助检查数据是否正确下载和放置
"""

import sys
from pathlib import Path

def check_directory(data_dir='./data/raw/'):
    """
    检查数据目录结构
    """
    data_dir = Path(data_dir)
    
    print("="*70)
    print("ECG数据目录诊断工具")
    print("="*70)
    print(f"\n检查目录: {data_dir.absolute()}\n")
    
    if not data_dir.exists():
        print(f"✗ 错误: 数据目录不存在!")
        print(f"  路径: {data_dir.absolute()}")
        print(f"\n请创建目录并下载数据:")
        print(f"  mkdir -p {data_dir}")
        print(f"  python download_datasets.py")
        return False
    
    print(f"✓ 数据目录存在\n")
    
    # 检查各个数据库
    databases = {
        'mitdb': 'MIT-BIH Arrhythmia Database',
        'ptbdb': 'PTB Diagnostic ECG Database',
        'nstdb': 'MIT-BIH Noise Stress Test Database',
        'incartdb': 'INCART Database (可选)'
    }
    
    all_good = True
    
    for db_name, description in databases.items():
        print(f"{'='*70}")
        print(f"检查: {description} ({db_name})")
        print(f"{'='*70}")
        
        db_path = data_dir / db_name
        
        # 检查目录
        if not db_path.exists():
            print(f"✗ 目录不存在: {db_path}")
            all_good = False
            continue
        
        print(f"✓ 目录存在: {db_path}")
        
        # 统计文件（排除old文件）
        all_hea_files = list(db_path.rglob('*.hea'))
        all_dat_files = list(db_path.rglob('*.dat'))
        all_atr_files = list(db_path.rglob('*.atr'))
        
        # 过滤掉包含"old"的文件
        hea_files = [f for f in all_hea_files if 'old' not in str(f).lower()]
        dat_files = [f for f in all_dat_files if 'old' not in str(f).lower()]
        atr_files = [f for f in all_atr_files if 'old' not in str(f).lower()]
        
        old_hea_count = len(all_hea_files) - len(hea_files)
        
        print(f"\n文件统计:")
        print(f"  .hea 文件 (头文件): {len(hea_files)}")
        print(f"  .dat 文件 (数据文件): {len(dat_files)}")
        print(f"  .atr 文件 (标注文件): {len(atr_files)}")
        
        if old_hea_count > 0:
            print(f"  ⚠️  已排除 {old_hea_count} 个'old'标记的文件")
        
        # 显示目录结构（标注old文件）
        print(f"\n目录结构预览:")
        all_files = sorted(db_path.rglob('*'))
        valid_files = [f for f in all_files if f.is_file() and 'old' not in str(f).lower()][:10]
        old_files_sample = [f for f in all_files if f.is_file() and 'old' in str(f).lower()][:3]
        
        for f in valid_files:
            rel_path = f.relative_to(db_path)
            size_kb = f.stat().st_size / 1024
            print(f"  ✓ {rel_path} ({size_kb:.1f} KB)")
        
        if old_files_sample:
            print(f"\n  Old文件示例（已自动排除）:")
            for f in old_files_sample:
                rel_path = f.relative_to(db_path)
                size_kb = f.stat().st_size / 1024
                print(f"  ✗ {rel_path} ({size_kb:.1f} KB) [OLD]")
        
        total_old = len([f for f in all_files if f.is_file() and 'old' in str(f).lower()])
        if total_old > 3:
            print(f"  ... (还有 {total_old - 3} 个old文件)")
        
        if len(valid_files) == 10:
            print(f"  ... (还有更多文件)")
        
        # 判断
        if len(hea_files) == 0:
            print(f"\n✗ 警告: 未找到.hea文件，数据可能不完整")
            all_good = False
        else:
            print(f"\n✓ 数据看起来正常")
        
        print()
    
    # 总结
    print("="*70)
    if all_good:
        print("✓ 所有必需数据库检查通过！")
        print("\n可以运行:")
        print("  python prepare_training_data.py")
    else:
        print("⚠ 部分数据库缺失或不完整")
        print("\n建议:")
        print("  1. 运行下载脚本: python download_datasets.py")
        print("  2. 或使用演示数据: python train.py --use-demo-data")
        print("  3. 如果数据确实存在: python prepare_training_data.py --skip-check")
    print("="*70)
    
    return all_good


def test_wfdb_loading(data_dir='./data/raw/'):
    """
    测试wfdb是否能正确加载数据
    """
    print("\n" + "="*70)
    print("测试wfdb加载")
    print("="*70)
    
    try:
        import wfdb
        print("✓ wfdb库已安装")
    except ImportError:
        print("✗ wfdb库未安装")
        print("  运行: pip install wfdb")
        return False
    
    data_dir = Path(data_dir)
    
    # 测试MIT-BIH
    print("\n测试加载MIT-BIH记录100...")
    try:
        mitdb_path = data_dir / 'mitdb'
        if (mitdb_path / '100.hea').exists():
            record = wfdb.rdrecord(str(mitdb_path / '100'))
            print(f"✓ 成功加载!")
            print(f"  采样率: {record.fs} Hz")
            print(f"  通道数: {record.n_sig}")
            print(f"  样本数: {len(record.p_signal)}")
        else:
            print(f"✗ 文件不存在: {mitdb_path / '100.hea'}")
    except Exception as e:
        print(f"✗ 加载失败: {e}")
    
    # 测试PTB
    print("\n测试加载PTB数据库...")
    try:
        ptbdb_path = data_dir / 'ptbdb'
        all_hea_files = list(ptbdb_path.rglob('*.hea'))
        # 排除old文件
        hea_files = [f for f in all_hea_files if 'old' not in str(f).lower()]
        
        if len(hea_files) > 0:
            test_file = hea_files[0]
            test_record = test_file.stem
            test_dir = test_file.parent
            record = wfdb.rdrecord(str(test_dir / test_record))
            print(f"✓ 成功加载记录: {test_record}")
            print(f"  采样率: {record.fs} Hz")
            print(f"  通道数: {record.n_sig}")
            print(f"  样本数: {len(record.p_signal)}")
            
            old_count = len(all_hea_files) - len(hea_files)
            if old_count > 0:
                print(f"  ℹ️  (已排除 {old_count} 个old文件)")
        else:
            print(f"✗ 未找到PTB数据文件")
    except Exception as e:
        print(f"✗ 加载失败: {e}")
    
    # 测试INCART
    print("\n测试加载INCART数据库...")
    try:
        incartdb_path = data_dir / 'incartdb'
        if incartdb_path.exists():
            all_hea_files = list(incartdb_path.rglob('*.hea'))
            # 排除old文件
            hea_files = [f for f in all_hea_files if 'old' not in str(f).lower()]
            
            if len(hea_files) > 0:
                test_file = hea_files[0]
                test_record = test_file.stem
                test_dir = test_file.parent
                record = wfdb.rdrecord(str(test_dir / test_record))
                print(f"✓ 成功加载记录: {test_record}")
                print(f"  采样率: {record.fs} Hz")
                print(f"  通道数: {record.n_sig}")
                print(f"  样本数: {len(record.p_signal)}")
                
                old_count = len(all_hea_files) - len(hea_files)
                if old_count > 0:
                    print(f"  ⚠️  已排除 {old_count} 个old文件")
                    print(f"  提示: INCART数据库中的old文件不应该被使用")
            else:
                print(f"✗ 未找到INCART数据文件")
        else:
            print(f"ℹ️  INCART数据库未下载（可选）")
    except Exception as e:
        print(f"✗ 加载失败: {e}")
    
    print("="*70)
    return True


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='检查ECG数据目录')
    parser.add_argument(
        '--data-dir',
        type=str,
        default='./data/raw/',
        help='数据目录路径'
    )
    parser.add_argument(
        '--test-loading',
        action='store_true',
        help='测试wfdb加载'
    )
    
    args = parser.parse_args()
    
    # 检查目录
    check_directory(args.data_dir)
    
    # 测试加载
    if args.test_loading:
        test_wfdb_loading(args.data_dir)

