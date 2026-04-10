# Nano Banana Pro - 快速启动指南

## ⚠️ 重要提示

**Redis 服务是必需的！** 任务队列功能需要 Redis 才能正常工作。

### 安装 Redis

1. 下载 Redis for Windows
   - 访问：https://github.com/microsoftarchive/redis/releases
   - 下载最新的 `Redis-x.y.z-msi` 文件

2. 安装 Redis
   - 双击下载的 `.msi` 文件
   - 按照安装向导完成安装

3. 验证安装
   - 打开命令提示符
   - 输入 `redis-cli ping`
   - 如果返回 `PONG`，说明安装成功

---

## 一键启动所有服务

双击运行 `start_all.bat` 即可自动启动所有服务：

- ✅ 后端 API
- ✅ Worker
- ✅ 前端
- ⚠️ Redis（需要先安装）

## 一键停止所有服务

双击运行 `stop_all.bat` 即可停止所有服务。

## 服务访问地址

- 前端: http://localhost:3001
- 后端: http://0.0.0.0:8000

## 注意事项

1. **必须先安装 Redis** - 任务队列需要 Redis 才能正常工作
2. 如果端口被占用，脚本会自动尝试其他端口
3. 启动后，请等待 3-5 秒让服务完全启动
4. 关闭启动窗口会停止所有服务

## 手动启动服务

如果需要单独启动某个服务，可以使用以下命令：

### 启动 Redis
```bash
redis-server
```

### 启动后端
```bash
cd "C:\Users\Administrator\Documents\trae_projects\Claude Code CLI\nano-banana-pro\backend"
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 启动 Worker
```bash
cd "C:\Users\Administrator\Documents\trae_projects\Claude Code CLI\nano-banana-pro\backend"
python -c "import sys; sys.path.append('.'); from app.worker import Worker; import asyncio; worker = Worker(); asyncio.run(worker.start())"
```

### 启动前端
```bash
cd "C:\Users\Administrator\Documents\trae_projects\Claude Code CLI\nano-banana-pro\frontend"
npm run dev
```

## 设置开机自启动

### 方法一：将启动脚本添加到启动文件夹

1. 按 `Win + R` 打开运行对话框
2. 输入 `shell:startup` 并回车
3. 将 `start_all.bat` 的快捷方式复制到启动文件夹
4. 重启电脑即可自动启动

### 方法二：使用任务计划程序

1. 打开"任务计划程序"
2. 创建基本任务
3. 设置触发器为"登录时"
4. 操作为"启动程序"
5. 浏览并选择 `start_all.bat`
6. 保存并重启电脑

### 方法三：使用 Windows 服务（推荐）

1. 以管理员身份运行 `install_service.bat`（需要先创建）
2. 服务会自动在后台运行，不受登录影响

## 可用模型

| 模型 | 状态 | 说明 |
|------|------|------|
| zimage | ✅ 可用 | 阿里云 Z-Image Turbo |
| seedream | ✅ 可用 | 火山引擎 Doubao Seedream 4.5 |
| nanobanana | ❌ SSL 问题 | Nano Banana PRO |

## 功能特性

- ✅ 文生图 / 图生图
- ✅ 多种宽高比支持 (1:1, 9:16, 16:9, 4:3, 3:4)
- ✅ 生成多张图片
- ✅ 图片下载功能
- ✅ 响应式设计
- ✅ 任务队列处理
- ✅ 开机自启动支持
