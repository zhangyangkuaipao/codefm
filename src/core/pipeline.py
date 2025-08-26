#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
核心处理管道
整合文档提取、敏感信息检测、脱敏处理的完整流程
"""

import time
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

from src.core.extractors.document_manager import DocumentExtractorManager, UnifiedExtractionResult
from src.core.detectors.rule_engine import RuleEngine, DetectionResult
from src.core.detectors.nlp_detector import NLPDetector, NLPDetectionResult
from src.core.detectors.ocr_engine import OCREngine, OCRExtractionResult
from src.core.maskers.data_masker import DataMasker
from src.core.verifiers.cloud_verifier import CloudVerifier, VerificationResult
from src.utils.logger import get_logger
from src.utils.config import config_manager

logger = get_logger(__name__)

@dataclass
class ProcessingResult:
    """处理结果数据类"""
    file_path: str                          # 文件路径
    original_text: str                      # 原始文本
    masked_text: str                        # 脱敏后文本
    detected_entities: List[Dict[str, Any]] # 检测到的敏感信息
    processing_stats: Dict[str, Any]        # 处理统计信息
    success: bool                           # 是否成功
    error_message: str = ""                 # 错误信息
    processing_time: float = 0.0            # 处理时间
    cloud_verification: Optional[VerificationResult] = None  # 云端验证结果

class SensitiveDataDetector:
    """敏感数据检测器"""
    
    def __init__(self):
        self.rule_engine = RuleEngine()
        self.nlp_detector = NLPDetector()
        self.ocr_engine = OCREngine()
        
        logger.info("敏感数据检测器初始化完成")
        
    def detect_from_text(self, text: str) -> List[Dict[str, Any]]:
        """从文本中检测敏感信息"""
        all_entities = []
        
        try:
            logger.info(f"开始检测敏感信息，文本长度: {len(text)} 字符")
            logger.debug(f"输入文本预览: {text[:200]}..." if len(text) > 200 else f"输入文本: {text}")
            
            # 1. 规则引擎检测
            logger.info("⭐ 步骤 1: 规则引擎检测")
            rule_results = self.rule_engine.detect(text)
            logger.info(f"规则引擎检测结果: 找到 {len(rule_results)} 个实体")
            
            for i, result in enumerate(rule_results):
                logger.debug(f"  规则检测 {i+1}: [{result.type}] '{result.text}' 位置({result.start}-{result.end}) 置信度:{result.confidence:.2f} 方法:{result.method}")
                all_entities.append({
                    'text': result.text,
                    'start': result.start,
                    'end': result.end,
                    'type': result.type,
                    'confidence': result.confidence,
                    'method': result.method
                })
            
            # 2. NLP检测
            logger.info("⭐ 步骤 2: NLP检测")
            if self.nlp_detector.is_available():
                nlp_results = self.nlp_detector.detect_entities(text)
                logger.info(f"NLP检测结果: 找到 {len(nlp_results)} 个实体")
                
                for i, result in enumerate(nlp_results):
                    logger.debug(f"  NLP检测 {i+1}: [{result.label}] '{result.text}' 位置({result.start}-{result.end}) 置信度:{result.confidence:.2f} 方法:{result.method}")
                    all_entities.append({
                        'text': result.text,
                        'start': result.start,
                        'end': result.end,
                        'type': result.label,
                        'confidence': result.confidence,
                        'method': result.method
                    })
            else:
                logger.warning("NLP检测器不可用，跳过NLP检测")
            
            # 3. 合并和去重
            logger.info("⭐ 步骤 3: 合并和去重处理")
            logger.debug(f"合并前总实体数: {len(all_entities)}")
            
            merged_entities = self._merge_overlapping_entities(all_entities)
            
            logger.info(f"合并后结果: 总计 {len(merged_entities)} 个独特实体")
            
            # 显示最终检测结果汇总
            entity_summary = {}
            for entity in merged_entities:
                entity_type = entity['type']
                if entity_type not in entity_summary:
                    entity_summary[entity_type] = []
                entity_summary[entity_type].append(f"'{entity['text']}'置信度:{entity['confidence']:.2f}")
            
            logger.info("📊 检测结果汇总:")
            for entity_type, items in entity_summary.items():
                logger.info(f"  {entity_type} ({len(items)}个): {', '.join(items)}")
            
            return merged_entities
            
        except Exception as e:
            logger.error(f"敏感信息检测失败: {e}")
            return []
            
    def detect_from_image(self, image_path: str) -> Tuple[str, List[Dict[str, Any]]]:
        """从图像中检测敏感信息"""
        try:
            # 1. OCR提取文本
            ocr_result = self.ocr_engine.extract_text_from_image(image_path)
            
            if not ocr_result.success:
                logger.error(f"OCR提取失败: {ocr_result.error_message}")
                return "", []
                
            extracted_text = ocr_result.full_text
            logger.info(f"OCR提取文本成功，长度: {len(extracted_text)}")
            
            # 2. 从提取的文本中检测敏感信息
            entities = self.detect_from_text(extracted_text)
            
            return extracted_text, entities
            
        except Exception as e:
            logger.error(f"图像敏感信息检测失败: {e}")
            return "", []
            
    def _merge_overlapping_entities(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """合并重叠的实体"""
        if not entities:
            return entities
            
        # 按位置排序
        sorted_entities = sorted(entities, key=lambda x: (x['start'], x['end']))
        
        merged = []
        for entity in sorted_entities:
            # 检查是否与已有实体重叠
            overlapped = False
            for i, existing in enumerate(merged):
                if self._is_overlapping(entity, existing):
                    # 如果重叠，保留置信度更高的
                    if entity['confidence'] > existing['confidence']:
                        merged[i] = entity
                    overlapped = True
                    break
                    
            if not overlapped:
                merged.append(entity)
                
        return merged
        
    def _is_overlapping(self, entity1: Dict[str, Any], entity2: Dict[str, Any]) -> bool:
        """检查两个实体是否重叠"""
        return not (entity1['end'] <= entity2['start'] or entity2['end'] <= entity1['start'])

class DesensitizationPipeline:
    """脱敏处理管道"""
    
    def __init__(self, enable_cloud_verification: bool = True):
        self.document_manager = DocumentExtractorManager()
        self.detector = SensitiveDataDetector()
        self.masker = DataMasker()
        
        # 初始化云端验证器
        self.enable_cloud_verification = enable_cloud_verification
        if enable_cloud_verification:
            self.cloud_verifier = CloudVerifier()
        else:
            self.cloud_verifier = None
        
        logger.info(f"脱敏处理管道初始化完成，云端验证: {'\u5f00\u542f' if enable_cloud_verification else '\u5173\u95ed'}")
        
    def process_file(self, file_path: str, output_dir: str = None) -> ProcessingResult:
        """处理单个文件"""
        start_time = time.time()
        
        try:
            file_path = Path(file_path)
            
            # 1. 检查文件是否存在
            if not file_path.exists():
                return ProcessingResult(
                    file_path=str(file_path),
                    original_text="",
                    masked_text="",
                    detected_entities=[],
                    processing_stats={},
                    success=False,
                    error_message=f"文件不存在: {file_path}"
                )
                
            logger.info(f"⭐ 开始处理文件: {file_path.name}")
            logger.info(f"文件路径: {file_path}")
            logger.info(f"文件大小: {file_path.stat().st_size} 字节 ({file_path.stat().st_size/1024:.1f}KB)")
            logger.info(f"文件类型: {file_path.suffix or '无后缀'}")
            
            # 2. 提取文本内容
            logger.info("⭐ 步骤 2: 文本提取")
            if self._is_image_file(file_path):
                logger.info("检测为图像文件，使用OCR提取")
                # 图像文件使用OCR
                extracted_text, detected_entities = self.detector.detect_from_image(str(file_path))
                if not extracted_text:
                    logger.error("图像文本提取失败")
                    return ProcessingResult(
                        file_path=str(file_path),
                        original_text="",
                        masked_text="",
                        detected_entities=[],
                        processing_stats={},
                        success=False,
                        error_message="图像文本提取失败"
                    )
                logger.info(f"OCR提取成功，文本长度: {len(extracted_text)} 字符")
            else:
                logger.info("检测为文档文件，使用文档解析器")
                # 文档文件使用文档提取器
                extraction_result = self.document_manager.extract(str(file_path))
                
                if not extraction_result.success:
                    logger.error(f"文档提取失败: {extraction_result.error_message}")
                    return ProcessingResult(
                        file_path=str(file_path),
                        original_text="",
                        masked_text="",
                        detected_entities=[],
                        processing_stats={},
                        success=False,
                        error_message=f"文档提取失败: {extraction_result.error_message}"
                    )
                    
                extracted_text = extraction_result.text
                logger.info(f"文档提取成功，文本长度: {len(extracted_text)} 字符")
                logger.debug(f"提取文本预览: {extracted_text[:200]}..." if len(extracted_text) > 200 else f"提取文本: {extracted_text}")
                
                # 3. 检测敏感信息
                logger.info("⭐ 步骤 3: 敏感信息检测")
                detected_entities = self.detector.detect_from_text(extracted_text)
                
            # 4. 脱敏处理
            logger.info("⭐ 步骤 4: 脱敏处理")
            logger.info(f"待脱敏实体数量: {len(detected_entities)}")
            
            # 显示脱敏前的实体信息
            for i, entity in enumerate(detected_entities):
                logger.debug(f"脱敏前 {i+1}: [{entity.get('type', 'unknown')}] '{entity.get('text', '')}' 位置({entity.get('start', 0)}-{entity.get('end', 0)})")
            
            masking_result = self.masker.mask_text(extracted_text, detected_entities)
            
            if not masking_result['success']:
                logger.error(f"脱敏处理失败: {masking_result.get('error_message', '未知错误')}")
                return ProcessingResult(
                    file_path=str(file_path),
                    original_text=extracted_text,
                    masked_text=extracted_text,
                    detected_entities=detected_entities,
                    processing_stats={},
                    success=False,
                    error_message=f"脱敏处理失败: {masking_result.get('error_message', '未知错误')}"
                )
                
            masked_text = masking_result['masked_text']
            
            # 显示脱敏结果统计
            masking_stats = masking_result.get('statistics', {})
            logger.info(f"脱敏结果统计: 总实体{masking_stats.get('total_entities', 0)}个, 成功{masking_stats.get('masked_entities', 0)}个, 失败{masking_stats.get('failed_entities', 0)}个")
            
            # 显示脱敏结果详情
            masking_results = masking_result.get('masking_results', [])
            logger.info("脱敏结果详情:")
            for i, result in enumerate(masking_results):
                if result.success:
                    logger.info(f"  ✓ 脱敏 {i+1}: [{result.entity_type}] '{result.original_text}' -> '{result.masked_text[result.start_pos:result.end_pos] if hasattr(result, 'start_pos') else '已脱敏'}' (方法: {result.masking_method})")
                else:
                    logger.warning(f"  ✗ 脱敏 {i+1}: [{result.entity_type}] '{result.original_text}' 失败 - {result.error_message}")
            
            # 显示脱敏前后对比示例
            if len(extracted_text) > 100:
                logger.debug(f"脱敏前文本示例: {extracted_text[:100]}...")
                logger.debug(f"脱敏后文本示例: {masked_text[:100]}...")
            else:
                logger.debug(f"脱敏前文本: {extracted_text}")
                logger.debug(f"脱敏后文本: {masked_text}")
            
            # 5. 云端验证（可选）
            logger.info("⭐ 步骤 5: 云端验证")
            cloud_verification_result = None
            if self.enable_cloud_verification and self.cloud_verifier and self.cloud_verifier.is_available():
                try:
                    logger.info(f"正在进行云端验证... 使用提供商: {self.cloud_verifier.get_current_provider()}")
                    logger.debug(f"验证文本长度: {len(masked_text)} 字符")
                    logger.debug(f"验证文本预览: {masked_text[:200]}..." if len(masked_text) > 200 else f"验证文本: {masked_text}")
                    
                    cloud_verification_result = self.cloud_verifier.verify_text_sync(
                        masked_text, 
                        context={
                            'original_entities_count': len(detected_entities),
                            'file_type': file_path.suffix,
                            'file_name': file_path.name
                        }
                    )
                    
                    if cloud_verification_result.success:
                        logger.info(f"云端验证成功 - 置信度: {cloud_verification_result.confidence:.2f}")
                        logger.info(f"检测到遗漏敏感信息: {'\u662f' if cloud_verification_result.is_sensitive_detected else '\u5426'}")
                        
                        if cloud_verification_result.is_sensitive_detected:
                            logger.warning(f"⚠️  云端验证检测到遗漏的敏感信息！")
                            if cloud_verification_result.detected_entities:
                                logger.warning(f"遗漏的实体: {cloud_verification_result.detected_entities}")
                            if cloud_verification_result.suggestions:
                                logger.info(f"云端建议: {cloud_verification_result.suggestions}")
                        else:
                            logger.info(f"✓ 云端验证通过，脱敏效果良好")
                    else:
                        logger.warning(f"云端验证失败: {cloud_verification_result.error_message}")
                        
                except Exception as e:
                    logger.warning(f"云端验证异常: {e}")
                    cloud_verification_result = None
            else:
                if not self.enable_cloud_verification:
                    logger.info("云端验证已禁用")
                elif not self.cloud_verifier:
                    logger.info("云端验证器未初始化")
                else:
                    logger.info(f"云端验证不可用: 当前提供商 {self.cloud_verifier.get_current_provider()}")
            
            # 6. 保存脱敏后的文件
            logger.info("⭐ 步骤 6: 保存脱敏文件")
            if output_dir:
                logger.info(f"指定输出目录: {output_dir}")
                try:
                    output_path = self._save_masked_file(file_path, masked_text, output_dir)
                    logger.info(f"✓ 文件保存成功: {output_path}")
                except Exception as e:
                    logger.error(f"文件保存失败: {e}")
                    output_path = None
            else:
                logger.info("未指定输出目录，仅在内存中处理")
                output_path = None
                
            # 7. 生成处理统计
            logger.info("⭐ 步骤 7: 生成处理统计")
            processing_time = time.time() - start_time
            processing_stats = {
                'file_size': file_path.stat().st_size,
                'text_length': len(extracted_text),
                'detected_entities_count': len(detected_entities),
                'masked_entities_count': masking_result['statistics']['masked_entities'],
                'failed_entities_count': masking_result['statistics']['failed_entities'],
                'processing_time': processing_time,
                'output_path': str(output_path) if output_path else None,
                'cloud_verification_enabled': self.enable_cloud_verification,
                'cloud_verification_success': cloud_verification_result.success if cloud_verification_result else False
            }
            
            # 显示最终统计
            logger.info("📊 最终处理统计:")
            logger.info(f"  文件大小: {processing_stats['file_size']} 字节 ({processing_stats['file_size']/1024:.1f}KB)")
            logger.info(f"  文本长度: {processing_stats['text_length']} 字符")
            logger.info(f"  检测实体: {processing_stats['detected_entities_count']} 个")
            logger.info(f"  脱敏成功: {processing_stats['masked_entities_count']} 个")
            logger.info(f"  脱敏失败: {processing_stats['failed_entities_count']} 个")
            logger.info(f"  处理时间: {processing_stats['processing_time']:.2f} 秒")
            logger.info(f"  输出文件: {processing_stats['output_path'] if processing_stats['output_path'] else '未保存'}")
            logger.info(f"  云端验证: {'开启' if processing_stats['cloud_verification_enabled'] else '关闭'} ({'\u6210\u529f' if processing_stats['cloud_verification_success'] else '\u5931\u8d25/\u672a\u6267\u884c'})")
            
            logger.info(f"\n✅ 文件处理完成: {file_path.name}")
            logger.info(f"   检测到 {len(detected_entities)} 个敏感信息，成功脱敏 {masking_result['statistics']['masked_entities']} 个")
            logger.info(f"   处理耗时: {processing_time:.2f} 秒")
            if output_path:
                logger.info(f"   输出文件: {output_path}")
            logger.info("-" * 60)
            
            return ProcessingResult(
                file_path=str(file_path),
                original_text=extracted_text,
                masked_text=masked_text,
                detected_entities=detected_entities,
                processing_stats=processing_stats,
                cloud_verification=cloud_verification_result,
                success=True,
                processing_time=processing_time
            )
            
        except Exception as e:
            error_msg = f"文件处理失败: {e}"
            logger.error(error_msg)
            
            return ProcessingResult(
                file_path=str(file_path),
                original_text="",
                masked_text="",
                detected_entities=[],
                processing_stats={},
                success=False,
                error_message=error_msg,
                processing_time=time.time() - start_time
            )
            
    def process_files_batch(self, file_paths: List[str], output_dir: str = None) -> List[ProcessingResult]:
        """批量处理多个文件"""
        results = []
        
        logger.info(f"开始批量处理 {len(file_paths)} 个文件")
        
        for i, file_path in enumerate(file_paths):
            logger.info(f"处理文件 {i+1}/{len(file_paths)}: {Path(file_path).name}")
            
            try:
                result = self.process_file(file_path, output_dir)
                results.append(result)
            except Exception as e:
                logger.error(f"处理文件 {file_path} 时出错: {e}")
                results.append(ProcessingResult(
                    file_path=file_path,
                    original_text="",
                    masked_text="",
                    detected_entities=[],
                    processing_stats={},
                    success=False,
                    error_message=str(e)
                ))
                
        # 生成批量处理统计
        successful_count = sum(1 for r in results if r.success)
        total_entities = sum(len(r.detected_entities) for r in results if r.success)
        total_time = sum(r.processing_time for r in results)
        
        logger.info(f"批量处理完成: 成功 {successful_count}/{len(file_paths)} 个文件")
        logger.info(f"总计检测到 {total_entities} 个敏感信息，耗时 {total_time:.2f} 秒")
        
        return results
        
    def _is_image_file(self, file_path: Path) -> bool:
        """检查是否为图像文件"""
        return self.detector.ocr_engine.is_supported_format(str(file_path))
        
    def _save_masked_file(self, original_path: Path, masked_text: str, output_dir: str) -> Path:
        """保存脱敏后的文件"""
        try:
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # 生成输出文件名
            suffix = config_manager.get_file_processing_config().output_suffix
            output_filename = f"{original_path.stem}{suffix}.txt"
            output_path = output_dir / output_filename
            
            # 保存脱敏文本
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(masked_text)
                
            logger.info(f"脱敏文件已保存: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"保存脱敏文件失败: {e}")
            raise
            
    def get_supported_formats(self) -> Dict[str, List[str]]:
        """获取支持的文件格式"""
        doc_formats = self.document_manager.get_supported_formats()
        img_formats = self.detector.ocr_engine.get_supported_formats()
        
        return {
            'documents': doc_formats,
            'images': img_formats
        }
        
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
                
            # 检查是否为文件
            if not file_path.is_file():
                validation_result['invalid_files'].append({
                    'path': str(file_path),
                    'reason': '不是文件'
                })
                continue
                
            # 检查格式支持
            is_doc_supported = self.document_manager.is_supported(str(file_path))
            is_img_supported = self.detector.ocr_engine.is_supported_format(str(file_path))
            
            if not (is_doc_supported or is_img_supported):
                validation_result['unsupported_files'].append({
                    'path': str(file_path),
                    'reason': f'不支持的文件格式: {file_path.suffix}'
                })
                continue
                
            # 文件有效
            validation_result['valid_files'].append(str(file_path))
            
        return validation_result
        
    def set_cloud_provider(self, provider_name: str, api_key: str) -> bool:
        """设置云端验证提供商"""
        if not self.cloud_verifier:
            logger.warning("云端验证未启用")
            return False
            
        return self.cloud_verifier.set_provider(provider_name, api_key)
        
    def enable_cloud_verification(self, enable: bool = True):
        """启用/禁用云端验证"""
        self.enable_cloud_verification = enable
        
        if enable and not self.cloud_verifier:
            self.cloud_verifier = CloudVerifier()
            
        logger.info(f"云端验证已{'\u5f00\u542f' if enable else '\u5173\u95ed'}")
        
    def get_cloud_verification_status(self) -> Dict[str, Any]:
        """获取云端验证状态"""
        if not self.cloud_verifier:
            return {
                'enabled': False,
                'available': False,
                'current_provider': None,
                'available_providers': []
            }
            
        return {
            'enabled': self.enable_cloud_verification,
            'available': self.cloud_verifier.is_available(),
            'current_provider': self.cloud_verifier.get_current_provider(),
            'available_providers': self.cloud_verifier.get_available_providers(),
            'provider_info': self.cloud_verifier.get_provider_info()
        }
        
    def get_pipeline_info(self) -> Dict[str, Any]:
        """获取管道信息"""
        return {
            'document_extractors': self.document_manager.get_extractor_info(),
            'ocr_engine': self.detector.ocr_engine.get_engine_info(),
            'nlp_detector': {
                'available': self.detector.nlp_detector.is_available(),
                'supported_types': self.detector.nlp_detector.get_supported_entity_types()
            },
            'rule_engine': {
                'supported_types': self.detector.rule_engine.get_supported_types()
            },
            'masker': {
                'available_strategies': self.masker.get_available_strategies(),
                'current_config': self.masker.get_current_config()
            },
            'cloud_verification': self.get_cloud_verification_status()
        }


class ProcessingPipeline:
    """为GUI提供的简化处理管道"""
    
    def __init__(self):
        self.desensitization_pipeline = DesensitizationPipeline()
        # 设置默认输出目录
        self.default_output_dir = Path.cwd() / "output" / "masked_files"
        self.default_output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"处理管道初始化完成，输出目录: {self.default_output_dir}")
    
    def process_file(self, file_path: str, options: dict = None) -> dict:
        """处理单个文件，返回GUI需要的结果格式"""
        try:
            # 设置处理选项
            if options:
                self._configure_pipeline(options)
            
            # 获取输出目录（优先使用选项中的，否则使用默认目录）
            output_dir = options.get('output_dir', str(self.default_output_dir)) if options else str(self.default_output_dir)
            
            # 处理文件，传入输出目录参数
            result = self.desensitization_pipeline.process_file(file_path, output_dir)
            
            # 转换为GUI格式
            gui_result = {
                'success': result.success,
                'file_path': result.file_path,
                'total_entities': len(result.detected_entities),
                'masked_entities': result.processing_stats.get('masked_entities_count', 0),
                'processing_time': result.processing_time,
                'output_path': result.processing_stats.get('output_path', None),
                'error': result.error_message if not result.success else None
            }
            
            # 如果成功保存了文件，记录日志
            if result.success and gui_result.get('output_path'):
                logger.info(f"脱敏文件已保存: {gui_result['output_path']}")
            
            return gui_result
            
        except Exception as e:
            logger.error(f"处理文件失败: {e}")
            return {
                'success': False,
                'file_path': file_path,
                'total_entities': 0,
                'masked_entities': 0,
                'processing_time': 0,
                'output_path': None,
                'error': str(e)
            }
    
    def _configure_pipeline(self, options: dict):
        """根据GUI选项配置管道"""
        try:
            # 配置云端验证
            cloud_enabled = options.get('cloud_verification', False)
            self.desensitization_pipeline.enable_cloud_verification(cloud_enabled)
            
            # 配置云端提供商
            if cloud_enabled:
                provider = options.get('cloud_provider', '')
                api_key = options.get('api_key', '')
                
                if provider and api_key:
                    provider_map = {
                        '千问': 'qianwen',
                        'OpenAI': 'openai',
                        '文心一言': 'wenxin'
                    }
                    
                    provider_key = provider_map.get(provider, provider.lower())
                    self.desensitization_pipeline.set_cloud_provider(provider_key, api_key)
                    
            logger.debug(f"管道配置完成: {options}")
            
        except Exception as e:
            logger.warning(f"配置管道时出错: {e}")
    
    def get_output_directory(self) -> str:
        """获取输出目录路径"""
        return str(self.default_output_dir)
    
    def set_output_directory(self, output_dir: str) -> bool:
        """设置输出目录"""
        try:
            self.default_output_dir = Path(output_dir)
            self.default_output_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"输出目录已设置为: {self.default_output_dir}")
            return True
        except Exception as e:
            logger.error(f"设置输出目录失败: {e}")
            return False