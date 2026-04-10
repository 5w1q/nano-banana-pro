from fastapi import FastAPI
import uvicorn
import uuid
import redis
from datetime import datetime
from pydantic import BaseModel
from typing import Optional, List
import json
import requests
from fastapi import Response
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, admin
from app.core.db import init_db
from app.api import tasks

# 初始化FastAPI
app = FastAPI(title="Nano Banana PRO Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 插回用户和管理员的数据线
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(admin.router, prefix="/admin", tags=["admin"])
app.include_router(tasks.router, prefix="", tags=["tasks"])

# 定义前端发来的 JSON 数据结构 (新增了 username 字段用于追踪计费)
class ImageGenerateRequest(BaseModel):
    prompt: str
    model: Optional[str] = None
    mode: Optional[str] = None
    imageUrl: Optional[str] = None
    imageUrlList: Optional[List[str]] = []
    username: Optional[str] = "admin"  # 👈 新增接收前端传来的用户名，如果没传默认算在admin账上

# 初始化 Redis 连接池 (加上 decode_responses=True 直接返回字符串，省去 decode 麻烦)
def get_redis():
    return redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

# ---------------- 1. 生图接口改造 (直接对接你的 Worker) ----------------
@app.post("/generate-image")
async def generate_image(request: ImageGenerateRequest):
    r = get_redis()
    task_id = str(uuid.uuid4()) # 生成唯一的任务ID
    now = datetime.utcnow().isoformat()

    # 组装任务数据 (完美契合你 worker.py 的 hset 和 hgetall 逻辑)
    task_data = {
        "prompt": request.prompt,
        "model": request.model or "nanobanannanapro",
        "username": request.username, # 👈 把用户名存入 Redis，供 worker.py 计费使用
        "status": "queued",
        "created_at": now,
        "updated_at": now,
        "error": "",
        "result": ""
    }

    # 1. 存入 Redis Hash 字典
    r.hset(f"task:{task_id}", mapping=task_data)

    # 2. 将 task_id 推入任务队列，通知 Worker 干活
    r.rpush("task_queue", task_id)

    return {
        "code": 200,
        "task_id": task_id,   # 下划线版
        "taskId": task_id,    # 驼峰版
        "id": task_id,        # 极简版
        "status": "queued",
        "data": {             # 嵌套版 (很多前端框架喜欢包一层 data)
            "task_id": task_id,
            "taskId": task_id
        }
    }

# ---------------- 2. 任务状态查询接口改造 ----------------
@app.get("/check-status/{task_id}")
async def check_status(task_id: str):
    r = get_redis()
    task_data = r.hgetall(f"task:{task_id}")

    if not task_data:
        return {"task_id": task_id, "id": task_id, "status": "not_found", "result": None}

    # 核心修复：把字符串拆解成前端认识的数组
    result_str = task_data.get("result")
    parsed_result = []
    if result_str:
        try:
            parsed_result = json.loads(result_str)
        except:
            parsed_result = [result_str] # 万一解析失败，强行包一层数组兜底

    return {
        "task_id": task_id,
        "id": task_id,
        "taskId": task_id,
        "status": task_data.get("status", "unknown"),
        "result": parsed_result,
        "images": parsed_result,
        "image_url": parsed_result[0] if parsed_result else None
    }

# ---------------- 3. 获取所有历史任务接口改造 ----------------
@app.get("/tasks/history")
async def get_task_history():
    r = get_redis()
    task_keys = r.keys("task:*")
    history = []

    for key in task_keys:
        if key == "task_queue":
            continue

        task_data = r.hgetall(key)
        task_id = key.replace("task:", "")

        task_data["task_id"] = task_id
        task_data["id"] = task_id
        task_data["taskId"] = task_id 

        # ---> 核心修复：给历史记录里的图片“拆包” <---
        result_str = task_data.get("result")
        parsed_result = []
        if result_str:
            try:
                parsed_result = json.loads(result_str)
            except:
                parsed_result = [result_str]

        # 把前端最爱的格式喂给它
        task_data["result"] = parsed_result
        task_data["images"] = parsed_result
        task_data["image_url"] = parsed_result[0] if parsed_result else None

        history.append(task_data)

    history.sort(key=lambda x: x.get("created_at", ""), reverse=True)

    return {
        "tasks": history,
        "total": len(history),
        "total_pages": 1
    }

# ---------------- 4. 图片代理接口 (满足前端跨域中转需求) ----------------
@app.get("/proxy-image")
def proxy_image(url: str):
    try:
        # 后端代替前端去阿里云拉取图片，然后再吐给前端
        res = requests.get(url, timeout=10)
        return Response(content=res.content, media_type=res.headers.get("Content-Type", "image/png"))
    except Exception as e:
        return {"error": f"Failed to fetch image: {str(e)}"}

# ---------------- 5. 标记过期接口 (安抚前端的报错机制) ----------------
@app.post("/tasks/{task_id}/mark-expired")
async def mark_task_expired(task_id: str):
    r = get_redis()
    # 前端非要说它过期了，那我们就顺着它，把 Redis 里的状态改一下
    r.hset(f"task:{task_id}", "status", "expired")
    return {"message": "Task marked as expired", "status": "success"}

# ---------------- 6. 取消任务接口 ----------------
@app.post("/cancel/{task_id}")
async def cancel_task(task_id: str):
    r = get_redis()

    # 1. 把任务状态改成取消
    task_key = f"task:{task_id}"
    if r.exists(task_key):
        r.hset(task_key, "status", "cancelled")

    # 2. 尝试把它从排队队列里踢出去（如果 Worker 还没拿到它的话）
    r.lrem("task_queue", 0, task_id)

    return {"message": "Task cancelled", "status": "success"}

# ---------------- 🚀 7. 全新：企业级财务报表接口 ----------------
@app.get("/api/admin/billing_stats", tags=["Admin Dashboard"])
async def get_billing_stats():
    r = get_redis()
    # 获取所有用户的账单记录键
    keys = r.keys("billing:user:*")
    user_stats = []
    total_system_cost = 0.0
    
    for key in keys:
        username = key.split(":")[-1]
        data = r.hgetall(key)
        
        # 提取统计数据
        success = int(data.get("total_success", 0))
        fail_official = int(data.get("total_fail_official", 0))
        fail_grsai = int(data.get("total_fail_grsai", 0))
        total_fail = fail_official + fail_grsai
        cost = round(float(data.get("total_cost", 0.0)), 2)
        
        total_system_cost += cost
        
        # 整理该用户用过的模型和尺寸明细 (例如: model_official_gemini-3..._1K: 5次)
        model_usage = {k: int(v) for k, v in data.items() if k.startswith("model_")}
        
        user_stats.append({
            "username": username,
            "success_count": success,
            "fail_count": total_fail,
            "total_cost_rmb": cost,
            "avg_cost_per_image": round(cost / success, 2) if success > 0 else 0.0,
            "model_usage_details": model_usage
        })
        
    # 按消费金额大户排行榜，从高到低排
    user_stats = sorted(user_stats, key=lambda x: x["total_cost_rmb"], reverse=True)
    
    return {
        "status": "success",
        "system_summary": {
            "total_users_active": len(user_stats),
            "total_system_cost_rmb": round(total_system_cost, 2),
            "pricing_reference": "官方直连: 0.92元(1K/2K), 1.65元(4K) | Grsai中转: 0.13~0.18元/张"
        },
        "user_details": user_stats
    }

# ---------------- 启动事件 -----------------------
@app.on_event("startup")
async def startup_event():
    print("✅ Backend启动中，连接 Redis...")
    try:
        r = get_redis()
        r.ping()
        print("✅ Redis 连接成功！引擎准备就绪！")
    except Exception as e:
        print(f"⚠️ Redis连接失败：{e}")

# 生产环境启动配置
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        workers=2
    )