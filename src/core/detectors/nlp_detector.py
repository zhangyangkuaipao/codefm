#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NLP检测器模块
集成spaCy进行命名实体识别，检测姓名、地址、公司名等敏感信息
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

try:
    import spacy
    from spacy import displacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False

try:
    import jieba
    import jieba.posseg as pseg
    JIEBA_AVAILABLE = True
except ImportError:
    JIEBA_AVAILABLE = False

from src.utils.logger import get_logger
from src.utils.config import config_manager

logger = get_logger(__name__)

@dataclass
class NLPDetectionResult:
    """NLP检测结果数据类"""
    text: str                    # 检测到的文本
    start: int                  # 开始位置
    end: int                    # 结束位置
    label: str                  # 实体标签
    confidence: float           # 置信度
    method: str = "nlp"         # 检测方法
    context: str = ""           # 上下文信息

class ChineseNameDetector:
    """中文姓名检测器"""
    
    def __init__(self):
        # 常见中文姓氏
        self.common_surnames = {
            '赵', '钱', '孙', '李', '周', '王', '冯', '陈', '褚', '卫', '蒋', '沈', '韩', '杨',
            '朱', '秦', '尤', '许', '何', '吕', '施', '张', '孔', '曹', '严', '华', '金', '魏',
            '陶', '姜', '戚', '谢', '邹', '喻', '柏', '水', '窦', '章', '云', '苏', '潘', '葛',
            '奚', '范', '彭', '郎', '鲁', '韦', '昌', '马', '苗', '凤', '花', '方', '俞', '任',
            '袁', '柳', '酆', '鲍', '史', '唐', '费', '廉', '岑', '薛', '雷', '贺', '倪', '汤',
            '滕', '殷', '罗', '毕', '郝', '邬', '安', '常', '乐', '于', '时', '傅', '皮', '卞',
            '齐', '康', '伍', '余', '元', '卜', '顾', '孟', '平', '黄', '和', '穆', '萧', '尹',
            '姚', '邵', '湛', '汪', '祁', '毛', '禹', '狄', '米', '贝', '明', '臧', '计', '伏',
            '成', '戴', '谈', '宋', '茅', '庞', '熊', '纪', '舒', '屈', '项', '祝', '董', '梁'
        }
        
        # 复姓
        self.compound_surnames = {
            '欧阳', '太史', '端木', '上官', '司马', '东方', '独孤', '南宫', '万俟', '闻人',
            '夏侯', '诸葛', '尉迟', '公羊', '赫连', '澹台', '皇甫', '宗政', '濮阳', '公冶',
            '淳于', '单于', '太叔', '申屠', '公孙', '仲孙', '轩辕', '令狐', '钟离', '宇文',
            '长孙', '慕容', '司徒', '司空'
        }
        
        # 常见名字用字
        self.common_name_chars = {
            '伟', '芳', '娜', '敏', '静', '立', '丽', '强', '磊', '军', '洋', '勇', '艳', '杰',
            '娟', '涛', '明', '超', '秀', '梅', '华', '文', '慧', '玉', '秋', '雪', '英', '莉',
            '婷', '鑫', '淼', '鹏', '飞', '宇', '航', '凯', '乐', '欣', '怡', '雅', '琳', '婧',
            '瑶', '颖', '萍', '红', '月', '彤', '岚', '雯', '晶', '贝', '璇', '菲', '露', '曼'
        }
        
        # 姓名上下文指示词
        self.name_contexts = {
            '先生', '女士', '老师', '同学', '同志', '医生', '护士', '经理', '总监', '主任',
            '局长', '部长', '科长', '董事', '总裁', '老板', '师傅', '队长', '组长', '班长'
        }
        
    def detect_names(self, text: str) -> List[NLPDetectionResult]:
        """检测中文姓名"""
        results = []
        
        # 方法1: 姓氏+名字模式匹配
        results.extend(self._detect_by_surname_pattern(text))
        
        # 方法2: 上下文指示词匹配
        results.extend(self._detect_by_context(text))
        
        # 去重
        results = self._deduplicate_results(results)
        
        return results
        
    def _detect_by_surname_pattern(self, text: str) -> List[NLPDetectionResult]:
        """基于姓氏模式检测姓名"""
        results = []
        
        # 检测复姓+名字
        for surname in self.compound_surnames:
            pattern = rf'{surname}[{"|".join(self.common_name_chars)}]{{1,2}}'
            for match in re.finditer(pattern, text):
                confidence = 0.8  # 复姓匹配置信度较高
                results.append(NLPDetectionResult(
                    text=match.group(),
                    start=match.start(),
                    end=match.end(),
                    label='name',
                    confidence=confidence,
                    method='surname_pattern'
                ))
                
        # 检测单姓+名字
        surname_pattern = '[' + ''.join(self.common_surnames) + ']'
        name_pattern = '[' + ''.join(self.common_name_chars) + ']{1,2}'
        pattern = rf'{surname_pattern}{name_pattern}'
        
        for match in re.finditer(pattern, text):
            # 检查是否已被复姓匹配覆盖
            is_covered = any(r.start <= match.start() < r.end for r in results)
            if not is_covered:
                confidence = 0.7  # 单姓匹配置信度中等
                results.append(NLPDetectionResult(
                    text=match.group(),
                    start=match.start(),
                    end=match.end(),
                    label='name',
                    confidence=confidence,
                    method='surname_pattern'
                ))
                
        return results
        
    def _detect_by_context(self, text: str) -> List[NLPDetectionResult]:
        """基于上下文指示词检测姓名"""
        results = []
        
        for context_word in self.name_contexts:
            # 姓名+上下文指示词
            pattern1 = rf'([{"|".join(self.common_surnames)}][{"|".join(self.common_name_chars)}]{{1,2}}){context_word}'
            for match in re.finditer(pattern1, text):
                name_text = match.group(1)
                confidence = 0.85  # 上下文匹配置信度高
                results.append(NLPDetectionResult(
                    text=name_text,
                    start=match.start(1),
                    end=match.end(1),
                    label='name',
                    confidence=confidence,
                    method='context_pattern',
                    context=context_word
                ))
                
            # 上下文指示词+姓名
            pattern2 = rf'{context_word}([{"|".join(self.common_surnames)}][{"|".join(self.common_name_chars)}]{{1,2}})'
            for match in re.finditer(pattern2, text):
                name_text = match.group(1)
                confidence = 0.85
                results.append(NLPDetectionResult(
                    text=name_text,
                    start=match.start(1),
                    end=match.end(1),
                    label='name',
                    confidence=confidence,
                    method='context_pattern',
                    context=context_word
                ))
                
        return results
        
    def _deduplicate_results(self, results: List[NLPDetectionResult]) -> List[NLPDetectionResult]:
        """去重检测结果"""
        if not results:
            return results
            
        # 按位置和文本去重
        seen = set()
        deduplicated = []
        
        for result in sorted(results, key=lambda x: x.confidence, reverse=True):
            key = (result.start, result.end, result.text)
            if key not in seen:
                seen.add(key)
                deduplicated.append(result)
                
        return deduplicated

