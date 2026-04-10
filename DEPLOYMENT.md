# 生产环境部署指南

## 系统架构概述

本系统采用异步任务队列架构，适合 100+ 并发用户场景：

```
用户请求 → Next.js 前端 → FastAPI 后端 → Redis 队列 → Worker 进程 → 外部 API
```

## 性能优化清单

### ✅ 已完成的优化

1. **Redis 连接池**
   - Worker: 50 个连接
   - API: 100 个连接
   - 避免频繁创建/销毁连接

2. **限流配置**
   - 从 5 请求/秒 提升到 20 请求/秒
   - 可根据 API 限制进一步调整

3. **多进程支持**
   - 配置文件支持 4 个工作进程
   - 充分利用多核 CPU

4. **Redis 持久化**
   - RDB + AOF 双重备份
   - 防止数据丢失

## 部署步骤

### 1. 环境准备

```bash
# 安装 Python 依赖
cd backend
pip install -r requirements.txt

# 安装 Node.js 依赖
cd frontend
npm install
```

### 2. 配置环境变量

编辑 `backend/.env`：

```env
# API 密钥（必须配置）
NANO_BANANA_API_KEY=your_key_here
SEEDREAM_API_KEY=your_key_here
Z_IMAGE_API_KEY=your_key_here

# Redis 配置
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# 限流配置（根据 API 限制调整）
MAX_REQUESTS_PER_SECOND=20

# 工作进程数（建议 CPU 核心数）
WORKERS=4
```

### 3. 启动 Redis（生产模式）

**Linux/Mac:**
```bash
redis-server redis_prod.conf
```

**Windows:**
```bash
redis-server redis_prod.conf
```

### 4. 启动后端服务

**Linux/Mac:**
```bash
chmod +x start_prod.sh
./start_prod.sh
```

**Windows:**
```cmd
start_prod.bat
```

或手动启动：
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4 --loop uvloop --http httptools
```

### 5. 启动 Worker 进程

```bash
python -c "import sys; sys.path.append('.'); from app.worker import Worker; import asyncio; worker = Worker(); asyncio.run(worker.start())"
```

建议启动多个 Worker 进程（2-4 个）以提高处理能力。

### 6. 启动前端服务

```bash
cd frontend
npm run build
npm start
```

## 性能监控

### 关键指标

- **并发用户数**: 100+
- **QPS (每秒查询数)**: 20-50
- **平均响应时间**: < 2s
- **Redis 连接数**: < 150
- **Worker 处理速度**: 根据外部 API 响应时间

### 监控命令

```bash
# 查看 Redis 连接数
redis-cli info clients

# 查看任务队列长度
redis-cli llen task_queue

# 查看系统负载
top  # Linux/Mac
taskmgr  # Windows
```

## 扩展建议

### 当用户数 > 200 时

1. **增加 Worker 进程**
   - 启动 4-8 个 Worker 进程

2. **增加后端工作进程**
   - 修改 `WORKERS=8` 或更高

3. **使用 Nginx 反向代理**
   - 负载均衡多个后端实例

4. **考虑 Redis 集群**
   - 使用 Redis Sentinel 或 Cluster

### 当用户数 > 500 时

1. **微服务化**
   - 分离 API 服务和 Worker 服务
   - 使用消息队列（RabbitMQ/Kafka）

2. **数据库优化**
   - 使用 PostgreSQL 替代 Redis 存储历史数据
   - Redis 仅用作任务队列和缓存

3. **CDN 加速**
   - 静态资源使用 CDN

4. **容器化部署**
   - 使用 Docker + Kubernetes

## 故障排查

### Worker 处理缓慢

```bash
# 检查任务队列堆积
redis-cli llen task_queue

# 检查 Worker 日志
# 查看 API 响应时间
```

### Redis 连接不足

```bash
# 检查连接数
redis-cli info clients | grep connected_clients

# 调整连接池大小
# 修改 worker.py 和 tasks.py 中的 max_connections
```

### API 限流

```bash
# 检查错误日志
# 调整 MAX_REQUESTS_PER_SECOND
# 联系 API 提供商提升配额
```

## 备份策略

### Redis 数据备份

```bash
# 手动备份 RDB
cp dump.rdb backup/dump_$(date +%Y%m%d).rdb

# 自动备份脚本（添加到 crontab）
0 2 * * * /path/to/backup_script.sh
```

### 配置文件备份

定期备份 `.env` 和 `redis_prod.conf`

## 安全建议

1. **API 密钥管理**
   - 不要将 `.env` 提交到版本控制
   - 使用环境变量或密钥管理服务

2. **网络安全**
   - 配置防火墙规则
   - 使用 HTTPS

3. **Redis 安全**
   - 设置密码（requirepass）
   - 禁用危险命令（已在配置中）

## 联系支持

如有问题，请检查：
1. 日志文件：`backend/logs/`
2. Redis 日志：`redis.log`
3. 系统资源使用情况
