# AutoFormFiller - AI 智能填表助手

<div align="center">

一款基于 AI 的智能填表客户端，一键填写招聘网站、报名系统等各类网页表单。

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-windows-lightgrey.svg)]()

[功能特点](#功能特点) • [快速开始](#快速开始) • [使用文档](#使用文档) • [技术栈](#技术栈) • [贡献指南](#贡献指南)

</div>

---

## 功能特点

### 核心功能

- 📝 **资料管理** - 友好的表单界面管理个人信息、教育背景、工作经历、家庭成员等
- 🚀 **一键填写** - 在内置浏览器打开网页后，点击按钮自动填写所有表单字段
- 🧠 **AI 智能匹配** - 集成 Claude AI，自动识别和适配不同网站的字段名称
- 📎 **文件自动上传** - 支持证件照、身份证、简历等文件自动上传
- 👨‍👩‍👧‍👦 **家庭成员表格** - 智能识别并填充家庭成员信息表格
- 🔄 **多套资料模板** - 支持保存多套资料方案（求职、报名等场景）
- 🔒 **本地加密存储** - 敏感信息使用 AES 加密存储在本地
- ⚙️ **自定义字段** - 支持添加自定义字段和匹配规则

### 亮点

- **零学习成本** - 图形化界面，无需编程知识
- **高准确率** - AI 加持的字段匹配，适配各类网站
- **隐私安全** - 所有数据本地加密存储，不上传云端
- **开箱即用** - 一键打包为独立 exe，无需安装 Python 环境

---

## 快速开始

### 方式一：下载可执行文件（推荐）

1. 前往 [Releases](https://github.com/hanfengchui/auto-form-filler-app/releases) 下载最新版本的 `AutoFormFiller.exe`
2. 双击运行即可使用

### 方式二：从源码运行

#### 环境要求

- Python 3.11+
- Windows 10/11

#### 安装步骤

```bash
# 1. 克隆仓库
git clone https://github.com/hanfengchui/auto-form-filler-app.git
cd auto-form-filler-app

# 2. 安装 Python 依赖
pip install -r requirements.txt

# 3. 安装 Playwright 浏览器
playwright install chromium

# 4. 运行应用
python main.py
```

---

## 使用文档

### 首次使用

1. **填写个人资料**
   - 在左侧资料管理面板填写个人信息、教育背景、工作经历等
   - 添加家庭成员信息（姓名、关系、政治面貌、工作单位等）
   - 上传证件照、身份证扫描件、简历等文件

2. **配置 AI 服务（可选）**
   - 点击"设置" → "AI 配置"
   - 填入 Claude API Key（可在 [Anthropic Console](https://console.anthropic.com/) 获取）
   - AI 服务可提高字段匹配准确率，但非必需

### 填写表单流程

1. **打开目标网页**
   - 在右侧内置浏览器中输入网址
   - 登录网站并导航到填表页面

2. **一键填写**
   - 点击工具栏的"一键填写"按钮
   - 程序会自动识别页面表单并填充数据

3. **家庭成员表格填充**
   - 如果页面包含家庭成员表格，点击"填充家庭成员"按钮
   - 程序会自动识别表格结构并逐行填入

4. **检查和提交**
   - 检查自动填写的内容是否正确
   - 手动补充程序未识别的字段
   - 完成后提交表单

### 高级功能

#### 自定义字段

对于特殊字段，可在"自定义资料"中添加：

1. 点击"添加自定义资料"
2. 输入字段名称和值
3. 配置匹配关键词（用于字段识别）

#### 多套资料模板

暂时支持单套资料，多套模板功能正在开发中。

---

## 项目结构

```
auto-form-filler-app/
├── main.py                          # 应用入口
├── requirements.txt                 # Python 依赖
├── CLAUDE.md                        # AI 开发指引
├── resources/
│   └── field_mappings.json          # 字段映射规则配置
├── src/
│   ├── app.py                       # 主应用类
│   ├── ui/
│   │   ├── main_window.py           # 主窗口 UI
│   │   ├── profile_editor.py        # 资料编辑器
│   │   └── file_manager.py          # 文件管理界面
│   ├── core/
│   │   ├── profile_manager.py       # 资料管理器
│   │   ├── field_matcher.py         # 字段匹配引擎
│   │   ├── form_filler_engine.py    # 表单填写引擎
│   │   ├── ai_service.py            # Claude AI 服务
│   │   └── ai_matcher.py            # AI 字段匹配器
│   ├── browser/
│   │   └── browser_service.py       # Playwright 浏览器服务
│   └── utils/
│       └── config.py                # 配置管理
├── dist/                            # 打包输出目录
└── build/                           # 构建临时目录
```

---

## 技术栈

- **UI 框架**: [PyQt6](https://www.riverbankcomputing.com/software/pyqt/) - 现代化的跨平台 GUI 框架
- **浏览器自动化**: [Playwright](https://playwright.dev/python/) - 高性能的浏览器控制库
- **AI 服务**: [Claude AI](https://www.anthropic.com/) - 智能字段匹配和表单理解
- **数据验证**: [Pydantic](https://docs.pydantic.dev/) - 数据模型验证
- **加密存储**: [cryptography](https://cryptography.io/) - AES 加密算法
- **打包工具**: [PyInstaller](https://pyinstaller.org/) - Python 程序打包

---

## 数据存储

所有用户数据存储在本地用户目录：

| 数据类型 | 存储路径 |
|---------|---------|
| 用户资料 | `~/.autoformfiller/profile.json` |
| 上传文件 | `~/.autoformfiller/files/` |
| AI 配置 | `~/.autoformfiller/ai_config.json` |
| 应用配置 | `~/.autoformfiller/config.json` |

敏感字段（身份证号、手机号等）使用 AES-256 加密存储。

---

## 打包为 exe

```bash
# 使用提供的打包脚本
build.bat

# 或手动打包
pyinstaller AutoFormFiller.spec
```

打包后的 exe 文件位于 `dist/AutoFormFiller/` 目录。

---

## 常见问题

### Q: 为什么有些字段没有填充？

A: 可能原因：
1. 字段名称不在匹配规则中 - 可在 `resources/field_mappings.json` 中添加
2. 字段为动态加载 - 等待页面完全加载后再点击填写
3. 字段类型特殊 - 部分自定义控件暂不支持

### Q: 如何提高填写准确率？

A:
1. 配置 Claude AI API Key，启用 AI 智能匹配
2. 在自定义字段中添加目标网站的特殊字段
3. 根据实际使用情况调整 `field_mappings.json`

### Q: 数据安全吗？

A:
- 所有数据存储在本地，不上传任何服务器
- 敏感信息使用 AES-256 加密
- AI 匹配仅发送字段名称，不发送个人信息

---

## 贡献指南

欢迎贡献代码、报告 Bug 或提出新功能建议！

### 贡献方式

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'feat: add some amazing feature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交 Pull Request

详见 [CONTRIBUTING.md](CONTRIBUTING.md)

### 开发指南

- 使用 Python 3.11+
- 遵循 PEP 8 代码规范
- 提交信息遵循 [Conventional Commits](https://www.conventionalcommits.org/)
- 关键功能需添加单元测试

---

## 开发路线图

- [x] v0.1 基础框架 + 资料管理
- [x] v0.2 浏览器集成 + 表单填写
- [x] v0.3 家庭成员表格填充
- [x] v0.4 Claude AI 智能匹配
- [ ] v0.5 多套资料模板
- [ ] v0.6 省市区联动处理
- [ ] v1.0 稳定版本发布

---

## 许可证

本项目采用 [MIT License](LICENSE) 开源。

---

## 致谢

- 感谢 [Anthropic](https://www.anthropic.com/) 提供 Claude AI 服务
- 感谢 [Playwright](https://playwright.dev/) 提供浏览器自动化能力

---

## 联系方式

- 项目地址：[https://github.com/hanfengchui/auto-form-filler-app](https://github.com/hanfengchui/auto-form-filler-app)
- 问题反馈：[Issues](https://github.com/hanfengchui/auto-form-filler-app/issues)

---

<div align="center">
Made with ❤️ by hanfengchui
</div>
