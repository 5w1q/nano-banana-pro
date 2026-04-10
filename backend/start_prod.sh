#!/bin/bash

# 生产环境启动脚本 - 后端服务
# 支持多进程部署，提高并发处理能力

# 加载环境变量
export $(cat .env | grep -v '^#' | xargs)

# 获取配置
WORKERS=${WORKERS:-4}
PORT=${PORT:-8000}

echo "=========================================="
echo "Nano Banana PRO - 生产环境启动"
echo "=========================================="
echo "工作进程数: $WORKERS"
echo "端口: $PORT"
echo "限流配置: $MAX_REQUESTS_PER_SECOND 请求/秒"
echo "=========================================="

# 启动 Uvicorn 服务器（多进程模式）
uvicorn main:app \
    --host 0.0.0.0 \
    --port $PORT \
    --workers $WORKERS \
    --loop uvloop \
    --http httptools \
    --access-log \
    --log-level info
