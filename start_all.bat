@echo off
chcp 65001 >nul
title Nano Banana Pro - 启动所有服务

echo ========================================
echo    Nano Banana Pro - 启动所有服务
echo ========================================
echo.

cd /d "C:\Users\Administrator\Documents\trae_projects\Claude Code CLI\nano-banana-pro"

echo [1/4] 检查 Redis 安装...
dir /s /b redis-server.exe C:\ 2>nul
if %ERRORLEVEL% equ 0 (
    echo Redis 已安装
) else (
    echo Redis 未安装，跳过 Redis 启动
    goto skip_redis
)

echo.
echo [2/4] 检查并启动后端服务...
tasklist /FI "IMAGENAME eq python.exe" 2>nul | findstr /C:"uvicorn"
if %ERRORLEVEL% equ 0 (
    echo 后端服务已在运行
) else (
    echo 正在启动后端服务...
    start "Backend API" cmd /k "cd /d C:\Users\Administrator\Documents\trae_projects\Claude Code CLI\nano-banana-pro\backend ^&^& python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"
    timeout /t 3 >nul
    echo 后端服务已启动
)

echo.
echo [3/4] 检查并启动 Worker...
tasklist /FI "IMAGENAME eq python.exe" 2>nul | findstr /C:"worker"
if %ERRORLEVEL% equ 0 (
    echo Worker 已在运行
) else (
    echo 正在启动 Worker...
    start "Worker" cmd /k "cd /d C:\Users\Administrator\Documents\trae_projects\Claude Code CLI\nano-banana-pro\backend ^&^& python -c "import sys; sys.path.append('.'); from app.worker import Worker; import asyncio; worker = Worker(); asyncio.run(worker.start())""
    timeout /t 2 >nul
    echo Worker 已启动
)

echo.
echo [4/4] 检查并启动前端服务...
tasklist /FI "IMAGENAME eq node.exe" 2>nul | findstr /C:"next dev"
if %ERRORLEVEL% equ 0 (
    echo 前端服务已在运行
) else (
    echo 正在启动前端服务...
    start "Frontend" cmd /k "cd /d C:\Users\Administrator\Documents\trae_projects\Claude Code CLI\nano-banana-pro\frontend ^&^& npm run dev"
    timeout /t 3 >nul
    echo 前端服务已启动
)

echo.
echo ========================================
echo    所有服务启动完成！
echo ========================================
echo.
echo 服务访问地址：
echo   前端: http://localhost:3001
echo   后端: http://0.0.0.0:8000
echo.
echo 按任意键关闭此窗口...
pause >nul

:skip_redis
echo.
echo ========================================
echo    注意：Redis 未安装
echo ========================================
echo.
echo 任务队列功能需要 Redis 才能正常工作
echo 请先安装 Redis：
echo.
echo 1. 下载 Redis for Windows
echo    https://github.com/microsoftarchive/redis/releases
echo.
echo 2. 解压并运行 redis-server.exe
echo.
echo 3. 重启此脚本即可自动启动 Redis
echo.
pause >nul
