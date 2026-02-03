@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ========================================
echo   AutoFormFiller 便携版打包脚本
echo ========================================
echo.

cd /d "%~dp0"

:: 检查 Python
echo [1/6] 检查 Python 环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python 3.11+
    pause
    exit /b 1
)

:: 安装依赖
echo.
echo [2/6] 安装/更新依赖...
pip install -r requirements.txt -q
pip install pyinstaller -q

:: 安装 Playwright 浏览器
echo.
echo [3/6] 安装 Playwright Chromium 浏览器...
python -m playwright install chromium

:: 获取浏览器路径
echo.
echo [4/6] 定位 Playwright 浏览器...
for /f "tokens=*" %%i in ('python -c "import os; print(os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))"') do set BROWSERS_PATH=%%i
echo 浏览器路径: %BROWSERS_PATH%

if not exist "%BROWSERS_PATH%" (
    echo 错误: 未找到 Playwright 浏览器目录
    echo 请手动运行: python -m playwright install chromium
    pause
    exit /b 1
)

:: 清理旧构建
echo.
echo [5/6] 清理旧构建...
if exist "dist" rmdir /s /q dist
if exist "build" rmdir /s /q build

:: 开始打包
echo.
echo [6/6] 开始打包（这可能需要几分钟）...
echo.

pyinstaller ^
    --name AutoFormFiller ^
    --windowed ^
    --noconfirm ^
    --clean ^
    --add-data "src;src" ^
    --add-data "resources;resources" ^
    --hidden-import PyQt6.QtCore ^
    --hidden-import PyQt6.QtGui ^
    --hidden-import PyQt6.QtWidgets ^
    --hidden-import PyQt6.sip ^
    --hidden-import requests ^
    --hidden-import pydantic ^
    --hidden-import pydantic.deprecated.decorator ^
    --hidden-import cryptography ^
    --hidden-import cryptography.fernet ^
    --hidden-import playwright ^
    --hidden-import playwright.sync_api ^
    --hidden-import playwright.async_api ^
    --collect-all playwright ^
    --exclude-module matplotlib ^
    --exclude-module numpy ^
    --exclude-module pandas ^
    --exclude-module PIL ^
    --exclude-module tkinter ^
    --exclude-module test ^
    --exclude-module tests ^
    main.py

if errorlevel 1 (
    echo.
    echo 打包失败！请检查错误信息。
    pause
    exit /b 1
)

:: 复制浏览器到输出目录
echo.
echo 复制 Playwright 浏览器到输出目录...
xcopy "%BROWSERS_PATH%" "dist\AutoFormFiller\ms-playwright\" /E /I /Q /Y

if errorlevel 1 (
    echo 警告: 复制浏览器失败，便携版可能无法独立运行
)

:: 创建启动说明
echo.
echo 创建使用说明...
(
echo AutoFormFiller 便携版
echo ======================
echo.
echo 双击 AutoFormFiller.exe 启动程序
echo.
echo 注意事项:
echo 1. 首次运行可能需要等待几秒钟
echo 2. 浏览器窗口会自动打开
echo 3. 个人资料保存在用户目录下的 .autoformfiller 文件夹
echo.
echo 如遇问题请联系开发者
) > "dist\AutoFormFiller\使用说明.txt"

echo.
echo ========================================
echo   打包完成！
echo ========================================
echo.
echo 输出目录: dist\AutoFormFiller\
echo.
echo 文件列表:
dir /b "dist\AutoFormFiller\"
echo.
echo 您可以将整个 AutoFormFiller 文件夹复制到其他电脑使用
echo.

pause
