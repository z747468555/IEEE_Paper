"""
清理"old"标记的旧数据
帮助释放磁盘空间并避免混淆
"""

import os
import shutil
from pathlib import Path
import argparse


def find_old_files(data_dir='./data/raw/'):
    """
    查找所有标记为"old"的文件和目录
    """
    data_dir = Path(data_dir)
    
    old_items = {
        'files': [],
        'directories': [],
        'total_size': 0
    }
    
    # 查找所有包含"old"的文件和目录
    for item in data_dir.rglob('*'):
        if 'old' in item.name.lower() or 'old' in str(item.parent).lower():
            if item.is_file():
                size = item.stat().st_size
                old_items['files'].append({
                    'path': item,
                    'size': size
                })
                old_items['total_size'] += size
            elif item.is_dir():
                # 计算目录大小
                dir_size = sum(f.stat().st_size for f in item.rglob('*') if f.is_file())
                old_items['directories'].append({
                    'path': item,
                    'size': dir_size
                })
                old_items['total_size'] += dir_size
    
    return old_items


def display_old_files(old_items):
    """
    显示找到的old文件
    """
    print("\n" + "="*70)
    print("找到的'old'标记的数据")
    print("="*70)
    
    if not old_items['files'] and not old_items['directories']:
        print("✓ 没有找到'old'标记的文件或目录")
        return
    
    # 显示目录
    if old_items['directories']:
        print(f"\n目录 ({len(old_items['directories'])} 个):")
        for item in old_items['directories']:
            size_mb = item['size'] / (1024 * 1024)
            print(f"  📁 {item['path'].relative_to(Path('./data/raw/'))} ({size_mb:.2f} MB)")
    
    # 显示文件
    if old_items['files']:
        print(f"\n文件 ({len(old_items['files'])} 个):")
        for item in old_items['files'][:20]:  # 只显示前20个
            size_kb = item['size'] / 1024
            print(f"  📄 {item['path'].relative_to(Path('./data/raw/'))} ({size_kb:.2f} KB)")
        
        if len(old_items['files']) > 20:
            print(f"  ... (还有 {len(old_items['files']) - 20} 个文件)")
    
    # 总大小
    total_mb = old_items['total_size'] / (1024 * 1024)
    print(f"\n总大小: {total_mb:.2f} MB")
    print("="*70)


def clean_old_files(old_items, dry_run=True):
    """
    清理old文件
    
    参数:
        old_items: 要清理的文件信息
        dry_run: 如果为True，只显示不实际删除
    """
    if not old_items['files'] and not old_items['directories']:
        return
    
    if dry_run:
        print("\n⚠ 预览模式（dry-run）：不会实际删除文件")
        print("使用 --confirm 参数来实际删除")
    else:
        print("\n开始清理...")
    
    deleted_count = 0
    
    # 删除目录
    for item in old_items['directories']:
        if dry_run:
            print(f"  [预览] 将删除目录: {item['path']}")
        else:
            try:
                shutil.rmtree(item['path'])
                print(f"  ✓ 已删除目录: {item['path']}")
                deleted_count += 1
            except Exception as e:
                print(f"  ✗ 删除失败: {item['path']} - {e}")
    
    # 删除文件
    for item in old_items['files']:
        if dry_run:
            print(f"  [预览] 将删除文件: {item['path']}")
        else:
            try:
                item['path'].unlink()
                print(f"  ✓ 已删除文件: {item['path']}")
                deleted_count += 1
            except Exception as e:
                print(f"  ✗ 删除失败: {item['path']} - {e}")
    
    if not dry_run:
        total_mb = old_items['total_size'] / (1024 * 1024)
        print(f"\n✓ 清理完成！释放了 {total_mb:.2f} MB 空间")


def main():
    parser = argparse.ArgumentParser(
        description='清理PhysioNet数据库中的"old"旧数据',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
说明:
  PhysioNet数据库中标记为"old"的数据通常是：
  - 旧版本的数据格式（已被新版本替代）
  - 废弃的记录（不再推荐使用）
  - 备份文件（保留用于兼容性）
  
  这些文件可以安全删除，不会影响训练。

示例:
  # 查看有哪些old文件（不删除）
  python clean_old_data.py
  
  # 实际删除old文件
  python clean_old_data.py --confirm
        """
    )
    
    parser.add_argument(
        '--data-dir',
        type=str,
        default='./data/raw/',
        help='数据目录路径 (默认: ./data/raw/)'
    )
    
    parser.add_argument(
        '--confirm',
        action='store_true',
        help='确认删除（不指定此选项时只预览）'
    )
    
    args = parser.parse_args()
    
    print("="*70)
    print("ECG数据清理工具 - 清理'old'标记的旧数据")
    print("="*70)
    print(f"\n扫描目录: {Path(args.data_dir).absolute()}")
    
    # 查找old文件
    old_items = find_old_files(args.data_dir)
    
    # 显示
    display_old_files(old_items)
    
    # 清理
    if old_items['files'] or old_items['directories']:
        if not args.confirm:
            print("\n提示: 这只是预览，文件不会被删除")
            print("要实际删除，请运行: python clean_old_data.py --confirm")
        else:
            print("\n" + "="*70)
            response = input("确认删除以上文件？(输入 'yes' 继续): ")
            if response.lower() == 'yes':
                clean_old_files(old_items, dry_run=False)
            else:
                print("已取消")
    
    print("\n" + "="*70)


if __name__ == '__main__':
    main()



