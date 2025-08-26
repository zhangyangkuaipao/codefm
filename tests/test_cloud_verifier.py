#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
云端验证模块单元测试
"""

import unittest
import asyncio
import sys
from pathlib import Path
from unittest.mock import Mock, patch

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.verifiers.cloud_verifier import (
    CloudVerifier, QianWenProvider, VerificationResult
)


class TestCloudVerifier(unittest.TestCase):
    """云端验证器测试类"""
    
    def setUp(self):
        """测试前准备"""
        # 创建模拟的云端验证器（不使用真实API）
        self.cloud_verifier = CloudVerifier()
    
    def test_initialization(self):
        """测试初始化"""
        verifier = CloudVerifier()
        self.assertIsInstance(verifier, CloudVerifier, "应该正确创建CloudVerifier实例")
        
        # 检查基本属性
        self.assertIsInstance(verifier.providers, dict, "providers应该是字典")
        
    def test_provider_info(self):
        """测试提供商信息"""
        info = self.cloud_verifier.get_provider_info()
        
        required_keys = ['current_provider', 'available_providers', 'total_providers', 'is_available']
        for key in required_keys:
            self.assertIn(key, info, f"提供商信息应该包含{key}")
    
    def test_set_provider_invalid(self):
        """测试设置无效提供商"""
        result = self.cloud_verifier.set_provider("invalid_provider", "test_key")
        self.assertFalse(result, "设置无效提供商应该返回False")
    
    def test_set_provider_valid(self):
        """测试设置有效提供商"""
        result = self.cloud_verifier.set_provider("qianwen", "test_api_key")
        self.assertTrue(result, "设置有效提供商应该返回True")
        
        # 检查当前提供商是否更新
        self.assertEqual(self.cloud_verifier.get_current_provider(), "qianwen", 
                        "当前提供商应该是qianwen")
    
    def test_available_providers(self):
        """测试获取可用提供商"""
        # 设置一个提供商
        self.cloud_verifier.set_provider("qianwen", "test_key")
        
        providers = self.cloud_verifier.get_available_providers()
        self.assertIsInstance(providers, list, "应该返回列表")
        
        if providers:  # 如果有可用提供商
            self.assertIn("qianwen", providers, "应该包含设置的qianwen提供商")
    
    @patch('src.core.verifiers.cloud_verifier.aiohttp.ClientSession')
    def test_sync_verification_mock(self, mock_session):
        """使用mock测试同步验证"""
        # 模拟API响应
        mock_response = Mock()
        mock_response.status = 200
        
        async def mock_json():
            return {
                'output': {
                    'text': '{"is_sensitive_detected": true, "confidence": 0.95, "detected_entities": [], "suggestions": []}'
                }
            }
        
        mock_response.json = mock_json
        
        mock_session.return_value.__aenter__.return_value.post.return_value.__aenter__.return_value = mock_response
        
        # 设置提供商
        self.cloud_verifier.set_provider("qianwen", "test_api_key")
        
        # 执行验证
        result = self.cloud_verifier.verify_text_sync("测试文本包含敏感信息")
        
        # 验证结果
        self.assertIsInstance(result, VerificationResult, "应该返回VerificationResult")
    
    def test_verification_result_structure(self):
        """测试验证结果结构"""
        # 创建一个验证结果实例
        result = VerificationResult(
            success=True,
            confidence=0.95,
            is_sensitive_detected=True,
            detected_entities=[],
            suggestions=["建议1", "建议2"],
            processing_time=1.5
        )
        
        # 检查所有必需字段
        self.assertTrue(result.success, "success字段应该存在")
        self.assertEqual(result.confidence, 0.95, "confidence应该是0.95")
        self.assertTrue(result.is_sensitive_detected, "is_sensitive_detected应该是True")
        self.assertIsInstance(result.detected_entities, list, "detected_entities应该是列表")
        self.assertIsInstance(result.suggestions, list, "suggestions应该是列表")
        self.assertEqual(result.processing_time, 1.5, "processing_time应该是1.5")
    
    def test_batch_verification_structure(self):
        """测试批量验证结构"""
        # 准备测试数据
        texts = ["文本1", "文本2"]
        
        # 由于需要真实API，这里主要测试方法存在性和基本结构
        try:
            # 检查方法是否存在
            self.assertTrue(hasattr(self.cloud_verifier, 'batch_verify'), 
                          "应该有batch_verify方法")
        except Exception as e:
            self.fail(f"批量验证测试失败: {e}")


class TestQianWenProvider(unittest.TestCase):
    """千问提供商测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.provider = QianWenProvider("test_api_key", "qwen-turbo")
    
    def test_initialization(self):
        """测试初始化"""
        provider = QianWenProvider("test_key", "test_model")
        
        self.assertEqual(provider.api_key, "test_key", "API key应该正确设置")
        self.assertEqual(provider.model, "test_model", "模型应该正确设置")
        self.assertTrue(provider.available, "有API key时应该可用")
    
    def test_initialization_no_key(self):
        """测试无API key的初始化"""
        provider = QianWenProvider("", "test_model")
        
        self.assertFalse(provider.available, "无API key时应该不可用")
    
    def test_is_available(self):
        """测试可用性检查"""
        # 有API key的提供商
        provider_with_key = QianWenProvider("test_key")
        self.assertTrue(provider_with_key.is_available(), "有API key应该可用")
        
        # 无API key的提供商
        provider_without_key = QianWenProvider("")
        self.assertFalse(provider_without_key.is_available(), "无API key应该不可用")
    
    def test_build_verification_prompt(self):
        """测试构建验证提示词"""
        prompt = self.provider._build_verification_prompt("测试文本")
        
        self.assertIsInstance(prompt, str, "提示词应该是字符串")
        self.assertIn("测试文本", prompt, "提示词应该包含测试文本")
        self.assertIn("敏感信息", prompt, "提示词应该包含敏感信息相关内容")
        self.assertIn("JSON", prompt, "提示词应该要求JSON格式返回")
    
    def test_extract_from_text(self):
        """测试从文本提取信息"""
        # 测试包含敏感信息的文本
        sensitive_text = "这段文本包含敏感信息"
        result = self.provider._extract_from_text(sensitive_text)
        
        self.assertIsInstance(result, dict, "应该返回字典")
        self.assertIn('is_sensitive_detected', result, "应该包含is_sensitive_detected")
        self.assertIn('confidence', result, "应该包含confidence")
        self.assertIn('detected_entities', result, "应该包含detected_entities")
        self.assertIn('suggestions', result, "应该包含suggestions")
        
        # 测试正常文本
        normal_text = "这是正常文本"
        result = self.provider._extract_from_text(normal_text)
        
        self.assertIsInstance(result, dict, "应该返回字典")


