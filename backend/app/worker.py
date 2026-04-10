import os

# 把 C:\Users\... 那串改成下面这样： 必须在其他导入之前加载 .env 文件
ENV_FILE_PATH = "/opt/nano-banana-pro/backend/.env"

from dotenv import load_dotenv
load_dotenv(ENV_FILE_PATH)

# 加载后打印调试信息
print(f"[Worker DEBUG] 加载 .env 文件: {ENV_FILE_PATH}")
print(f"[Worker DEBUG] NANO_BANANA_API_URL: {os.getenv('NANO_BANANA_API_URL', '未设置')}")

import asyncio
import redis
import json
from datetime import datetime
from app.nano_banana_api import ImageAPIFactory
from app.rate_limiter import RateLimiter
from app.core.config import RedisConfig, WorkerConfig
from app.core.db import SessionLocal
from app.models.task import Task


def update_task_in_db(task_id: str, status: str, image_url: str = None, image_urls: list = None):
    """Update task status and image_url in database"""
    db = SessionLocal()
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if task:
            task.status = status
            if image_url:
                task.image_url = image_url
            if image_urls:
                task.image_urls = json.dumps(image_urls)
            db.commit()
            print(f"Updated task {task_id} in DB: status={status}, image_url={image_url}, image_urls_count={len(image_urls) if image_urls else 0}")
        else:
            print(f"Task {task_id} not found in DB")
    except Exception as e:
        db.rollback()
        print(f"Failed to update task {task_id} in DB: {e}")
    finally:
        db.close()


