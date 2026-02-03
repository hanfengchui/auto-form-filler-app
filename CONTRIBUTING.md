# 贡献指南

感谢你对 AutoFormFiller 项目的兴趣！本文档将指导你如何参与项目贡献。

## 行为准则

- 尊重所有贡献者
- 欢迎建设性的批评
- 专注于对项目最有利的事情
- 对社区成员表现出同理心

## 如何贡献

### 报告 Bug

如果你发现了 Bug，请通过 [Issues](https://github.com/hanfengchui/auto-form-filler-app/issues) 报告：

1. 使用清晰的标题描述问题
2. 提供详细的重现步骤
3. 说明预期行为和实际行为
4. 提供环境信息（操作系统、Python 版本等）
5. 如果可能，提供截图或错误日志

### 建议新功能

通过 Issues 提交功能建议：

1. 使用 `[Feature Request]` 标签
2. 清晰描述功能需求和使用场景
3. 说明该功能对用户的价值
4. 如果可能，提供实现思路

### 提交代码

#### 开发环境搭建

```bash
# 1. Fork 并克隆仓库
git clone https://github.com/YOUR_USERNAME/auto-form-filler-app.git
cd auto-form-filler-app

# 2. 创建虚拟环境
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# 3. 安装依赖
pip install -r requirements.txt
playwright install chromium

# 4. 运行测试
python -m pytest tests/
```

#### 代码规范

- 遵循 [PEP 8](https://www.python.org/dev/peps/pep-0008/) Python 代码规范
- 使用有意义的变量和函数名
- 添加必要的注释和文档字符串
- 保持函数简短（建议少于 50 行）
- 文件不超过 800 行

#### 提交信息规范

使用 [Conventional Commits](https://www.conventionalcommits.org/) 格式：

```
<type>: <description>

[optional body]
```

类型（type）：
- `feat`: 新功能
- `fix`: Bug 修复
- `docs`: 文档更新
- `style`: 代码格式调整
- `refactor`: 重构
- `test`: 测试相关
- `chore`: 构建/工具链更新

示例：

```
feat: 添加省市区级联选择功能

- 新增省市区数据源
- 实现三级联动组件
- 集成到资料编辑器
```

#### Pull Request 流程

1. **创建分支**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **开发并提交**
   ```bash
   git add .
   git commit -m "feat: your feature description"
   ```

3. **推送到 Fork 仓库**
   ```bash
   git push origin feature/your-feature-name
   ```

4. **创建 Pull Request**
   - 前往 GitHub 仓库页面
   - 点击 "New Pull Request"
   - 选择你的分支
   - 填写 PR 描述

5. **PR 描述模板**
   ```markdown
   ## 变更类型
   - [ ] Bug 修复
   - [ ] 新功能
   - [ ] 文档更新
   - [ ] 性能优化
   - [ ] 其他

   ## 变更说明
   简要描述本次 PR 的内容

   ## 测试计划
   - [ ] 已添加单元测试
   - [ ] 已通过手动测试
   - [ ] 已测试边界情况

   ## 相关 Issue
   Closes #issue_number
   ```

#### 代码审查

- 所有 PR 都需要至少一位维护者审查
- 确保 CI 检查通过
- 根据反馈进行修改
- 保持 PR 专注于单一功能或修复

## 开发指南

### 项目架构

```
src/
├── ui/          # UI 层（PyQt6 界面）
├── core/        # 核心业务逻辑
├── browser/     # 浏览器自动化
└── utils/       # 工具函数
```

### 关键模块

| 模块 | 职责 | 扩展建议 |
|------|------|---------|
| `profile_manager.py` | 资料管理 | 添加新的数据字段时需更新 |
| `field_matcher.py` | 字段匹配 | 添加新的匹配规则 |
| `form_filler_engine.py` | 表单填写 | 支持新的控件类型 |
| `ai_service.py` | AI 服务 | 优化 AI 提示词 |

### 添加新字段

1. 在 `profile_manager.py` 中更新数据结构
2. 在 `profile_editor.py` 中添加 UI 组件
3. 在 `field_mappings.json` 中添加匹配规则
4. 更新 `form_filler_engine.py` 的填充逻辑

### 测试

- 单元测试：`tests/unit/`
- 集成测试：`tests/integration/`
- 运行测试：`python -m pytest tests/`

## 文档贡献

文档改进同样重要：

- 修正拼写和语法错误
- 改进示例代码
- 补充使用场景说明
- 翻译为其他语言

## 问题标签说明

| 标签 | 说明 |
|------|------|
| `good first issue` | 适合新手的简单问题 |
| `bug` | Bug 报告 |
| `enhancement` | 功能增强 |
| `documentation` | 文档相关 |
| `help wanted` | 需要社区帮助 |

## 联系方式

- GitHub Issues: [提交问题](https://github.com/hanfengchui/auto-form-filler-app/issues)
- Pull Requests: [贡献代码](https://github.com/hanfengchui/auto-form-filler-app/pulls)

## 致谢

感谢所有为本项目做出贡献的开发者！

你的贡献将被记录在 [CHANGELOG.md](CHANGELOG.md) 中。
