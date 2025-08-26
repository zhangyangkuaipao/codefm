#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
性能测试模块
测试大文件处理性能和内存占用
"""

import time
import os
import psutil
import sys
from pathlib import Path
from typing import Dict, List, Any
import threading
from memory_profiler import profile
import gc

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.detectors.rule_engine import RuleEngine
from src.core.maskers.data_masker import DataMasker
from src.core.extractors.document_parser import DocumentParser
from src.utils.logger import get_logger

logger = get_logger(__name__)


class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self):
        self.process = psutil.Process()
        self.start_memory = 0
        self.peak_memory = 0
        self.start_time = 0
        self.monitoring = False
        self.memory_samples = []
        
    def start_monitoring(self):
        """开始监控"""
        self.start_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        self.peak_memory = self.start_memory
        self.start_time = time.time()
        self.monitoring = True
        self.memory_samples = []
        
        # 启动内存监控线程
        self.monitor_thread = threading.Thread(target=self._monitor_memory)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        
    def stop_monitoring(self) -> Dict[str, Any]:
        """停止监控并返回结果"""
        self.monitoring = False
        if hasattr(self, 'monitor_thread'):
            self.monitor_thread.join(timeout=1)
            
        end_time = time.time()
        end_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        
        return {
            'start_memory_mb': self.start_memory,
            'end_memory_mb': end_memory,
            'peak_memory_mb': self.peak_memory,
            'memory_increase_mb': end_memory - self.start_memory,
            'processing_time_s': end_time - self.start_time,
            'memory_samples': len(self.memory_samples),
            'avg_memory_mb': sum(self.memory_samples) / len(self.memory_samples) if self.memory_samples else 0
        }
        
    def _monitor_memory(self):
        """监控内存使用"""
        while self.monitoring:
            try:
                current_memory = self.process.memory_info().rss / 1024 / 1024  # MB
                self.memory_samples.append(current_memory)
                if current_memory > self.peak_memory:
                    self.peak_memory = current_memory
                time.sleep(0.1)  # 每100ms采样一次
            except Exception:
                break


class PerformanceTest:
    """性能测试类"""
    
    def __init__(self):
        self.rule_engine = RuleEngine()
        self.data_masker = DataMasker()
        self.document_parser = DocumentParser()
        self.monitor = PerformanceMonitor()
        
    def generate_test_text(self, size_mb: float) -> str:
        """生成指定大小的测试文本"""
        base_text = """
        这是一段包含敏感信息的测试文本。
        姓名: 张三, 李四, 王五, 赵六
        电话: 13800138000, 13912345678, 18612345678
        邮箱: zhangsan@example.com, lisi@test.com
        身份证: 110101199001011234, 320101198801015678
        银行卡: 6222000012345678901, 6225000098765432109
        地址: 北京市朝阳区某某街道123号, 上海市浦东新区某某路456号
        公司: 某某科技有限公司, 某某集团股份有限公司
        IP地址: 192.168.1.100, 10.0.0.1
        车牌号: 京A12345, 沪B67890
        
        这段文本会被重复多次以达到指定的文件大小。
        """
        
        # 计算需要重复的次数
        base_size = len(base_text.encode('utf-8')) / 1024 / 1024  # MB
        repeat_times = int(size_mb / base_size) + 1
        
        return base_text * repeat_times
    
    def test_rule_engine_performance(self, text_size_mb: float) -> Dict[str, Any]:
        """测试规则引擎性能"""
        print(f"\n=== 规则引擎性能测试 (文本大小: {text_size_mb}MB) ===")
        
        # 生成测试文本
        test_text = self.generate_test_text(text_size_mb)
        actual_size = len(test_text.encode('utf-8')) / 1024 / 1024
        
        print(f"实际文本大小: {actual_size:.2f}MB")
        print(f"文本字符数: {len(test_text):,}")
        
        # 开始监控
        self.monitor.start_monitoring()
        
        try:
            # 执行检测
            start_time = time.time()
            entities = self.rule_engine.detect(test_text)
            end_time = time.time()
            
            # 停止监控
            performance_data = self.monitor.stop_monitoring()
            
            # 统计结果
            entity_stats = {}
            for entity in entities:
                entity_type = entity.type
                if entity_type not in entity_stats:
                    entity_stats[entity_type] = 0
                entity_stats[entity_type] += 1
            
            result = {
                'test_type': 'rule_engine',
                'text_size_mb': actual_size,
                'text_length': len(test_text),
                'processing_time_s': end_time - start_time,
                'entities_found': len(entities),
                'entity_stats': entity_stats,
                'throughput_mb_s': actual_size / (end_time - start_time),
                'throughput_chars_s': len(test_text) / (end_time - start_time),
                **performance_data
            }
            
            print(f"处理时间: {result['processing_time_s']:.2f}秒")
            print(f"检测到实体: {result['entities_found']}个")
            print(f"处理速度: {result['throughput_mb_s']:.2f}MB/s")
            print(f"内存峰值: {result['peak_memory_mb']:.2f}MB")
            print(f"内存增长: {result['memory_increase_mb']:.2f}MB")
            
            return result
            
        except Exception as e:
            self.monitor.stop_monitoring()
            print(f"规则引擎性能测试失败: {e}")
            return {'error': str(e)}
    
    def test_data_masker_performance(self, text_size_mb: float) -> Dict[str, Any]:
        """测试数据脱敏性能"""
        print(f"\n=== 数据脱敏性能测试 (文本大小: {text_size_mb}MB) ===")
        
        # 生成测试文本和实体
        test_text = self.generate_test_text(text_size_mb)
        actual_size = len(test_text.encode('utf-8')) / 1024 / 1024
        
        # 先检测实体
        entities = self.rule_engine.detect(test_text)
        
        print(f"实际文本大小: {actual_size:.2f}MB")
        print(f"检测到实体: {len(entities)}个")
        
        # 转换实体格式
        entity_dicts = []
        for entity in entities:
            entity_dicts.append({
                'type': entity.type,
                'text': entity.text,
                'start': entity.start,
                'end': entity.end
            })
        
        # 开始监控
        self.monitor.start_monitoring()
        
        try:
            # 执行脱敏
            start_time = time.time()
            result = self.data_masker.mask_text(test_text, entity_dicts)
            end_time = time.time()
            
            # 停止监控
            performance_data = self.monitor.stop_monitoring()
            
            # 统计结果
            masked_text_size = len(result['masked_text'].encode('utf-8')) / 1024 / 1024
            
            performance_result = {
                'test_type': 'data_masker',
                'text_size_mb': actual_size,
                'masked_text_size_mb': masked_text_size,
                'entities_processed': len(entity_dicts),
                'entities_masked': result['statistics']['masked_entities'],
                'processing_time_s': end_time - start_time,
                'throughput_mb_s': actual_size / (end_time - start_time),
                'masking_success_rate': result['statistics']['masked_entities'] / len(entity_dicts) if entity_dicts else 0,
                **performance_data
            }
            
            print(f"处理时间: {performance_result['processing_time_s']:.2f}秒")
            print(f"脱敏成功率: {performance_result['masking_success_rate']:.2%}")
            print(f"处理速度: {performance_result['throughput_mb_s']:.2f}MB/s")
            print(f"内存峰值: {performance_result['peak_memory_mb']:.2f}MB")
            print(f"内存增长: {performance_result['memory_increase_mb']:.2f}MB")
            
            return performance_result
            
        except Exception as e:
            self.monitor.stop_monitoring()
            print(f"数据脱敏性能测试失败: {e}")
            return {'error': str(e)}
    
    def test_complete_pipeline_performance(self, text_size_mb: float) -> Dict[str, Any]:
        """测试完整流水线性能"""
        print(f"\n=== 完整流水线性能测试 (文本大小: {text_size_mb}MB) ===")
        
        # 生成测试文本
        test_text = self.generate_test_text(text_size_mb)
        actual_size = len(test_text.encode('utf-8')) / 1024 / 1024
        
        print(f"实际文本大小: {actual_size:.2f}MB")
        
        # 开始监控
        self.monitor.start_monitoring()
        
        try:
            start_time = time.time()
            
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
            
            total_time = time.time() - start_time
            
            # 停止监控
            performance_data = self.monitor.stop_monitoring()
            
            result = {
                'test_type': 'complete_pipeline',
                'text_size_mb': actual_size,
                'total_processing_time_s': total_time,
                'detection_time_s': step1_time,
                'masking_time_s': step2_time,
                'entities_detected': len(entities),
                'entities_masked': masking_result['statistics']['masked_entities'],
                'overall_throughput_mb_s': actual_size / total_time,
                'detection_throughput_mb_s': actual_size / step1_time,
                'masking_throughput_mb_s': actual_size / step2_time,
                **performance_data
            }
            
            print(f"总处理时间: {result['total_processing_time_s']:.2f}秒")
            print(f"  - 检测时间: {result['detection_time_s']:.2f}秒 ({step1_time/total_time:.1%})")
            print(f"  - 脱敏时间: {result['masking_time_s']:.2f}秒 ({step2_time/total_time:.1%})")
            print(f"整体处理速度: {result['overall_throughput_mb_s']:.2f}MB/s")
            print(f"内存峰值: {result['peak_memory_mb']:.2f}MB")
            print(f"内存增长: {result['memory_increase_mb']:.2f}MB")
            
            return result
            
        except Exception as e:
            self.monitor.stop_monitoring()
            print(f"完整流水线性能测试失败: {e}")
            return {'error': str(e)}
    
    def test_memory_stress(self) -> Dict[str, Any]:
        """测试内存压力"""
        print(f"\n=== 内存压力测试 ===")
        
        results = []
        sizes = [1, 5, 10, 20, 50]  # MB
        
        for size in sizes:
            print(f"\n测试 {size}MB 文本...")
            
            # 强制垃圾回收
            gc.collect()
            
            try:
                result = self.test_complete_pipeline_performance(size)
                if 'error' not in result:
                    results.append(result)
                    
                    # 检查内存增长趋势
                    if result['memory_increase_mb'] > 500:  # 超过500MB增长
                        print(f"警告: 内存增长过大 ({result['memory_increase_mb']:.2f}MB)")
                        
            except MemoryError:
                print(f"内存不足，无法处理 {size}MB 文本")
                break
            except Exception as e:
                print(f"测试 {size}MB 时出错: {e}")
        
        return {
            'test_type': 'memory_stress',
            'results': results,
            'max_size_tested_mb': max([r['text_size_mb'] for r in results]) if results else 0
        }
    
    def run_all_tests(self) -> Dict[str, Any]:
        """运行所有性能测试"""
        print("开始性能测试...")
        print(f"系统信息: CPU={psutil.cpu_count()}核, 内存={psutil.virtual_memory().total/1024/1024/1024:.1f}GB")
        
        all_results = {}
        
        # 测试不同大小的文本
        test_sizes = [1, 5, 10]  # MB
        
        for size in test_sizes:
            print(f"\n{'='*60}")
            print(f"测试 {size}MB 文本")
            print(f"{'='*60}")
            
            # 规则引擎测试
            try:
                rule_result = self.test_rule_engine_performance(size)
                all_results[f'rule_engine_{size}mb'] = rule_result
            except Exception as e:
                print(f"规则引擎测试失败: {e}")
            
            # 数据脱敏测试
            try:
                masker_result = self.test_data_masker_performance(size)
                all_results[f'data_masker_{size}mb'] = masker_result
            except Exception as e:
                print(f"数据脱敏测试失败: {e}")
            
            # 完整流水线测试
            try:
                pipeline_result = self.test_complete_pipeline_performance(size)
                all_results[f'pipeline_{size}mb'] = pipeline_result
            except Exception as e:
                print(f"完整流水线测试失败: {e}")
        
        # 内存压力测试
        try:
            stress_result = self.test_memory_stress()
            all_results['memory_stress'] = stress_result
        except Exception as e:
            print(f"内存压力测试失败: {e}")
        
        return all_results
    
    def generate_report(self, results: Dict[str, Any]) -> str:
        """生成性能测试报告"""
        report = []
        report.append("性能测试报告")
        report.append("=" * 50)
        report.append(f"测试时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"系统信息: CPU={psutil.cpu_count()}核, 内存={psutil.virtual_memory().total/1024/1024/1024:.1f}GB")
        report.append("")
        
        # 汇总统计
        report.append("汇总统计:")
        report.append("-" * 30)
        
        pipeline_results = [v for k, v in results.items() if k.startswith('pipeline_') and 'error' not in v]
        if pipeline_results:
            avg_throughput = sum(r['overall_throughput_mb_s'] for r in pipeline_results) / len(pipeline_results)
            max_memory = max(r['peak_memory_mb'] for r in pipeline_results)
            
            report.append(f"平均处理速度: {avg_throughput:.2f} MB/s")
            report.append(f"最大内存使用: {max_memory:.2f} MB")
        
        report.append("")
        
        # 详细结果
        for test_name, result in results.items():
            if 'error' in result:
                report.append(f"{test_name}: 失败 - {result['error']}")
                continue
                
            report.append(f"{test_name}:")
            if 'processing_time_s' in result:
                report.append(f"  处理时间: {result['processing_time_s']:.2f}秒")
            if 'throughput_mb_s' in result:
                report.append(f"  处理速度: {result['throughput_mb_s']:.2f}MB/s")
            if 'peak_memory_mb' in result:
                report.append(f"  内存峰值: {result['peak_memory_mb']:.2f}MB")
            report.append("")
        
        return "\n".join(report)


def main():
    """主函数"""
    print("开始性能测试...")
    
    try:
        # 检查依赖
        import psutil
        print("✓ psutil 可用")
    except ImportError:
        print("✗ 需要安装 psutil: pip install psutil")
        return
    
    try:
        import memory_profiler
        print("✓ memory_profiler 可用")
    except ImportError:
        print("✗ 需要安装 memory_profiler: pip install memory-profiler")
        print("  继续测试，但可能缺少某些功能...")
    
    # 创建性能测试实例
    performance_test = PerformanceTest()
    
    # 运行测试
    results = performance_test.run_all_tests()
    
    # 生成报告
    report = performance_test.generate_report(results)
    
    # 保存报告
    report_file = Path(__file__).parent / "performance_report.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n性能测试完成！")
    print(f"报告已保存到: {report_file}")
    print("\n" + "="*50)
    print(report)


if __name__ == "__main__":
    main()