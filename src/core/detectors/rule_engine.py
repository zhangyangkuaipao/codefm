#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
规则引擎检测器
基于正则表达式识别格式化敏感信息
"""

import re
from typing import List, Dict, Tuple, Any
from dataclasses import dataclass
from src.utils.logger import get_logger
from src.utils.config import config_manager

logger = get_logger(__name__)

@dataclass
class DetectionResult:
    """检测结果数据类"""
    text: str                # 检测到的文本
    start: int              # 开始位置
    end: int                # 结束位置  
    type: str               # 敏感信息类型
    confidence: float       # 置信度
    method: str = "rule"    # 检测方法

class RuleEngine:
    """规则引擎检测器"""
    
    def __init__(self):
        self.patterns = {}
        self._load_patterns()
        
    def _load_patterns(self):
        """加载检测规则"""
        # 电话号码规则
        phone_config = config_manager.get_sensitive_type_config('phone')
        if phone_config.enabled:
            self.patterns['phone'] = {
                'patterns': phone_config.patterns or [
                    r'1[3-9]\d{9}',                    # 手机号
                    r'0\d{2,3}-?\d{7,8}',              # 座机号
                    r'\d{3,4}-\d{7,8}',                # 带区号座机
                    r'\(\d{3,4}\)\d{7,8}',             # 括号格式
                ],
                'validator': self._validate_phone
            }
            
        # 邮箱规则  
        email_config = config_manager.get_sensitive_type_config('email')
        if email_config.enabled:
            self.patterns['email'] = {
                'patterns': email_config.patterns or [
                    r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
                    r'\w+@\w+\.\w+',
                ],
                'validator': self._validate_email
            }
            
        # 身份证号规则
        id_card_config = config_manager.get_sensitive_type_config('id_card')
        if id_card_config.enabled:
            self.patterns['id_card'] = {
                'patterns': id_card_config.patterns or [
                    r'\b\d{17}[\dXx]\b',               # 18位身份证
                    r'\b\d{15}\b',                     # 15位身份证
                ],
                'validator': self._validate_id_card
            }
            
        # 银行卡号规则
        bank_card_config = config_manager.get_sensitive_type_config('bank_card')
        if bank_card_config.enabled:
            self.patterns['bank_card'] = {
                'patterns': [
                    r'(?<!\d)\d{16,19}(?!\d)',              # 16-19位银行卡号
                    r'\d{4}\s?\d{4}\s?\d{4}\s?\d{4,7}',   # 分段格式
                ],
                'validator': self._validate_bank_card
            }
        
        # IP地址规则
        self.patterns['ip_address'] = {
            'patterns': [
                r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b',  # IPv4地址
            ],
            'validator': self._validate_ip_address
        }
        
        # 车牌号规则
        self.patterns['license_plate'] = {
            'patterns': [
                r'[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领A-Z][A-Z][A-Z0-9]{4}[A-Z0-9挂学警港澳]',
            ],
            'validator': None
        }
        
        logger.info(f"规则引擎已加载 {len(self.patterns)} 类检测规则")
        
    def detect(self, text: str) -> List[DetectionResult]:
        """检测文本中的敏感信息"""
        results = []
        
        for entity_type, pattern_config in self.patterns.items():
            patterns = pattern_config['patterns']
            validator = pattern_config['validator']
            
            for pattern in patterns:
                try:
                    for match in re.finditer(pattern, text):
                        matched_text = match.group()
                        start, end = match.span()
                        
                        # 使用验证器进一步验证
                        confidence = 0.8  # 默认置信度
                        if validator:
                            is_valid, conf = validator(matched_text)
                            if not is_valid:
                                continue
                            confidence = conf
                            
                        result = DetectionResult(
                            text=matched_text,
                            start=start,
                            end=end,
                            type=entity_type,
                            confidence=confidence,
                            method="rule"
                        )
                        results.append(result)
                        
                except re.error as e:
                    logger.error(f"正则表达式错误: {pattern}, {e}")
                    
        # 去重和排序
        results = self._deduplicate_results(results)
        results.sort(key=lambda x: x.start)
        
        logger.debug(f"规则引擎检测到 {len(results)} 个敏感信息")
        return results
        
    def _validate_phone(self, phone: str) -> Tuple[bool, float]:
        """验证电话号码"""
        # 移除所有非数字字符
        digits = re.sub(r'\D', '', phone)
        
        # 手机号验证
        if len(digits) == 11 and digits.startswith('1'):
            if digits[1] in '3456789':
                return True, 0.95
            else:
                return True, 0.7
                
        # 座机号验证
        if len(digits) >= 10 and len(digits) <= 12:
            if digits.startswith('0'):
                return True, 0.85
                
        return False, 0.0
        
    def _validate_email(self, email: str) -> Tuple[bool, float]:
        """验证邮箱地址"""
        # 基本格式检查
        if '@' not in email or '.' not in email:
            return False, 0.0
            
        # 分离用户名和域名
        try:
            username, domain = email.rsplit('@', 1)
            
            # 用户名检查
            if len(username) < 1 or len(username) > 64:
                return False, 0.0
                
            # 域名检查
            if len(domain) < 3 or '.' not in domain:
                return False, 0.0
                
            # 常见域名提高置信度
            common_domains = ['qq.com', '163.com', '126.com', 'gmail.com', 
                            'hotmail.com', 'outlook.com', 'sina.com']
            if any(domain.endswith(d) for d in common_domains):
                return True, 0.95
                
            return True, 0.8
            
        except ValueError:
            return False, 0.0
            
    def _validate_id_card(self, id_card: str) -> Tuple[bool, float]:
        """验证身份证号"""
        # 移除所有非数字和X字符
        clean_id = re.sub(r'[^\dXx]', '', id_card).upper()
        
        # 18位身份证
        if len(clean_id) == 18:
            # 简单的校验位验证
            if self._check_id_checksum(clean_id):
                return True, 0.95
            else:
                return True, 0.7  # 格式正确但校验位可能错误
                
        # 15位身份证  
        elif len(clean_id) == 15:
            return True, 0.8
            
        return False, 0.0
        
    def _check_id_checksum(self, id_card: str) -> bool:
        """检查身份证校验位"""
        if len(id_card) != 18:
            return False
            
        try:
            # 权重因子
            weights = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
            # 校验码
            check_codes = ['1', '0', 'X', '9', '8', '7', '6', '5', '4', '3', '2']
            
            # 计算校验位
            sum_value = sum(int(id_card[i]) * weights[i] for i in range(17))
            check_index = sum_value % 11
            
            return id_card[17] == check_codes[check_index]
        except (ValueError, IndexError):
            return False
            
    def _validate_bank_card(self, card_number: str) -> Tuple[bool, float]:
        """验证银行卡号"""
        # 移除所有非数字字符
        digits = re.sub(r'\D', '', card_number)
        
        # 长度检查
        if len(digits) < 16 or len(digits) > 19:
            return False, 0.0
            
        # Luhn算法验证
        if self._luhn_check(digits):
            return True, 0.9
        else:
            return True, 0.6  # 格式正确但可能不是真实卡号
            
    def _luhn_check(self, card_number: str) -> bool:
        """Luhn算法校验银行卡号"""
        def digits_of(n):
            return [int(d) for d in str(n)]
            
        digits = digits_of(card_number)
        odd_digits = digits[-1::-2]
        even_digits = digits[-2::-2]
        checksum = sum(odd_digits)
        for d in even_digits:
            checksum += sum(digits_of(d*2))
        return checksum % 10 == 0
        
    def _validate_ip_address(self, ip: str) -> Tuple[bool, float]:
        """验证IP地址"""
        try:
            parts = ip.split('.')
            if len(parts) != 4:
                return False, 0.0
                
            for part in parts:
                num = int(part)
                if num < 0 or num > 255:
                    return False, 0.0
                    
            # 排除一些明显不是IP的情况
            if ip.startswith('0.') or ip.endswith('.0'):
                return True, 0.6
            if ip.startswith('127.') or ip.startswith('192.168.'):
                return True, 0.9
                
            return True, 0.8
            
        except ValueError:
            return False, 0.0
            
    def _deduplicate_results(self, results: List[DetectionResult]) -> List[DetectionResult]:
        """去重检测结果"""
        if not results:
            return results
            
        # 按位置和类型去重
        seen = set()
        deduplicated = []
        
        for result in results:
            key = (result.start, result.end, result.type)
            if key not in seen:
                seen.add(key)
                deduplicated.append(result)
                
        return deduplicated
        
    def add_custom_pattern(self, entity_type: str, pattern: str, validator=None):
        """添加自定义检测规则"""
        if entity_type not in self.patterns:
            self.patterns[entity_type] = {'patterns': [], 'validator': validator}
        
        self.patterns[entity_type]['patterns'].append(pattern)
        logger.info(f"添加自定义规则: {entity_type} -> {pattern}")
        
    def get_supported_types(self) -> List[str]:
        """获取支持的检测类型"""
        return list(self.patterns.keys())