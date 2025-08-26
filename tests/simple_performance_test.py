#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化性能测试模块
不依赖额外的性能监控库
"""

import time
import sys
import gc
from pathlib import Path
from typing import Dict, List, Any

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.detectors.rule_engine import RuleEngine
from src.core.maskers.data_masker import DataMasker
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SimplePerformanceTest:
    """简化性能测试类"""
    
    def __init__(self):
        self.rule_engine = RuleEngine()
        self.data_masker = DataMasker()
        
    def get_memory_usage(self):
        """获取内存使用情况（跨平台）"""
        try:
            # 尝试使用psutil
            import psutil
            process = psutil.Process()
            return process.memory_info().rss / 1024 / 1024  # MB
        except ImportError:
            # 如果psutil不可用，返回0
            return 0
        except:
            return 0
    
    def generate_test_text(self, size_kb: int) -> str:
        """生成指定大小（KB）的测试文本"""
        base_text = """测试文本包含敏感信息：
姓名：张三，李四，王五
电话：13800138000，13912345678
邮箱：test@example.com
身份证：110101199001011234
银行卡：6222000012345678901
地址：北京市朝阳区某某街道123号
公司：某某科技有限公司
IP：192.168.1.100
车牌：京A12345
"""
        
        # 计算需要重复的次数
        base_size_kb = len(base_text.encode('utf-8')) / 1024
        repeat_times = max(1, int(size_kb / base_size_kb))
        
        return base_text * repeat_times
    
    def test_detection_performance(self, text_size_kb: int) -> Dict[str, Any]:
        """测试检测性能"""
        print(f"\n=== 检测性能测试 (文本大小: {text_size_kb}KB) ===")
        
        # 生成测试文本
        test_text = self.generate_test_text(text_size_kb)
        actual_size_kb = len(test_text.encode('utf-8')) / 1024
        
        print(f"实际文本大小: {actual_size_kb:.2f}KB")
        print(f"文本字符数: {len(test_text):,}")
        
        # 记录开始状态
        start_memory = self.get_memory_usage()
        start_time = time.time()
        
        # 强制垃圾回收
        gc.collect()
        
        try:
            # 执行检测
            entities = self.rule_engine.detect(test_text)
            
            # 记录结束状态
            end_time = time.time()
            end_memory = self.get_memory_usage()
            
            # 统计实体类型
            entity_stats = {}
            for entity in entities:
                entity_type = entity.type
                entity_stats[entity_type] = entity_stats.get(entity_type, 0) + 1
            
            processing_time = end_time - start_time
            throughput = actual_size_kb / processing_time if processing_time > 0 else 0
            
            result = {
                'test_type': 'detection',
                'text_size_kb': actual_size_kb,
                'text_length': len(test_text),
                'processing_time_s': processing_time,
                'entities_found': len(entities),
                'entity_stats': entity_stats,
                'throughput_kb_s': throughput,
                'memory_start_mb': start_memory,
                'memory_end_mb': end_memory,
                'memory_increase_mb': end_memory - start_memory if end_memory > 0 and start_memory > 0 else 0
            }
            
            print(f"处理时间: {processing_time:.3f}秒")
            print(f"检测到实体: {len(entities)}个")
            print(f"实体统计: {entity_stats}")
            print(f"处理速度: {throughput:.2f}KB/s")
            if end_memory > 0:
                print(f"内存变化: {start_memory:.2f}MB -> {end_memory:.2f}MB")
            
            return result
            
        except Exception as e:
            print(f"检测性能测试失败: {e}")
            return {'error': str(e)}
    
    def test_masking_performance(self, text_size_kb: int) -> Dict[str, Any]:
        """测试脱敏性能"""
        print(f"\n=== 脱敏性能测试 (文本大小: {text_size_kb}KB) ===")
        
        # 生成测试文本和实体
        test_text = self.generate_test_text(text_size_kb)
        actual_size_kb = len(test_text.encode('utf-8')) / 1024
        
        # 先检测实体
        entities = self.rule_engine.detect(test_text)
        entity_dicts = []
        for entity in entities:
            entity_dicts.append({
                'type': entity.type,
                'text': entity.text,
                'start': entity.start,
                'end': entity.end
            })
        
        print(f"实际文本大小: {actual_size_kb:.2f}KB")
        print(f"检测到实体: {len(entities)}个")
        
        # 记录开始状态
        start_memory = self.get_memory_usage()
        start_time = time.time()
        
        # 强制垃圾回收
        gc.collect()
        
        try:
            # 执行脱敏
            result = self.data_masker.mask_text(test_text, entity_dicts)
            
            # 记录结束状态
            end_time = time.time()
            end_memory = self.get_memory_usage()
            
            processing_time = end_time - start_time
            throughput = actual_size_kb / processing_time if processing_time > 0 else 0
            
            performance_result = {
                'test_type': 'masking',
                'text_size_kb': actual_size_kb,
                'entities_processed': len(entity_dicts),
                'entities_masked': result['statistics']['masked_entities'],
                'processing_time_s': processing_time,
                'throughput_kb_s': throughput,
                'masking_success_rate': result['statistics']['masked_entities'] / len(entity_dicts) if entity_dicts else 0,
                'memory_start_mb': start_memory,
                'memory_end_mb': end_memory,
                'memory_increase_mb': end_memory - start_memory if end_memory > 0 and start_memory > 0 else 0
            }
            
            print(f"处理时间: {processing_time:.3f}秒")
            print(f"脱敏成功率: {performance_result['masking_success_rate']:.2%}")
            print(f"处理速度: {throughput:.2f}KB/s")
            if end_memory > 0:
                print(f"内存变化: {start_memory:.2f}MB -> {end_memory:.2f}MB")
            
            return performance_result
            
        except Exception as e:
            print(f"脱敏性能测试失败: {e}")
            return {'error': str(e)}
    
    def test_pipeline_performance(self, text_size_kb: int) -> Dict[str, Any]:
        """测试完整流水线性能"""
        print(f"\n=== 完整流水线性能测试 (文本大小: {text_size_kb}KB) ===")
        
        # 生成测试文本
        test_text = self.generate_test_text(text_size_kb)
        actual_size_kb = len(test_text.encode('utf-8')) / 1024
        
        print(f"实际文本大小: {actual_size_kb:.2f}KB")
        
        # 记录开始状态
        start_memory = self.get_memory_usage()
        start_time = time.time()
        
        # 强制垃圾回收
        gc.collect()
        
        try:
            # 步骤1: 实体检测
            step1_start = time.time()
            entities = self.rule_engine.detect(test_text)
            step1_time = time.time() - step1_start
            
            # 步骤2: 数据脱敏
            step2_start = time.time()
            entity_dicts = []
            for entity in entities:
                entity_dicts.append({
                    'type': entity.type,
                    'text': entity.text,
                    'start': entity.start,
                    'end': entity.end
                })
            
            masking_result = self.data_masker.mask_text(test_text, entity_dicts)
            step2_time = time.time() - step2_start
            
            # 记录结束状态
            total_time = time.time() - start_time
            end_memory = self.get_memory_usage()
            
            throughput = actual_size_kb / total_time if total_time > 0 else 0
            
            result = {
                'test_type': 'pipeline',
                'text_size_kb': actual_size_kb,
                'total_processing_time_s': total_time,
                'detection_time_s': step1_time,
                'masking_time_s': step2_time,
                'entities_detected': len(entities),
                'entities_masked': masking_result['statistics']['masked_entities'],
                'overall_throughput_kb_s': throughput,
                'detection_percentage': (step1_time / total_time * 100) if total_time > 0 else 0,
                'masking_percentage': (step2_time / total_time * 100) if total_time > 0 else 0,
                'memory_start_mb': start_memory,
                'memory_end_mb': end_memory,
                'memory_increase_mb': end_memory - start_memory if end_memory > 0 and start_memory > 0 else 0
            }
            
            print(f"总处理时间: {total_time:.3f}秒")
            print(f"  - 检测时间: {step1_time:.3f}秒 ({result['detection_percentage']:.1f}%)")
            print(f"  - 脱敏时间: {step2_time:.3f}秒 ({result['masking_percentage']:.1f}%)")
            print(f"整体处理速度: {throughput:.2f}KB/s")
            print(f"检测到实体: {len(entities)}个，脱敏成功: {masking_result['statistics']['masked_entities']}个")
            if end_memory > 0:
                print(f"内存变化: {start_memory:.2f}MB -> {end_memory:.2f}MB")
            
            return result
            
        except Exception as e:
            print(f"完整流水线性能测试失败: {e}")
            return {'error': str(e)}
    
    def run_scalability_test(self) -> Dict[str, Any]:
        """运行可扩展性测试"""
        print(f"\n=== 可扩展性测试 ===")
        
        sizes = [10, 50, 100, 500, 1000]  # KB
        results = []
        
        for size in sizes:
            print(f"\n测试 {size}KB 文本...")
            
            try:
                result = self.test_pipeline_performance(size)
                if 'error' not in result:
                    results.append(result)
                else:
                    print(f"测试 {size}KB 时失败: {result['error']}")
                    break
                    
            except Exception as e:
                print(f"测试 {size}KB 时出错: {e}")
                break
        
        # 分析结果
        if len(results) >= 2:
            print(f"\n可扩展性分析:")
            print(f"测试范围: {results[0]['text_size_kb']:.1f}KB - {results[-1]['text_size_kb']:.1f}KB")
            
            # 计算处理速度趋势
            speeds = [r['overall_throughput_kb_s'] for r in results]
            avg_speed = sum(speeds) / len(speeds)
            speed_variation = (max(speeds) - min(speeds)) / avg_speed * 100
            
            print(f"平均处理速度: {avg_speed:.2f}KB/s")
            print(f"速度变化率: {speed_variation:.1f}%")
            
            # 内存使用趋势
            memory_increases = [r['memory_increase_mb'] for r in results if r['memory_increase_mb'] > 0]
            if memory_increases:
                avg_memory_increase = sum(memory_increases) / len(memory_increases)
                print(f"平均内存增长: {avg_memory_increase:.2f}MB")
        
        return {
            'test_type': 'scalability',
            'results': results,
            'max_size_tested_kb': max([r['text_size_kb'] for r in results]) if results else 0
        }
    
    def run_all_tests(self) -> Dict[str, Any]:
        """运行所有性能测试"""
        print("开始简化性能测试...")
        print(f"Python版本: {sys.version}")
        
        all_results = {}
        
        # 测试不同大小的文本
        test_sizes = [50, 200, 500]  # KB
        
        for size in test_sizes:
            print(f"\n{'='*50}")
            print(f"测试 {size}KB 文本")
            print(f"{'='*50}")
            
            # 检测性能测试
            try:
                detection_result = self.test_detection_performance(size)
                all_results[f'detection_{size}kb'] = detection_result
            except Exception as e:
                print(f"检测性能测试失败: {e}")
            
            # 脱敏性能测试
            try:
                masking_result = self.test_masking_performance(size)
                all_results[f'masking_{size}kb'] = masking_result
            except Exception as e:
                print(f"脱敏性能测试失败: {e}")
            
            # 完整流水线测试
            try:
                pipeline_result = self.test_pipeline_performance(size)
                all_results[f'pipeline_{size}kb'] = pipeline_result
            except Exception as e:
                print(f"完整流水线测试失败: {e}")
        
        # 可扩展性测试
        try:
            scalability_result = self.run_scalability_test()
            all_results['scalability'] = scalability_result
        except Exception as e:
            print(f"可扩展性测试失败: {e}")
        
        return all_results
    
    def generate_report(self, results: Dict[str, Any]) -> str:
        """生成性能测试报告"""
        report = []
        report.append("简化性能测试报告")
        report.append("=" * 40)
        report.append(f"测试时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Python版本: {sys.version}")
        report.append("")
        
        # 汇总统计
        pipeline_results = [v for k, v in results.items() if k.startswith('pipeline_') and 'error' not in v]
        if pipeline_results:
            report.append("汇总统计:")
            report.append("-" * 20)
            
            avg_throughput = sum(r['overall_throughput_kb_s'] for r in pipeline_results) / len(pipeline_results)
            total_entities = sum(r['entities_detected'] for r in pipeline_results)
            
            report.append(f"平均处理速度: {avg_throughput:.2f} KB/s")
            report.append(f"总检测实体数: {total_entities}")
            
            # 内存使用统计
            memory_changes = [r['memory_increase_mb'] for r in pipeline_results if r['memory_increase_mb'] > 0]
            if memory_changes:
                avg_memory = sum(memory_changes) / len(memory_changes)
                report.append(f"平均内存增长: {avg_memory:.2f} MB")
        
        report.append("")
        
        # 详细结果
        for test_name, result in results.items():
            if 'error' in result:
                report.append(f"{test_name}: 失败 - {result['error']}")
                continue
                
            report.append(f"{test_name}:")
            if 'processing_time_s' in result:
                report.append(f"  处理时间: {result['processing_time_s']:.3f}秒")
            if 'overall_throughput_kb_s' in result:
                report.append(f"  处理速度: {result['overall_throughput_kb_s']:.2f}KB/s")
            elif 'throughput_kb_s' in result:
                report.append(f"  处理速度: {result['throughput_kb_s']:.2f}KB/s")
            if 'entities_detected' in result:
                report.append(f"  检测实体: {result['entities_detected']}个")
            if 'memory_increase_mb' in result and result['memory_increase_mb'] > 0:
                report.append(f"  内存增长: {result['memory_increase_mb']:.2f}MB")
            report.append("")
        
        return "\n".join(report)


def main():
    """主函数"""
    print("开始简化性能测试...")
    
    # 创建性能测试实例
    performance_test = SimplePerformanceTest()
    
    # 运行测试
    results = performance_test.run_all_tests()
    
    # 生成报告
    report = performance_test.generate_report(results)
    
    # 保存报告
    report_file = Path(__file__).parent / "simple_performance_report.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n简化性能测试完成！")
    print(f"报告已保存到: {report_file}")
    print("\n" + "="*40)
    print(report)


if __name__ == "__main__":
    main()