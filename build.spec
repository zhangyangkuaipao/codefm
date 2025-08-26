# -*- mode: python ; coding: utf-8 -*-
"""
文件脱敏工具 PyInstaller 打包配置文件
"""

import os
import sys
from pathlib import Path

# 项目根目录
project_root = Path(__file__).parent

# 添加项目路径
sys.path.insert(0, str(project_root))

block_cipher = None

# 数据文件收集
datas = [
    # 配置文件
    ('config.yaml', '.'),
    # 词库文件
    ('resources/dictionaries', 'resources/dictionaries'),
    # 静态资源
    ('resources', 'resources'),
]

# 隐藏导入的模块
hiddenimports = [
    # PyQt5相关
    'PyQt5.QtCore',
    'PyQt5.QtGui', 
    'PyQt5.QtWidgets',
    
    # PaddleOCR相关
    'paddleocr',
    'paddlepaddle',
    'opencv-cv2',
    'PIL',
    'PIL.Image',
    'PIL.ImageTk',
    
    # spaCy相关
    'spacy',
    'spacy.lang.zh',
    'spacy.lang.zh.Chinese',
    'spacy.tokenizer',
    'spacy.matcher',
    
    # NLP工具
    'jieba',
    'jieba.analyse',
    
    # 文档处理
    'PyPDF2',
    'docx',
    'openpyxl',
    'xlrd',
    
    # 网络请求
    'requests',
    'httpx',
    'aiohttp',
    
    # 数据处理
    'numpy',
    'pandas',
    
    # 配置和日志
    'yaml',
    'loguru',
    'tqdm',
    
    # 系统相关
    'platform',
    'threading',
    'asyncio',
    'json',
    're',
    'os',
    'sys',
    'pathlib',
    'typing',
    
    # 项目模块
    'src.core.detectors.rule_engine',
    'src.core.detectors.nlp_detector', 
    'src.core.detectors.ocr_engine',
    'src.core.extractors.document_manager',
    'src.core.extractors.pdf_extractor',
    'src.core.extractors.word_extractor',
    'src.core.extractors.excel_extractor',
    'src.core.extractors.text_extractor',
    'src.core.maskers.data_masker',
    'src.core.verifiers.cloud_verifier',
    'src.core.pipeline',
    'src.ui.main_window',
    'src.utils.config',
    'src.utils.logger',
]

# 排除的模块（减少包大小）
excludes = [
    'tkinter',
    'matplotlib',
    'scipy',
    'sklearn',
    'tensorflow',
    'torch',
    'torchvision',
    'jupyter',
    'notebook',
    'IPython',
    'pytest',
    'sphinx',
    'setuptools',
    'distutils',
]

# 主程序分析
a = Analysis(
    ['main.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# 去除重复文件
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# 可执行文件配置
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
    console=False,  # 不显示控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # 可以添加图标文件路径
)

# 收集文件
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