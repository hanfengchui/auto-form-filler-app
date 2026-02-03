# CLAUDE.md - AutoFormFiller 项目指引

> 本文件供 Claude Code AI 自动读取，包含项目概述、架构说明和开发记录。

---

## 项目概述

**项目名称**: AutoFormFiller - 自动填表客户端

**项目路径**: `C:\Users\Administrator.BF-202308051916\projects\auto-form-filler-app`

**技术栈**: Python 3.11 + PyQt6 + Playwright + Claude AI

**用途**: 一键填写招聘网站、报名系统等各类网页表单的 Windows 桌面应用

---

## 项目结构

```
auto-form-filler-app/
├── main.py                          # 应用入口
├── requirements.txt                 # Python 依赖
├── CLAUDE.md                        # AI 开发指引（本文件）
├── resources/
│   └── field_mappings.json          # 字段映射规则配置
├── src/
│   ├── app.py                       # 主应用类
│   ├── ui/
│   │   ├── main_window.py           # 主窗口 UI (1100+ 行)
│   │   ├── profile_editor.py        # 资料编辑器 (670+ 行)
│   │   └── file_manager.py          # 文件管理界面
│   ├── core/
│   │   ├── profile_manager.py       # 资料管理器 (287 行)
│   │   ├── field_matcher.py         # 字段匹配引擎 (444 行)
│   │   ├── form_filler.py           # 表单填写器（基础版）
│   │   ├── form_filler_engine.py    # 表单填写引擎（增强版，920 行）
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

## 核心模块说明

### UI 层 (`src/ui/`)

| 文件 | 核心类 | 职责 |
|------|--------|------|
| `main_window.py` | `MainWindow` | 主窗口，左右分栏（资料管理 + 浏览器） |
| `main_window.py` | `FillWorker` | 表单填写后台线程 |
| `main_window.py` | `FamilyFillWorker` | 家庭成员表格填写线程 |
| `profile_editor.py` | `ProfileEditor` | 资料编辑器主组件 |
| `profile_editor.py` | `FamilyMemberDialog` | 家庭成员编辑对话框 |
| `profile_editor.py` | `FamilyMemberWidget` | 家庭成员显示组件 |
| `profile_editor.py` | `AddCustomFieldDialog` | 自定义资料对话框 |
| `file_manager.py` | `FileManagerWidget` | 文件管理界面 |

### 核心层 (`src/core/`)

| 文件 | 核心类 | 职责 |
|------|--------|------|
| `profile_manager.py` | `ProfileManager` | 资料的加载、保存、验证、加密 |
| `field_matcher.py` | `FieldMatcher` | 基于关键词的字段匹配 |
| `form_filler_engine.py` | `FormFillerEngine` | 表单填写引擎，支持 AI |
| `ai_service.py` | `ClaudeAIService` | Claude AI 服务封装 |

### 浏览器层 (`src/browser/`)

| 文件 | 核心类 | 职责 |
|------|--------|------|
| `browser_service.py` | `BrowserService` | Playwright 浏览器自动化 |

---

## 数据结构

### 用户资料结构 (`~/.autoformfiller/profile.json`)

```python
{
    "personal": {
        "name": "",           # 姓名
        "gender": "",         # 性别
        "birthday": "",       # 出生日期
        "idCard": "",         # 身份证号
        "phone": "",          # 手机号
        "email": "",          # 邮箱
        "ethnicity": "",      # 民族
        "politicalStatus": "", # 政治面貌
        "maritalStatus": "",  # 婚姻状况
        "hometown": "",       # 籍贯
        "address": "",        # 现住址
        "postalCode": ""      # 邮编
    },
    "education": {
        "degree": "",         # 学历
        "school": "",         # 学校
        "major": "",          # 专业
        "graduationDate": ""  # 毕业时间
    },
    "work": {
        "company": "",        # 公司
        "department": "",     # 部门
        "position": "",       # 职位
        "startDate": "",      # 入职时间
        "endDate": "",        # 离职时间
        "responsibilities": "" # 工作职责
    },
    "workHistory": [          # 工作经历数组
        {
            "company": "",
            "department": "",
            "position": "",
            "startDate": "",
            "endDate": "",
            "responsibilities": ""
        }
    ],
    "emergency": {
        "contactName": "",    # 紧急联系人
        "contactPhone": "",   # 联系电话
        "relationship": ""    # 关系
    },
    "family": [               # 家庭成员数组
        {
            "relation": "父亲",
            "name": "张三",
            "age": "55",
            "politicalStatus": "群众",
            "company": "XX公司",
            "position": "退休"
        }
    ],
    "files": {
        "avatar": "",         # 证件照
        "idCardFront": "",    # 身份证正面
        "resume": ""          # 简历
    },
    "custom": {}              # 自定义字段
}
```

---

## 配置文件位置

| 配置 | 路径 |
|------|------|
| 用户资料 | `~/.autoformfiller/profile.json` |
| 文件目录 | `~/.autoformfiller/files/` |
| AI 配置 | `~/.autoformfiller/ai_config.json` |
| 应用配置 | `~/.autoformfiller/config.json` |

---

## 开发注意事项

### 1. 文件路径格式
- Windows 环境使用完整绝对路径
- 示例：`C:\Users\Administrator.BF-202308051916\projects\auto-form-filler-app\src\ui\profile_editor.py`

### 2. PyQt6 信号机制
- 数据变更后发送 `custom_changed` 信号
- MainWindow 监听信号自动保存

### 3. 多线程注意
- 耗时操作使用 QThread
- 通过 pyqtSignal 与主线程通信
- 避免在子线程直接操作 UI

### 4. 数据持久化
- ProfileManager 负责所有数据的加载和保存
- 数据存储在用户目录 `~/.autoformfiller/`

### 5. 字段匹配
- 优先使用 `resources/field_mappings.json` 配置
- 自定义字段支持用户配置匹配关键词
- AI 匹配作为兜底方案

---

## 常用开发命令

```bash
# 安装依赖
pip install -r requirements.txt

