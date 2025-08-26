#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF文档提取器
使用PyPDF2提取PDF文档中的文本内容
"""

import os
from pathlib import Path
from typing import Dict, Any, List
from dataclasses import dataclass

try:
    import PyPDF2
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False

from src.utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class ExtractionResult:
    """文本提取结果数据类"""
    text: str                    # 提取的文本内容
    page_count: int              # 页面数量
    metadata: Dict[str, Any]     # 文档元数据
    success: bool                # 是否提取成功
    error_message: str = ""      # 错误信息

class PDFExtractor:
    """PDF文档提取器"""
    
    def __init__(self):
        """初始化PDF提取器"""
        if not PYPDF2_AVAILABLE:
            logger.warning("PyPDF2未安装，PDF提取功能将不可用")
            
    def extract(self, file_path: str) -> ExtractionResult:
        """提取PDF文档文本"""
        if not PYPDF2_AVAILABLE:
            return ExtractionResult(
                text="",
                page_count=0,
                metadata={},
                success=False,
                error_message="PyPDF2未安装"
            )
            
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                return ExtractionResult(
                    text="",
                    page_count=0,
                    metadata={},
                    success=False,
                    error_message=f"文件不存在: {file_path}"
                )
                
            # 打开PDF文件
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # 获取页面数量
                page_count = len(pdf_reader.pages)
                
                # 提取文本
                text_content = []
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():  # 只添加非空页面
                            text_content.append(f"--- 第{page_num + 1}页 ---\\n{page_text}")
                    except Exception as e:
                        logger.warning(f"提取第{page_num + 1}页文本时出错: {e}")
                        
                # 获取文档元数据
                metadata = {}
                try:
                    if pdf_reader.metadata:
                        metadata = {
                            'title': pdf_reader.metadata.get('/Title', ''),
                            'author': pdf_reader.metadata.get('/Author', ''),
                            'subject': pdf_reader.metadata.get('/Subject', ''),
                            'creator': pdf_reader.metadata.get('/Creator', ''),
                            'producer': pdf_reader.metadata.get('/Producer', ''),
                            'creation_date': str(pdf_reader.metadata.get('/CreationDate', '')),
                            'modification_date': str(pdf_reader.metadata.get('/ModDate', ''))
                        }
                except Exception as e:
                    logger.warning(f"获取PDF元数据时出错: {e}")
                    
                # 合并所有文本
                full_text = "\\n\\n".join(text_content)
                
                logger.info(f"成功提取PDF文档: {file_path.name}, 页数: {page_count}, 文本长度: {len(full_text)}")
                
                return ExtractionResult(
                    text=full_text,
                    page_count=page_count,
                    metadata=metadata,
                    success=True
                )
                
        except Exception as e:
            error_msg = f"提取PDF文档失败: {e}"
            logger.error(error_msg)
            
            return ExtractionResult(
                text="",
                page_count=0,
                metadata={},
                success=False,
                error_message=error_msg
            )
            
    def is_supported(self, file_path: str) -> bool:
        """检查是否支持该文件格式"""
        if not PYPDF2_AVAILABLE:
            return False
            
        file_path = Path(file_path)
        return file_path.suffix.lower() == '.pdf'
        
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式"""
        return ['.pdf'] if PYPDF2_AVAILABLE else []
        
    def extract_with_structure(self, file_path: str) -> Dict[str, Any]:
        """提取PDF文档并保持结构信息"""
        result = self.extract(file_path)
        
        if not result.success:
            return {'success': False, 'error': result.error_message}
            
        # 尝试解析文档结构
        structure = {
            'pages': [],
            'total_pages': result.page_count,
            'metadata': result.metadata,
            'full_text': result.text
        }
        
        try:
            # 按页面分割文本
            pages_text = result.text.split('--- 第')
            for i, page_text in enumerate(pages_text[1:], 1):  # 跳过第一个空元素
                page_content = page_text.split(' ---\\n', 1)
                if len(page_content) == 2:
                    page_number = i
                    page_text_content = page_content[1]
                    
                    structure['pages'].append({
                        'page_number': page_number,
                        'text': page_text_content,
                        'text_length': len(page_text_content)
                    })
                    
        except Exception as e:
            logger.warning(f"解析PDF结构时出错: {e}")
            
        structure['success'] = True
        return structure