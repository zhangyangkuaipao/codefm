#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OCR引擎模块
集成PaddleOCR，实现图像预处理和文字识别
"""

import os
import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

try:
    from paddleocr import PaddleOCR
    PADDLEOCR_AVAILABLE = True
except ImportError:
    PADDLEOCR_AVAILABLE = False

try:
    from PIL import Image, ImageEnhance, ImageFilter
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from src.utils.logger import get_logger
from src.utils.config import config_manager

logger = get_logger(__name__)

@dataclass
class OCRResult:
    """OCR识别结果数据类"""
    text: str                    # 识别的文本
    bbox: List[List[int]]        # 边界框坐标
    confidence: float            # 置信度
    line_number: int = 0         # 行号

@dataclass
class OCRExtractionResult:
    """OCR提取结果数据类"""
    full_text: str               # 完整文本
    ocr_results: List[OCRResult] # 详细OCR结果
    image_info: Dict[str, Any]   # 图像信息
    success: bool                # 是否成功
    error_message: str = ""      # 错误信息
    processing_time: float = 0.0 # 处理时间

class ImagePreprocessor:
    """图像预处理器"""
    
    def __init__(self):
        self.available = PIL_AVAILABLE and cv2 is not None
        if not self.available:
            logger.warning("图像处理库不完整，预处理功能可能受限")
            
    def preprocess_image(self, image_path: str, enhancement_options: Dict[str, Any] = None) -> Optional[np.ndarray]:
        """预处理图像以提高OCR效果"""
        try:
            # 读取图像
            if isinstance(image_path, str):
                image = cv2.imread(image_path)
            else:
                image = image_path
                
            if image is None:
                logger.error(f"无法读取图像: {image_path}")
                return None
                
            # 默认增强选项
            options = enhancement_options or {
                'resize': True,
                'denoise': True,
                'enhance_contrast': True,
                'binarize': False,
                'deskew': True
            }
            
            processed_image = image.copy()
            
            # 1. 调整图像大小
            if options.get('resize', True):
                processed_image = self._resize_image(processed_image)
                
            # 2. 去噪
            if options.get('denoise', True):
                processed_image = self._denoise_image(processed_image)
                
            # 3. 增强对比度
            if options.get('enhance_contrast', True):
                processed_image = self._enhance_contrast(processed_image)
                
            # 4. 二值化
            if options.get('binarize', False):
                processed_image = self._binarize_image(processed_image)
                
            # 5. 校正倾斜
            if options.get('deskew', True):
                processed_image = self._deskew_image(processed_image)
                
            return processed_image
            
        except Exception as e:
            logger.error(f"图像预处理失败: {e}")
            return None
            
    def _resize_image(self, image: np.ndarray, min_height: int = 800) -> np.ndarray:
        """调整图像大小"""
        height, width = image.shape[:2]
        
        if height < min_height:
            scale = min_height / height
            new_width = int(width * scale)
            new_height = int(height * scale)
            
            image = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
            logger.debug(f"图像大小调整: {width}x{height} -> {new_width}x{new_height}")
            
        return image
        
    def _denoise_image(self, image: np.ndarray) -> np.ndarray:
        """图像去噪"""
        # 使用非局部均值去噪
        denoised = cv2.fastNlMeansDenoisingColored(image, None, 10, 10, 7, 21)
        return denoised
        
    def _enhance_contrast(self, image: np.ndarray) -> np.ndarray:
        """增强对比度"""
        # 转换为LAB颜色空间
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        
        # 对L通道应用CLAHE (Contrast Limited Adaptive Histogram Equalization)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        
        # 合并通道
        enhanced = cv2.merge([l, a, b])
        enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
        
        return enhanced
        
    def _binarize_image(self, image: np.ndarray) -> np.ndarray:
        """图像二值化"""
        # 转换为灰度图
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
            
        # 自适应阈值二值化
        binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        # 转换回BGR格式
        binary_bgr = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)
        
        return binary_bgr
        
    def _deskew_image(self, image: np.ndarray) -> np.ndarray:
        """校正图像倾斜"""
        try:
            # 转换为灰度图
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
                
            # 边缘检测
            edges = cv2.Canny(gray, 50, 150, apertureSize=3)
            
            # 霍夫变换检测直线
            lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=100)
            
            if lines is not None:
                # 计算平均角度
                angles = []
                for rho, theta in lines[:20]:  # 只取前20条直线
                    angle = theta * 180 / np.pi - 90
                    angles.append(angle)
                    
                if angles:
                    # 使用中位数角度
                    median_angle = np.median(angles)
                    
                    # 如果倾斜角度超过阈值才进行校正
                    if abs(median_angle) > 0.5:
                        # 获取旋转矩阵
                        height, width = image.shape[:2]
                        center = (width // 2, height // 2)
                        rotation_matrix = cv2.getRotationMatrix2D(center, median_angle, 1.0)
                        
                        # 应用旋转
                        deskewed = cv2.warpAffine(image, rotation_matrix, (width, height), 
                                                flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
                        
                        logger.debug(f"图像倾斜校正: {median_angle:.2f}度")
                        return deskewed
                        
        except Exception as e:
            logger.warning(f"倾斜校正失败: {e}")
            
        return image

class PaddleOCREngine:
    """PaddleOCR引擎"""
    
    def __init__(self):
        self.ocr = None
        self.available = PADDLEOCR_AVAILABLE
        self.preprocessor = ImagePreprocessor()
        
        if self.available:
            self._initialize_ocr()
        else:
            logger.warning("PaddleOCR未安装，OCR功能将不可用")
            
    def _initialize_ocr(self):
        """初始化PaddleOCR"""
        try:
            # 从配置获取OCR参数
            ocr_config = config_manager.get_ocr_config()
            
            self.ocr = PaddleOCR(
                use_angle_cls=ocr_config.use_angle_cls,
                lang=ocr_config.lang,
                use_space_char=ocr_config.use_space_char,
                show_log=False
            )
            
            logger.info("PaddleOCR初始化成功")
            
        except Exception as e:
            logger.error(f"PaddleOCR初始化失败: {e}")
            self.available = False
            
    def extract_text(self, image_path: str, preprocess: bool = True) -> OCRExtractionResult:
        """从图像中提取文本"""
        if not self.available:
            return OCRExtractionResult(
                full_text="",
                ocr_results=[],
                image_info={},
                success=False,
                error_message="PaddleOCR不可用"
            )
            
        try:
            import time
            start_time = time.time()
            
            # 获取图像信息
            image_info = self._get_image_info(image_path)
            
            # 预处理图像
            if preprocess:
                processed_image = self.preprocessor.preprocess_image(image_path)
                if processed_image is not None:
                    # 保存临时文件用于OCR
                    temp_path = f"temp_processed_{int(time.time())}.jpg"
                    cv2.imwrite(temp_path, processed_image)
                    ocr_input = temp_path
                else:
                    ocr_input = image_path
            else:
                ocr_input = image_path
                
            # 执行OCR
            ocr_raw_results = self.ocr.ocr(ocr_input, cls=True)
            
            # 清理临时文件
            if preprocess and 'temp_processed_' in str(ocr_input):
                try:
                    os.remove(ocr_input)
                except:
                    pass
                    
            # 处理OCR结果
            ocr_results = []
            full_text_lines = []
            
            if ocr_raw_results and ocr_raw_results[0]:
                for i, line in enumerate(ocr_raw_results[0]):
                    if line:
                        bbox = line[0]
                        text_info = line[1]
                        text = text_info[0]
                        confidence = text_info[1]
                        
                        # 转换bbox格式
                        bbox_int = [[int(point[0]), int(point[1])] for point in bbox]
                        
                        ocr_result = OCRResult(
                            text=text,
                            bbox=bbox_int,
                            confidence=confidence,
                            line_number=i
                        )
                        
                        ocr_results.append(ocr_result)
                        full_text_lines.append(text)
                        
            # 合并文本
            full_text = "\\n".join(full_text_lines)
            processing_time = time.time() - start_time
            
            logger.info(f"OCR完成: 识别了 {len(ocr_results)} 行文本，耗时 {processing_time:.2f}秒")
            
            return OCRExtractionResult(
                full_text=full_text,
                ocr_results=ocr_results,
                image_info=image_info,
                success=True,
                processing_time=processing_time
            )
            
        except Exception as e:
            error_msg = f"OCR文本提取失败: {e}"
            logger.error(error_msg)
            
            return OCRExtractionResult(
                full_text="",
                ocr_results=[],
                image_info={},
                success=False,
                error_message=error_msg
            )
            
    def _get_image_info(self, image_path: str) -> Dict[str, Any]:
        """获取图像信息"""
        try:
            if PIL_AVAILABLE:
                with Image.open(image_path) as img:
                    return {
                        'width': img.width,
                        'height': img.height,
                        'format': img.format,
                        'mode': img.mode,
                        'file_size': os.path.getsize(image_path)
                    }
            else:
                # 使用opencv获取基本信息
                image = cv2.imread(image_path)
                if image is not None:
                    height, width = image.shape[:2]
                    return {
                        'width': width,
                        'height': height,
                        'file_size': os.path.getsize(image_path)
                    }
                    
        except Exception as e:
            logger.warning(f"获取图像信息失败: {e}")
            
        return {}
        
    def batch_extract(self, image_paths: List[str], preprocess: bool = True) -> List[OCRExtractionResult]:
        """批量提取多个图像的文本"""
        results = []
        
        logger.info(f"开始批量OCR处理 {len(image_paths)} 个图像")
        
        for i, image_path in enumerate(image_paths):
            try:
                logger.info(f"处理图像 {i+1}/{len(image_paths)}: {Path(image_path).name}")
                result = self.extract_text(image_path, preprocess)
                results.append(result)
            except Exception as e:
                logger.error(f"处理图像 {image_path} 时出错: {e}")
                results.append(OCRExtractionResult(
                    full_text="",
                    ocr_results=[],
                    image_info={},
                    success=False,
                    error_message=str(e)
                ))
                
        successful_count = sum(1 for r in results if r.success)
        logger.info(f"批量OCR完成: 成功 {successful_count}/{len(image_paths)} 个图像")
        
        return results
        
    def is_supported_format(self, file_path: str) -> bool:
        """检查是否支持该图像格式"""
        supported_formats = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.webp'}
        return Path(file_path).suffix.lower() in supported_formats
        
    def get_supported_formats(self) -> List[str]:
        """获取支持的图像格式"""
        return ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.webp']

class OCREngine:
    """OCR引擎管理器"""
    
    def __init__(self):
        self.paddle_ocr = PaddleOCREngine()
        
        logger.info("OCR引擎管理器初始化完成")
        
    def extract_text_from_image(self, image_path: str, preprocess: bool = True) -> OCRExtractionResult:
        """从图像提取文本"""
        if not self.paddle_ocr.available:
            return OCRExtractionResult(
                full_text="",
                ocr_results=[],
                image_info={},
                success=False,
                error_message="没有可用的OCR引擎"
            )
            
        return self.paddle_ocr.extract_text(image_path, preprocess)
        
    def batch_extract_from_images(self, image_paths: List[str], preprocess: bool = True) -> List[OCRExtractionResult]:
        """批量从图像提取文本"""
        if not self.paddle_ocr.available:
            return [OCRExtractionResult(
                full_text="",
                ocr_results=[],
                image_info={},
                success=False,
                error_message="没有可用的OCR引擎"
            ) for _ in image_paths]
            
        return self.paddle_ocr.batch_extract(image_paths, preprocess)
        
    def is_supported_format(self, file_path: str) -> bool:
        """检查是否支持该文件格式"""
        return self.paddle_ocr.is_supported_format(file_path)
        
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式"""
        return self.paddle_ocr.get_supported_formats()
        
    def is_available(self) -> bool:
        """检查OCR引擎是否可用"""
        return self.paddle_ocr.available
        
    def get_engine_info(self) -> Dict[str, Any]:
        """获取OCR引擎信息"""
        return {
            'paddle_ocr': {
                'available': self.paddle_ocr.available,
                'supported_formats': self.paddle_ocr.get_supported_formats()
            }
        }