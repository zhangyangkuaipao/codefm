#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文档提取器管理器
统一管理各种格式的文档文本提取功能
"""

import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass

from src.core.extractors.pdf_extractor import PDFExtractor, ExtractionResult as PDFResult
from src.core.extractors.word_extractor import WordExtractor, ExtractionResult as WordResult  
from src.core.extractors.excel_extractor import ExcelExtractor, ExtractionResult as ExcelResult
from src.core.extractors.text_extractor import TextExtractor, ExtractionResult as TextResult
from src.utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class UnifiedExtractionResult:
    """统一的文本提取结果"""
    text: str                    # 提取的文本内容
    file_path: str               # 文件路径
    file_type: str               # 文件类型
    metadata: Dict[str, Any]     # 文档元数据
    success: bool                # 是否提取成功
    error_message: str = ""      # 错误信息
    extractor_used: str = ""     # 使用的提取器
    statistics: Dict[str, Any] = None  # 统计信息

class DocumentExtractorManager:
    """文档提取器管理器"""
    
    def __init__(self):
        """初始化提取器管理器"""
        self.extractors = {}
        self._initialize_extractors()
        
    def _initialize_extractors(self):
        """初始化各种格式的提取器"""
        # PDF提取器
        self.extractors['pdf'] = PDFExtractor()
        logger.info("PDF提取器已初始化")
        
        # Word提取器
        self.extractors['word'] = WordExtractor()
        logger.info("Word提取器已初始化")
        
        # Excel提取器
        self.extractors['excel'] = ExcelExtractor()
        logger.info("Excel提取器已初始化")
        
        # 文本提取器
        self.extractors['text'] = TextExtractor()
        logger.info("文本提取器已初始化")
        
        logger.info("文档提取器管理器初始化完成")
        
    def extract(self, file_path: str) -> UnifiedExtractionResult:
        """提取文档文本内容"""
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                return UnifiedExtractionResult(
                    text="",
                    file_path=str(file_path),
                    file_type="unknown",
                    metadata={},
                    success=False,
                    error_message=f"文件不存在: {file_path}"
                )
                
            # 判断文件类型并选择合适的提取器
            extractor_name, extractor = self._get_extractor_for_file(file_path)
            
            if not extractor:
                return UnifiedExtractionResult(
                    text="",
                    file_path=str(file_path),
                    file_type=file_path.suffix.lower(),
                    metadata={},
                    success=False,
                    error_message=f"不支持的文件格式: {file_path.suffix}"
                )
                
            logger.info(f"使用 {extractor_name} 提取器处理文件: {file_path.name}")
            
            # 执行文本提取
            result = extractor.extract(str(file_path))
            
            # 转换为统一格式
            unified_result = self._convert_to_unified_result(
                result, str(file_path), extractor_name
            )
            
            logger.info(f"文档提取完成: {file_path.name}, 成功: {unified_result.success}")
            return unified_result
            
        except Exception as e:
            error_msg = f"文档提取出错: {e}"
            logger.error(error_msg)
            
            return UnifiedExtractionResult(
                text="",
                file_path=str(file_path),
                file_type="unknown",
                metadata={},
                success=False,
                error_message=error_msg
            )
            
    def _get_extractor_for_file(self, file_path: Path) -> tuple:
        """根据文件类型选择合适的提取器"""
        file_ext = file_path.suffix.lower()
        
        # PDF文件
        if file_ext == '.pdf':
            return 'pdf', self.extractors['pdf']
            
        # Word文件
        elif file_ext in ['.docx', '.docm']:
            return 'word', self.extractors['word']
            
        # Excel文件
        elif file_ext in ['.xlsx', '.xlsm', '.xls']:
            return 'excel', self.extractors['excel']
            
        # 文本文件
        elif self.extractors['text'].is_supported(str(file_path)):
            return 'text', self.extractors['text']
            
        return None, None
        
    def _convert_to_unified_result(self, result: Union[PDFResult, WordResult, ExcelResult, TextResult], 
                                 file_path: str, extractor_name: str) -> UnifiedExtractionResult:
        """转换为统一的提取结果格式"""
        
        # 确定文件类型
        file_ext = Path(file_path).suffix.lower()
        
        # 生成统计信息
        statistics = {
            'text_length': len(result.text),
            'word_count': len(result.text.split()) if result.text else 0,
            'character_count': len(result.text) if result.text else 0
        }
        
        # 根据提取器类型添加特定统计信息
        if extractor_name == 'pdf':
            statistics['page_count'] = result.page_count
        elif extractor_name == 'word':
            statistics['paragraph_count'] = result.paragraph_count
        elif extractor_name == 'excel':
            statistics['sheet_count'] = result.sheet_count
        elif extractor_name == 'text':
            statistics['line_count'] = result.line_count
            
        return UnifiedExtractionResult(
            text=result.text,
            file_path=file_path,
            file_type=file_ext,
            metadata=result.metadata,
            success=result.success,
            error_message=result.error_message,
            extractor_used=extractor_name,
            statistics=statistics
        )
        
    def extract_batch(self, file_paths: List[str]) -> List[UnifiedExtractionResult]:
        """批量提取多个文档"""
        results = []
        
        logger.info(f"开始批量提取 {len(file_paths)} 个文档")
        
        for i, file_path in enumerate(file_paths):
            try:
                logger.info(f"处理文件 {i+1}/{len(file_paths)}: {Path(file_path).name}")
                result = self.extract(file_path)
                results.append(result)
            except Exception as e:
                logger.error(f"处理文件 {file_path} 时出错: {e}")
                results.append(UnifiedExtractionResult(
                    text="",
                    file_path=file_path,
                    file_type="unknown",
                    metadata={},
                    success=False,
                    error_message=str(e)
                ))
                
        successful_count = sum(1 for r in results if r.success)
        logger.info(f"批量提取完成: 成功 {successful_count}/{len(file_paths)} 个文档")
        
        return results
        
    def get_supported_formats(self) -> Dict[str, List[str]]:
        """获取所有支持的文件格式"""
        formats = {}
        
        for name, extractor in self.extractors.items():
            try:
                formats[name] = extractor.get_supported_formats()
            except:
                formats[name] = []
                
        return formats
        
    def is_supported(self, file_path: str) -> bool:
        """检查是否支持该文件格式"""
        file_path = Path(file_path)
        
        for extractor in self.extractors.values():
            try:
                if extractor.is_supported(str(file_path)):
                    return True
            except:
                continue
                
        return False
        
    def get_extractor_info(self) -> Dict[str, Dict[str, Any]]:
        """获取提取器信息"""
        info = {}
        
        for name, extractor in self.extractors.items():
            try:
                info[name] = {
                    'name': name,
                    'class': extractor.__class__.__name__,
                    'supported_formats': extractor.get_supported_formats(),
                    'available': True
                }
            except Exception as e:
                info[name] = {
                    'name': name,
                    'class': extractor.__class__.__name__,
                    'supported_formats': [],
                    'available': False,
                    'error': str(e)
                }
                
        return info
        
    def extract_with_structure(self, file_path: str) -> Dict[str, Any]:
        """提取文档结构信息"""
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                return {'success': False, 'error': f'文件不存在: {file_path}'}
                
            # 获取对应的提取器
            extractor_name, extractor = self._get_extractor_for_file(file_path)
            
            if not extractor:
                return {'success': False, 'error': f'不支持的文件格式: {file_path.suffix}'}
                
            # 检查提取器是否支持结构提取
            if not hasattr(extractor, 'extract_with_structure'):
                return {'success': False, 'error': f'{extractor_name}提取器不支持结构提取'}
                
            return extractor.extract_with_structure(str(file_path))
            
        except Exception as e:
            logger.error(f"提取文档结构时出错: {e}")
            return {'success': False, 'error': str(e)}
            
    def validate_files(self, file_paths: List[str]) -> Dict[str, Any]:
        """验证文件列表"""
        validation_result = {
            'total_files': len(file_paths),
            'valid_files': [],
            'invalid_files': [],
            'unsupported_files': [],
            'missing_files': []
        }
        
        for file_path in file_paths:
            file_path = Path(file_path)
            
            # 检查文件是否存在
            if not file_path.exists():
                validation_result['missing_files'].append({
                    'path': str(file_path),
                    'reason': '文件不存在'
                })
                continue
                
            # 检查是否为文件（而不是目录）
            if not file_path.is_file():
                validation_result['invalid_files'].append({
                    'path': str(file_path),
                    'reason': '不是文件'
                })
                continue
                
            # 检查是否支持该格式
            if not self.is_supported(str(file_path)):
                validation_result['unsupported_files'].append({
                    'path': str(file_path),
                    'reason': f'不支持的文件格式: {file_path.suffix}'
                })
                continue
                
            # 文件有效
            validation_result['valid_files'].append(str(file_path))
            
        return validation_result