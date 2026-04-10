from fastapi import APIRouter, HTTPException, Body, Depends, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_
import redis
import json
import uuid
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
from app.core.db import get_db
from app.models.task import Task
from app.models.user import User
from app.api.auth import get_current_user, get_current_user_optional
import oss2
import httpx
import base64

# 确保从正确的路径加载 .env 文件
# 文件在 backend/.env，当前文件在 backend/app/api/tasks.py
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(env_path)

router = APIRouter()

redis_pool = redis.ConnectionPool(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    db=int(os.getenv("REDIS_DB", "0")),
    max_connections=100,
    decode_responses=False
)
redis_client = redis.Redis(connection_pool=redis_pool)


def get_oss_bucket():
    """获取 OSS Bucket 实例"""
    try:
        access_key_id = os.getenv("OSS_ACCESS_KEY_ID")
        access_key_secret = os.getenv("OSS_ACCESS_KEY_SECRET")
        bucket_name = os.getenv("OSS_BUCKET_NAME")
        endpoint = os.getenv("OSS_ENDPOINT", "oss-cn-beijing.aliyuncs.com")
        
        if all([access_key_id, access_key_secret, bucket_name]):
            auth = oss2.Auth(access_key_id, access_key_secret)
            bucket = oss2.Bucket(auth, endpoint, bucket_name)
            return bucket
    except Exception as e:
        print(f"OSS 初始化失败: {e}")
    return None


