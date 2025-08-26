#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速GUI测试脚本
验证主程序能否正常启动
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_imports():
    """测试模块导入"""
    print("=== 模块导入测试 ===")
    
    try:
        from PyQt5.QtWidgets import QApplication
        print("✓ PyQt5.QtWidgets 导入成功")
    except ImportError as e:
        print(f"❌ PyQt5 导入失败: {e}")
        return False
    
    try:
        from src.ui.main_window import MainWindow
        print("✓ MainWindow 导入成功")
    except ImportError as e:
        print(f"❌ MainWindow 导入失败: {e}")
        return False
    
    try:
        from src.utils.config import config_manager
        print("✓ config_manager 导入成功")
    except ImportError as e:
        print(f"❌ config_manager 导入失败: {e}")
        return False
    
    return True

def test_main_window():
    """测试主窗口创建"""
    print("\n=== 主窗口创建测试 ===")
    
    try:
        from PyQt5.QtWidgets import QApplication
        from PyQt5.QtCore import Qt
        from src.ui.main_window import MainWindow
        
        # 创建应用程序
        app = QApplication(sys.argv)
        app.setApplicationName("文件脱敏工具测试")
        
        # 创建主窗口
        main_window = MainWindow()
        print("✓ 主窗口创建成功")
        
        # 检查窗口属性
        print(f"  窗口标题: {main_window.windowTitle()}")
        print(f"  窗口大小: {main_window.size().width()}x{main_window.size().height()}")
        
        # 显示窗口（短暂显示后关闭）
        main_window.show()
        print("✓ 窗口显示成功")
        
        # 快速关闭
        app.processEvents()
        main_window.close()
        app.quit()
        
        print("✓ 窗口关闭成功")
        return True
        
    except Exception as e:
        print(f"❌ 主窗口测试失败: {e}")
        return False

def test_config_files():
    """测试配置文件"""
    print("\n=== 配置文件测试 ===")
    
    # 检查配置文件
    config_file = project_root / "config.yaml"
    if config_file.exists():
        print(f"✓ 配置文件存在: {config_file}")
        try:
            import yaml
            with open(config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            print("✓ 配置文件格式正确")
        except Exception as e:
            print(f"❌ 配置文件格式错误: {e}")
            return False
    else:
        print("❌ 配置文件不存在")
        return False
    
    # 检查词库文件
    dict_dir = project_root / "resources" / "dictionaries"
    if dict_dir.exists():
        dict_files = list(dict_dir.glob("*.txt"))
        print(f"✓ 词库目录存在，包含 {len(dict_files)} 个文件")
        for dict_file in dict_files:
            try:
                with open(dict_file, 'r', encoding='utf-8') as f:
                    lines = len(f.readlines())
                print(f"  - {dict_file.name}: {lines}行")
            except Exception as e:
                print(f"  ❌ {dict_file.name}: 读取失败 - {e}")
                return False
    else:
        print("❌ 词库目录不存在")
        return False
    
    return True

def main():
    """主测试函数"""
    print("文件脱敏工具 - 快速GUI测试")
    print("=" * 40)
    
    all_passed = True
    
    # 模块导入测试
    if not test_imports():
        all_passed = False
    
    # 配置文件测试
    if not test_config_files():
        all_passed = False
    
    # 主窗口测试
    if not test_main_window():
        all_passed = False
    
    print("\n" + "=" * 40)
    if all_passed:
        print("🎉 所有测试通过！程序可以正常运行。")
        print("可以开始打包...")
    else:
        print("❌ 测试失败！请修复问题后再打包。")
    
    return all_passed

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n测试被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n测试过程中出现未预期的错误: {e}")
        sys.exit(1)