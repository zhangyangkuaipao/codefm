#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单测试脚本
验证已创建的模块功能
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

def test_config_manager():
    """测试配置管理器"""
    print("=== 测试配置管理器 ===")
    try:
        from src.utils.config import config_manager
        
        # 获取应用配置
        app_config = config_manager.get_app_config()
        print(f"应用名称: {app_config.name}")
        print(f"版本: {app_config.version}")
        
        # 获取支持的文件格式
        file_config = config_manager.get_file_processing_config()
        print(f"支持的文件格式: {file_config.supported_formats}")
        
        print("✅ 配置管理器测试通过")
        
    except Exception as e:
        print(f"❌ 配置管理器测试失败: {e}")

def test_logger():
    """测试日志系统"""
    print("\\n=== 测试日志系统 ===")
    try:
        from src.utils.logger import get_logger
        
        logger = get_logger("test")
        logger.info("这是一条测试日志")
        logger.warning("这是一条警告日志")
        
        print("✅ 日志系统测试通过")
        
    except Exception as e:
        print(f"❌ 日志系统测试失败: {e}")

def test_rule_engine():
    """测试规则引擎"""
    print("\\n=== 测试规则引擎 ===")
    try:
        from src.core.detectors.rule_engine import RuleEngine
        
        rule_engine = RuleEngine()
        
        # 测试文本
        test_text = """
        张三的电话是13812345678，邮箱是zhangsan@example.com。
        身份证号码：110101199001011234
        银行卡号：6222021234567890123
        """
        
        results = rule_engine.detect(test_text)
        
        print(f"检测到 {len(results)} 个敏感信息:")
        for result in results:
            print(f"  - {result.type}: {result.text} (置信度: {result.confidence:.2f})")
            
        print("✅ 规则引擎测试通过")
        
    except Exception as e:
        print(f"❌ 规则引擎测试失败: {e}")

def test_text_extractor():
    """测试文本提取器"""
    print("\\n=== 测试文本提取器 ===")
    try:
        from src.core.extractors.text_extractor import TextExtractor
        
        extractor = TextExtractor()
        
        # 创建测试文件
        test_file = "test_sample.txt"
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write("这是一个测试文件\\n包含一些文本内容\\n用于测试提取功能")
        
        # 提取文本
        result = extractor.extract(test_file)
        
        if result.success:
            print(f"提取成功: 行数={result.line_count}, 文本长度={len(result.text)}")
            print("✅ 文本提取器测试通过")
        else:
            print(f"❌ 文本提取失败: {result.error_message}")
            
        # 清理测试文件
        if os.path.exists(test_file):
            os.remove(test_file)
            
    except Exception as e:
        print(f"❌ 文本提取器测试失败: {e}")

def test_document_manager():
    """测试文档管理器"""
    print("\\n=== 测试文档管理器 ===")
    try:
        from src.core.extractors.document_manager import DocumentExtractorManager
        
        manager = DocumentExtractorManager()
        
        # 获取支持的格式
        formats = manager.get_supported_formats()
        print("支持的文件格式:")
        for extractor_name, format_list in formats.items():
            print(f"  {extractor_name}: {format_list}")
            
        # 获取提取器信息
        info = manager.get_extractor_info()
        print("\\n提取器状态:")
        for name, details in info.items():
            status = "可用" if details['available'] else "不可用"
            print(f"  {name}: {status}")
            
        print("✅ 文档管理器测试通过")
        
    except Exception as e:
        print(f"❌ 文档管理器测试失败: {e}")

def test_main_window():
    """测试主窗口（简单测试）"""
    print("\\n=== 测试主窗口 ===")
    try:
        from src.ui.main_window import MainWindow
        
        # 创建主窗口实例（不显示）
        window = MainWindow()
        print(f"窗口标题: {window.title}")
        
        print("✅ 主窗口测试通过")
        
    except Exception as e:
        print(f"❌ 主窗口测试失败: {e}")

def main():
    """运行所有测试"""
    print("开始测试文件脱敏工具核心模块...")
    print("=" * 50)
    
    # 运行各项测试
    test_logger()
    test_config_manager()
    test_rule_engine()
    test_text_extractor()
    test_document_manager()
    test_main_window()
    
    print("\\n" + "=" * 50)
    print("测试完成！")

if __name__ == "__main__":
    main()