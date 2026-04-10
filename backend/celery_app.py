from celery import Celery
import os
from dotenv import load_dotenv

# 加载环境变量（兼容有无.env文件）
load_dotenv(dotenv_path="/opt/nano-banana-pro/backend/.env", override=True)

# 初始化 Celery 应用
celery_app = Celery(
    "nano-banana-pro",
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0"),
    task_default_queue="celery",
    task_default_exchange="celery",
    task_default_routing_key="celery"
)

# 基础配置
celery_app.conf.update(
    timezone="Asia/Singapore",
    enable_utc=True,
    worker_concurrency=1,
    task_acks_late=True,
    worker_pool="solo"
)