@router.post("/generate-image")
async def submit_task(
    image_base64: str = Body(default=""),
    image_base64_list: list = Body(default=[]),
    image_url: str = Body(default=""),
    image_url_list: list = Body(default=[]),
    prompt: str = Body(default=""),
    negative_prompt: str = Body(default=""),
    parameters: dict = Body(default=None),
    model: str = Body(default="nanobanana"),
    mode: str = Body(default="text2image"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Submit image generation task (requires authentication)
    
    - **image_base64**: Base64 encoded reference image (optional)
    - **image_base64_list**: List of base64 encoded images (optional)
    - **prompt**: Positive prompt
    - **negative_prompt**: Negative prompt (optional)
    - **parameters**: Generation parameters
    - **model**: Model to use (nanobanana, nanobanannanapro), default is nanobanana
    """
    try:
        if not prompt:
            raise HTTPException(status_code=400, detail="Prompt cannot be empty")
        
        valid_models = ["nanobanana", "nanobanannanapro"]
        if model.lower() not in valid_models:
            raise HTTPException(status_code=400, detail=f"Invalid model, use: {', '.join(valid_models)}")
        
        # 检查用户是否有权限使用该模型
        if not current_user.can_use_model(model.lower()):
            raise HTTPException(
                status_code=403, 
                detail=f"您没有权限使用 {model} 模型。请联系管理员申请权限。"
            )
        
        task_id = str(uuid.uuid4())
        
        db_task = Task(
            id=task_id,
            user_id=current_user.id,
            prompt=prompt,
            model_name=model.lower(),
            status="queued"
        )
        db.add(db_task)
        db.commit()
        db.refresh(db_task)
        print(f"Task {task_id} created in database for user {current_user.username}")
        
        task_data = {
            "task_id": task_id,
            "user_id": current_user.id,
            "image_base64": image_base64,
            "image_base64_list": image_base64_list,
            "image_url": image_url,
            "image_url_list": image_url_list,
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "parameters": parameters or {},
            "model": model.lower(),
            "mode": mode,
            "status": "pending",
            "result": None,
            "error": None,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        
        print(f"Storing task: {task_id}")
        print(f"image_url: {image_url}")
        print(f"image_url_list: {image_url_list}")
        print(f"model: {model}")
        print(f"mode: {mode}")
        
        if isinstance(task_data['parameters'], dict):
            task_data['parameters'] = json.dumps(task_data['parameters'])
        
        if isinstance(task_data['image_base64_list'], list):
            task_data['image_base64_list'] = json.dumps(task_data['image_base64_list'])
        
        if isinstance(task_data['image_url_list'], list):
            task_data['image_url_list'] = json.dumps(task_data['image_url_list'])
        
        for key, value in task_data.items():
            if value is None:
                task_data[key] = ''
        
        for key, value in task_data.items():
            redis_client.hset(f"task:{task_id}", key, value)

        # --- 拆除 Redis 内存炸弹：设置任务 3 天后自动销毁 (259200秒) ---
        redis_client.expire(f"task:{task_id}", 259200)
        # redis_client.lpush("task_queue", task_id)
      #  from app.celery_app import generate_image_task
      #  generate_image_task.delay(task_id)
        redis_client.rpush("task_queue", task_id)

        
        print(f"Task {task_id} added to queue")
        return {"task_id": task_id}
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to submit task: {str(e)}")


def get_thumbnail_url(image_url: str, width: int = 400) -> str:
    """
    生成缩略图 URL
    支持阿里云 OSS 图片处理
    注意：签名 URL（包含 Expires、OSSAccessKeyId、Signature）不能添加额外参数
    """
    if not image_url:
        return None
    
    # 检查是否是签名 URL（包含签名参数的 URL 不能添加额外参数）
    has_signature = any(param in image_url for param in ['Expires=', 'OSSAccessKeyId=', 'Signature='])
    
    # 阿里云 OSS 图片处理参数
    # 格式: url?x-oss-process=image/resize,w_400
    # 但签名 URL 不能添加额外参数
    if "aliyuncs.com" in image_url and not has_signature:
        # 检查是否已有查询参数
        separator = "&" if "?" in image_url else "?"
        return f"{image_url}{separator}x-oss-process=image/resize,w_{width},limit_0"
    
    # 火山引擎的 URL 或签名 URL 不支持添加处理参数，直接返回原图

    # 前端可以使用 CSS 来控制显示大小
    return image_url


@router.get("/tasks/history")
async def get_task_history(
    page: int = 1,
    limit: int = 20,
    thumbnail_width: int = 400,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get paginated task history for current user (ordered by creation time, descending)
    
    - **page**: Page number (default: 1)
    - **limit**: Items per page (default: 20)
    - **thumbnail_width**: Thumbnail width in pixels (default: 400)
    """
    try:
        offset = (page - 1) * limit
        
        query = db.query(Task).filter(Task.user_id == current_user.id)
        
        total = query.count()
        
        tasks = query.order_by(Task.created_at.desc()).offset(offset).limit(limit).all()
        
        result = []
        for task in tasks:
            task_dict = task.to_dict()
            
            if task_dict.get('image_urls'):
                task_dict['thumbnail_urls'] = [
                    get_thumbnail_url(url, thumbnail_width) 
                    for url in task_dict['image_urls']
                ]
            elif task_dict.get('image_url'):
                task_dict['thumbnail_url'] = get_thumbnail_url(task_dict['image_url'], thumbnail_width)
            
            result.append(task_dict)
        
        return {
            "tasks": result,
            "total": total,
            "page": page,
            "limit": limit,
            "total_pages": (total + limit - 1) // limit
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch task history: {str(e)}")


@router.delete("/tasks/{task_id}")
async def delete_task(
    task_id: str, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a task by ID and optionally delete the associated image from OSS
    Users can only delete their own tasks (admins can delete any task)
    """
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        
        if task.user_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=403, detail="You can only delete your own tasks")
        
        # 取消任务（如果还在队列中）
        cancelled = cancel_task(task_id)
        
        # 更新数据库状态
        if task.status in ['queued', 'processing']:
            task.status = 'cancelled'
            db.commit()
        
        # 删除 OSS 图片
        if task.image_urls:
            try:
                bucket = get_oss_bucket()
                if bucket:
                    for image_url in task.image_urls:
                        if ".aliyuncs.com/" in image_url:
                            object_key = image_url.split(".aliyuncs.com/")[1]
                            bucket.delete_object(object_key)
                            print(f"Deleted OSS object: {object_key}")
            except Exception as e:
                print(f"Failed to delete OSS object: {e}")
        
        if task.image_url:
            try:
                bucket = get_oss_bucket()
                if bucket:
                    image_url = task.image_url
                    if ".aliyuncs.com/" in image_url:
                        object_key = image_url.split(".aliyuncs.com/")[1]
                        bucket.delete_object(object_key)
                        print(f"Deleted OSS object: {object_key}")
            except Exception as e:
                print(f"Failed to delete OSS object: {e}")
        
        db.delete(task)
        db.commit()
        
        redis_client.delete(f"task:{task_id}")
        
        return {"message": "Task deleted successfully", "task_id": task_id, "cancelled": cancelled}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete task: {str(e)}")


@router.post("/cancel/{task_id}")
async def cancel_task_endpoint(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Cancel a running task
    Users can only cancel their own tasks (admins can cancel any task)
    """
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        
        if task.user_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=403, detail="You can only cancel your own tasks")
        
        # 只能取消排队中或处理中的任务
        if task.status not in ['queued', 'processing']:
            raise HTTPException(status_code=400, detail=f"Cannot cancel task with status: {task.status}")
        
        # 从 Redis 队列中移除任务
        cancelled = cancel_task(task_id)
        
        # 更新数据库状态
        task.status = 'cancelled'
        db.commit()
        
        # 清理 Redis 中的任务数据
        redis_client.hset(f"task:{task_id}", "status", "cancelled")
        redis_client.hset(f"task:{task_id}", "error", "Task cancelled by user")
        
        return {"message": "Task cancelled successfully", "task_id": task_id, "cancelled": cancelled}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to cancel task: {str(e)}")


def cancel_task(task_id: str) -> bool:
    """
    从任务队列中取消任务
    返回是否成功取消
    """
    try:
        # 尝试从队列中移除任务
        # 注意：Redis 的 lrem 会移除列表中匹配的元素
        removed = redis_client.lrem("task_queue", 0, task_id)
        if removed > 0:
            print(f"Task {task_id} removed from queue")
            return True
        
        # 如果任务不在队列中，可能正在处理
        # 设置取消标志，Worker 会检查这个标志
        redis_client.hset(f"task:{task_id}", "cancelled", "true")
        print(f"Task {task_id} marked as cancelled")
        return True
    except Exception as e:
        print(f"Failed to cancel task {task_id}: {e}")
        return False


@router.get("/proxy-image")
async def proxy_image(url: str):
    """
    代理图片请求，绕过 Referer 限制
    """
    try:
        import urllib.parse
        
        # URL 可能被双重编码，需要解码
        decoded_url = urllib.parse.unquote(url)
        # 如果还是编码的，再解码一次
        if '%' in decoded_url:
            decoded_url = urllib.parse.unquote(decoded_url)
        
        print(f"Proxy image request: {decoded_url[:100]}...")
        
        # 验证 URL 是否合法
        if not decoded_url or not decoded_url.startswith('http'):
            raise HTTPException(status_code=400, detail="Invalid URL")
        
        # 只允许代理已知的图片域名
        allowed_domains = [
            'ark-content-generation-v2-cn-beijing.tos-cn-beijing.volces.com',
            'ark-content-generation-v2-cn-beijing.tos-cn-beijing.aliyuncs.com',
            'oss-cn-beijing.aliyuncs.com',  # 阿里云 OSS 北京区域
            'aliyuncs.com',  # 阿里云 OSS 所有区域
        ]
        
        if not any(domain in decoded_url for domain in allowed_domains):
            raise HTTPException(status_code=403, detail="Domain not allowed")
        
        # 转发请求
        async with httpx.AsyncClient(timeout=30.0) as client:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8',
            }
            response = await client.get(decoded_url, headers=headers)
            response.raise_for_status()
            
            # 获取内容类型
            content_type = response.headers.get('content-type', 'image/jpeg')
            
            # 读取完整图片数据
            image_data = await response.aread()
            
            print(f"Proxy image success: {decoded_url[:50]}... content-type: {content_type}, size: {len(image_data)}")
            
            # 返回图片数据（使用 Response 而不是 StreamingResponse 以确保 CORS 头正确）
            from fastapi.responses import Response
            return Response(
                content=image_data,
                media_type=content_type,
                headers={
                    'Cache-Control': 'public, max-age=3600',
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Methods': 'GET, OPTIONS',
                    'Access-Control-Allow-Headers': '*',
                    'Cross-Origin-Resource-Policy': 'cross-origin'
                }
            )
    except httpx.HTTPStatusError as e:
        print(f"Proxy image HTTP error: {e}")
        raise HTTPException(status_code=e.response.status_code, detail=f"Failed to fetch image: {e}")
    except Exception as e:
        print(f"Proxy image error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to proxy image: {str(e)}")


@router.options("/proxy-image")
async def proxy_image_options():
    """处理 CORS 预检请求"""
    from fastapi.responses import Response
    return Response(
        content="",
        headers={
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Methods': 'GET, OPTIONS',
            'Access-Control-Allow-Headers': '*',
            'Cross-Origin-Resource-Policy': 'cross-origin'
        }
    )


@router.post("/tasks/{task_id}/mark-expired")
async def mark_task_expired(
    task_id: str, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    标记任务图片已过期
    设置 expired_at 为当前时间，N+1天后会被清理
    用户只能标记自己的任务（管理员可以标记任何任务）
    """
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        
        if task.user_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=403, detail="You can only mark your own tasks as expired")
        
        if task.expired_at is None:
            task.expired_at = datetime.utcnow()
            db.commit()
            print(f"Task {task_id} marked as expired at {task.expired_at}")
        
        return {"message": "Task marked as expired", "task_id": task_id, "expired_at": task.expired_at.isoformat() if task.expired_at else None}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to mark task as expired: {str(e)}")


@router.post("/tasks/cleanup-expired")
async def cleanup_expired_tasks(background_tasks: BackgroundTasks, days: int = 1, db: Session = Depends(get_db)):
    """
    清理已过期超过指定天数的任务
    默认清理过期超过1天的任务（N+1天）
    """
    try:
        cutoff_time = datetime.utcnow() - timedelta(days=days)
        
        expired_tasks = db.query(Task).filter(
            Task.expired_at.isnot(None),
            Task.expired_at < cutoff_time
        ).all()
        
        deleted_count = 0
        for task in expired_tasks:
            try:
                if task.image_url:
                    bucket = get_oss_bucket()
                    if bucket and ".aliyuncs.com/" in task.image_url:
                        object_key = task.image_url.split(".aliyuncs.com/")[1]
                        bucket.delete_object(object_key)
                        print(f"Deleted OSS object: {object_key}")
            except Exception as e:
                print(f"Failed to delete OSS object: {e}")
            
            db.delete(task)
            deleted_count += 1
        
        db.commit()
        
        for task in expired_tasks:
            redis_client.delete(f"task:{task.id}")
        
        return {
            "message": f"Cleaned up {deleted_count} expired tasks",
            "deleted_count": deleted_count,
            "cutoff_time": cutoff_time.isoformat()
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to cleanup expired tasks: {str(e)}")
