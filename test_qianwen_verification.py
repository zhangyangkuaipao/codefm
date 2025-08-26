#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
千问API云端验证测试脚本
"""

import asyncio
from src.core.verifiers.cloud_verifier import CloudVerifier
from src.core.pipeline import DesensitizationPipeline
from src.utils.logger import get_logger

logger = get_logger(__name__)

def test_qianwen_cloud_verification():
    """测试千问云端验证功能"""
    print("=== 千问云端验证测试 ===")
    
    # 创建云端验证器
    verifier = CloudVerifier()
    
    # 检查千问提供商状态
    print(f"云端验证器可用: {verifier.is_available()}")
    print(f"当前提供商: {verifier.get_current_provider()}")
    print(f"可用提供商: {verifier.get_available_providers()}")
    
    # 提供商信息
    info = verifier.get_provider_info()
    print(f"提供商信息: {info}")
    
    if not verifier.is_available():
        print("❌ 云端验证不可用，请检查API key配置")
        return
    
    # 测试不同类型的文本
    test_cases = [
        {
            "name": "包含真实敏感信息的原始文本",
            "text": "我是张三，手机号是13800138000，身份证号是110101199001011234，邮箱是zhangsan@example.com，住址是北京市朝阳区建国路1号。",
            "expected_sensitive": True
        },
        {
            "name": "部分脱敏的文本",
            "text": "我是张三，手机号是138****8000，身份证号是110101********1234，邮箱是zha***@example.com。",
            "expected_sensitive": True  # 仍然包含真实姓名
        },
        {
            "name": "完全脱敏的文本",
            "text": "我是[姓名]，手机号是[电话号码]，身份证号是[身份证号]，邮箱是[邮箱地址]，住址是[地址]。",
            "expected_sensitive": False
        },
        {
            "name": "正常商务文本",
            "text": "公司将于下周召开年度会议，请各部门做好准备工作。会议室位于三楼会议厅。",
            "expected_sensitive": False
        },
        {
            "name": "混合脱敏文本",
            "text": "联系人是李四，电话号码是[电话号码]，公司地址是某某科技有限公司。",
            "expected_sensitive": True  # 包含真实姓名和公司信息
        }
    ]
    
    print("\n=== 开始云端验证测试 ===")
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🔍 测试案例 {i}: {test_case['name']}")
        print(f"测试文本: {test_case['text']}")
        print(f"预期包含敏感信息: {test_case['expected_sensitive']}")
        
        # 执行云端验证
        result = verifier.verify_text_sync(test_case['text'])
        
        if result.success:
            print(f"✅ 验证成功")
            print(f"📊 检测结果: {'包含敏感信息' if result.is_sensitive_detected else '无敏感信息'}")
            print(f"📈 置信度: {result.confidence:.2f}")
            print(f"⏱️ 处理时间: {result.processing_time:.2f}秒")
            
            if result.detected_entities:
                print(f"🎯 检测到的实体: {len(result.detected_entities)}个")
                for entity in result.detected_entities:
                    print(f"   - {entity}")
            
            if result.suggestions:
                print(f"💡 改进建议:")
                for suggestion in result.suggestions:
                    print(f"   - {suggestion}")
                    
            # 验证结果与预期的比较
            if result.is_sensitive_detected == test_case['expected_sensitive']:
                print("✅ 验证结果符合预期")
            else:
                print("⚠️ 验证结果与预期不符")
                
        else:
            print(f"❌ 验证失败: {result.error_message}")

def test_pipeline_with_cloud_verification():
    """测试集成云端验证的完整处理管道"""
    print("\n\n=== 完整管道云端验证测试 ===")
    
    # 创建启用云端验证的处理管道
    pipeline = DesensitizationPipeline(enable_cloud_verification=True)
    
    # 检查云端验证状态
    cloud_status = pipeline.get_cloud_verification_status()
    print(f"管道云端验证状态: {cloud_status}")
    
    if not cloud_status['available']:
        print("❌ 管道中的云端验证不可用")
        return
    
    # 创建测试文本文件
    test_text = """
    个人信息表
    姓名：王小明
    电话：13912345678
    邮箱：xiaoming@company.com
    身份证：320101198501011234
    地址：江苏省南京市鼓楼区中山路123号
    公司：某某科技有限公司
    """
    
    # 保存到临时文件
    test_file_path = "test_temp_file.txt"
    with open(test_file_path, 'w', encoding='utf-8') as f:
        f.write(test_text)
    
    try:
        print(f"\n📄 处理测试文件: {test_file_path}")
        print(f"原始内容:\n{test_text}")
        
        # 处理文件
        result = pipeline.process_file(test_file_path)
        
        if result.success:
            print(f"\n✅ 文件处理成功")
            print(f"🔍 检测到敏感信息: {len(result.detected_entities)}个")
            
            # 显示检测到的敏感信息
            if result.detected_entities:
                print("\n📊 检测到的敏感信息:")
                for entity in result.detected_entities:
                    print(f"   - {entity['type']}: {entity['text']} (置信度: {entity['confidence']:.2f})")
            
            print(f"\n📝 脱敏后文本:\n{result.masked_text}")
            
            # 显示云端验证结果
            if result.cloud_verification:
                cv = result.cloud_verification
                print(f"\n🌐 云端验证结果:")
                print(f"   验证成功: {cv.success}")
                if cv.success:
                    print(f"   检测到遗漏敏感信息: {cv.is_sensitive_detected}")
                    print(f"   验证置信度: {cv.confidence:.2f}")
                    print(f"   处理时间: {cv.processing_time:.2f}秒")
                    
                    if cv.detected_entities:
                        print(f"   云端检测到的实体: {cv.detected_entities}")
                    
                    if cv.suggestions:
                        print(f"   改进建议: {cv.suggestions}")
                else:
                    print(f"   验证失败: {cv.error_message}")
            else:
                print("❌ 未进行云端验证")
                
            # 处理统计
            stats = result.processing_stats
            print(f"\n📈 处理统计:")
            print(f"   文件大小: {stats['file_size']} 字节")
            print(f"   文本长度: {stats['text_length']} 字符")
            print(f"   检测实体数: {stats['detected_entities_count']}")
            print(f"   成功脱敏数: {stats['masked_entities_count']}")
            print(f"   失败脱敏数: {stats['failed_entities_count']}")
            print(f"   总处理时间: {stats['processing_time']:.2f}秒")
            print(f"   云端验证启用: {stats['cloud_verification_enabled']}")
            print(f"   云端验证成功: {stats['cloud_verification_success']}")
            
        else:
            print(f"❌ 文件处理失败: {result.error_message}")
            
    finally:
        # 清理测试文件
        import os
        if os.path.exists(test_file_path):
            os.remove(test_file_path)
            print(f"\n🗑️ 已清理测试文件: {test_file_path}")

def main():
    """主测试函数"""
    print("🚀 开始千问API云端验证功能测试...")
    
    try:
        # 基础云端验证测试
        test_qianwen_cloud_verification()
        
        # 完整管道测试
        test_pipeline_with_cloud_verification()
        
        print("\n🎉 所有测试完成！")
        
    except Exception as e:
        logger.error(f"测试过程中出现错误: {e}")
        print(f"❌ 测试失败: {e}")

if __name__ == "__main__":
    main()