@echo off
REM 生产环境启动脚本 - Windows 后端服务
REM 支持多进程部署，提高并发处理能力

echo ==========================================
echo Nano Banana PRO - 生产环境启动
echo ==========================================
echo 工作进程数: 4
echo 端口: 8000
echo ==========================================

REM 启动 Uvicorn 服务器（多进程模式）
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4 --loop uvloop --http httptools --access-log --log-level info

pause