# 安装 Playwright 浏览器
playwright install chromium

# 运行应用
python main.py

# 打包
build.bat
```

---

## 已实现功能

- [x] 个人信息管理（姓名、性别、身份证、手机等）
- [x] 教育背景管理
- [x] 工作经历管理
- [x] 紧急联系人管理
- [x] 家庭成员管理（添加、编辑、删除）
- [x] 自定义资料字段
- [x] 文件管理（证件照、身份证、简历等）
- [x] Playwright 浏览器集成
- [x] 智能字段匹配
- [x] 表单自动填写
- [x] 家庭成员表格自动填充
- [x] Claude AI 智能识别

## 待开发功能

- [ ] 多套资料模板管理
- [ ] 省市区联动处理
- [ ] 智能匹配优化

---

# 开发变更记录

> **重要**: 每次开发修改后，请在此处追加记录，格式如下。

---

## 2026-01-27 - 增加工作经历录入与 AI 适配

**问题**: 面试资料填写时需录入多段工作经历，且各网站字段格式不同，需支持 AI 智能适配。

**修改文件**: `src/ui/profile_editor.py`, `src/core/profile_manager.py`, `src/core/ai_service.py`

### 修改内容

- 新增工作经历列表录入 UI（添加/编辑/删除），支持多条记录
- 工作信息补充离职时间与工作职责字段
- Profile 数据新增 `workHistory` 列表，并在扁平化时输出 `workHistory.序号.字段` 供填表与 AI 匹配
- AI 可用字段提示加入工作经历索引描述，便于智能匹配

## 2025-01-27 - 添加家庭成员录入功能

**问题**: 项目已有"填充家庭成员"按钮和填充逻辑（`form_filler_engine.py` 的 `fill_family_table()` 方法），但缺少家庭成员信息的录入界面。

**修改文件**: `src/ui/profile_editor.py`

### 新增类

1. **FamilyMemberDialog** (第 19-107 行)
   - 添加/编辑家庭成员的对话框
   - 字段：称谓/关系、姓名、年龄、政治面貌、工作单位、职务/身份
   - 称谓下拉框可编辑，预设：父亲、母亲、配偶、儿子、女儿、兄弟、姐妹等

2. **FamilyMemberWidget** (第 110-185 行)
   - 家庭成员显示组件
   - 显示格式：`序号. 称谓 - 姓名 (年龄岁) | 工作单位`
   - 提供编辑（蓝色）和删除（红色）按钮

### 修改 ProfileEditor 类

| 方法 | 行号 | 说明 |
|------|------|------|
| `__init__` | 254-261 | 新增 `family_members` 和 `family_widgets` 列表 |
| `setup_ui` | 289-291 | 在紧急联系人和自定义资料之间添加家庭成员分组 |
| `create_family_group` | 466-500 | 创建家庭成员 UI 分组，绿色添加按钮 |
| `add_family_member` | 502-509 | 弹出对话框添加家庭成员 |
| `edit_family_member` | 511-518 | 编辑已有家庭成员 |
| `remove_family_member` | 520-532 | 删除家庭成员（带确认对话框） |
| `_refresh_family_widgets` | 534-548 | 刷新家庭成员显示列表 |
| `load_family_members` | 550-553 | 从 ProfileManager 加载数据 |
| `save_family_members` | 555-557 | 保存数据到 ProfileManager |
| `refresh` | 636-637 | 添加 `load_family_members()` 调用 |
| `save_to_manager` | 653-654 | 添加 `save_family_members()` 调用 |

### 数据流

```
用户添加家庭成员
  └─> FamilyMemberDialog 弹出
      └─> 用户填写信息并确认
          └─> family_members 列表更新
              └─> _refresh_family_widgets() 刷新显示
                  └─> custom_changed 信号触发
                      └─> MainWindow 自动保存
```

### 与填充功能的关联

- `form_filler_engine.py` 的 `fill_family_table()` 方法读取 `profile_manager.data.get('family', [])`
- 字段映射完全匹配：
  - `relation` → 称谓、关系、与本人关系
  - `name` → 姓名、名字
  - `age` → 年龄
  - `politicalStatus` → 政治面貌
  - `company` → 工作单位、单位、公司
  - `position` → 身份、职务、职位

---

<!--
## YYYY-MM-DD - 功能标题

**问题**: 描述问题或需求

**修改文件**: 列出修改的文件

### 修改内容

详细描述修改内容...

-->
