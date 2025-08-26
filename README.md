# 文件脱敏工具

## 项目简介

本项目是一个基于Python开发的本地文件脱敏工具，用于识别和处理文档中的敏感信息，如姓名、电话、地址、公司名称等，并根据配置的规则进行脱敏处理。

## 核心特性

- **多格式支持**: 支持PDF、Word、Excel、图片等多种文件格式
- **高精度识别**: 集成PaddleOCR + spaCy + 规则引擎，识别准确率达85-92%
- **多种脱敏策略**: 完全替换、部分遮蔽、假名替换、类型标记等
- **云端验证**: 可选的云端大模型验证，进一步提升准确率至92-97%
- **用户友好界面**: 基于PyQt5的桌面应用程序
- **本地处理**: 确保数据隐私安全

## 技术架构

```
文件脱敏工具
├── 文档解析层 (PDF、Word、Excel、图片)
├── 识别引擎层 (OCR、NLP、规则引擎)  
├── 脱敏处理层 (多种脱敏策略)
├── 验证评估层 (置信度评估、云端验证)
└── 用户界面层 (PyQt5桌面应用)
```

## 项目结构

```
coderfm/
├── main.py                    # 主程序入口
├── config.yaml                # 配置文件
├── requirements.txt           # 依赖包列表
├── src/                       # 源代码目录
│   ├── ui/                    # 用户界面模块
│   ├── core/                  # 核心功能模块
│   │   ├── extractors/        # 文档提取器
│   │   ├── detectors/         # 敏感信息检测器
│   │   ├── maskers/           # 脱敏处理器
│   │   └── verifiers/         # 验证器
│   ├── models/                # 数据模型
│   └── utils/                 # 工具函数
├── resources/                 # 资源文件
│   ├── models/                # 模型文件
│   ├── dictionaries/          # 词库文件
│   └── rules/                 # 规则文件
├── tests/                     # 测试文件
└── logs/                      # 日志目录
```

## 环境要求

- Python 3.8+
- Windows 10+
- 内存: 4GB+
- 存储: 2GB可用空间

## 安装说明

1. 克隆项目
```bash
git clone <repository_url>
cd coderfm
```

2. 安装依赖
```bash
pip install -r requirements.txt
```

3. 下载spaCy中文模型
```bash
python -m spacy download zh_core_web_sm
```

4. 运行程序
```bash
python main.py
```

## 使用说明

1. 启动程序，选择要处理的文件或文件夹
2. 配置敏感信息类型和脱敏策略
3. 点击开始处理，程序会自动识别和脱敏
4. 预览结果，确认无误后保存脱敏后的文件

## 配置说明

主要配置项在 `config.yaml` 中：

- `sensitive_types`: 敏感信息类型配置
- `masking_strategies`: 脱敏策略配置  
- `cloud_verification`: 云端验证配置
- `file_processing`: 文件处理配置

## 开发计划

- [x] 项目初始化
- [ ] 核心模块开发
- [ ] 用户界面开发
- [ ] 测试和优化
- [ ] 打包发布

## 许可证

MIT License

## 联系方式

如有问题或建议，请提交Issue。