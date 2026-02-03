@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ========================================
echo   AutoFormFiller portable build (default)
echo ========================================
echo.

call "%~dp0build_portable.bat"
exit /b %errorlevel%
