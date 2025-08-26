#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单的主程序测试
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_main():
    """测试主程序启动"""
    try:
        print("正在启动文件脱敏工具...")
        
        # 尝试导入主程序
        import main
        
        print("✓ 主程序模块导入成功")
        print("请在GUI窗口中测试开始处理功能")
        
        # 启动主程序
        main.main()
        
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        print("\n请检查是否安装了所有依赖包:")
        print("pip install loguru pyyaml tqdm")

if __name__ == "__main__":
    test_main()