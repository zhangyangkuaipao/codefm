#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试配置和文件保存功能
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

def test_config():
    """测试配置管理"""
    print("=== 配置管理测试 ===")
    
    try:
        from src.utils.config import config_manager
        
        # 测试文件处理配置
        file_config = config_manager.get_file_processing_config()
        print(f"✓ 文件处理配置加载成功")
        print(f"  支持格式: {file_config.supported_formats}")
        print(f"  最大文件大小: {file_config.max_file_size}MB")
        print(f"  输出后缀: {file_config.output_suffix}")
        
        return True
        
    except Exception as e:
        print(f"❌ 配置管理测试失败: {e}")
        return False

def test_pipeline():
    """测试处理管道"""
    print("\n=== 处理管道测试 ===")
    
    try:
        from src.core.pipeline import ProcessingPipeline
        
        # 创建处理管道
        pipeline = ProcessingPipeline()
        print(f"✓ 处理管道创建成功")
        print(f"✓ 默认输出目录: {pipeline.get_output_directory()}")
        
        # 检查输出目录是否存在
        output_dir = Path(pipeline.get_output_directory())
        if output_dir.exists():
            print(f"✓ 输出目录已存在")
        else:
            print(f"⚠️  输出目录不存在，将会自动创建")
        
        return True
        
    except Exception as e:
        print(f"❌ 处理管道测试失败: {e}")
        return False

def test_file_save():
    """测试文件保存功能"""
    print("\n=== 文件保存测试 ===")
    
    try:
        from src.core.pipeline import DesensitizationPipeline
        from pathlib import Path
        
        # 创建脱敏管道
        pipeline = DesensitizationPipeline()
        
        # 创建测试输出目录
        test_output_dir = Path.cwd() / "test_output"
        test_output_dir.mkdir(exist_ok=True)
        
        # 测试文件保存
        test_text = "这是一段测试文本，包含敏感信息：张三的电话是13800138000"
        test_file_path = Path("test_file.txt")
        
        saved_path = pipeline._save_masked_file(test_file_path, test_text, str(test_output_dir))
        
        if saved_path.exists():
            print(f"✓ 文件保存成功: {saved_path}")
            
            # 读取保存的内容
            with open(saved_path, 'r', encoding='utf-8') as f:
                content = f.read()
            print(f"✓ 文件内容: {content[:50]}...")
            
            # 清理测试文件
            saved_path.unlink()
            test_output_dir.rmdir()
            print(f"✓ 测试文件已清理")
            
            return True
        else:
            print(f"❌ 文件保存失败")
            return False
        
    except Exception as e:
        print(f"❌ 文件保存测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("文件脱敏工具 - 配置和保存功能测试")
    print("=" * 50)
    
    all_passed = True
    
    # 测试配置管理
    if not test_config():
        all_passed = False
    
    # 测试处理管道
    if not test_pipeline():
        all_passed = False
    
    # 测试文件保存
    if not test_file_save():
        all_passed = False
    
    print("\n" + "=" * 50)
    if all_passed:
        print("🎉 所有测试通过！文件保存功能正常。")
        print("\n💡 可能的问题原因:")
        print("1. 处理过程中可能有异常导致文件未保存")
        print("2. 当前处理管道配置可能需要更新")
        print("3. 建议重新运行程序并观察完整的日志输出")
    else:
        print("❌ 部分测试失败，请检查配置和依赖。")

if __name__ == "__main__":
    main()