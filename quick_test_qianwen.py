#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
千问API核心功能简化测试
"""

from src.core.verifiers.cloud_verifier import CloudVerifier
from src.utils.logger import get_logger

logger = get_logger(__name__)

def quick_test():
    """快速测试千问API功能"""
    print("🚀 千问API快速测试开始...")
    
    # 创建云端验证器
    verifier = CloudVerifier()
    
    print(f"✅ 云端验证器可用: {verifier.is_available()}")
    print(f"📡 当前提供商: {verifier.get_current_provider()}")
    
    if not verifier.is_available():
        print("❌ 云端验证不可用")
        return
    
    # 测试几个核心案例
    test_cases = [
        ("包含真实姓名", "我是张三，在某某公司工作。", True),
        ("已完全脱敏", "我是[姓名]，在[公司名称]工作。", False),
        ("正常文本", "今天天气很好，适合出门。", False)
    ]
    
    for name, text, expected in test_cases:
        print(f"\n🔍 测试: {name}")
        print(f"📝 文本: {text}")
        
        result = verifier.verify_text_sync(text)
        
        if result.success:
            detected = "是" if result.is_sensitive_detected else "否"
            expected_str = "是" if expected else "否"
            status = "✅" if result.is_sensitive_detected == expected else "⚠️"
            
            print(f"{status} 检测敏感信息: {detected} (预期: {expected_str})")
            print(f"📊 置信度: {result.confidence:.2f}")
            print(f"⏱️ 耗时: {result.processing_time:.1f}秒")
        else:
            print(f"❌ 验证失败: {result.error_message}")
    
    print("\n🎉 快速测试完成！")

if __name__ == "__main__":
    quick_test()