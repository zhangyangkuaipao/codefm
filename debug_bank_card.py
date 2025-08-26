#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调试银行卡号检测
"""

from src.core.detectors.rule_engine import RuleEngine

def test_bank_card():
    engine = RuleEngine()
    
    test_text = "卡号4000123456789012"
    print(f"测试文本: {test_text}")
    
    # 检查patterns是否包含bank_card
    print(f"可用模式: {list(engine.patterns.keys())}")
    
    if 'bank_card' in engine.patterns:
        bank_card_patterns = engine.patterns['bank_card']['patterns']
        print(f"银行卡模式: {bank_card_patterns}")
        
        # 手动测试正则表达式
        import re
        for pattern in bank_card_patterns:
            matches = list(re.finditer(pattern, test_text))
            print(f"模式 '{pattern}' 匹配结果: {matches}")
            for match in matches:
                print(f"  匹配文本: '{match.group()}'")
                
                # 测试验证器
                validator = engine.patterns['bank_card']['validator']
                if validator:
                    is_valid, conf = validator(match.group())
                    print(f"  验证结果: valid={is_valid}, confidence={conf}")
    else:
        print("银行卡模式未加载!")
    
    # 完整检测
    results = engine.detect(test_text)
    print(f"完整检测结果: {len(results)} 个")
    for result in results:
        print(f"  {result.type}: {result.text} (confidence: {result.confidence})")

if __name__ == "__main__":
    test_bank_card()