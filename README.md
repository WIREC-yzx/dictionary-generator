# 字典生成器

一个功能强大的密码字典和用户名字典生成工具，支持多线程、社工字典、规则引擎等功能。适用于渗透测试、安全审计和密码策略验证（仅限合法授权使用）。

## 功能特色

- **多种生成模式**：字符集组合、规则模板、内置弱密码库、社工信息生成
- **用户名专业功能**：中文姓名转拼音（14种格式）、网络设备用户名、前缀后缀组合
- **高性能设计**：多核并行处理、分批写入避免内存溢出、进度显示
- **多种实用工具**：IP地址生成、用户名密码交叉组合、文件压缩

## 安装使用

### 环境要求

- Python 3.6+
- 依赖包: pypinyin, tqdm, colorama, PySide6(GUI)

### 安装

1. 克隆仓库或下载源代码
2. 安装依赖项：
   ```
   pip install -r requirements.txt
   ```

### 使用方式

#### 命令行模式

```bash
# 基本使用示例
python dictionary_generator.py password -d -l -m 6 -M 8 -o passwords.txt  # 生成6-8位数字+小写字母密码
python dictionary_generator.py social -n "张三" -b "19900101" -o social.txt  # 生成社工密码
python dictionary_generator.py username -n "张三,李四" -o usernames.txt  # 生成用户名
python dictionary_generator.py ip -c "192.168.1.0/24" -o ips.txt  # 生成IP地址列表
```

更多命令行选项:
```bash
# 密码字典
python dictionary_generator.py password --help
# 社工字典
python dictionary_generator.py social --help
# 用户名字典
python dictionary_generator.py username --help
# IP地址列表
python dictionary_generator.py ip --help
# 交叉生成
python dictionary_generator.py cross --help
```

#### 图形界面模式

```bash
python gui_app.py
```

## 主要功能说明

### 1. 密码字典生成

- **字符集组合**：可选数字、小写字母、大写字母、特殊符号或自定义字符集
- **长度范围**：支持设定最小和最大长度
- **重复限制**：限制字符连续重复次数
- **规则引擎**：使用类Crunch语法定义模板
  - `@` = 小写字母
  - `,` = 大写字母
  - `%` = 数字
  - `^` = 特殊符号
- **内置弱密码**：提供常见服务的默认密码

### 2. 社工字典生成

基于个人信息生成可能的密码组合：
- 姓名（支持中英文）
- 生日（多种格式变形）
- 手机号
- 公司名称
- 域名

### 3. 用户名字典生成

- **中文转拼音**：支持14种不同格式的拼音变形
- **网络设备用户名**：常见网络设备默认用户名
- **前缀后缀组合**：灵活添加前缀和后缀

### 4. IP地址生成

- CIDR表示法 (例如: 192.168.1.0/24)
- B类网段 (例如: 192.168.0.0/16)
- C类网段 (例如: 192.168.1.0/24)

## 合法合规使用声明

⚠️ **注意**: 此工具仅供授权的安全测试和教育研究使用。使用者在使用此工具时必须遵守当地法律法规，并获得相关授权。严禁将其用于任何非法活动。开发者不对使用者的行为承担任何责任。

## 贡献

欢迎提交Issue和Pull Request。在贡献代码之前，请确保：
1. 代码符合项目风格
2. 添加了适当的测试（如果适用）
3. 更新了相关文档

## 许可证

本项目采用 [在此填入许可证名称，如MIT/GPL等] 许可证 - 查看 [LICENSE](LICENSE) 文件获取详情。

## 联系方式

如果你有任何问题、建议或反馈，请通过以下方式联系：
- 提交Issue至项目仓库
- 项目维护者邮箱：[在此填入你的邮箱]

项目结构继续...
```
