#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块
负责加载和管理应用程序配置
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass
from src.utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class AppConfig:
    """应用配置数据类"""
    name: str
    version: str
    author: str
    description: str

@dataclass
class OCRConfig:
    """OCR配置数据类"""
    engine: str
    lang: str
    use_angle_cls: bool
    use_space_char: bool

@dataclass
class NLPConfig:
    """NLP配置数据类"""
    spacy_model: str
    use_jieba: bool

@dataclass
class SensitiveTypeConfig:
    """敏感信息类型配置"""
    enabled: bool
    patterns: Optional[list] = None
    min_length: Optional[int] = None
    max_length: Optional[int] = None

@dataclass
class MaskingStrategyConfig:
    """脱敏策略配置"""
    method: str  # full, partial, fake, tag
    mask_char: Optional[str] = None
    keep_first: Optional[int] = None
    keep_last: Optional[int] = None
    fake_names: Optional[list] = None
    tag: Optional[str] = None

@dataclass
class CloudVerificationConfig:
    """云端验证配置"""
    enabled: bool
    providers: Dict[str, Dict[str, Any]]

@dataclass
class FileProcessingConfig:
    """文件处理配置"""
    supported_formats: list
    max_file_size: int
    output_suffix: str

@dataclass
class LoggingConfig:
    """日志配置"""
    level: str
    file: str
    max_size: str
    backup_count: int

class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = Path(config_path)
        self._config_data = {}
        self.load_config()
        
    def load_config(self) -> None:
        """加载配置文件"""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self._config_data = yaml.safe_load(f)
                logger.info(f"配置文件已加载: {self.config_path}")
            else:
                logger.warning(f"配置文件不存在: {self.config_path}，使用默认配置")
                self._create_default_config()
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            self._create_default_config()
            
    def _create_default_config(self) -> None:
        """创建默认配置"""
        self._config_data = {
            'app': {
                'name': '文件脱敏工具',
                'version': '1.0.0',
                'author': 'Qoder Assistant',
                'description': '本地文件敏感信息识别和脱敏工具'
            },
            'ocr': {
                'engine': 'paddleocr',
                'lang': 'ch',
                'use_angle_cls': True,
                'use_space_char': True
            },
            'nlp': {
                'spacy_model': 'zh_core_web_sm',
                'use_jieba': True
            },
            'sensitive_types': {
                'phone': {'enabled': True, 'patterns': ['1[3-9]\\d{9}', '0\\d{2,3}-?\\d{7,8}']},
                'email': {'enabled': True, 'patterns': ['\\w+@\\w+\\.\\w+']},
                'id_card': {'enabled': True, 'patterns': ['\\d{17}[\\dXx]']},
                'name': {'enabled': True, 'min_length': 2, 'max_length': 4},
                'address': {'enabled': True},
                'company': {'enabled': True}
            },
            'masking_strategies': {
                'phone': {'method': 'partial', 'mask_char': '*', 'keep_first': 3, 'keep_last': 4},
                'email': {'method': 'partial', 'mask_char': '*', 'keep_first': 2, 'keep_last': 0},
                'name': {'method': 'fake', 'fake_names': ['张三', '李四', '王五', '赵六']},
                'address': {'method': 'tag', 'tag': '[地址]'},
                'company': {'method': 'tag', 'tag': '[公司名称]'}
            },
            'cloud_verification': {
                'enabled': True,
                'providers': {
                    'openai': {'api_key': '', 'model': 'gpt-3.5-turbo', 'max_tokens': 1000},
                    'qianwen': {'api_key': '', 'model': 'qwen-turbo'}
                }
            },
            'file_processing': {
                'supported_formats': ['.pdf', '.docx', '.xlsx', '.txt', '.png', '.jpg', '.jpeg'],
                'max_file_size': 50,
                'output_suffix': '_masked'
            },
            'logging': {
                'level': 'INFO',
                'file': 'logs/app.log',
                'max_size': '10MB',
                'backup_count': 5
            }
        }
        
    def save_config(self) -> None:
        """保存配置到文件"""
        try:
            # 确保配置目录存在
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self._config_data, f, default_flow_style=False, 
                         allow_unicode=True, indent=2)
            logger.info(f"配置已保存到: {self.config_path}")
        except Exception as e:
            logger.error(f"保存配置文件失败: {e}")
            
    def get_app_config(self) -> AppConfig:
        """获取应用配置"""
        app_data = self._config_data.get('app', {})
        return AppConfig(**app_data)
        
    def get_ocr_config(self) -> OCRConfig:
        """获取OCR配置"""
        ocr_data = self._config_data.get('ocr', {})
        return OCRConfig(**ocr_data)
        
    def get_nlp_config(self) -> NLPConfig:
        """获取NLP配置"""
        nlp_data = self._config_data.get('nlp', {})
        return NLPConfig(**nlp_data)
        
    def get_sensitive_type_config(self, type_name: str) -> SensitiveTypeConfig:
        """获取敏感信息类型配置"""
        types_data = self._config_data.get('sensitive_types', {})
        type_data = types_data.get(type_name, {'enabled': False})
        return SensitiveTypeConfig(**type_data)
        
    def get_masking_strategy_config(self, type_name: str) -> MaskingStrategyConfig:
        """获取脱敏策略配置"""
        strategies_data = self._config_data.get('masking_strategies', {})
        strategy_data = strategies_data.get(type_name, {'method': 'tag', 'tag': f'[{type_name}]'})
        return MaskingStrategyConfig(**strategy_data)
        
    def get_cloud_verification_config(self) -> CloudVerificationConfig:
        """获取云端验证配置"""
        cloud_data = self._config_data.get('cloud_verification', {'enabled': False, 'providers': {}})
        return CloudVerificationConfig(**cloud_data)
        
    def get_file_processing_config(self) -> FileProcessingConfig:
        """获取文件处理配置"""
        file_data = self._config_data.get('file_processing', {})
        return FileProcessingConfig(**file_data)
        
    def get_logging_config(self) -> LoggingConfig:
        """获取日志配置"""
        log_data = self._config_data.get('logging', {})
        return LoggingConfig(**log_data)
        
    def update_config(self, section: str, key: str, value: Any) -> None:
        """更新配置项"""
        if section not in self._config_data:
            self._config_data[section] = {}
        self._config_data[section][key] = value
        logger.info(f"配置已更新: {section}.{key} = {value}")
        
    def get_config_value(self, section: str, key: str, default: Any = None) -> Any:
        """获取配置值"""
        return self._config_data.get(section, {}).get(key, default)

# 全局配置管理器实例
config_manager = ConfigManager()