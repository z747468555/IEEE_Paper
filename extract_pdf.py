"""
通用PDF文本提取工具
使用PyMuPDF库提取PDF文件中的文本内容
支持单个文件、批量处理和交互式选择

使用方法：
1. 直接运行：python extract_pdf.py （交互式界面）
2. 指定文件：python extract_pdf.py 文件名.pdf
3. 指定输出：python extract_pdf.py 文件名.pdf 输出文件.txt
4. 批量处理：python extract_pdf.py --batch
"""

import fitz  # PyMuPDF
import sys
import os
from pathlib import Path

# 设置Windows控制台UTF-8编码，支持中文和emoji
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


def find_pdf_files(directory="."):
    """
    查找目录中的所有PDF文件
    
    参数:
        directory: 要搜索的目录（默认为当前目录）
    
    返回:
        PDF文件路径列表
    """
    pdf_files = []
    for file in Path(directory).glob("*.pdf"):
        pdf_files.append(str(file))
    return sorted(pdf_files)


def extract_pdf_text(pdf_path, output_path=None, show_page_separator=True):
    """
    从PDF文件中提取文本
    
    参数:
        pdf_path: PDF文件路径
        output_path: 输出文本文件路径（可选，不指定则自动生成）
        show_page_separator: 是否显示页码分隔符（默认True）
    
    返回:
        提取的文本内容，失败返回None
    """
    try:
        # 检查文件是否存在
        if not os.path.exists(pdf_path):
            print(f"❌ 错误：文件不存在 - {pdf_path}")
            return None
        
        # 打开PDF文件
        print(f"\n{'='*70}")
        print(f"📄 正在处理PDF文件: {os.path.basename(pdf_path)}")
        doc = fitz.open(pdf_path)
        print(f"📊 总页数: {len(doc)}")
        print(f"{'='*70}\n")
        
        # 提取所有页面的文本
        full_text = ""
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text()
            
            if show_page_separator:
                full_text += f"\n{'='*60}\n"
                full_text += f"第 {page_num + 1} 页\n"
                full_text += f"{'='*60}\n\n"
            
            full_text += text
            
            # 显示进度
            if (page_num + 1) % 10 == 0 or (page_num + 1) == len(doc):
                progress = (page_num + 1) / len(doc) * 100
                print(f"⏳ 进度: {page_num + 1}/{len(doc)} 页 ({progress:.1f}%)")
        
        doc.close()
        
        # 自动生成输出文件名（如果未指定）
        if output_path is None:
            base_name = os.path.splitext(os.path.basename(pdf_path))[0]
            output_path = f"{base_name}_extracted.txt"
        
        # 保存到文件
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(full_text)
        
        print(f"\n✅ 提取完成！")
        print(f"📝 提取字符数: {len(full_text):,}")
        print(f"💾 已保存到: {output_path}\n")
        
        return full_text
        
    except Exception as e:
        print(f"\n❌ 错误: {e}\n")
        import traceback
        traceback.print_exc()
        return None


def interactive_mode():
    """
    交互式模式，让用户选择要处理的PDF文件
    """
    print("\n" + "="*70)
    print("📚 PDF文本提取工具 - 交互式模式")
    print("="*70 + "\n")
    
    # 查找当前目录的PDF文件
    pdf_files = find_pdf_files()
    
    if not pdf_files:
        print("❌ 当前目录没有找到PDF文件")
        print("💡 提示: 请将PDF文件放在脚本所在目录，或使用命令行参数指定文件路径\n")
        return
    
    # 显示找到的PDF文件
    print(f"📁 在当前目录找到 {len(pdf_files)} 个PDF文件:\n")
    for idx, pdf_file in enumerate(pdf_files, 1):
        file_size = os.path.getsize(pdf_file) / (1024 * 1024)  # MB
        print(f"  [{idx}] {os.path.basename(pdf_file)} ({file_size:.2f} MB)")
    
    print(f"\n  [0] 批量处理所有PDF文件")
    print(f"  [Q] 退出\n")
    
    # 用户选择
    choice = input("请选择要处理的文件编号 (或输入Q退出): ").strip()
    
    if choice.upper() == 'Q':
        print("\n👋 已退出\n")
        return
    
    try:
        choice_num = int(choice)
        
        # 批量处理
        if choice_num == 0:
            print("\n🔄 开始批量处理所有PDF文件...\n")
            success_count = 0
            for pdf_file in pdf_files:
                result = extract_pdf_text(pdf_file)
                if result:
                    success_count += 1
            print(f"\n✨ 批量处理完成！成功: {success_count}/{len(pdf_files)}\n")
        
        # 处理单个文件
        elif 1 <= choice_num <= len(pdf_files):
            selected_pdf = pdf_files[choice_num - 1]
            extract_pdf_text(selected_pdf)
        else:
            print(f"\n❌ 无效的选择，请输入 1-{len(pdf_files)} 之间的数字\n")
    
    except ValueError:
        print("\n❌ 无效的输入，请输入数字\n")


def batch_process():
    """
    批量处理当前目录中的所有PDF文件
    """
    print("\n🔄 批量处理模式\n")
    pdf_files = find_pdf_files()
    
    if not pdf_files:
        print("❌ 当前目录没有找到PDF文件\n")
        return
    
    print(f"找到 {len(pdf_files)} 个PDF文件，开始批量处理...\n")
    success_count = 0
    
    for idx, pdf_file in enumerate(pdf_files, 1):
        print(f"\n[{idx}/{len(pdf_files)}] 处理文件:")
        result = extract_pdf_text(pdf_file)
        if result:
            success_count += 1
    
    print(f"\n{'='*70}")
    print(f"✨ 批量处理完成！成功: {success_count}/{len(pdf_files)}")
    print(f"{'='*70}\n")


def show_help():
    """
    显示帮助信息
    """
    help_text = """
    ╔══════════════════════════════════════════════════════════════════╗
    ║              📚 PDF文本提取工具 - 使用说明                        ║
    ╚══════════════════════════════════════════════════════════════════╝
    
    使用方法：
    
    1️⃣  交互式模式（推荐）:
       python extract_pdf.py
       
    2️⃣  处理指定文件:
       python extract_pdf.py 文件名.pdf
       
    3️⃣  指定输出文件名:
       python extract_pdf.py 文件名.pdf 输出文件.txt
       
    4️⃣  批量处理所有PDF:
       python extract_pdf.py --batch
       
    5️⃣  显示帮助信息:
       python extract_pdf.py --help
    
    功能特点：
    ✨ 支持交互式选择文件
    ✨ 自动识别当前目录的所有PDF文件
    ✨ 支持批量处理
    ✨ 自动生成输出文件名
    ✨ 显示提取进度和统计信息
    ✨ 完善的错误处理
    
    """
    print(help_text)


if __name__ == "__main__":
    # 检查命令行参数
    if len(sys.argv) == 1:
        # 没有参数，启动交互式模式
        interactive_mode()
    
    elif "--help" in sys.argv or "-h" in sys.argv:
        # 显示帮助
        show_help()
    
    elif "--batch" in sys.argv or "-b" in sys.argv:
        # 批量处理模式
        batch_process()
    
    else:
        # 命令行参数模式
        pdf_file = sys.argv[1]
        output_file = sys.argv[2] if len(sys.argv) > 2 else None
        extract_pdf_text(pdf_file, output_file)

