#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
脱敏处理器模块
实现完全替换、部分遮蔽、假名替换、类型标记等多种脱敏策略
"""

import re
import random
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from abc import ABC, abstractmethod

from src.utils.logger import get_logger
from src.utils.config import config_manager

logger = get_logger(__name__)

@dataclass
class MaskingResult:
    """脱敏结果数据类"""
    original_text: str           # 原始文本
    masked_text: str            # 脱敏后文本
    entity_type: str            # 敏感信息类型
    start_pos: int              # 开始位置
    end_pos: int                # 结束位置
    masking_method: str         # 脱敏方法
    success: bool               # 是否成功
    error_message: str = ""     # 错误信息

class BaseMasker(ABC):
    """脱敏器基类"""
    
    @abstractmethod
    def mask(self, text: str, entity_type: str, start: int, end: int) -> MaskingResult:
        """执行脱敏操作"""
        pass

class FullReplacementMasker(BaseMasker):
    """完全替换脱敏器"""
    
    def __init__(self, replacement_map: Dict[str, str] = None):
        self.replacement_map = replacement_map or {
            'phone': '[电话号码]',
            'email': '[邮箱地址]',
            'name': '[姓名]',
            'address': '[地址]',
            'company': '[公司名称]',
            'id_card': '[身份证号]',
            'bank_card': '[银行卡号]',
            'ip_address': '[IP地址]',
            'license_plate': '[车牌号]'
        }
        
    def mask(self, text: str, entity_type: str, start: int, end: int) -> MaskingResult:
        """完全替换敏感信息"""
        try:
            original_text = text[start:end]
            replacement = self.replacement_map.get(entity_type, f'[{entity_type}]')
            
            masked_text = text[:start] + replacement + text[end:]
            
            return MaskingResult(
                original_text=original_text,
                masked_text=masked_text,
                entity_type=entity_type,
                start_pos=start,
                end_pos=end,
                masking_method="full_replacement",
                success=True
            )
            
        except Exception as e:
            return MaskingResult(
                original_text=text[start:end] if start < len(text) and end <= len(text) else "",
                masked_text=text,
                entity_type=entity_type,
                start_pos=start,
                end_pos=end,
                masking_method="full_replacement",
                success=False,
                error_message=str(e)
            )

class PartialMaskingMasker(BaseMasker):
    """部分遮蔽脱敏器"""
    
    def __init__(self, mask_char: str = '*'):
        self.mask_char = mask_char
        self.rules = {
            'phone': {'keep_first': 3, 'keep_last': 4},
            'email': {'keep_first': 2, 'keep_last': 0, 'keep_domain': True},
            'id_card': {'keep_first': 4, 'keep_last': 4},
            'bank_card': {'keep_first': 4, 'keep_last': 4},
            'name': {'keep_first': 1, 'keep_last': 0},
            'ip_address': {'keep_first': 3, 'keep_last': 0}
        }
        
    def mask(self, text: str, entity_type: str, start: int, end: int) -> MaskingResult:
        """部分遮蔽敏感信息"""
        try:
            original_text = text[start:end]
            masked_entity = self._apply_partial_mask(original_text, entity_type)
            
            masked_text = text[:start] + masked_entity + text[end:]
            
            return MaskingResult(
                original_text=original_text,
                masked_text=masked_text,
                entity_type=entity_type,
                start_pos=start,
                end_pos=end,
                masking_method="partial_masking",
                success=True
            )
            
        except Exception as e:
            return MaskingResult(
                original_text=text[start:end] if start < len(text) and end <= len(text) else "",
                masked_text=text,
                entity_type=entity_type,
                start_pos=start,
                end_pos=end,
                masking_method="partial_masking",
                success=False,
                error_message=str(e)
            )
            
    def _apply_partial_mask(self, original: str, entity_type: str) -> str:
        """应用部分遮蔽规则"""
        if entity_type not in self.rules:
            # 默认规则：保留前1位，其余用*替换
            if len(original) <= 1:
                return self.mask_char
            return original[0] + self.mask_char * (len(original) - 1)
            
        rule = self.rules[entity_type]
        
        if entity_type == 'email':
            return self._mask_email(original, rule)
        elif entity_type == 'phone':
            return self._mask_phone(original, rule)
        else:
            return self._mask_general(original, rule)
            
    def _mask_email(self, email: str, rule: Dict[str, Any]) -> str:
        """遮蔽邮箱"""
        if '@' not in email:
            return self.mask_char * len(email)
            
        local, domain = email.rsplit('@', 1)
        keep_first = rule.get('keep_first', 2)
        
        if len(local) <= keep_first:
            masked_local = local
        else:
            masked_local = local[:keep_first] + self.mask_char * (len(local) - keep_first)
            
        if rule.get('keep_domain', True):
            return f"{masked_local}@{domain}"
        else:
            return f"{masked_local}@{self.mask_char * len(domain)}"
            
    def _mask_phone(self, phone: str, rule: Dict[str, Any]) -> str:
        """遮蔽电话号码"""
        # 移除所有非数字字符用于计算，但保持原格式
        digits_only = re.sub(r'\D', '', phone)
        
        if len(digits_only) < 7:
            return self.mask_char * len(phone)
            
        keep_first = rule.get('keep_first', 3)
        keep_last = rule.get('keep_last', 4)
        
        # 保持原始格式，只替换数字
        result = phone
        digit_positions = [(m.start(), m.end()) for m in re.finditer(r'\d', phone)]
        
        # 从后往前替换，避免位置偏移
        for i in reversed(range(len(digit_positions))):
            pos_start, pos_end = digit_positions[i]
            
            if i >= keep_first and i < len(digit_positions) - keep_last:
                result = result[:pos_start] + self.mask_char + result[pos_end:]
                
        return result
        
    def _mask_general(self, text: str, rule: Dict[str, Any]) -> str:
        """通用遮蔽规则"""
        keep_first = rule.get('keep_first', 1)
        keep_last = rule.get('keep_last', 0)
        
        if len(text) <= keep_first + keep_last:
            return text
            
        if keep_last == 0:
            return text[:keep_first] + self.mask_char * (len(text) - keep_first)
        else:
            middle_length = len(text) - keep_first - keep_last
            return text[:keep_first] + self.mask_char * middle_length + text[-keep_last:]

class FakeReplacementMasker(BaseMasker):
    """假名替换脱敏器"""
    
    def __init__(self):
        self.fake_data = {
            'name': ['张三', '李四', '王五', '赵六', '钱七', '孙八', '周九', '吴十'],
            'phone': ['138****1234', '139****5678', '186****9012', '187****3456'],
            'email': ['user1@example.com', 'user2@example.com', 'test@example.com'],
            'company': ['某某公司', '某某集团', '某某有限公司', '某某科技'],
            'address': ['某某省某某市', '某某区某某街道', '某某路某某号'],
            'id_card': ['110101********1234', '320101********5678'],
            'bank_card': ['6222************1234', '6225************5678']
        }
        
    def mask(self, text: str, entity_type: str, start: int, end: int) -> MaskingResult:
        """使用假数据替换敏感信息"""
        try:
            original_text = text[start:end]
            fake_value = self._get_fake_value(entity_type, original_text)
            
            masked_text = text[:start] + fake_value + text[end:]
            
            return MaskingResult(
                original_text=original_text,
                masked_text=masked_text,
                entity_type=entity_type,
                start_pos=start,
                end_pos=end,
                masking_method="fake_replacement",
                success=True
            )
            
        except Exception as e:
            return MaskingResult(
                original_text=text[start:end] if start < len(text) and end <= len(text) else "",
                masked_text=text,
                entity_type=entity_type,
                start_pos=start,
                end_pos=end,
                masking_method="fake_replacement",
                success=False,
                error_message=str(e)
            )
            
    def _get_fake_value(self, entity_type: str, original: str) -> str:
        """获取假数据"""
        if entity_type in self.fake_data:
            return random.choice(self.fake_data[entity_type])
        else:
            return f"[假{entity_type}]"

class TypeTagMasker(BaseMasker):
    """类型标记脱敏器"""
    
    def __init__(self):
        self.type_tags = {
            'phone': '[电话]',
            'email': '[邮箱]',
            'name': '[姓名]',
            'address': '[地址]',
            'company': '[公司]',
            'id_card': '[身份证]',
            'bank_card': '[银行卡]',
            'ip_address': '[IP]',
            'license_plate': '[车牌]'
        }
        
    def mask(self, text: str, entity_type: str, start: int, end: int) -> MaskingResult:
        """使用类型标记替换敏感信息"""
        try:
            original_text = text[start:end]
            tag = self.type_tags.get(entity_type, f'[{entity_type}]')
            
            masked_text = text[:start] + tag + text[end:]
            
            return MaskingResult(
                original_text=original_text,
                masked_text=masked_text,
                entity_type=entity_type,
                start_pos=start,
                end_pos=end,
                masking_method="type_tag",
                success=True
            )
            
        except Exception as e:
            return MaskingResult(
                original_text=text[start:end] if start < len(text) and end <= len(text) else "",
                masked_text=text,
                entity_type=entity_type,
                start_pos=start,
                end_pos=end,
                masking_method="type_tag",
                success=False,
                error_message=str(e)
            )

class DataMasker:
    """数据脱敏管理器"""
    
    def __init__(self):
        self.maskers = {
            'full': FullReplacementMasker(),
            'partial': PartialMaskingMasker(),
            'fake': FakeReplacementMasker(),
            'tag': TypeTagMasker()
        }
        
        # 加载配置
        self.strategy_config = self._load_strategy_config()
        
        logger.info("数据脱敏器初始化完成")
        
    def _load_strategy_config(self) -> Dict[str, str]:
        """加载脱敏策略配置"""
        config = {}
        try:
            # 从配置管理器获取策略配置
            for entity_type in ['phone', 'email', 'name', 'address', 'company', 'id_card']:
                strategy_config = config_manager.get_masking_strategy_config(entity_type)
                config[entity_type] = strategy_config.method
        except Exception as e:
            logger.warning(f"加载脱敏策略配置失败: {e}，使用默认配置")
            config = {
                'phone': 'partial',
                'email': 'partial', 
                'name': 'fake',
                'address': 'tag',
                'company': 'tag',
                'id_card': 'partial'
            }
            
        return config
        
    def mask_text(self, text: str, entities: List[Dict[str, Any]]) -> Dict[str, Any]:
        """对文本进行脱敏处理"""
        try:
            logger.info(f"⭐ 开始脱敏处理，文本长度: {len(text)} 字符，实体数量: {len(entities)}")
            logger.debug(f"原文本预览: {text[:100]}..." if len(text) > 100 else f"原文本: {text}")
            
            if not entities:
                logger.info("没有检测到敏感实体，无需脱敏")
                return {
                    'success': True,
                    'original_text': text,
                    'masked_text': text,
                    'masking_results': [],
                    'statistics': {
                        'total_entities': 0,
                        'masked_entities': 0,
                        'failed_entities': 0
                    }
                }
            
            # 显示待脱敏的实体信息
            logger.info("📋 待脱敏实体列表:")
            for i, entity in enumerate(entities):
                entity_type = entity.get('type', entity.get('label', 'unknown'))
                text_content = entity.get('text', '')
                start = entity.get('start', 0)
                end = entity.get('end', 0)
                confidence = entity.get('confidence', 0.0)
                logger.info(f"  {i+1}. [{entity_type}] '{text_content}' 位置({start}-{end}) 置信度:{confidence:.2f}")
            
            masked_text = text
            masking_results = []
            
            # 按位置排序，从后往前处理避免位置偏移
            sorted_entities = sorted(entities, key=lambda x: x.get('start', 0), reverse=True)
            logger.info(f"⚙️  按位置从后往前处理 {len(sorted_entities)} 个实体")
            
            for i, entity in enumerate(sorted_entities):
                entity_type = entity.get('type', entity.get('label', 'unknown')).lower()
                start = entity.get('start', 0)
                end = entity.get('end', start + len(entity.get('text', '')))
                original_text = entity.get('text', text[start:end] if start < len(text) and end <= len(text) else '')
                confidence = entity.get('confidence', 0.0)
                
                logger.info(f"\n🔄 处理实体 {len(sorted_entities)-i}/{len(sorted_entities)}:")
                logger.info(f"   类型: {entity_type}")
                logger.info(f"   内容: '{original_text}'")
                logger.info(f"   位置: {start}-{end}")
                logger.info(f"   置信度: {confidence:.2f}")
                
                # 获取脱敏策略
                strategy = self.strategy_config.get(entity_type, 'tag')
                masker = self.maskers.get(strategy, self.maskers['tag'])
                
                logger.info(f"   策略: {strategy} ({type(masker).__name__})")
                
                # 显示脱敏前的上下文
                context_start = max(0, start - 20)
                context_end = min(len(masked_text), end + 20)
                context_before = masked_text[context_start:start]
                context_after = masked_text[end:context_end]
                logger.debug(f"   上下文: '...{context_before}[{original_text}]{context_after}...'")
                
                # 执行脱敏
                result = masker.mask(masked_text, entity_type, start, end)
                
                if result.success:
                    old_text = masked_text
                    masked_text = result.masked_text
                    masking_results.append(result)
                    
                    # 获取脱敏后的内容
                    masked_content = masked_text[start:start + len(result.masked_text) - len(old_text) + (end - start)]
                    
                    logger.info(f"   ✅ 脱敏成功: '{original_text}' -> '{result.masked_text[start:result.masked_text.find(original_text.replace(original_text, '')) if original_text else start]}'")
                    logger.debug(f"   脱敏方法: {result.masking_method}")
                    
                    # 显示脱敏后的上下文
                    new_context_start = max(0, start - 20)
                    new_context_end = min(len(masked_text), start + len(masked_text) - len(old_text) + (end - start) + 20)
                    new_context_before = masked_text[new_context_start:start]
                    new_context_after = masked_text[start + len(masked_text) - len(old_text) + (end - start):new_context_end]
                    logger.debug(f"   脱敏后上下文: '...{new_context_before}[已脱敏]{new_context_after}...'")
                    
                else:
                    logger.error(f"   ❌ 脱敏失败: {result.error_message}")
                    masking_results.append(result)
                    
                # 显示当前处理进度
                processed = len(sorted_entities) - i
                total = len(sorted_entities)
                logger.debug(f"   进度: {processed}/{total} ({processed/total*100:.1f}%)")
            
            # 统计结果
            successful_count = len([r for r in masking_results if r.success])
            failed_count = len([r for r in masking_results if not r.success])
            
            logger.info(f"\n📊 脱敏处理完成统计:")
            logger.info(f"   总实体数: {len(entities)}")
            logger.info(f"   成功脱敏: {successful_count} 个")
            logger.info(f"   失败脱敏: {failed_count} 个")
            logger.info(f"   成功率: {successful_count/len(entities)*100:.1f}%" if entities else "   成功率: N/A")
            
            # 显示脱敏策略统计
            strategy_stats = {}
            entity_type_stats = {}
            for result in masking_results:
                if result.success:
                    method = result.masking_method
                    entity_type = result.entity_type
                    strategy_stats[method] = strategy_stats.get(method, 0) + 1
                    entity_type_stats[entity_type] = entity_type_stats.get(entity_type, 0) + 1
            
            if strategy_stats:
                logger.info(f"📈 脱敏策略统计: {', '.join([f'{k}:{v}个' for k, v in strategy_stats.items()])}")
            
            if entity_type_stats:
                logger.info(f"🏷️  实体类型统计: {', '.join([f'{k}:{v}个' for k, v in entity_type_stats.items()])}")
            
            # 显示脱敏前后文本对比
            if len(text) > 200:
                logger.debug(f"脱敏前文本示例: {text[:200]}...")
                logger.debug(f"脱敏后文本示例: {masked_text[:200]}...")
            else:
                logger.debug(f"脱敏前完整文本: {text}")
                logger.debug(f"脱敏后完整文本: {masked_text}")
            
            # 显示文本变化统计
            original_length = len(text)
            masked_length = len(masked_text)
            length_diff = masked_length - original_length
            
            logger.info(f"📝 文本长度变化: {original_length} -> {masked_length} 字符 ({length_diff:+d})")
            
            # 最终结果总结
            if successful_count > 0:
                logger.info(f"✅ 脱敏处理成功完成! 成功处理 {successful_count} 个敏感实体")
            else:
                logger.warning(f"⚠️  脱敏处理完成，但没有成功处理任何实体")
            
            if failed_count > 0:
                logger.error(f"❌ 有 {failed_count} 个实体脱敏失败，请检查日志详情")
                # 显示失败的实体详情
                failed_entities = [r for r in masking_results if not r.success]
                for i, failed in enumerate(failed_entities[:5]):  # 只显示前5个失败案例
                    logger.error(f"   失败 {i+1}: [{failed.entity_type}] '{failed.original_text}' - {failed.error_message}")
                if len(failed_entities) > 5:
                    logger.error(f"   ... 还有 {len(failed_entities) - 5} 个失败案例")
            
            logger.info("✨ 脱敏处理结束")
                    
            return {
                'success': True,
                'original_text': text,
                'masked_text': masked_text,
                'masking_results': masking_results,
                'statistics': {
                    'total_entities': len(entities),
                    'masked_entities': len([r for r in masking_results if r.success]),
                    'failed_entities': len([r for r in masking_results if not r.success])
                }
            }
            
        except Exception as e:
            error_msg = f"文本脱敏处理失败: {e}"
            logger.error("❌ 脱敏处理异常终止")
            logger.error(error_msg)
            
            return {
                'success': False,
                'original_text': text,
                'masked_text': text,
                'masking_results': [],
                'error_message': error_msg,
                'statistics': {
                    'total_entities': len(entities),
                    'masked_entities': 0,
                    'failed_entities': len(entities)
                }
            }
            
    def mask_entities_batch(self, texts: List[str], entities_list: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """批量处理多个文本的脱敏"""
        results = []
        
        for i, (text, entities) in enumerate(zip(texts, entities_list)):
            try:
                result = self.mask_text(text, entities)
                result['index'] = i
                results.append(result)
            except Exception as e:
                logger.error(f"批量脱敏第{i}个文本失败: {e}")
                results.append({
                    'success': False,
                    'index': i,
                    'original_text': text,
                    'masked_text': text,
                    'error_message': str(e)
                })
                
        return results
        
    def set_strategy(self, entity_type: str, strategy: str) -> bool:
        """设置特定实体类型的脱敏策略"""
        if strategy not in self.maskers:
            logger.error(f"不支持的脱敏策略: {strategy}")
            return False
            
        self.strategy_config[entity_type] = strategy
        logger.info(f"设置 {entity_type} 的脱敏策略为: {strategy}")
        return True
        
    def get_available_strategies(self) -> List[str]:
        """获取可用的脱敏策略"""
        return list(self.maskers.keys())
        
    def get_current_config(self) -> Dict[str, str]:
        """获取当前脱敏策略配置"""
        return self.strategy_config.copy()
        
    def preview_masking(self, text: str, entity_type: str, strategy: str = None) -> str:
        """预览脱敏效果"""
        if strategy is None:
            strategy = self.strategy_config.get(entity_type, 'tag')
            
        if strategy not in self.maskers:
            return f"不支持的策略: {strategy}"
            
        masker = self.maskers[strategy]
        result = masker.mask(text, entity_type, 0, len(text))
        
        return result.masked_text if result.success else f"预览失败: {result.error_message}"