#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
云端验证功能测试脚本
"""

import asyncio
from src.core.verifiers.cloud_verifier import CloudVerifier, VerificationResult
from src.utils.logger import get_logger

logger = get_logger(__name__)

def test_cloud_verifier():
    """测试云端验证器"""
    print("=== 云端验证器测试 ===")
    
    # 创建云端验证器
    verifier = CloudVerifier()
    
    # 检查状态
    print(f"云端验证器可用: {verifier.is_available()}")
    print(f"当前提供商: {verifier.get_current_provider()}")
    print(f"可用提供商: {verifier.get_available_providers()}")
    
    # 提供商信息
    info = verifier.get_provider_info()
    print(f"提供商信息: {info}")
    
    # 测试文本
    test_texts = [
        "这是一段正常的文本，没有敏感信息。",
        "我的电话是138****1234，邮箱是user@example.com。",
        "张三的身份证号码是110101********1234。",
        "[姓名] 的电话号码是 [电话号码]，地址是 [地址]。"  # 已脱敏的文本
    ]
    
    print("\n=== 模拟验证测试 ===")
    for i, text in enumerate(test_texts, 1):
        print(f"\n测试文本 {i}: {text}")
        
        # 同步验证
        result = verifier.verify_text_sync(text)
        print(f"验证结果: 成功={result.success}, 检测到敏感信息={result.is_sensitive_detected}")
        
        if result.success:
            print(f"置信度: {result.confidence:.2f}")
            if result.detected_entities:
                print(f"检测到的实体: {result.detected_entities}")
            if result.suggestions:
                print(f"建议: {result.suggestions}")
        else:
            print(f"验证失败: {result.error_message}")

async def test_async_verification():
    """测试异步验证"""
    print("\n=== 异步验证测试 ===")
    
    verifier = CloudVerifier()
    
    test_texts = [
        "张三的手机号是13800138000",
        "[姓名] 的手机号是 [电话号码]"
    ]
    
    # 批量异步验证
    results = await verifier.batch_verify(test_texts)
    
    for i, result in enumerate(results, 1):
        print(f"\n批量验证结果 {i}:")
        print(f"成功: {result.success}")
        print(f"检测到敏感信息: {result.is_sensitive_detected}")
        print(f"置信度: {result.confidence:.2f}")

def test_provider_configuration():
    """测试提供商配置"""
    print("\n=== 提供商配置测试 ===")
    
    verifier = CloudVerifier()
    
    # 测试设置无效的提供商
    result = verifier.set_provider("invalid_provider", "test_key")
    print(f"设置无效提供商: {result}")
    
    # 测试设置有效的提供商（但没有真实API key）
    result = verifier.set_provider("openai", "test_api_key")
    print(f"设置OpenAI提供商: {result}")
    
    # 检查状态
    print(f"当前提供商: {verifier.get_current_provider()}")
    print(f"提供商信息: {verifier.get_provider_info()}")

def main():
    """主测试函数"""
    print("开始云端验证功能测试...")
    
    try:
        # 基础功能测试
        test_cloud_verifier()
        
        # 提供商配置测试
        test_provider_configuration()
        
        # 异步验证测试
        print("\n正在运行异步验证测试...")
        asyncio.run(test_async_verification())
        
        print("\n=== 所有测试完成 ===")
        
    except Exception as e:
        logger.error(f"测试过程中出现错误: {e}")
        print(f"测试失败: {e}")

if __name__ == "__main__":
    main()