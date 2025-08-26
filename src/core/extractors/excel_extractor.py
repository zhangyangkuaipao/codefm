#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Excel文档提取器
使用openpyxl提取Excel文档中的文本内容
"""

import os
from pathlib import Path
from typing import Dict, Any, List, Union
from dataclasses import dataclass

try:
    from openpyxl import load_workbook
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

try:
    import xlrd
    XLRD_AVAILABLE = True
except ImportError:
    XLRD_AVAILABLE = False

from src.utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class ExtractionResult:
    """文本提取结果数据类"""
    text: str                    # 提取的文本内容
    sheet_count: int             # 工作表数量
    metadata: Dict[str, Any]     # 文档元数据
    success: bool                # 是否提取成功
    error_message: str = ""      # 错误信息

class ExcelExtractor:
    """Excel文档提取器"""
    
    def __init__(self):
        """初始化Excel提取器"""
        if not OPENPYXL_AVAILABLE and not XLRD_AVAILABLE:
            logger.warning("openpyxl和xlrd都未安装，Excel提取功能将不可用")
        elif not OPENPYXL_AVAILABLE:
            logger.warning("openpyxl未安装，只支持.xls格式")
        elif not XLRD_AVAILABLE:
            logger.warning("xlrd未安装，只支持.xlsx格式")
            
    def extract(self, file_path: str) -> ExtractionResult:
        """提取Excel文档文本"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            return ExtractionResult(
                text="",
                sheet_count=0,
                metadata={},
                success=False,
                error_message=f"文件不存在: {file_path}"
            )
            
        # 根据文件扩展名选择合适的提取方法
        file_ext = file_path.suffix.lower()
        
        if file_ext in ['.xlsx', '.xlsm']:
            return self._extract_xlsx(file_path)
        elif file_ext == '.xls':
            return self._extract_xls(file_path)
        else:
            return ExtractionResult(
                text="",
                sheet_count=0,
                metadata={},
                success=False,
                error_message=f"不支持的文件格式: {file_ext}"
            )
            
    def _extract_xlsx(self, file_path: Path) -> ExtractionResult:
        """提取.xlsx/.xlsm文件"""
        if not OPENPYXL_AVAILABLE:
            return ExtractionResult(
                text="",
                sheet_count=0,
                metadata={},
                success=False,
                error_message="openpyxl未安装，无法处理.xlsx文件"
            )
            
        try:
            # 加载工作簿
            workbook = load_workbook(file_path, read_only=True, data_only=True)
            sheet_names = workbook.sheetnames
            sheet_count = len(sheet_names)
            
            # 提取所有工作表的内容
            all_sheets_content = []
            
            for sheet_name in sheet_names:
                try:
                    worksheet = workbook[sheet_name]
                    sheet_content = self._extract_worksheet_content(worksheet, sheet_name)
                    if sheet_content.strip():
                        all_sheets_content.append(sheet_content)
                except Exception as e:
                    logger.warning(f"提取工作表 '{sheet_name}' 时出错: {e}")
                    
            # 获取元数据
            metadata = {}
            try:
                props = workbook.properties
                metadata = {
                    'title': props.title or '',
                    'subject': props.subject or '',
                    'creator': props.creator or '',
                    'keywords': props.keywords or '',
                    'description': props.description or '',
                    'created': str(props.created) if props.created else '',
                    'modified': str(props.modified) if props.modified else '',
                    'last_modified_by': props.lastModifiedBy or ''
                }
            except Exception as e:
                logger.warning(f"获取Excel元数据时出错: {e}")
                
            # 合并所有内容
            full_text = "\\n\\n".join(all_sheets_content)
            
            # 关闭工作簿
            workbook.close()
            
            logger.info(f"成功提取Excel文档: {file_path.name}, 工作表数: {sheet_count}, 文本长度: {len(full_text)}")
            
            return ExtractionResult(
                text=full_text,
                sheet_count=sheet_count,
                metadata=metadata,
                success=True
            )
            
        except Exception as e:
            error_msg = f"提取Excel文档失败: {e}"
            logger.error(error_msg)
            
            return ExtractionResult(
                text="",
                sheet_count=0,
                metadata={},
                success=False,
                error_message=error_msg
            )
            
    def _extract_xls(self, file_path: Path) -> ExtractionResult:
        """提取.xls文件"""
        if not XLRD_AVAILABLE:
            return ExtractionResult(
                text="",
                sheet_count=0,
                metadata={},
                success=False,
                error_message="xlrd未安装，无法处理.xls文件"
            )
            
        try:
            import xlrd
            
            # 打开工作簿
            workbook = xlrd.open_workbook(file_path)
            sheet_names = workbook.sheet_names()
            sheet_count = len(sheet_names)
            
            # 提取所有工作表的内容
            all_sheets_content = []
            
            for sheet_name in sheet_names:
                try:
                    worksheet = workbook.sheet_by_name(sheet_name)
                    sheet_content = self._extract_xls_worksheet_content(worksheet, sheet_name)
                    if sheet_content.strip():
                        all_sheets_content.append(sheet_content)
                except Exception as e:
                    logger.warning(f"提取工作表 '{sheet_name}' 时出错: {e}")
                    
            # 合并所有内容
            full_text = "\\n\\n".join(all_sheets_content)
            
            logger.info(f"成功提取Excel文档: {file_path.name}, 工作表数: {sheet_count}, 文本长度: {len(full_text)}")
            
            return ExtractionResult(
                text=full_text,
                sheet_count=sheet_count,
                metadata={},  # xlrd不支持获取详细元数据
                success=True
            )
            
        except Exception as e:
            error_msg = f"提取Excel文档失败: {e}"
            logger.error(error_msg)
            
            return ExtractionResult(
                text="",
                sheet_count=0,
                metadata={},
                success=False,
                error_message=error_msg
            )
            
    def _extract_worksheet_content(self, worksheet, sheet_name: str) -> str:
        """提取工作表内容(openpyxl)"""
        content_lines = [f"=== 工作表: {sheet_name} ==="]
        
        # 获取工作表的实际使用范围
        if worksheet.max_row == 1 and worksheet.max_column == 1:
            # 空工作表
            return ""
            
        try:
            # 逐行提取数据
            for row in worksheet.iter_rows(values_only=True):
                # 过滤空行和只包含None的行
                row_values = [str(cell) if cell is not None else "" for cell in row]
                row_text = " | ".join(row_values).strip()
                
                if row_text and row_text != " | " * (len(row_values) - 1):
                    content_lines.append(row_text)
                    
        except Exception as e:
            logger.warning(f"提取工作表行数据时出错: {e}")
            
        return "\\n".join(content_lines)
        
    def _extract_xls_worksheet_content(self, worksheet, sheet_name: str) -> str:
        """提取工作表内容(xlrd)"""
        content_lines = [f"=== 工作表: {sheet_name} ==="]
        
        if worksheet.nrows == 0:
            return ""
            
        try:
            # 逐行提取数据
            for row_idx in range(worksheet.nrows):
                row_values = []
                for col_idx in range(worksheet.ncols):
                    try:
                        cell = worksheet.cell(row_idx, col_idx)
                        cell_value = str(cell.value).strip() if cell.value else ""
                        row_values.append(cell_value)
                    except Exception:
                        row_values.append("")
                        
                row_text = " | ".join(row_values).strip()
                if row_text and row_text != " | " * (len(row_values) - 1):
                    content_lines.append(row_text)
                    
        except Exception as e:
            logger.warning(f"提取工作表行数据时出错: {e}")
            
        return "\\n".join(content_lines)
        
    def is_supported(self, file_path: str) -> bool:
        """检查是否支持该文件格式"""
        file_path = Path(file_path)
        file_ext = file_path.suffix.lower()
        
        if file_ext in ['.xlsx', '.xlsm']:
            return OPENPYXL_AVAILABLE
        elif file_ext == '.xls':
            return XLRD_AVAILABLE
            
        return False
        
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式"""
        formats = []
        if OPENPYXL_AVAILABLE:
            formats.extend(['.xlsx', '.xlsm'])
        if XLRD_AVAILABLE:
            formats.append('.xls')
        return formats
        
    def extract_with_structure(self, file_path: str) -> Dict[str, Any]:
        """提取Excel文档并保持结构信息"""
        result = self.extract(file_path)
        
        if not result.success:
            return {'success': False, 'error': result.error_message}
            
        file_path = Path(file_path)
        file_ext = file_path.suffix.lower()
        
        if file_ext in ['.xlsx', '.xlsm'] and OPENPYXL_AVAILABLE:
            return self._extract_xlsx_structure(file_path)
        elif file_ext == '.xls' and XLRD_AVAILABLE:
            return self._extract_xls_structure(file_path)
        else:
            return {'success': False, 'error': '不支持的文件格式或缺少依赖'}
            
    def _extract_xlsx_structure(self, file_path: Path) -> Dict[str, Any]:
        """提取xlsx文件结构"""
        try:
            workbook = load_workbook(file_path, read_only=True, data_only=True)
            
            structure = {
                'sheets': [],
                'metadata': {},
                'statistics': {
                    'sheet_count': len(workbook.sheetnames),
                    'total_cells': 0,
                    'non_empty_cells': 0
                }
            }
            
            # 获取元数据
            try:
                props = workbook.properties
                structure['metadata'] = {
                    'title': props.title or '',
                    'creator': props.creator or '',
                    'created': str(props.created) if props.created else '',
                    'modified': str(props.modified) if props.modified else ''
                }
            except:
                pass
                
            # 提取每个工作表的详细信息
            for sheet_name in workbook.sheetnames:
                worksheet = workbook[sheet_name]
                
                sheet_info = {
                    'name': sheet_name,
                    'max_row': worksheet.max_row,
                    'max_column': worksheet.max_column,
                    'data': []
                }
                
                # 提取数据
                non_empty_count = 0
                total_count = 0
                
                for row in worksheet.iter_rows(values_only=True):
                    row_data = []
                    for cell in row:
                        total_count += 1
                        cell_value = str(cell) if cell is not None else ""
                        if cell_value:
                            non_empty_count += 1
                        row_data.append(cell_value)
                    sheet_info['data'].append(row_data)
                    
                sheet_info['non_empty_cells'] = non_empty_count
                sheet_info['total_cells'] = total_count
                
                structure['sheets'].append(sheet_info)
                structure['statistics']['total_cells'] += total_count
                structure['statistics']['non_empty_cells'] += non_empty_count
                
            workbook.close()
            structure['success'] = True
            return structure
            
        except Exception as e:
            logger.error(f"提取Excel结构时出错: {e}")
            return {'success': False, 'error': str(e)}