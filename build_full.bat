@echo off
chcp 65001 >nul
echo ========================================
echo   AutoFormFiller 完整版打包脚本
echo   (包含 Playwright Chromium 浏览器)
echo ========================================
echo.

cd /d "%~dp0"

echo [1/5] 检查 Python 环境...
python --version
if errorlevel 1 (
    echo 错误: 未找到 Python
    pause
    exit /b 1
)

echo.
echo [2/5] 安装依赖...
pip install -r requirements.txt

echo.
echo [3/5] 安装 Playwright 浏览器...
python -m playwright install chromium

echo.
echo [4/5] 获取 Playwright 浏览器路径...
for /f "tokens=*" %%i in ('python -c "import subprocess; result = subprocess.run(['python', '-m', 'playwright', 'install', '--dry-run', 'chromium'], capture_output=True, text=True); print(result.stdout)" 2^>nul') do set PLAYWRIGHT_OUTPUT=%%i

REM 获取 Playwright 浏览器目录
for /f "tokens=*" %%i in ('python -c "from pathlib import Path; import os; browsers_path = Path(os.environ.get('LOCALAPPDATA', '')) / 'ms-playwright'; print(browsers_path)"') do set PLAYWRIGHT_BROWSERS=%%i

echo Playwright 浏览器目录: %PLAYWRIGHT_BROWSERS%

echo.
echo [5/5] 开始打包（包含浏览器，文件较大）...
pyinstaller --clean ^
    --name AutoFormFiller ^
    --windowed ^
    --onedir ^
    --add-data "src;src" ^
    --add-data "resources;resources" ^
    --add-data "%PLAYWRIGHT_BROWSERS%;ms-playwright" ^
    --hidden-import PyQt6.QtCore ^
    --hidden-import PyQt6.QtGui ^
    --hidden-import PyQt6.QtWidgets ^
    --hidden-import requests ^
    --hidden-import pydantic ^
    --hidden-import cryptography ^
    --hidden-import cryptography.fernet ^
    --hidden-import playwright ^
    --hidden-import playwright.sync_api ^
    --exclude-module matplotlib ^
    --exclude-module numpy ^
    --exclude-module pandas ^
    --exclude-module PIL ^
    --exclude-module tkinter ^
    main.py

if errorlevel 1 (
    echo 打包失败！
    pause
    exit /b 1
)

echo.
echo ========================================
echo   打包成功！
echo ========================================
echo.
echo 输出目录: dist\AutoFormFiller\
echo 主程序:   dist\AutoFormFiller\AutoFormFiller.exe
echo.
echo 可以将整个 dist\AutoFormFiller 文件夹复制到其他电脑运行
echo.

pause
