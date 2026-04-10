import asyncio
import sys
from app.worker import start_workers
from app.core.db import SessionLocal
from app.models.task import Task
from app.models.user import User

if __name__ == "__main__":
    print("========================================")
    print("🚀 工业级独立画图引擎 (Standalone Worker) 已启动")
    print("========================================")
    try:
        # 直接运行原作者写好的调度器
        asyncio.run(start_workers())
    except KeyboardInterrupt:
        print("Worker 进程已手动停止。")
    except Exception as e:
        print(f"Worker 进程发生致命错误: {e}")
        sys.exit(1)
def sync_to_db(task_id, status, image_url=None, error=None):
    """同步任务状态到数据库"""
    db = SessionLocal()
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if task:
            task.status = status
            if image_url:
                task.image_url = image_url
            if error:
                task.error = error
            task.updated_at = datetime.utcnow()
            db.commit()
            print(f"✅ 已同步数据库状态: {task_id} -> {status}")
        else:
            print(f"⚠️ 数据库中找不到任务: {task_id}")
    except Exception as e:
        print(f"❌ 数据库同步失败: {task_id}, 错误: {str(e)}")
        db.rollback()
    finally:
        db.close()

