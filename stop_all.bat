@echo off
chcp 65001 >nul
title Nano Banana Pro - 停止所有服务

echo ========================================
echo    Nano Banana Pro - 停止所有服务
echo ========================================
echo.

echo [1/4] 停止前端服务...
taskkill /F /IM node.exe /FI "WINDOWTITLE eq Frontend*" 2>nul
if %ERRORLEVEL% equ 0 (
    echo 前端服务已停止
) else (
    echo 前端服务未在运行
)

echo.
echo [2/4] 停止后端服务...
taskkill /F /IM python.exe /FI "WINDOWTITLE eq Backend*" 2>nul
if %ERRORLEVEL% equ 0 (
    echo 后端服务已停止
) else (
    echo 后端服务未在运行
)

echo.
echo [3/4] 停止 Worker...
taskkill /F /IM python.exe /FI "WINDOWTITLE eq Worker*" 2>nul
if %ERRORLEVEL% equ 0 (
    echo Worker 已停止
) else (
    echo Worker 未在运行
)

echo.
echo [4/4] 停止 Redis...
taskkill /F /IM redis-server.exe 2>nul
if %ERRORLEVEL% equ 0 (
    echo Redis 已停止
) else (
    echo Redis 未在运行
)

echo.
echo ========================================
echo    所有服务已停止
echo ========================================
echo.
timeout /t 2 >nul
