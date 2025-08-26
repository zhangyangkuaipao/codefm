#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查找脱敏文件位置
"""

import os
from pathlib import Path

def find_masked_files():
    """查找脱敏后的文件"""
    print("正在搜索脱敏文件...")
    
    # 当前工作目录下的output文件夹
    project_root = Path.cwd()
    output_dir = project_root / "output" / "masked_files"
    
    print(f"项目目录: {project_root}")
    print(f"默认输出目录: {output_dir}")
    
    if output_dir.exists():
        print(f"\n✓ 找到输出目录: {output_dir}")
        
        # 列出所有脱敏文件
        masked_files = list(output_dir.glob("*_masked.txt"))
        
        if masked_files:
            print(f"\n找到 {len(masked_files)} 个脱敏文件:")
            for i, file_path in enumerate(masked_files, 1):
                file_size = file_path.stat().st_size
                mod_time = file_path.stat().st_mtime
                import time
                mod_time_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(mod_time))
                print(f"{i}. {file_path.name}")
                print(f"   路径: {file_path}")
                print(f"   大小: {file_size} 字节")
                print(f"   修改时间: {mod_time_str}")
                print()
        else:
            print("\n未找到脱敏文件 (*_masked.txt)")
            
            # 检查是否有其他文件
            all_files = list(output_dir.glob("*"))
            if all_files:
                print(f"但是找到了 {len(all_files)} 个其他文件:")
                for file_path in all_files:
                    print(f"  - {file_path.name}")
            else:
                print("输出目录为空")
    else:
        print(f"\n❌ 输出目录不存在: {output_dir}")
        
        # 搜索项目根目录下是否有脱敏文件
        print("\n正在项目根目录搜索脱敏文件...")
        root_masked_files = list(project_root.glob("**/*_masked.txt"))
        
        if root_masked_files:
            print(f"在项目目录下找到 {len(root_masked_files)} 个脱敏文件:")
            for file_path in root_masked_files:
                print(f"  - {file_path}")
        else:
            print("在项目目录下未找到任何脱敏文件")
    
    # 显示如何手动打开输出目录
    print(f"\n💡 提示:")
    print(f"1. 脱敏文件应该保存在: {output_dir}")
    print(f"2. 您可以手动打开这个目录: explorer \"{output_dir}\"")
    print(f"3. 或者在文件管理器中导航到: {output_dir}")

def main():
    """主函数"""
    print("文件脱敏工具 - 输出文件查找器")
    print("=" * 50)
    
    find_masked_files()
    
    print("\n" + "=" * 50)
    print("搜索完成！")

if __name__ == "__main__":
    main()