#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试详细日志功能
验证各个处理环节的日志输出是否正常
"""

import sys
import os
import logging
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def setup_logging():
    """设置日志级别为DEBUG以查看所有日志"""
    from src.utils.logger import get_logger
    
    # 设置根日志器级别为DEBUG
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    
    # 添加控制台处理器
    if not root_logger.handlers:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.DEBUG)
        
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
    
    return get_logger(__name__)

def test_pipeline_logging():
    """测试处理管道的详细日志"""
    logger = setup_logging()
    
    try:
        logger.info("=" * 60)
        logger.info("开始测试文件脱敏处理管道的详细日志功能")
        logger.info("=" * 60)
        
        from src.core.pipeline import DesensitizationPipeline
        
        # 创建处理管道
        pipeline = DesensitizationPipeline(enable_cloud_verification=True)
        
        # 创建测试文本文件
        test_file_path = project_root / "test_sample.txt"
        test_content = """
测试文档内容：

联系人信息：
姓名：张三
电话：13812345678
邮箱：zhangsan@example.com
身份证：110101199001011234
银行卡：6225123456789012345
地址：北京市朝阳区某某街道123号
公司：北京某某科技有限公司

这是一个包含多种敏感信息的测试文档。
IP地址：192.168.1.1
车牌号：京A12345
"""
        
        # 写入测试文件
        with open(test_file_path, 'w', encoding='utf-8') as f:
            f.write(test_content.strip())
        
        logger.info(f"创建测试文件: {test_file_path}")
        
        # 设置输出目录
        output_dir = project_root / "test_output"
        output_dir.mkdir(exist_ok=True)
        
        logger.info(f"设置输出目录: {output_dir}")
        
        # 执行文件处理
        logger.info("\n" + "🚀" * 30)
        logger.info("开始执行文件处理，观察详细日志输出...")
        logger.info("🚀" * 30 + "\n")
        
        result = pipeline.process_file(str(test_file_path), str(output_dir))
        
        logger.info("\n" + "✨" * 30)
        logger.info("文件处理完成！")
        logger.info("✨" * 30)
        
        # 显示处理结果
        logger.info(f"\n📋 处理结果汇总:")
        logger.info(f"   成功: {result.success}")
        logger.info(f"   检测实体数: {len(result.detected_entities)}")
        logger.info(f"   处理时间: {result.processing_time:.2f}秒")
        if result.processing_stats:
            stats = result.processing_stats
            logger.info(f"   脱敏成功数: {stats.get('masked_entities_count', 0)}")
            logger.info(f"   脱敏失败数: {stats.get('failed_entities_count', 0)}")
            logger.info(f"   输出文件: {stats.get('output_path', '未保存')}")
        
        # 清理测试文件
        if test_file_path.exists():
            test_file_path.unlink()
            logger.info(f"清理测试文件: {test_file_path}")
            
        return True
        
    except Exception as e:
        logger.error(f"测试失败: {e}")
        logger.exception("详细错误信息:")
        return False

def test_masker_logging():
    """测试数据脱敏器的详细日志"""
    logger = setup_logging()
    
    try:
        logger.info("\n" + "=" * 60)
        logger.info("开始测试数据脱敏器的详细日志功能")
        logger.info("=" * 60)
        
        from src.core.maskers.data_masker import DataMasker
        
        masker = DataMasker()
        
        # 测试文本
        test_text = "我的姓名是张三，电话号码是13812345678，邮箱是zhangsan@example.com"
        
        # 模拟检测到的实体
        test_entities = [
            {
                'text': '张三',
                'start': 4,
                'end': 6,
                'type': 'name',
                'confidence': 0.95,
                'method': 'rule_engine'
            },
            {
                'text': '13812345678',
                'start': 13,
                'end': 24,
                'type': 'phone',
                'confidence': 0.98,
                'method': 'rule_engine'
            },
            {
                'text': 'zhangsan@example.com',
                'start': 28,
                'end': 48,
                'type': 'email',
                'confidence': 0.92,
                'method': 'rule_engine'
            }
        ]
        
        logger.info(f"测试文本: {test_text}")
        logger.info(f"模拟实体: {len(test_entities)} 个")
        
        # 执行脱敏处理
        logger.info("\n" + "🔒" * 30)
        logger.info("开始执行脱敏处理，观察详细日志输出...")
        logger.info("🔒" * 30 + "\n")
        
        result = masker.mask_text(test_text, test_entities)
        
        logger.info("\n" + "✨" * 30)
        logger.info("脱敏处理完成！")
        logger.info("✨" * 30)
        
        # 显示脱敏结果
        logger.info(f"\n📝 脱敏结果:")
        logger.info(f"   成功: {result['success']}")
        logger.info(f"   原文本: {result['original_text']}")
        logger.info(f"   脱敏文本: {result['masked_text']}")
        
        return True
        
    except Exception as e:
        logger.error(f"测试失败: {e}")
        logger.exception("详细错误信息:")
        return False

def main():
    """主测试函数"""
    logger = setup_logging()
    
    logger.info("🧪 开始测试详细日志功能")
    logger.info(f"项目路径: {project_root}")
    
    success_count = 0
    total_tests = 2
    
    # 测试1: 处理管道日志
    if test_pipeline_logging():
        success_count += 1
        logger.info("✅ 处理管道日志测试通过")
    else:
        logger.error("❌ 处理管道日志测试失败")
    
    # 测试2: 脱敏器日志
    if test_masker_logging():
        success_count += 1
        logger.info("✅ 脱敏器日志测试通过")
    else:
        logger.error("❌ 脱敏器日志测试失败")
    
    # 总结
    logger.info("\n" + "🏁" * 30)
    logger.info(f"测试完成: {success_count}/{total_tests} 通过")
    
    if success_count == total_tests:
        logger.info("🎉 所有测试都通过了！详细日志功能正常工作。")
        logger.info("现在您可以运行实际的文件处理来查看完整的日志输出。")
        return True
    else:
        logger.error("❌ 部分测试失败，请检查错误信息。")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)