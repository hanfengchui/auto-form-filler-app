# AutoFormFiller 打包说明

## 打包方式

由于本程序使用了 **Playwright** 浏览器自动化库，打包有两种方式：

### 方式一：轻量版（推荐用于开发测试）

运行 `build.bat`，生成单个 exe 文件（约 50-100MB）。

**优点**：文件小，打包快
**缺点**：目标机器需要单独安装 Playwright 浏览器

目标机器需要执行：
```cmd
pip install playwright
python -m playwright install chromium
```

### 方式二：完整版（推荐用于分发）

运行 `build_portable.bat`，生成便携版文件夹（约 300-500MB）。

**优点**：开箱即用，无需安装任何依赖
**缺点**：文件较大

---

## 快速打包步骤

### 1. 确保环境正确

```cmd
python --version   # 确认 Python 3.11+
pip --version
```

### 2. 安装打包依赖

```cmd
pip install pyinstaller
```

### 3. 运行打包脚本

```cmd
# 轻量版
build.bat

# 或完整便携版
build_portable.bat
```

### 4. 获取输出

- 轻量版输出：`dist\AutoFormFiller.exe`
- 便携版输出：`dist\AutoFormFiller\` 文件夹

---

## 在目标机器上运行

### 轻量版

1. 复制 `AutoFormFiller.exe` 到目标机器
2. 安装 Python 和 Playwright：
   ```cmd
   pip install playwright
   python -m playwright install chromium
   ```
3. 双击运行 `AutoFormFiller.exe`

### 便携版

1. 复制整个 `AutoFormFiller` 文件夹到目标机器
2. 双击运行 `AutoFormFiller\AutoFormFiller.exe`
3. 无需安装任何依赖

---

## 常见问题

### Q: 打包失败，提示找不到模块？

确保已安装所有依赖：
```cmd
pip install -r requirements.txt
```

### Q: 运行时提示浏览器未安装？

轻量版需要手动安装浏览器：
```cmd
python -m playwright install chromium
```

### Q: 杀毒软件报警？

PyInstaller 打包的 exe 可能触发误报，请添加白名单。

### Q: 文件太大？

可以使用 UPX 压缩（需要单独安装 UPX）：
```cmd
pip install pyinstaller[upx]
```

---

## 目录结构

打包后的便携版结构：
```
AutoFormFiller/
├── AutoFormFiller.exe    # 主程序
├── ms-playwright/        # Chromium 浏览器（便携版）
├── src/                  # 源代码模块
├── resources/            # 资源文件
└── _internal/            # PyInstaller 运行时
```

用户数据存储位置（不会打包进去）：
```
C:\Users\<用户名>\.autoformfiller\
├── profile.json          # 个人资料
└── files/                # 上传的文件
```
