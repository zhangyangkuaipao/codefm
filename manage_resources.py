#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
资源文件管理脚本
检查和组织打包所需的资源文件
"""

import os
import shutil
import json
from pathlib import Path
from typing import Dict, List, Any

class ResourceManager:
    """资源文件管理器"""
    
    def __init__(self, project_root: Path = None):
        self.project_root = project_root or Path(__file__).parent
        self.resources_dir = self.project_root / "resources"
        
    def check_resources(self) -> Dict[str, Any]:
        """检查资源文件状态"""
        print("=== 资源文件状态检查 ===")
        
        report = {
            'dictionaries': {},
            'models': {},
            'configs': {},
            'total_size_mb': 0,
            'missing_files': [],
            'status': 'ok'
        }
        
        # 检查词库文件
        dict_dir = self.resources_dir / "dictionaries"
        if dict_dir.exists():
            for dict_file in dict_dir.glob("*.txt"):
                size_kb = dict_file.stat().st_size / 1024
                report['dictionaries'][dict_file.name] = {
                    'size_kb': round(size_kb, 2),
                    'exists': True
                }
                print(f"✓ 词库文件: {dict_file.name} ({size_kb:.1f}KB)")
        else:
            print("⚠️  词库目录不存在")
            report['missing_files'].append('dictionaries/')
        
        # 检查配置文件
        config_file = self.project_root / "config.yaml"
        if config_file.exists():
            size_kb = config_file.stat().st_size / 1024
            report['configs']['config.yaml'] = {
                'size_kb': round(size_kb, 2),
                'exists': True
            }
            print(f"✓ 配置文件: config.yaml ({size_kb:.1f}KB)")
        else:
            print("⚠️  配置文件不存在")
            report['missing_files'].append('config.yaml')
        
        # 检查模型目录（可能为空）
        models_dir = self.resources_dir / "models"
        if models_dir.exists():
            model_files = list(models_dir.glob("*"))
            if model_files:
                for model_file in model_files:
                    if model_file.is_file():
                        size_mb = model_file.stat().st_size / 1024 / 1024
                        report['models'][model_file.name] = {
                            'size_mb': round(size_mb, 2),
                            'exists': True
                        }
                        print(f"✓ 模型文件: {model_file.name} ({size_mb:.1f}MB)")
            else:
                print("ℹ️  模型目录为空（使用系统默认模型）")
        else:
            print("ℹ️  模型目录不存在（将创建）")
            models_dir.mkdir(exist_ok=True)
        
        # 计算总大小
        total_size = 0
        for category in ['dictionaries', 'models', 'configs']:
            for filename, info in report[category].items():
                if 'size_kb' in info:
                    total_size += info['size_kb'] / 1024
                elif 'size_mb' in info:
                    total_size += info['size_mb']
        
        report['total_size_mb'] = round(total_size, 2)
        
        if report['missing_files']:
            report['status'] = 'warning'
        
        print(f"\n总资源大小: {report['total_size_mb']:.1f}MB")
        
        return report
    
    def create_resource_manifest(self) -> str:
        """创建资源文件清单"""
        print("\n=== 创建资源文件清单 ===")
        
        manifest = {
            'version': '1.0.0',
            'created_at': str(Path(__file__).stat().st_mtime),
            'resources': {}
        }
        
        # 扫描所有资源文件
        if self.resources_dir.exists():
            for root, dirs, files in os.walk(self.resources_dir):
                root_path = Path(root)
                rel_path = root_path.relative_to(self.resources_dir)
                
                for file in files:
                    file_path = root_path / file
                    rel_file_path = rel_path / file
                    
                    manifest['resources'][str(rel_file_path)] = {
                        'size_bytes': file_path.stat().st_size,
                        'size_kb': round(file_path.stat().st_size / 1024, 2),
                        'required': True,
                        'type': self._get_file_type(file_path)
                    }
        
        # 添加配置文件
        config_file = self.project_root / "config.yaml"
        if config_file.exists():
            manifest['resources']['config.yaml'] = {
                'size_bytes': config_file.stat().st_size,
                'size_kb': round(config_file.stat().st_size / 1024, 2),
                'required': True,
                'type': 'config'
            }
        
        # 保存清单文件
        manifest_file = self.resources_dir / "resource_manifest.json"
        with open(manifest_file, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        
        print(f"✓ 资源清单已保存: {manifest_file}")
        print(f"✓ 包含 {len(manifest['resources'])} 个资源文件")
        
        return str(manifest_file)
    
    def _get_file_type(self, file_path: Path) -> str:
        """获取文件类型"""
        suffix = file_path.suffix.lower()
        
        if suffix == '.txt':
            return 'dictionary'
        elif suffix in ['.json', '.yaml', '.yml']:
            return 'config'
        elif suffix in ['.pkl', '.model', '.bin']:
            return 'model'
        elif suffix in ['.png', '.jpg', '.jpeg', '.ico']:
            return 'image'
        else:
            return 'other'
    
    def optimize_resources(self) -> Dict[str, Any]:
        """优化资源文件（压缩、去重等）"""
        print("\n=== 资源文件优化 ===")
        
        optimization_report = {
            'original_size_mb': 0,
            'optimized_size_mb': 0,
            'savings_mb': 0,
            'optimizations': []
        }
        
        # 检查词库文件是否有重复内容
        dict_dir = self.resources_dir / "dictionaries"
        if dict_dir.exists():
            for dict_file in dict_dir.glob("*.txt"):
                original_size = dict_file.stat().st_size
                optimized_size = self._optimize_dictionary(dict_file)
                
                if optimized_size < original_size:
                    savings = (original_size - optimized_size) / 1024
                    optimization_report['optimizations'].append({
                        'file': dict_file.name,
                        'type': 'deduplication',
                        'savings_kb': round(savings, 2)
                    })
                    print(f"✓ 优化词库 {dict_file.name}: 节省 {savings:.1f}KB")
        
        # 计算总节省
        total_savings_kb = sum(opt['savings_kb'] for opt in optimization_report['optimizations'])
        optimization_report['savings_mb'] = round(total_savings_kb / 1024, 2)
        
        if optimization_report['optimizations']:
            print(f"✓ 优化完成，总计节省: {optimization_report['savings_mb']:.1f}MB")
        else:
            print("ℹ️  无需优化，资源文件已是最优状态")
        
        return optimization_report
    
    def _optimize_dictionary(self, dict_file: Path) -> int:
        """优化词库文件（去重、排序）"""
        try:
            # 读取文件内容
            with open(dict_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # 去重和排序
            unique_lines = sorted(set(line.strip() for line in lines if line.strip()))
            
            # 如果有改进，则写回文件
            if len(unique_lines) < len(lines):
                with open(dict_file, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(unique_lines) + '\n')
            
            return dict_file.stat().st_size
            
        except Exception as e:
            print(f"⚠️  优化 {dict_file.name} 时出错: {e}")
            return dict_file.stat().st_size
    
    def prepare_for_packaging(self) -> Dict[str, Any]:
        """为打包准备资源文件"""
        print("\n=== 打包准备 ===")
        
        # 创建打包临时目录
        package_dir = self.project_root / "package_temp"
        if package_dir.exists():
            shutil.rmtree(package_dir)
        package_dir.mkdir()
        
        # 复制必要的资源文件
        target_resources_dir = package_dir / "resources"
        if self.resources_dir.exists():
            shutil.copytree(self.resources_dir, target_resources_dir)
            print(f"✓ 复制资源目录: {self.resources_dir} -> {target_resources_dir}")
        
        # 复制配置文件
        config_file = self.project_root / "config.yaml"
        if config_file.exists():
            shutil.copy2(config_file, package_dir / "config.yaml")
            print(f"✓ 复制配置文件: {config_file}")
        
        # 创建打包信息文件
        package_info = {
            'project_name': '文件脱敏工具',
            'version': '1.0.0',
            'resources_included': [],
            'total_size_mb': 0
        }
        
        # 统计打包的文件
        total_size = 0
        for root, dirs, files in os.walk(package_dir):
            for file in files:
                file_path = Path(root) / file
                rel_path = file_path.relative_to(package_dir)
                size_mb = file_path.stat().st_size / 1024 / 1024
                
                package_info['resources_included'].append({
                    'path': str(rel_path),
                    'size_mb': round(size_mb, 3)
                })
                total_size += size_mb
        
        package_info['total_size_mb'] = round(total_size, 2)
        
        # 保存打包信息
        with open(package_dir / "package_info.json", 'w', encoding='utf-8') as f:
            json.dump(package_info, f, indent=2, ensure_ascii=False)
        
        print(f"✓ 打包准备完成")
        print(f"✓ 打包目录: {package_dir}")
        print(f"✓ 资源文件数量: {len(package_info['resources_included'])}")
        print(f"✓ 总大小: {package_info['total_size_mb']:.2f}MB")
        
        return {
            'package_dir': str(package_dir),
            'package_info': package_info
        }
    
    def validate_resources(self) -> bool:
        """验证资源文件完整性"""
        print("\n=== 资源文件验证 ===")
        
        all_valid = True
        
        # 验证词库文件
        required_dicts = ['surnames.txt', 'companies.txt', 'locations.txt', 'titles.txt']
        dict_dir = self.resources_dir / "dictionaries"
        
        for dict_name in required_dicts:
            dict_file = dict_dir / dict_name
            if dict_file.exists():
                try:
                    with open(dict_file, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                    if len(lines) > 0:
                        print(f"✓ {dict_name}: {len(lines)} 条记录")
                    else:
                        print(f"⚠️  {dict_name}: 文件为空")
                        all_valid = False
                except Exception as e:
                    print(f"❌ {dict_name}: 读取错误 - {e}")
                    all_valid = False
            else:
                print(f"❌ {dict_name}: 文件不存在")
                all_valid = False
        
        # 验证配置文件
        config_file = self.project_root / "config.yaml"
        if config_file.exists():
            try:
                import yaml
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                print(f"✓ config.yaml: 配置正常")
            except Exception as e:
                print(f"❌ config.yaml: 格式错误 - {e}")
                all_valid = False
        else:
            print(f"❌ config.yaml: 文件不存在")
            all_valid = False
        
        print(f"\n验证结果: {'通过' if all_valid else '失败'}")
        return all_valid

def main():
    """主函数"""
    print("文件脱敏工具 - 资源文件管理器")
    print("=" * 40)
    
    manager = ResourceManager()
    
    # 检查资源状态
    resource_report = manager.check_resources()
    
    # 验证资源完整性
    if not manager.validate_resources():
        print("\n❌ 资源文件验证失败，请检查缺失的文件")
        return False
    
    # 优化资源文件
    optimization_report = manager.optimize_resources()
    
    # 创建资源清单
    manifest_file = manager.create_resource_manifest()
    
    # 为打包准备资源
    package_info = manager.prepare_for_packaging()
    
    print(f"\n🎉 资源文件准备完成！")
    print(f"资源总数: {len(resource_report['dictionaries']) + len(resource_report['configs'])}")
    print(f"资源大小: {resource_report['total_size_mb']:.1f}MB")
    print(f"清单文件: {manifest_file}")
    print(f"打包目录: {package_info['package_dir']}")
    
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        exit(1)