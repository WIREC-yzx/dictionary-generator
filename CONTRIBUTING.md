# 贡献指南

感谢您有兴趣为字典生成器项目做出贡献！在提交您的贡献之前，请先阅读以下指南。

## 行为准则

请遵循我们的行为准则，共同创建一个友好的社区环境。

## 开始贡献

### 报告Bug

当报告bug时，请包含以下信息：
- 详细的bug描述
- 复现bug的步骤
- 预期的行为
- 实际的行为
- 您使用的操作系统和Python版本
- 相关的日志输出

### 提交功能请求

当提交功能请求时，请清楚地描述该功能的目的以及它如何工作的。

### Pull Request流程

1. Fork项目
2. 创建您的功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交您的更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启一个Pull Request

### 代码风格

- 遵循PEP 8代码风格指南
- 编写有意义的提交信息
- 添加适当的注释和文档字符串
- 在提交前运行测试确保所有测试都通过

## 开发设置

1. Fork仓库
2. 克隆您的fork: `git clone https://github.com/yourusername/dictionary-generator.git`
3. 创建虚拟环境: `python -m venv venv && source venv/bin/activate` (Linux/Mac) 或 `python -m venv venv && venv\Scripts\activate` (Windows)
4. 安装依赖: `pip install -r requirements.txt`
5. 运行测试: `python -m pytest`

## 代码结构

- `dictionary_generator.py`: 主程序入口点
- `generators/`: 不同类型的生成器模块
- `utils/`: 工具函数
- `config/`: 配置文件
- `gui/`: 图形界面模块
- `tests/`: 测试文件

## 测试

在提交更改前，请确保运行所有测试：

```bash
python -m pytest
```

如果您添加了新功能，请同时添加相应的测试。

## 联系

如有疑问，请通过GitHub Issue联系项目维护者。