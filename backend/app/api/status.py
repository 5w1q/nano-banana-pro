from fastapi import APIRouter, HTTPException
import redis
import os
import json
from dotenv import load_dotenv
from app.core.config import RedisConfig

# 确保从正确的路径加载 .env 文件
# 文件在 backend/.env，当前文件在 backend/app/api/status.py
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(env_path)

router = APIRouter()

redis_client = redis.Redis(
    host=RedisConfig.REDIS_HOST,
    port=RedisConfig.REDIS_PORT,
    db=RedisConfig.REDIS_DB
)

@router.get("/check-status/{task_id}")
async def check_status(task_id: str):
    """
    Check task status with queue position for 100+ concurrent users
    
    - **task_id**: Task unique identifier
    
    Returns:
        - status: Task status (pending, processing, completed, failed)
        - result: Generated image(s) URL(s) or base64
        - error: Error message if failed
        - position: Queue position (if queued)
        - estimated_wait: Estimated wait time in seconds (if queued)
    """
    try:
        task_data = redis_client.hgetall(f"task:{task_id}")
        
        if not task_data:
            raise HTTPException(status_code=404, detail="Task not found")
        
        decoded_task_data = {}
        for k, v in task_data.items():
            key = k.decode() if isinstance(k, bytes) else k
            if v is None:
                value = None
            elif isinstance(v, bytes):
                value = v.decode()
            else:
                value = v
            decoded_task_data[key] = value
        task_data = decoded_task_data
        
        status = task_data.get("status")
        
        result = task_data.get("result")
        if result and isinstance(result, str):
            try:
                parsed_result = json.loads(result)
                result = parsed_result
            except json.JSONDecodeError:
                pass
        
        response = {
            "status": status,
            "result": result,
            "error": task_data.get("error")
        }
        
        if status == "queued":
            queue_length = redis_client.llen("task_queue")
            if queue_length > 0:
                response["position"] = queue_length
                avg_process_time = 5
                response["estimated_wait"] = queue_length * avg_process_time
            else:
                response["position"] = 0
                response["estimated_wait"] = 0
        
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to check status: {str(e)}")
