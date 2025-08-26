#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Word文档提取器
使用python-docx提取Word文档中的文本内容
"""

import os
from pathlib import Path
from typing import Dict, Any, List
from dataclasses import dataclass

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

from src.utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class ExtractionResult:
    """文本提取结果数据类"""
    text: str                    # 提取的文本内容
    paragraph_count: int         # 段落数量
    metadata: Dict[str, Any]     # 文档元数据
    success: bool                # 是否提取成功
    error_message: str = ""      # 错误信息

class WordExtractor:
    """Word文档提取器"""
    
    def __init__(self):
        """初始化Word提取器"""
        if not DOCX_AVAILABLE:
            logger.warning("python-docx未安装，Word提取功能将不可用")
            
    def extract(self, file_path: str) -> ExtractionResult:
        """提取Word文档文本"""
        if not DOCX_AVAILABLE:
            return ExtractionResult(
                text="",
                paragraph_count=0,
                metadata={},
                success=False,
                error_message="python-docx未安装"
            )
            
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                return ExtractionResult(
                    text="",
                    paragraph_count=0,
                    metadata={},
                    success=False,
                    error_message=f"文件不存在: {file_path}"
                )
                
            # 打开Word文档
            doc = Document(file_path)
            
            # 提取段落文本
            paragraphs = []
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:  # 只添加非空段落
                    paragraphs.append(text)
                    
            # 提取表格文本
            table_texts = []
            for table in doc.tables:
                table_content = []
                for row in table.rows:
                    row_content = []
                    for cell in row.cells:
                        cell_text = cell.text.strip()
                        if cell_text:
                            row_content.append(cell_text)
                    if row_content:
                        table_content.append(" | ".join(row_content))
                        
                if table_content:
                    table_texts.append("\\n".join(table_content))
                    
            # 获取文档属性/元数据
            metadata = {}
            try:
                props = doc.core_properties
                metadata = {
                    'title': props.title or '',
                    'author': props.author or '',
                    'subject': props.subject or '',
                    'keywords': props.keywords or '',
                    'comments': props.comments or '',
                    'created': str(props.created) if props.created else '',
                    'modified': str(props.modified) if props.modified else '',
                    'last_modified_by': props.last_modified_by or '',
                    'revision': str(props.revision) if props.revision else ''
                }
            except Exception as e:
                logger.warning(f"获取Word文档属性时出错: {e}")
                
            # 合并所有文本内容
            all_texts = []
            
            # 添加段落文本
            if paragraphs:
                all_texts.append("=== 正文内容 ===")
                all_texts.extend(paragraphs)
                
            # 添加表格文本
            if table_texts:
                all_texts.append("\\n=== 表格内容 ===")
                all_texts.extend(table_texts)
                
            full_text = "\\n".join(all_texts)
            paragraph_count = len(paragraphs)
            
            logger.info(f"成功提取Word文档: {file_path.name}, 段落数: {paragraph_count}, 表格数: {len(table_texts)}, 文本长度: {len(full_text)}")
            
            return ExtractionResult(
                text=full_text,
                paragraph_count=paragraph_count,
                metadata=metadata,
                success=True
            )
            
        except Exception as e:
            error_msg = f"提取Word文档失败: {e}"
            logger.error(error_msg)
            
            return ExtractionResult(
                text="",
                paragraph_count=0,
                metadata={},
                success=False,
                error_message=error_msg
            )
            
    def is_supported(self, file_path: str) -> bool:
        """检查是否支持该文件格式"""
        if not DOCX_AVAILABLE:
            return False
            
        file_path = Path(file_path)
        return file_path.suffix.lower() in ['.docx', '.docm']
        
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式"""
        return ['.docx', '.docm'] if DOCX_AVAILABLE else []
        
    def extract_with_structure(self, file_path: str) -> Dict[str, Any]:
        """提取Word文档并保持结构信息"""
        result = self.extract(file_path)
        
        if not result.success:
            return {'success': False, 'error': result.error_message}
            
        try:
            doc = Document(file_path)
            
            # 详细结构信息
            structure = {
                'paragraphs': [],
                'tables': [],
                'metadata': result.metadata,
                'full_text': result.text,
                'statistics': {
                    'paragraph_count': result.paragraph_count,
                    'table_count': len(doc.tables),
                    'text_length': len(result.text)
                }
            }
            
            # 提取段落详细信息
            for i, para in enumerate(doc.paragraphs):
                if para.text.strip():
                    para_info = {
                        'index': i,
                        'text': para.text.strip(),
                        'style': para.style.name if para.style else 'Normal',
                        'alignment': str(para.alignment) if para.alignment else 'Left'
                    }
                    structure['paragraphs'].append(para_info)
                    
            # 提取表格详细信息
            for i, table in enumerate(doc.tables):
                table_data = []
                for row in table.rows:
                    row_data = []
                    for cell in row.cells:
                        row_data.append(cell.text.strip())
                    table_data.append(row_data)
                    
                table_info = {
                    'index': i,
                    'rows': len(table.rows),
                    'columns': len(table.columns) if table.rows else 0,
                    'data': table_data
                }
                structure['tables'].append(table_info)
                
            structure['success'] = True
            return structure
            
        except Exception as e:
            logger.error(f"提取Word文档结构时出错: {e}")
            return {'success': False, 'error': str(e)}
            
    def extract_styles(self, file_path: str) -> Dict[str, Any]:
        """提取文档样式信息"""
        if not DOCX_AVAILABLE:
            return {'success': False, 'error': 'python-docx未安装'}
            
        try:
            doc = Document(file_path)
            
            styles_info = {
                'paragraph_styles': [],
                'character_styles': [],
                'table_styles': [],
                'numbering_styles': []
            }
            
            # 提取样式信息
            for style in doc.styles:
                style_info = {
                    'name': style.name,
                    'type': str(style.type),
                    'builtin': style.builtin
                }
                
                if 'paragraph' in str(style.type).lower():
                    styles_info['paragraph_styles'].append(style_info)
                elif 'character' in str(style.type).lower():
                    styles_info['character_styles'].append(style_info)
                elif 'table' in str(style.type).lower():
                    styles_info['table_styles'].append(style_info)
                elif 'numbering' in str(style.type).lower():
                    styles_info['numbering_styles'].append(style_info)
                    
            styles_info['success'] = True
            return styles_info
            
        except Exception as e:
            logger.error(f"提取Word文档样式时出错: {e}")
            return {'success': False, 'error': str(e)}