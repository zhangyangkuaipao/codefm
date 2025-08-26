#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件脱敏工具打包脚本
使用PyInstaller将项目打包成可执行文件
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

def main():
    """主打包函数"""
    print("=== 文件脱敏工具打包脚本 ===")
    
    # 获取项目根目录
    project_root = Path(__file__).parent
    print(f"项目根目录: {project_root}")
    
    # 检查PyInstaller是否安装
    try:
        import PyInstaller
        print(f"✓ PyInstaller版本: {PyInstaller.__version__}")
    except ImportError:
        print("✗ 未安装PyInstaller，正在安装...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)
        print("✓ PyInstaller安装完成")
    
    # 检查主程序文件
    main_file = project_root / "main.py"
    if not main_file.exists():
        print("✗ 未找到main.py文件")
        return False
    
    print("✓ 找到主程序文件")
    
    # 切换到项目目录
    os.chdir(project_root)
    
    # 清理之前的构建文件
    build_dir = project_root / "build"
    dist_dir = project_root / "dist"
    
    if build_dir.exists():
        print("清理build目录...")
        shutil.rmtree(build_dir)
    
    if dist_dir.exists():
        print("清理dist目录...")
        shutil.rmtree(dist_dir)
    
    # 基础打包命令（简化版）
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onedir",  # 生成文件夹而不是单个exe
        "--windowed",  # 不显示控制台窗口
        "--noconfirm",  # 覆盖输出目录
        "--clean",  # 清理缓存
        "--name", "文件脱敏工具",
        # 添加数据文件
        "--add-data", "config.yaml;.",
        "--add-data", "resources;resources",
        # 隐藏导入
        "--hidden-import", "PyQt5.QtCore",
        "--hidden-import", "PyQt5.QtGui", 
        "--hidden-import", "PyQt5.QtWidgets",
        "--hidden-import", "yaml",
        "--hidden-import", "loguru",
        "--hidden-import", "paddleocr",
        "--hidden-import", "spacy",
        "--hidden-import", "jieba",
        # 主程序
        "main.py"
    ]
    
    print("开始打包...")
    print(f"执行命令: {' '.join(cmd)}")
    
    try:
        # 执行打包
        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
        
        if result.returncode == 0:
            print("✓ 打包成功!")
            
            # 检查输出目录
            output_dir = dist_dir / "文件脱敏工具"
            if output_dir.exists():
                print(f"✓ 输出目录: {output_dir}")
                
                # 列出生成的文件
                files = list(output_dir.iterdir())
                print(f"✓ 生成文件数量: {len(files)}")
                
                # 查找主执行文件
                exe_file = output_dir / "文件脱敏工具.exe"
                if exe_file.exists():
                    size_mb = exe_file.stat().st_size / 1024 / 1024
                    print(f"✓ 主执行文件: {exe_file.name} ({size_mb:.1f}MB)")
                else:
                    print("✗ 未找到主执行文件")
                
                return True
            else:
                print("✗ 未找到输出目录")
                return False
        else:
            print("✗ 打包失败!")
            print("错误输出:")
            print(result.stderr)
            return False
            
    except Exception as e:
        print(f"✗ 打包过程出错: {e}")
        return False

def create_simple_spec():
    """创建简化的spec文件"""
    spec_content = '''# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('config.yaml', '.'),
        ('resources', 'resources'),
    ],
    hiddenimports=[
        'PyQt5.QtCore',
        'PyQt5.QtGui', 
        'PyQt5.QtWidgets',
        'yaml',
        'loguru',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'scipy',
        'sklearn',
        'tensorflow',
        'torch',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='文件脱敏工具',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='文件脱敏工具',
)
'''
    
    spec_file = Path(__file__).parent / "simple_build.spec"
    with open(spec_file, 'w', encoding='utf-8') as f:
        f.write(spec_content)
    
    print(f"✓ 创建简化spec文件: {spec_file}")
    return spec_file

def build_with_spec():
    """使用spec文件打包"""
    print("\n=== 使用spec文件打包 ===")
    
    spec_file = create_simple_spec()
    
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        str(spec_file)
    ]
    
    print(f"执行命令: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
        
        if result.returncode == 0:
            print("✓ spec文件打包成功!")
            return True
        else:
            print("✗ spec文件打包失败!")
            print("错误输出:")
            print(result.stderr)
            return False
            
    except Exception as e:
        print(f"✗ spec文件打包出错: {e}")
        return False

if __name__ == "__main__":
    print("选择打包方式:")
    print("1. 简单打包（推荐）")
    print("2. 使用spec文件打包")
    
    choice = input("请选择 (1/2): ").strip()
    
    if choice == "2":
        success = build_with_spec()
    else:
        success = main()
    
    if success:
        print("\n🎉 打包完成! 请检查dist目录下的输出文件。")
    else:
        print("\n❌ 打包失败，请检查错误信息。")