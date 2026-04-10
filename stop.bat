@echo off
chcp 65001 >nul
echo ========================================
echo   Nano Banana PRO 停止脚本
echo ========================================
echo.

echo 正在停止后端服务...
taskkill /FI "WINDOWTITLE eq Nano Banana Backend*" /F >nul 2>&1

echo 正在停止前端服务...
taskkill /FI "WINDOWTITLE eq Nano Banana Frontend*" /F >nul 2>&1

echo.
echo 所有服务已停止。
echo.
pause
