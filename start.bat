@echo off
chcp 65001 >nul
echo ========================================
echo   Nano Banana PRO 启动脚本
echo ========================================
echo.

cd /d "%~dp0"

echo [1/3] 启动后端服务...
cd backend
start "Nano Banana Backend" cmd /k "python main.py"
cd ..

echo 等待后端启动...
timeout /t 5 /nobreak >nul

echo [2/3] 启动前端服务...
cd frontend
start "Nano Banana Frontend" cmd /k "npm run start"
cd ..

echo.
echo ========================================
echo   服务已启动！
echo ========================================
echo.
echo 后端地址: http://localhost:8000
echo 前端地址: http://localhost:3000
echo.
echo 局域网访问: 请将 localhost 替换为本机 IP 地址
echo 本机 IP 地址:
ipconfig | findstr /i "IPv4"
echo.
echo 按任意键退出此窗口...
pause >nul
