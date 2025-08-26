#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
纯文本文件提取器
处理.txt等纯文本文件
"""

import os
import chardet
from pathlib import Path
from typing import Dict, Any, List
from dataclasses import dataclass

from src.utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class ExtractionResult:
    """文本提取结果数据类"""
    text: str                    # 提取的文本内容
    line_count: int              # 行数
    metadata: Dict[str, Any]     # 文件元数据
    success: bool                # 是否提取成功
    error_message: str = ""      # 错误信息

class TextExtractor:
    """纯文本提取器"""
    
    def __init__(self):
        """初始化文本提取器"""
        self.supported_encodings = [
            'utf-8', 'utf-8-sig', 'gbk', 'gb2312', 'gb18030',
            'big5', 'latin1', 'ascii', 'cp1252'
        ]
        
    def extract(self, file_path: str) -> ExtractionResult:
        """提取文本文件内容"""
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                return ExtractionResult(
                    text="",
                    line_count=0,
                    metadata={},
                    success=False,
                    error_message=f"文件不存在: {file_path}"
                )
                
            # 检测文件编码
            encoding = self._detect_encoding(file_path)
            
            # 读取文件内容
            try:
                with open(file_path, 'r', encoding=encoding, errors='replace') as f:
                    content = f.read()
            except UnicodeDecodeError:
                # 如果检测到的编码失败，尝试其他编码
                content = self._read_with_fallback_encoding(file_path)
                
            # 统计行数
            lines = content.splitlines()
            line_count = len(lines)
            
            # 获取文件元数据
            metadata = self._get_file_metadata(file_path, encoding)
            
            logger.info(f"成功提取文本文件: {file_path.name}, 编码: {encoding}, 行数: {line_count}, 文本长度: {len(content)}")
            
            return ExtractionResult(
                text=content,
                line_count=line_count,
                metadata=metadata,
                success=True
            )
            
        except Exception as e:
            error_msg = f"提取文本文件失败: {e}"
            logger.error(error_msg)
            
            return ExtractionResult(
                text="",
                line_count=0,
                metadata={},
                success=False,
                error_message=error_msg
            )
            
    def _detect_encoding(self, file_path: Path) -> str:
        """检测文件编码"""
        try:
            # 读取文件的前几KB来检测编码
            with open(file_path, 'rb') as f:
                raw_data = f.read(10240)  # 读取10KB
                
            # 使用chardet检测编码
            result = chardet.detect(raw_data)
            detected_encoding = result['encoding']
            confidence = result['confidence']
            
            logger.debug(f"检测到编码: {detected_encoding}, 置信度: {confidence}")
            
            # 如果检测置信度较高且编码在支持列表中，使用检测结果
            if confidence > 0.8 and detected_encoding and detected_encoding.lower() in [enc.lower() for enc in self.supported_encodings]:
                return detected_encoding
                
            # 否则尝试常用编码
            for encoding in ['utf-8', 'gbk', 'gb2312']:
                try:
                    raw_data.decode(encoding)
                    return encoding
                except UnicodeDecodeError:
                    continue
                    
            # 最后使用utf-8作为默认编码
            return 'utf-8'
            
        except Exception as e:
            logger.warning(f"编码检测失败: {e}，使用默认编码utf-8")
            return 'utf-8'
            
    def _read_with_fallback_encoding(self, file_path: Path) -> str:
        """使用备用编码读取文件"""
        for encoding in self.supported_encodings:
            try:
                with open(file_path, 'r', encoding=encoding, errors='replace') as f:
                    content = f.read()
                logger.info(f"使用备用编码 {encoding} 成功读取文件")
                return content
            except Exception:
                continue
                
        # 如果所有编码都失败，使用二进制模式读取并转换
        logger.warning("所有编码尝试失败，使用二进制模式读取")
        with open(file_path, 'rb') as f:
            raw_content = f.read()
            
        # 尝试解码，忽略错误
        for encoding in ['utf-8', 'gbk', 'latin1']:
            try:
                return raw_content.decode(encoding, errors='ignore')
            except:
                continue
                
        return str(raw_content, errors='ignore')
        
    def _get_file_metadata(self, file_path: Path, encoding: str) -> Dict[str, Any]:
        """获取文件元数据"""
        try:
            stat = file_path.stat()
            
            metadata = {
                'filename': file_path.name,
                'file_size': stat.st_size,
                'created_time': str(stat.st_ctime),
                'modified_time': str(stat.st_mtime),
                'accessed_time': str(stat.st_atime),
                'encoding': encoding,
                'file_extension': file_path.suffix.lower()
            }
            
            return metadata
            
        except Exception as e:
            logger.warning(f"获取文件元数据失败: {e}")
            return {'encoding': encoding}
            
    def is_supported(self, file_path: str) -> bool:
        """检查是否支持该文件格式"""
        file_path = Path(file_path)
        supported_extensions = {'.txt', '.md', '.csv', '.log', '.ini', '.conf', '.cfg', '.json', '.xml', '.html', '.htm', '.py', '.js', '.css', '.sql'}
        return file_path.suffix.lower() in supported_extensions
        
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式"""
        return ['.txt', '.md', '.csv', '.log', '.ini', '.conf', '.cfg', '.json', '.xml', '.html', '.htm']
        
    def extract_with_structure(self, file_path: str) -> Dict[str, Any]:
        """提取文本文件并分析结构"""
        result = self.extract(file_path)
        
        if not result.success:
            return {'success': False, 'error': result.error_message}
            
        try:
            lines = result.text.splitlines()
            
            structure = {
                'lines': [],
                'metadata': result.metadata,
                'statistics': {
                    'line_count': result.line_count,
                    'character_count': len(result.text),
                    'word_count': len(result.text.split()),
                    'empty_lines': 0,
                    'max_line_length': 0,
                    'avg_line_length': 0
                },
                'full_text': result.text
            }
            
            # 分析每行内容
            total_length = 0
            for i, line in enumerate(lines):
                line_info = {
                    'number': i + 1,
                    'content': line,
                    'length': len(line),
                    'is_empty': len(line.strip()) == 0
                }
                
                structure['lines'].append(line_info)
                
                if line_info['is_empty']:
                    structure['statistics']['empty_lines'] += 1
                    
                total_length += len(line)
                if len(line) > structure['statistics']['max_line_length']:
                    structure['statistics']['max_line_length'] = len(line)
                    
            # 计算平均行长度
            if result.line_count > 0:
                structure['statistics']['avg_line_length'] = total_length / result.line_count
                
            structure['success'] = True
            return structure
            
        except Exception as e:
            logger.error(f"分析文本结构时出错: {e}")
            return {'success': False, 'error': str(e)}
            
    def extract_csv_structure(self, file_path: str, delimiter: str = ',') -> Dict[str, Any]:
        """专门处理CSV文件结构"""
        if not file_path.lower().endswith('.csv'):
            return {'success': False, 'error': '不是CSV文件'}
            
        try:
            import csv
            
            file_path = Path(file_path)
            encoding = self._detect_encoding(file_path)
            
            structure = {
                'headers': [],
                'rows': [],
                'statistics': {
                    'row_count': 0,
                    'column_count': 0
                },
                'metadata': self._get_file_metadata(file_path, encoding)
            }
            
            with open(file_path, 'r', encoding=encoding, newline='') as f:
                # 尝试检测CSV方言
                sample = f.read(1024)
                f.seek(0)
                
                try:
                    dialect = csv.Sniffer().sniff(sample, delimiters=',;\\t|')
                    reader = csv.reader(f, dialect)
                except:
                    reader = csv.reader(f, delimiter=delimiter)
                
                rows = list(reader)
                
                if rows:
                    structure['headers'] = rows[0]
                    structure['rows'] = rows[1:] if len(rows) > 1 else []
                    structure['statistics']['row_count'] = len(rows) - 1
                    structure['statistics']['column_count'] = len(rows[0]) if rows else 0
                    
            structure['success'] = True
            return structure
            
        except Exception as e:
            logger.error(f"分析CSV结构时出错: {e}")
            return {'success': False, 'error': str(e)}