class SpacyNLPDetector:
    """基于spaCy的NLP检测器"""
    
    def __init__(self):
        self.nlp = None
        self.model_loaded = False
        
        if SPACY_AVAILABLE:
            self._load_model()
        else:
            logger.warning("spaCy未安装，NLP检测功能将不可用")
            
    def _load_model(self):
        """加载spaCy模型"""
        try:
            # 尝试加载中文模型
            model_name = config_manager.get_nlp_config().spacy_model
            self.nlp = spacy.load(model_name)
            self.model_loaded = True
            logger.info(f"spaCy中文模型加载成功: {model_name}")
        except OSError:
            logger.warning(f"无法加载spaCy中文模型，请安装: python -m spacy download {model_name}")
            try:
                # 尝试加载英文模型作为备选
                self.nlp = spacy.load('en_core_web_sm')
                self.model_loaded = True
                logger.info("加载spaCy英文模型作为备选")
            except OSError:
                logger.error("无法加载任何spaCy模型")
                
    def detect_entities(self, text: str) -> List[NLPDetectionResult]:
        """使用spaCy检测命名实体"""
        if not self.model_loaded:
            return []
            
        try:
            doc = self.nlp(text)
            results = []
            
            for ent in doc.ents:
                # 映射spaCy标签到我们的类型
                entity_type = self._map_spacy_label(ent.label_)
                
                if entity_type:
                    confidence = self._calculate_confidence(ent)
                    
                    results.append(NLPDetectionResult(
                        text=ent.text,
                        start=ent.start_char,
                        end=ent.end_char,
                        label=entity_type,
                        confidence=confidence,
                        method='spacy_ner'
                    ))
                    
            return results
            
        except Exception as e:
            logger.error(f"spaCy实体识别失败: {e}")
            return []
            
    def _map_spacy_label(self, spacy_label: str) -> Optional[str]:
        """映射spaCy标签到我们的实体类型"""
        mapping = {
            'PERSON': 'name',           # 人名
            'ORG': 'company',           # 组织/公司
            'GPE': 'address',           # 地理政治实体
            'LOC': 'address',           # 地点
            'FACILITY': 'address',      # 设施
            'MONEY': 'financial',       # 金融信息
            'DATE': 'date',             # 日期
            'TIME': 'time',             # 时间
            'PERCENT': 'percentage',    # 百分比
            'ORDINAL': 'ordinal',       # 序数
            'CARDINAL': 'number'        # 基数
        }
        
        return mapping.get(spacy_label)
        
    def _calculate_confidence(self, entity) -> float:
        """计算实体置信度"""
        # spaCy没有直接的置信度，基于一些启发式规则
        base_confidence = 0.8
        
        # 根据实体长度调整
        if len(entity.text) < 2:
            base_confidence -= 0.2
        elif len(entity.text) > 10:
            base_confidence -= 0.1
            
        # 根据标签类型调整
        if entity.label_ in ['PERSON', 'ORG']:
            base_confidence += 0.1
            
        return max(0.5, min(0.95, base_confidence))

