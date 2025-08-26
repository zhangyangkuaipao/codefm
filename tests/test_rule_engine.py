#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
规则引擎单元测试
"""

import unittest
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.detectors.rule_engine import RuleEngine, DetectionResult


class TestRuleEngine(unittest.TestCase):
    """规则引擎测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.rule_engine = RuleEngine()
    
    def test_phone_detection(self):
        """测试电话号码检测"""
        test_cases = [
            ("我的手机号是13800138000", 1),
            ("联系电话：021-12345678", 1),
            ("电话13912345678，备用18612345678", 2),
            ("没有电话号码的文本", 0),
            ("错误号码12345", 0)
        ]
        
        for text, expected_count in test_cases:
            with self.subTest(text=text):
                results = self.rule_engine.detect(text)
                phone_results = [r for r in results if r.type == 'phone']
                self.assertEqual(len(phone_results), expected_count, 
                               f"文本'{text}'的电话检测结果不符合预期")
    
    def test_email_detection(self):
        """测试邮箱检测"""
        test_cases = [
            ("我的邮箱是test@example.com", 1),
            ("联系邮箱：user123@company.com.cn", 1),
            ("多个邮箱：a@b.com, test@domain.org", 2),
            ("无效邮箱@@@test", 0),
            ("没有邮箱的文本", 0)
        ]
        
        for text, expected_count in test_cases:
            with self.subTest(text=text):
                results = self.rule_engine.detect(text)
                email_results = [r for r in results if r.type == 'email']
                self.assertEqual(len(email_results), expected_count,
                               f"文本'{text}'的邮箱检测结果不符合预期")
    
    def test_id_card_detection(self):
        """测试身份证号检测"""
        test_cases = [
            ("身份证号：110101199001011234", 1),
            ("身份证110101199001011234和320101198501011234", 2),
            ("错误身份证123456", 0),
            ("身份证号码：11010119900101123X", 1),
            ("没有身份证的文本", 0)
        ]
        
        for text, expected_count in test_cases:
            with self.subTest(text=text):
                results = self.rule_engine.detect(text)
                id_card_results = [r for r in results if r.type == 'id_card']
                self.assertEqual(len(id_card_results), expected_count,
                               f"文本'{text}'的身份证检测结果不符合预期")
    
    def test_bank_card_detection(self):
        """测试银行卡号检测"""
        test_cases = [
            ("银行卡号：6222021234567890", 1),  # 16位有效卡号
            ("卡号4000123456789012", 1),  # 16位有效卡号
            ("短号码123456", 0),
            ("多张卡：6222021234567890, 4000123456789012", 2)
        ]
        
        for text, expected_count in test_cases:
            with self.subTest(text=text):
                results = self.rule_engine.detect(text)
                bank_card_results = [r for r in results if r.type == 'bank_card']
                self.assertEqual(len(bank_card_results), expected_count,
                               f"文本'{text}'的银行卡检测结果不符合预期")
    
    def test_ip_address_detection(self):
        """测试IP地址检测"""
        test_cases = [
            ("服务器IP：192.168.1.1", 1),
            ("多个IP：10.0.0.1, 172.16.0.1", 2),
            ("无效IP：999.999.999.999", 0),
            ("无效IP：192.168.1", 0)
        ]
        
        for text, expected_count in test_cases:
            with self.subTest(text=text):
                results = self.rule_engine.detect(text)
                ip_results = [r for r in results if r.type == 'ip_address']
                self.assertEqual(len(ip_results), expected_count,
                               f"文本'{text}'的IP地址检测结果不符合预期")
    
    def test_license_plate_detection(self):
        """测试车牌号检测"""
        test_cases = [
            ("车牌号：京A12345", 1),
            ("车辆：沪B67890, 粤C11111", 2),
            ("错误车牌ABC123", 0),
            ("没有车牌的文本", 0)
        ]
        
        for text, expected_count in test_cases:
            with self.subTest(text=text):
                results = self.rule_engine.detect(text)
                plate_results = [r for r in results if r.type == 'license_plate']
                self.assertEqual(len(plate_results), expected_count,
                               f"文本'{text}'的车牌号检测结果不符合预期")
    
    def test_detection_result_format(self):
        """测试检测结果格式"""
        text = "电话13800138000，邮箱test@example.com"
        results = self.rule_engine.detect(text)
        
        self.assertGreater(len(results), 0, "应该有检测结果")
        
        for result in results:
            self.assertIsInstance(result, DetectionResult, "结果应该是DetectionResult类型")
            self.assertIsInstance(result.text, str, "text应该是字符串")
            self.assertIsInstance(result.start, int, "start应该是整数")
            self.assertIsInstance(result.end, int, "end应该是整数")
            self.assertIsInstance(result.type, str, "type应该是字符串")
            self.assertIsInstance(result.confidence, float, "confidence应该是浮点数")
            self.assertIsInstance(result.method, str, "method应该是字符串")
            
            # 检查位置信息
            self.assertGreaterEqual(result.start, 0, "start应该大于等于0")
            self.assertLessEqual(result.end, len(text), "end应该小于等于文本长度")
            self.assertLess(result.start, result.end, "start应该小于end")
            
            # 检查提取的文本
            extracted_text = text[result.start:result.end]
            self.assertEqual(result.text, extracted_text, "提取的文本应该与位置匹配")
    
    def test_mixed_content(self):
        """测试混合内容检测"""
        text = """
        个人信息：
        姓名：张三
        电话：13800138000
        邮箱：zhangsan@company.com
        身份证：110101199001011234
        银行卡：6222021234567890123
        IP地址：192.168.1.100
        车牌：京A12345
        """
        
        results = self.rule_engine.detect(text)
        
        # 按类型分组统计
        type_counts = {}
        for result in results:
            type_counts[result.type] = type_counts.get(result.type, 0) + 1
        
        # 验证各种类型都被检测到
        expected_types = ['phone', 'email', 'id_card', 'bank_card', 'ip_address', 'license_plate']
        for expected_type in expected_types:
            self.assertIn(expected_type, type_counts, f"应该检测到{expected_type}")
            self.assertGreater(type_counts[expected_type], 0, f"{expected_type}的数量应该大于0")
    
    def test_confidence_scores(self):
        """测试置信度分数"""
        text = "手机号13800138000"
        results = self.rule_engine.detect(text)
        
        for result in results:
            self.assertGreaterEqual(result.confidence, 0.0, "置信度应该大于等于0")
            self.assertLessEqual(result.confidence, 1.0, "置信度应该小于等于1")
    
    def test_edge_cases(self):
        """测试边界情况"""
        edge_cases = [
            "",  # 空字符串
            " ",  # 空格
            "普通文本没有敏感信息",  # 无敏感信息
            "重复重复13800138000重复13800138000重复",  # 重复内容
        ]
        
        for text in edge_cases:
            with self.subTest(text=repr(text)):
                try:
                    results = self.rule_engine.detect(text)
                    self.assertIsInstance(results, list, "应该返回列表")
                except Exception as e:
                    self.fail(f"处理边界情况时发生异常：{e}")


if __name__ == '__main__':
    unittest.main()