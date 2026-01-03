"""
下载PhysioNet ECG数据库
用于ECG信号质量评估项目
"""

import os
import sys
from pathlib import Path

# 检查wfdb是否安装
try:
    import wfdb
except ImportError:
    print("错误: 需要安装wfdb库")
    print("请运行: pip install wfdb")
    sys.exit(1)


def download_database(db_name, target_dir, description):
    """
    下载指定的PhysioNet数据库
    
    参数:
        db_name: 数据库名称
        target_dir: 目标目录
        description: 数据库描述
    """
    print(f"\n{'='*70}")
    print(f"下载: {description}")
    print(f"数据库: {db_name}")
    print(f"目标: {target_dir}")
    print(f"{'='*70}")
    
    try:
        # 创建目录
        os.makedirs(target_dir, exist_ok=True)
        
        # 下载数据库
        print("开始下载... (这可能需要几分钟)")
        wfdb.dl_database(db_name, dl_dir=target_dir)
        
        # 检查下载是否成功
        files = list(Path(target_dir).glob('*'))
        if len(files) > 0:
            print(f"✓ 下载完成！共 {len(files)} 个文件")
            return True
        else:
            print("✗ 下载失败：目录为空")
            return False
            
    except Exception as e:
        print(f"✗ 下载失败: {e}")
        return False


def main():
    """主函数"""
    
    print("\n" + "="*70)
    print("   ECG数据库下载工具")
    print("   用于论文复现: Automatic ECG Signal Quality Assessment")
    print("="*70)
    
    # 数据根目录
    data_dir = Path('./data/raw/')
    data_dir.mkdir(parents=True, exist_ok=True)
    
    # 数据库列表
    databases = [
        {
            'name': 'mitdb',
            'dir': data_dir / 'mitdb',
            'description': 'MIT-BIH Arrhythmia Database (训练用)',
            'size': '约 25 MB',
            'required': True
        },
        {
            'name': 'ptbdb',
            'dir': data_dir / 'ptbdb',
            'description': 'PTB Diagnostic ECG Database (训练用)',
            'size': '约 550 MB',
            'required': True
        },
        {
            'name': 'nstdb',
            'dir': data_dir / 'nstdb',
            'description': 'MIT-BIH Noise Stress Test Database (噪声数据)',
            'size': '约 7 MB',
            'required': True
        },
        {
            'name': 'incartdb',
            'dir': data_dir / 'incartdb',
            'description': 'INCART Database (测试用)',
            'size': '约 77 MB',
            'required': False
        },
    ]
    
    # 显示将要下载的数据库
    print("\n将下载以下数据库:\n")
    for i, db in enumerate(databases, 1):
        status = "必需" if db['required'] else "可选"
        print(f"  {i}. {db['description']}")
        print(f"     大小: {db['size']} | 状态: {status}")
    
    print(f"\n总大小: 约 660 MB (必需) + 77 MB (可选)")
    print(f"保存位置: {data_dir.absolute()}")
    
    # 确认下载
    print("\n" + "="*70)
    response = input("是否继续下载? (y/n): ").lower()
    
    if response != 'y':
        print("已取消下载")
        return
    
    # 开始下载
    print("\n开始下载数据库...")
    success_count = 0
    failed_databases = []
    
    for i, db in enumerate(databases, 1):
        print(f"\n进度: [{i}/{len(databases)}]")
        
        # 检查是否已存在
        if db['dir'].exists() and len(list(db['dir'].glob('*'))) > 0:
            print(f"跳过: {db['description']} (已存在)")
            success_count += 1
            continue
        
        # 下载
        success = download_database(
            db['name'],
            str(db['dir']),
            db['description']
        )
        
        if success:
            success_count += 1
        else:
            failed_databases.append(db['description'])
    
    # 总结
    print("\n" + "="*70)
    print("下载完成！")
    print("="*70)
    print(f"成功: {success_count}/{len(databases)}")
    
    if failed_databases:
        print(f"\n失败的数据库:")
        for db_desc in failed_databases:
            print(f"  - {db_desc}")
        print("\n提示: 您可以稍后重新运行此脚本")
    
    print(f"\n数据保存在: {data_dir.absolute()}")
    
    # 下一步提示
    if success_count >= 3:  # 至少下载了必需的3个数据库
        print("\n" + "="*70)
        print("✓ 必需数据库已下载完成！")
        print("\n下一步:")
        print("  1. 运行数据准备脚本:")
        print("     python prepare_training_data.py")
        print("  2. 或直接开始训练:")
        print("     python train.py --use-demo-data")
        print("="*70)
    else:
        print("\n⚠ 警告: 缺少必需的数据库")
        print("建议重新运行此脚本或手动下载")


if __name__ == '__main__':
    main()