class JiebaSegmentDetector:
    """基于jieba分词的检测器"""
    
    def __init__(self):
        self.available = JIEBA_AVAILABLE
        if not self.available:
            logger.warning("jieba未安装，分词检测功能将不可用")
            
    def detect_entities(self, text: str) -> List[NLPDetectionResult]:
        """使用jieba进行词性标注和实体检测"""
        if not self.available:
            return []
            
        try:
            results = []
            words = pseg.cut(text)
            
            current_pos = 0
            for word, flag in words:
                # 查找词在文本中的位置
                start_pos = text.find(word, current_pos)
                if start_pos == -1:
                    current_pos += len(word)
                    continue
                    
                end_pos = start_pos + len(word)
                current_pos = end_pos
                
                # 根据词性标注判断实体类型
                entity_type = self._map_jieba_flag(flag)
                
                if entity_type and len(word) > 1:  # 过滤单字符
                    confidence = self._calculate_jieba_confidence(word, flag)
                    
                    results.append(NLPDetectionResult(
                        text=word,
                        start=start_pos,
                        end=end_pos,
                        label=entity_type,
                        confidence=confidence,
                        method='jieba_seg'
                    ))
                    
            return results
            
        except Exception as e:
            logger.error(f"jieba分词检测失败: {e}")
            return []
            
    def _map_jieba_flag(self, flag: str) -> Optional[str]:
        """映射jieba词性标注到实体类型"""
        mapping = {
            'nr': 'name',        # 人名
            'ns': 'address',     # 地名
            'nt': 'company',     # 机构名
            'nz': 'other_name',  # 其他专名
        }
        
        return mapping.get(flag)
        
    def _calculate_jieba_confidence(self, word: str, flag: str) -> float:
        """计算jieba检测的置信度"""
        base_confidence = 0.7
        
        # 根据词性调整
        if flag == 'nr':  # 人名
            base_confidence = 0.75
        elif flag == 'ns':  # 地名
            base_confidence = 0.8
        elif flag == 'nt':  # 机构名
            base_confidence = 0.7
            
        # 根据词长度调整
        if len(word) >= 3:
            base_confidence += 0.1
            
        return min(0.9, base_confidence)

class NLPDetector:
    """综合NLP检测器"""
    
    def __init__(self):
        self.spacy_detector = SpacyNLPDetector()
        self.jieba_detector = JiebaSegmentDetector()
        self.name_detector = ChineseNameDetector()
        
        logger.info("NLP检测器初始化完成")
        
    def detect_entities(self, text: str) -> List[NLPDetectionResult]:
        """综合使用多种NLP方法检测实体"""
        all_results = []
        
        # spaCy检测
        if self.spacy_detector.model_loaded:
            spacy_results = self.spacy_detector.detect_entities(text)
            all_results.extend(spacy_results)
            logger.debug(f"spaCy检测到 {len(spacy_results)} 个实体")
            
        # jieba检测
        if self.jieba_detector.available:
            jieba_results = self.jieba_detector.detect_entities(text)
            all_results.extend(jieba_results)
            logger.debug(f"jieba检测到 {len(jieba_results)} 个实体")
            
        # 中文姓名专门检测
        name_results = self.name_detector.detect_names(text)
        all_results.extend(name_results)
        logger.debug(f"姓名检测器检测到 {len(name_results)} 个姓名")
        
        # 合并和去重
        merged_results = self._merge_results(all_results)
        
        logger.info(f"NLP检测完成，共检测到 {len(merged_results)} 个实体")
        return merged_results
        
    def _merge_results(self, results: List[NLPDetectionResult]) -> List[NLPDetectionResult]:
        """合并和去重检测结果"""
        if not results:
            return results
            
        # 按位置排序
        results.sort(key=lambda x: (x.start, x.end))
        
        merged = []
        for result in results:
            # 检查是否与已有结果重叠
            overlapped = False
            for existing in merged:
                if self._is_overlapping(result, existing):
                    # 如果重叠，保留置信度更高的
                    if result.confidence > existing.confidence:
                        merged.remove(existing)
                        merged.append(result)
                    overlapped = True
                    break
                    
            if not overlapped:
                merged.append(result)
                
        return sorted(merged, key=lambda x: x.start)
        
    def _is_overlapping(self, result1: NLPDetectionResult, result2: NLPDetectionResult) -> bool:
        """检查两个结果是否重叠"""
        return not (result1.end <= result2.start or result2.end <= result1.start)
        
    def get_supported_entity_types(self) -> List[str]:
        """获取支持的实体类型"""
        return ['name', 'company', 'address', 'date', 'time', 'financial', 'other_name']
        
    def is_available(self) -> bool:
        """检查NLP检测器是否可用"""
        return (self.spacy_detector.model_loaded or 
                self.jieba_detector.available or
                True)  # 姓名检测器总是可用