class Worker:
    def __init__(self):
        self.redis_pool = RedisConfig.get_connection_pool(max_connections=100)
        self.redis_client = redis.Redis(connection_pool=self.redis_pool)
        self.running = False
    
    # 核心修复：给 start 方法添加正确缩进（与 __init__ 同级）
    async def start(self):
        import sys
        import asyncio
        self.running = True
        print("Worker 开始监听任务队列...")
        task_count = 0  # 【防线三：计数器】
        
        while self.running:
            try:
                # 【防线二：使用 rpoplpush 可靠消费】
                task_id = self.redis_client.rpoplpush("task_queue", "processing_queue")
                
                if task_id:
                    if isinstance(task_id, bytes):
                        task_id = task_id.decode()
                    elif isinstance(task_id, list):
                        task_id = task_id[0]
                        if isinstance(task_id, bytes):
                            task_id = task_id.decode()
                    
                    if isinstance(task_id, str):
                        try:
                            # 【防线三：Worker 级极限超时 300 秒，哪怕死锁也会被强制掐断】
                            await asyncio.wait_for(self.process_task(task_id), timeout=300.0)
                        except asyncio.TimeoutError:
                            print(f"[ERROR] 任务 {task_id} 处理时间超过300秒，强行打断！")
                        finally:
                            # 【防线二：处理完后，不论成功失败，从 processing_queue 删除】
                            self.redis_client.lrem("processing_queue", 0, task_id)
                            
                        # 【防线三：处理 100 个任务后自杀重启，清理内存】
                        task_count += 1
                        if task_count >= 100:
                            print("[INFO] 已处理100个任务，主动退出进程以释放内存...")
                            sys.exit(0)
                    else:
                        self.redis_client.lrem("processing_queue", 0, task_id)
                else:
                    await asyncio.sleep(0.5) # 没有任务时休息0.5秒，防止CPU空转飙升到100%
                    
            except Exception as e:
                print(f"Worker 错误: {str(e)}")
                await asyncio.sleep(1)
    
    async def stop(self):
        self.running = False
        print("Worker 已停止")
    
    async def process_task(self, task_id: str):
        print(f"开始处理任务: {task_id}")
        
        try:
            self.redis_client.hset(f"task:{task_id}", "status", "processing")
            self.redis_client.hset(f"task:{task_id}", "updated_at", datetime.utcnow().isoformat())
            
            # Update DB status to processing
            update_task_in_db(task_id, "processing")
            
            task_data = self.redis_client.hgetall(f"task:{task_id}")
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
            
            model = task_data.get("model", "nanobanana")

            print(f"[Worker] 正在获取 API 客户端: {model}")
            print(f"[Worker] 环境变量 NANO_BANANA_API_KEY: {'已设置' if os.getenv('NANO_BANANA_API_KEY') else '未设置'}")

            api_client = ImageAPIFactory.get_api_client(model)
            
            image_base64 = task_data.get("image_base64", "")
            image_base64_list = task_data.get("image_base64_list", [])
            image_url = task_data.get("image_url", "")
            image_url_list = task_data.get("image_url_list", "")
            
            if isinstance(image_base64_list, str):
                try:
                    image_base64_list = json.loads(image_base64_list)
                except:
                    image_base64_list = []
            
            # 解析 parameters
            parameters = {}
            params_str = task_data.get("parameters", "{}")
            if params_str:
                try:
                    parameters = json.loads(params_str)
                except:
                    parameters = {}
            
            print(f"DEBUG Turbo Worker - parameters: {parameters}")
            
            result = await api_client.generate_image(
                image_base64,
                task_data.get("prompt", ""),
                task_data.get("negative_prompt", ""),
                parameters
            )
            
            self.redis_client.hset(f"task:{task_id}", "status", "completed")
            
            # Extract image URL from result
            db_image_url = None
            db_image_urls = None
            if isinstance(result, list):
                result_json = json.dumps(result)
                self.redis_client.hset(f"task:{task_id}", "result", result_json)
                db_image_url = result[0] if result else None
                db_image_urls = result
            elif isinstance(result, str):
                self.redis_client.hset(f"task:{task_id}", "result", result)
                db_image_url = result
                db_image_urls = [result]
            else:
                result_json = json.dumps([result])
                self.redis_client.hset(f"task:{task_id}", "result", result_json)
                db_image_url = str(result) if result else None
                db_image_urls = [result] if result else None
            
            self.redis_client.hset(f"task:{task_id}", "error", "")
            self.redis_client.hset(f"task:{task_id}", "updated_at", datetime.utcnow().isoformat())
            
            # Update DB with success status and image URL
            update_task_in_db(task_id, "succeeded", db_image_url, db_image_urls)
            
            print(f"任务完成: {task_id}")
            
        except Exception as e:
            error_message = str(e) if e is not None else "Unknown error"
            self.redis_client.hset(f"task:{task_id}", "status", "failed")
            self.redis_client.hset(f"task:{task_id}", "result", "")
            self.redis_client.hset(f"task:{task_id}", "error", error_message if error_message is not None else "")
            self.redis_client.hset(f"task:{task_id}", "updated_at", datetime.utcnow().isoformat())
            
            # Update DB with failed status
            update_task_in_db(task_id, "failed")
            
            print(f"任务失败: {task_id}, 错误: {error_message}")


