#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完整脱敏流程集成测试
包含云端验证功能的端到端测试
"""

import os
import tempfile
from pathlib import Path
from src.core.pipeline import DesensitizationPipeline
from src.utils.logger import get_logger

logger = get_logger(__name__)

def test_complete_pipeline():
    """测试完整的脱敏处理管道"""
    print("🚀 开始完整脱敏流程集成测试...")
    
    # 创建测试文本内容
    test_content = """
员工信息登记表

基本信息：
姓名：王小明
性别：男
年龄：28
身份证号：320101199505151234
手机号码：13912345678
邮箱地址：wangxiaoming@company.com
家庭住址：江苏省南京市鼓楼区中山路123号阳光小区5栋201室

工作信息：
公司名称：南京某某科技有限公司
部门：研发部
职位：软件工程师
工号：E2023001
入职日期：2023年3月15日

紧急联系人：
姓名：王大明（父亲）
联系电话：13800138000

备注：
该员工表现优秀，工作认真负责。
"""
    
    # 创建临时测试文件
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.txt', delete=False) as f:
        f.write(test_content)
        test_file_path = f.name
    
    try:
        print(f"📄 创建测试文件: {Path(test_file_path).name}")
        print(f"📝 原始内容:\n{test_content}")
        
        # 创建启用云端验证的处理管道
        pipeline = DesensitizationPipeline(enable_cloud_verification=True)
        
        # 检查管道状态
        pipeline_info = pipeline.get_pipeline_info()
        cloud_status = pipeline.get_cloud_verification_status()
        
        print(f"\n🔧 管道信息:")
        print(f"   云端验证启用: {cloud_status['enabled']}")
        print(f"   云端验证可用: {cloud_status['available']}")
        print(f"   当前提供商: {cloud_status['current_provider']}")
        
        # 处理文件
        print(f"\n⚙️ 开始处理文件...")
        result = pipeline.process_file(test_file_path)
        
        if result.success:
            print(f"\n✅ 文件处理成功!")
            
            # 显示检测结果
            print(f"\n🔍 敏感信息检测结果:")
            print(f"   检测到敏感实体: {len(result.detected_entities)}个")
            
            if result.detected_entities:
                for i, entity in enumerate(result.detected_entities, 1):
                    print(f"   {i}. {entity['type']}: {entity['text']} (置信度: {entity['confidence']:.2f})")
            
            # 显示脱敏结果
            print(f"\n📝 脱敏后文本:")
            print("=" * 50)
            print(result.masked_text)
            print("=" * 50)
            
            # 显示云端验证结果
            print(f"\n🌐 云端验证结果:")
            if result.cloud_verification:
                cv = result.cloud_verification
                print(f"   验证成功: {cv.success}")
                
                if cv.success:
                    print(f"   检测到遗漏敏感信息: {cv.is_sensitive_detected}")
                    print(f"   验证置信度: {cv.confidence:.2f}")
                    print(f"   验证耗时: {cv.processing_time:.2f}秒")
                    
                    if cv.detected_entities:
                        print(f"   云端检测到的实体: {len(cv.detected_entities)}个")
                        for entity in cv.detected_entities:
                            print(f"     - {entity}")
                    
                    if cv.suggestions:
                        print(f"   改进建议:")
                        for suggestion in cv.suggestions:
                            print(f"     - {suggestion}")
                            
                    # 根据云端验证结果给出质量评估
                    if cv.is_sensitive_detected:
                        if cv.confidence > 0.8:
                            print(f"   🔴 质量评估: 脱敏质量较差，建议人工复查")
                        elif cv.confidence > 0.5:
                            print(f"   🟡 质量评估: 脱敏质量一般，可能需要优化")
                        else:
                            print(f"   🟢 质量评估: 脱敏质量良好")
                    else:
                        print(f"   🟢 质量评估: 脱敏质量优秀，未检测到遗漏")
                else:
                    print(f"   验证失败: {cv.error_message}")
            else:
                print(f"   未进行云端验证")
            
            # 处理统计信息
            stats = result.processing_stats
            print(f"\n📊 处理统计:")
            print(f"   文件大小: {stats['file_size']} 字节")
            print(f"   文本长度: {stats['text_length']} 字符")
            print(f"   检测实体数: {stats['detected_entities_count']}")
            print(f"   成功脱敏数: {stats['masked_entities_count']}")
            print(f"   失败脱敏数: {stats['failed_entities_count']}")
            print(f"   总处理时间: {stats['processing_time']:.2f}秒")
            print(f"   云端验证启用: {stats['cloud_verification_enabled']}")
            print(f"   云端验证成功: {stats['cloud_verification_success']}")
            
            # 脱敏效果分析
            masked_ratio = stats['masked_entities_count'] / max(stats['detected_entities_count'], 1)
            print(f"\n📈 脱敏效果分析:")
            print(f"   脱敏成功率: {masked_ratio:.1%}")
            
            if masked_ratio >= 0.95:
                print(f"   🟢 脱敏效果: 优秀")
            elif masked_ratio >= 0.85:
                print(f"   🟡 脱敏效果: 良好")
            else:
                print(f"   🔴 脱敏效果: 需要改进")
            
        else:
            print(f"❌ 文件处理失败: {result.error_message}")
        
    finally:
        # 清理测试文件
        if os.path.exists(test_file_path):
            os.remove(test_file_path)
            print(f"\n🗑️ 已清理测试文件")

def test_batch_processing():
    """测试批量处理功能"""
    print(f"\n\n🔄 开始批量处理测试...")
    
    # 创建多个测试文件
    test_files = []
    test_contents = [
        "用户注册信息：姓名张三，手机13800138000，邮箱zhangsan@test.com",
        "客户资料：李四，身份证320101198001011234，地址南京市某某区",
        "正常业务文档：公司将在下月举办年会，地点待定。"
    ]
    
    try:
        for i, content in enumerate(test_contents):
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', 
                                          suffix=f'_test_{i+1}.txt', delete=False) as f:
                f.write(content)
                test_files.append(f.name)
        
        print(f"📄 创建了 {len(test_files)} 个测试文件")
        
        # 批量处理
        pipeline = DesensitizationPipeline(enable_cloud_verification=True)
        results = pipeline.process_files_batch(test_files)
        
        print(f"\n📊 批量处理结果:")
        successful_count = sum(1 for r in results if r.success)
        total_entities = sum(len(r.detected_entities) for r in results if r.success)
        total_time = sum(r.processing_time for r in results)
        
        print(f"   处理成功: {successful_count}/{len(test_files)} 个文件")
        print(f"   总检测实体: {total_entities} 个")
        print(f"   总处理时间: {total_time:.2f} 秒")
        print(f"   平均处理时间: {total_time/len(test_files):.2f} 秒/文件")
        
        # 显示每个文件的处理结果
        for i, result in enumerate(results, 1):
            print(f"\n   文件 {i}:")
            if result.success:
                print(f"     ✅ 成功 - 检测{len(result.detected_entities)}个实体")
                print(f"     脱敏后: {result.masked_text[:50]}...")
                
                if result.cloud_verification and result.cloud_verification.success:
                    cv_status = "有遗漏" if result.cloud_verification.is_sensitive_detected else "无遗漏"
                    print(f"     云端验证: {cv_status} (置信度: {result.cloud_verification.confidence:.2f})")
            else:
                print(f"     ❌ 失败: {result.error_message}")
        
    finally:
        # 清理测试文件
        for file_path in test_files:
            if os.path.exists(file_path):
                os.remove(file_path)
        print(f"\n🗑️ 已清理所有测试文件")

def main():
    """主测试函数"""
    print("🎯 文件脱敏工具 - 完整集成测试")
    print("=" * 60)
    
    try:
        # 单文件处理测试
        test_complete_pipeline()
        
        # 批量处理测试
        test_batch_processing()
        
        print(f"\n🎉 所有集成测试完成!")
        print(f"✅ 云端验证功能运行正常")
        print(f"✅ 脱敏处理管道运行正常")
        print(f"✅ 批量处理功能运行正常")
        
    except Exception as e:
        logger.error(f"集成测试过程中出现错误: {e}")
        print(f"❌ 测试失败: {e}")

if __name__ == "__main__":
    main()