class TestVerificationResult(unittest.TestCase):
    """验证结果测试类"""
    
    def test_verification_result_creation(self):
        """测试验证结果创建"""
        result = VerificationResult(
            success=True,
            confidence=0.85,
            is_sensitive_detected=False,
            detected_entities=[],
            suggestions=["建议1"],
            processing_time=2.0,
            error_message=""
        )
        
        self.assertTrue(result.success, "success应该是True")
        self.assertEqual(result.confidence, 0.85, "confidence应该是0.85")
        self.assertFalse(result.is_sensitive_detected, "is_sensitive_detected应该是False")
        self.assertEqual(len(result.detected_entities), 0, "detected_entities应该为空")
        self.assertEqual(len(result.suggestions), 1, "suggestions应该有1个元素")
        self.assertEqual(result.processing_time, 2.0, "processing_time应该是2.0")
        self.assertEqual(result.error_message, "", "error_message应该为空")
    
    def test_verification_result_failure(self):
        """测试失败的验证结果"""
        result = VerificationResult(
            success=False,
            confidence=0.0,
            is_sensitive_detected=False,
            detected_entities=[],
            suggestions=[],
            processing_time=0.0,
            error_message="API调用失败"
        )
        
        self.assertFalse(result.success, "success应该是False")
        self.assertEqual(result.confidence, 0.0, "失败时confidence应该是0.0")
        self.assertNotEqual(result.error_message, "", "失败时应该有错误信息")
    
    def test_verification_result_with_entities(self):
        """测试包含检测实体的验证结果"""
        entities = [
            {"type": "姓名", "value": "张三"},
            {"type": "电话", "value": "13800138000"}
        ]
        
        result = VerificationResult(
            success=True,
            confidence=0.95,
            is_sensitive_detected=True,
            detected_entities=entities,
            suggestions=["需要进一步脱敏"],
            processing_time=1.5
        )
        
        self.assertTrue(result.is_sensitive_detected, "检测到实体时应该是True")
        self.assertEqual(len(result.detected_entities), 2, "应该有2个检测到的实体")
        self.assertGreater(result.confidence, 0.9, "检测到实体时置信度应该较高")


if __name__ == '__main__':
    # 设置测试运行器
    unittest.main(verbosity=2)