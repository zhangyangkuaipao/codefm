#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件脱敏工具主程序入口
Author: Qoder Assistant
Description: 本地文件敏感信息识别和脱敏工具
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.ui.main_window import MainWindow
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

def main():
    """主程序入口"""
    # 设置高DPI支持
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    app = QApplication(sys.argv)
    app.setApplicationName("文件脱敏工具")
    app.setApplicationVersion("1.0.0")
    
    # 创建主窗口
    main_window = MainWindow()
    main_window.show()
    
    # 启动应用程序
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()