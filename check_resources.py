#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化资源文件检查脚本
"""

import os
from pathlib import Path

def check_resources():
    """检查资源文件"""
    print("=== 资源文件检查 ===")
    
    project_root = Path(__file__).parent
    
    # 检查配置文件
    config_file = project_root / "config.yaml"
    if config_file.exists():
        size_kb = config_file.stat().st_size / 1024
        print(f"✓ config.yaml ({size_kb:.1f}KB)")
    else:
        print("❌ config.yaml 不存在")
    
    # 检查词库目录
    dict_dir = project_root / "resources" / "dictionaries"
    if dict_dir.exists():
        print(f"✓ 词库目录存在")
        for txt_file in dict_dir.glob("*.txt"):
            size_kb = txt_file.stat().st_size / 1024
            with open(txt_file, 'r', encoding='utf-8') as f:
                lines = len(f.readlines())
            print(f"  - {txt_file.name}: {lines}行, {size_kb:.1f}KB")
    else:
        print("❌ 词库目录不存在")
    
    # 检查资源总大小
    resources_dir = project_root / "resources"
    if resources_dir.exists():
        total_size = 0
        file_count = 0
        for root, dirs, files in os.walk(resources_dir):
            for file in files:
                file_path = Path(root) / file
                total_size += file_path.stat().st_size
                file_count += 1
        
        print(f"✓ 资源文件总数: {file_count}")
        print(f"✓ 资源总大小: {total_size/1024:.1f}KB")
    
    print("检查完成!")

if __name__ == "__main__":
    check_resources()