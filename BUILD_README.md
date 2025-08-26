# 文件脱敏工具打包说明

## 概述
本文档说明如何将文件脱敏工具打包成可执行的exe文件。

## 打包方式

### 方式一：使用批处理脚本（推荐）
最简单的打包方式，适合Windows用户：

1. 双击运行 `build.bat`
2. 脚本会自动检查环境并开始打包
3. 打包完成后在 `dist/文件脱敏工具/` 目录找到可执行文件

### 方式二：使用Python脚本
1. 运行打包脚本：
```bash
python build_package.py
```

2. 按照提示选择打包方式

### 方式三：手动使用PyInstaller
1. 安装PyInstaller：
```bash
pip install pyinstaller
```

2. 使用spec文件打包：
```bash
pyinstaller build.spec
```

3. 或使用简单命令：
```bash
pyinstaller --onedir --windowed --name "文件脱敏工具" main.py
```

## 打包配置

### 包含的文件
- `main.py` - 主程序入口
- `config.yaml` - 配置文件
- `resources/` - 词库和资源文件
- `src/` - 源代码模块

### 隐藏导入模块
打包时会自动包含以下模块：
- PyQt5 (UI框架)
- PaddleOCR (OCR引擎)
- spaCy (NLP处理)
- jieba (中文分词)
- 其他必要依赖

### 排除模块
为减少包大小，排除了以下模块：
- matplotlib
- scipy
- sklearn
- tensorflow
- torch

## 输出结果

### 目录结构
```
dist/
└── 文件脱敏工具/
    ├── 文件脱敏工具.exe    # 主执行文件
    ├── config.yaml         # 配置文件
    ├── resources/          # 资源目录
    │   └── dictionaries/   # 词库文件
    └── _internal/          # 依赖库文件
```

### 包大小
- 预计大小：400-600MB
- 主要占用：PaddleOCR模型文件和PyQt5库

## 注意事项

### 环境要求
- Python 3.8+
- 已安装项目依赖包
- Windows 10/11 (推荐)

### 常见问题

1. **缺少模块错误**
   - 确保已安装所有依赖：`pip install -r requirements.txt`
   - 检查隐藏导入配置

2. **包体积过大**
   - 考虑使用`--onefile`选项打包成单个exe
   - 排除不必要的模块

3. **运行时错误**
   - 检查资源文件是否正确包含
   - 确保配置文件路径正确

### 优化建议

1. **减小包大小**
   - 移除不必要的依赖
   - 使用虚拟环境避免包含多余包
   - 考虑使用UPX压缩

2. **提高性能**
   - 预编译Python字节码
   - 优化资源文件加载

## 测试

打包完成后，建议进行以下测试：
1. 在不同Windows版本上运行
2. 测试所有核心功能
3. 验证资源文件加载
4. 检查配置文件读写

## 分发

### 文件清单
分发时需要包含整个 `dist/文件脱敏工具/` 目录，不能只分发exe文件。

### 安装说明
1. 解压到任意目录
2. 双击运行 `文件脱敏工具.exe`
3. 首次运行可能需要较长时间初始化

## 技术细节

### PyInstaller配置
- 使用 `--onedir` 模式便于调试和资源管理
- 使用 `--windowed` 隐藏控制台窗口
- 自动处理PyQt5和PaddleOCR的复杂依赖

### 资源文件处理
- 配置文件和词库通过 `--add-data` 参数包含
- 运行时通过相对路径访问资源

### 兼容性
- 目标平台：Windows x64
- Python版本：3.8-3.11
- 支持Windows 10/11

## 更新日志
- v1.0.0: 初始版本，支持基本打包功能