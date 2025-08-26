#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速安装脚本 - 安装文件脱敏工具所需的依赖包
"""

import subprocess
import sys

def install_package(package):
    """安装单个包"""
    try:
        print(f"正在安装 {package}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        print(f"✓ {package} 安装成功")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {package} 安装失败: {e}")
        return False

def main():
    """主安装函数"""
    print("文件脱敏工具 - 依赖安装脚本")
    print("=" * 40)
    
    # 核心依赖列表
    core_packages = [
        "loguru",       # 日志
        "pyyaml",       # YAML配置
        "tqdm",         # 进度条
    ]
    
    # 可选依赖（如果需要完整功能）
    optional_packages = [
        "PyQt5",        # GUI框架
        "requests",     # HTTP请求
        "pillow",       # 图像处理
    ]
    
    print("安装核心依赖...")
    success_count = 0
    
    for package in core_packages:
        if install_package(package):
            success_count += 1
    
    print(f"\n核心依赖安装完成: {success_count}/{len(core_packages)}")
    
    if success_count == len(core_packages):
        print("✅ 所有核心依赖安装成功！")
        print("\n可以运行以下命令测试:")
        print("python test_main.py")
        print("python main.py")
    else:
        print("❌ 部分依赖安装失败，请手动安装")
        print("\n手动安装命令:")
        for package in core_packages:
            print(f"pip install {package}")

if __name__ == "__main__":
    main()