class TurboWorker:
    def __init__(self):
        self.redis_pool = RedisConfig.get_connection_pool(max_connections=50)
        self.redis_client = redis.Redis(connection_pool=self.redis_pool)
        self.semaphore = asyncio.Semaphore(WorkerConfig.TURBO_MAX_CONCURRENT)
        self.running = False
    
    async def start(self):
        import sys
        import asyncio
        self.running = True
        print("Turbo Worker 开始监听任务队列（高并发模式）...")
        task_count = 0  # 【新增防线三：记录处理的任务数，用于防内存泄漏】
        
        while self.running:
            try:
                async with self.semaphore:
                    # 【修改防线二：使用 rpoplpush，任务取出时放入 processing_queue 保护起来】
                    task_id = self.redis_client.rpoplpush("task_queue", "processing_queue")
                    
                    if task_id:
                        if isinstance(task_id, bytes):
                            task_id = task_id.decode()
                        elif isinstance(task_id, list):
                            task_id = task_id[0]
                            if isinstance(task_id, bytes):
                                task_id = task_id.decode()
                        
                        if isinstance(task_id, str):
                            try:
                                # 【新增防线三：加上 300 秒极限超时，防止底层 C 库死锁或无限假死】
                                await asyncio.wait_for(self.process_task(task_id), timeout=300.0)
                            except asyncio.TimeoutError:
                                print(f"[ERROR] Turbo 任务 {task_id} 处理时间超过300秒，强行打断！")
                            except Exception as e:
                                print(f"[ERROR] Turbo 任务 {task_id} 处理发生异常: {e}")
                            finally:
                                # 【新增防线二：无论成功、失败还是超时，最后都要把任务从保护队列中删掉】
                                self.redis_client.lrem("processing_queue", 0, task_id)
                                
                            # 【新增防线三：处理 100 个任务后强制退出，Supervisor会自动拉起新进程，释放干净内存】
                            task_count += 1
                            if task_count >= 100:
                                print("[INFO] Turbo Worker 已处理100个任务，主动退出进程以释放内存...")
                                sys.exit(0)
                        else:
                            print(f"Invalid task_id type: {type(task_id)}")
                            # 如果拿到的是垃圾脏数据，也要从保护队列里清掉，防止堆积
                            self.redis_client.lrem("processing_queue", 0, task_id)
                    else:
                        await asyncio.sleep(0.05)
            except Exception as e:
                # 防止 Redis 偶尔抖动导致整个死循环崩溃
                print(f"[ERROR] Turbo Worker 循环外部发生异常: {e}")
                await asyncio.sleep(1)
                    
            except Exception as e:
                print(f"Turbo Worker 错误: {str(e)}")
                await asyncio.sleep(1)
    
    async def stop(self):
        self.running = False
        print("Turbo Worker 已停止")
    
    async def process_task(self, task_id: str):
        print(f"Turbo Worker 处理任务: {task_id}")
        
        try:
            self.redis_client.hset(f"task:{task_id}", "status", "processing")
            self.redis_client.hset(f"task:{task_id}", "updated_at", datetime.utcnow().isoformat())
            
            # Update DB status to processing
            update_task_in_db(task_id, "processing")
            
            task_data = self.redis_client.hgetall(f"task:{task_id}")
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
            
            model = task_data.get("model", "nanobanana")
            
            api_client = ImageAPIFactory.get_api_client(model)
            
            image_base64 = task_data.get("image_base64", "")
            image_base64_list = task_data.get("image_base64_list", [])
            image_url = task_data.get("image_url", "")
            image_url_list = task_data.get("image_url_list", "")
            
            task_mode = task_data.get("mode", "text2image")
            print(f"DEBUG Turbo Worker - task_id: {task_id}")
            print(f"DEBUG Turbo Worker - model: {model}")
            print(f"DEBUG Turbo Worker - mode from task_data: {task_mode}")
            print(f"DEBUG Turbo Worker - image_url: {image_url[:50] if image_url else 'empty'}")
            print(f"DEBUG Turbo Worker - image_url_list: {image_url_list[:50] if image_url_list else 'empty'}")
            print(f"DEBUG Turbo Worker - image_base64: {image_base64[:50] if image_base64 else 'empty'}")
            print(f"DEBUG Turbo Worker - image_base64_list: {image_base64_list[:50] if image_base64_list else 'empty'}")
            
            # 处理 NanoBanana 和 NanoBanana Pro 的图生图
            if model in ["nanobanana", "nanobanannanapro"]:
                has_image = False
                
                # 优先检查 image_url_list（OSS 上传的图片 URL）
                if image_url_list and image_url_list != "" and image_url_list != "[]":
                    try:
                        if isinstance(image_url_list, str):
                            parsed_url_list = json.loads(image_url_list)
                        else:
                            parsed_url_list = image_url_list
                        if isinstance(parsed_url_list, list) and len(parsed_url_list) > 0:
                            image_base64 = parsed_url_list
                            has_image = True
                            print(f"DEBUG Turbo Worker - Using image_url_list with {len(parsed_url_list)} images from OSS")
                    except Exception as e:
                        print(f"DEBUG Turbo Worker - Failed to parse image_url_list: {e}")
                
                # 检查单图 URL
                if not has_image and image_url and image_url != "":
                    image_base64 = image_url
                    has_image = True
                    print(f"DEBUG Turbo Worker - Using image_url (single image)")
                
                # 检查单张 base64 图片（前端直接上传）
                if not has_image and image_base64 and image_base64 != "":
                    has_image = True
                    print(f"DEBUG Turbo Worker - Using image_base64 (single base64 image)")
                
                # 解析 image_base64_list（可能是 JSON 字符串）
                if not has_image and image_base64_list:
                    parsed_image_list = []
                    if isinstance(image_base64_list, str):
                        try:
                            parsed_image_list = json.loads(image_base64_list)
                            print(f"DEBUG Turbo Worker - Parsed image_base64_list: {len(parsed_image_list)} images")
                        except:
                            parsed_image_list = []
                    elif isinstance(image_base64_list, list):
                        parsed_image_list = image_base64_list
                    
                    if parsed_image_list and len(parsed_image_list) > 0:
                        image_base64 = parsed_image_list
                        has_image = True
                        print(f"DEBUG Turbo Worker - Using image_base64_list with {len(parsed_image_list)} images")
                
                if not has_image:
                    print(f"DEBUG Turbo Worker - No image data found for {model}")
            
            # 解析 parameters
            parameters = {}
            params_str = task_data.get("parameters", "{}")
            if params_str:
                try:
                    parameters = json.loads(params_str)
                except:
                    parameters = {}
            
            print(f"DEBUG Turbo Worker - parameters: {parameters}")
            
            result = await api_client.generate_image(
                image_base64,
                task_data.get("prompt", ""),
                task_data.get("negative_prompt", ""),
                parameters
            )
            
            self.redis_client.hset(f"task:{task_id}", "status", "completed")
            
            # Extract image URL from result
            db_image_url = None
            db_image_urls = None
            if isinstance(result, list):
                result_json = json.dumps(result)
                self.redis_client.hset(f"task:{task_id}", "result", result_json)
                db_image_url = result[0] if result else None
                db_image_urls = result
            elif isinstance(result, str):
                self.redis_client.hset(f"task:{task_id}", "result", result)
                db_image_url = result
                db_image_urls = [result]
            else:
                result_json = json.dumps([result])
                self.redis_client.hset(f"task:{task_id}", "result", result_json)
                db_image_url = str(result) if result else None
                db_image_urls = [result] if result else None
            
            self.redis_client.hset(f"task:{task_id}", "error", "")
            self.redis_client.hset(f"task:{task_id}", "updated_at", datetime.utcnow().isoformat())
            
            # Update DB with success status and image URL
            update_task_in_db(task_id, "succeeded", db_image_url, db_image_urls)
            
            print(f"Turbo Worker 任务完成: {task_id}")
            
        except Exception as e:
            error_message = str(e) if e is not None else "Unknown error"
            self.redis_client.hset(f"task:{task_id}", "status", "failed")
            self.redis_client.hset(f"task:{task_id}", "result", "")
            self.redis_client.hset(f"task:{task_id}", "error", error_message if error_message is not None else "")
            self.redis_client.hset(f"task:{task_id}", "updated_at", datetime.utcnow().isoformat())
            
            # Update DB with failed status
            update_task_in_db(task_id, "failed")
            
            print(f"Turbo Worker 任务失败: {task_id}, 错误: {error_message}")


async def start_workers():
    turbo_worker = TurboWorker()
    
    try:
        await turbo_worker.start()
    except KeyboardInterrupt:
        print("接收到中断信号，正在关闭 Workers...")
        await turbo_worker.stop()


if __name__ == "__main__":
    start_workers()
