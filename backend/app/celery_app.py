# /opt/nano-banana-pro/backend/celery_app.py
from celery import Celery
import os
from dotenv import load_dotenv

# 关键：加载.env文件（绝对路径，避免工作目录问题）
load_dotenv(dotenv_path="/opt/nano-banana-pro/backend/.env")

# 初始化Celery（核心修复：确保Worker和Backend使用同一配置）
celery_app = Celery(
    "nano-banana-pro",
    # Broker/Backend 优先从.env读取，默认用Redis 0库（新加坡服务器适配）
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0"),
    # 强制默认队列，避免路由不匹配导致任务"丢失"
    task_default_queue="celery",
    task_default_exchange="celery",
    task_default_routing_key="celery",
)

# 生产环境优化配置
celery_app.conf.update(
    timezone="Asia/Singapore",  # 匹配新加坡服务器时区
    enable_utc=True,
    worker_concurrency=2,       # 合理设置并发数（避免资源耗尽）
    task_acks_late=True,        # 任务执行完再确认，防止重复执行
    worker_prefetch_multiplier=1,  # 避免Worker预取过多任务导致空转
)

# 注册生图任务（替换为你实际的任务路径，示例为app.tasks.generate_image）
# 确保任务路由到默认celery队列
celery_app.conf.task_routes = {
    "app.tasks.generate_image": {"queue": "celery"},
}