import os
os.environ["GRPC_ENABLE_FORK_SUPPORT"] = "1"
os.environ["GRPC_POLL_STRATEGY"] = "epoll1"
import httpx
import json
import asyncio
from dotenv import load_dotenv
import urllib3
import uuid
from datetime import datetime
import socket
import base64
import redis

# 建立 Redis 连接池和计费连接
redis_pool = redis.ConnectionPool(host='127.0.0.1', port=6379, db=0, decode_responses=True)
rc = redis.Redis(connection_pool=redis_pool)
rc_billing = redis.Redis(connection_pool=redis_pool)

env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(env_path)

PROXY_URL = os.getenv("NANO_BANANA_PROXY", "http://127.0.0.1:7897")
USE_PROXY = os.getenv("NANO_BANANA_USE_PROXY", "true").lower() == "true"
PROXY_API_KEY = os.getenv("PROXY_API_KEY", "")
NANO_BANANA_API_KEY = os.getenv("NANO_BANANA_API_KEY", "")
NANO_BANANA_MODEL = os.getenv("NANO_BANANA_MODEL", "gemini-2.5-flash-image")
NANO_BANANA_PRO_MODEL = os.getenv("NANO_BANANA_PRO_MODEL", "gemini-3-pro-image-preview")

if USE_PROXY:
    os.environ['HTTP_PROXY'] = PROXY_URL
    os.environ['HTTPS_PROXY'] = PROXY_URL
    print(f"[DEBUG] nano_banana_api.py 已配置代理: {PROXY_URL}")
else:
    print(f"[DEBUG] nano_banana_api.py 代理未启用 (USE_PROXY={USE_PROXY})")

os.environ['GOOGLE_API_KEY'] = NANO_BANANA_API_KEY

from google import genai
from google.genai import types

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def get_proxy_client(timeout: float = 60.0, use_proxy: bool = True) -> httpx.AsyncClient:
    if not use_proxy:
        return httpx.AsyncClient(timeout=timeout, verify=False)

    proxy_url = PROXY_URL
    if PROXY_API_KEY:
        if "@" in proxy_url:
            protocol = proxy_url.split("://")[0]
            rest = proxy_url.split("://")[1]
            if "@" in rest:
                auth_part, host_part = rest.split("@", 1)
                proxy_url = f"{protocol}://{auth_part}:{PROXY_API_KEY}@{host_part}"
            else:
                proxy_url = f"{protocol}://{PROXY_API_KEY}@{rest}"
        else:
            protocol = proxy_url.split("://")[0]
            host = proxy_url.split("://")[1]
            proxy_url = f"{protocol}://{PROXY_API_KEY}@{host}"

    return httpx.AsyncClient(
        timeout=timeout,
        proxy=proxy_url,
        verify=False
    )

def handle_network_error(e: Exception, context: str = "网络请求") -> str:
    if isinstance(e, httpx.ConnectTimeout):
        return f"{context}失败: 连接超时，请检查网络或代理设置"
    elif isinstance(e, httpx.ReadTimeout):
        return f"{context}失败: 读取超时，服务器响应过慢"
    elif isinstance(e, httpx.WriteTimeout):
        return f"{context}失败: 写入超时"
    elif isinstance(e, httpx.ConnectError):
        return f"{context}失败: 无法连接服务器，请检查网络"
    else:
        return f"{context}失败: {type(e).__name__} - {str(e)}"

def get_oss_bucket():
    try:
        import oss2
        oss_endpoint = os.getenv("OSS_ENDPOINT")
        oss_access_key_id = os.getenv("OSS_ACCESS_KEY_ID")
        oss_access_key_secret = os.getenv("OSS_ACCESS_KEY_SECRET")
        oss_bucket_name = os.getenv("OSS_BUCKET_NAME")
        
        if oss_endpoint and oss_access_key_id and oss_access_key_secret and oss_bucket_name:
            auth = oss2.Auth(oss_access_key_id, oss_access_key_secret)
            bucket = oss2.Bucket(auth, oss_endpoint, oss_bucket_name)
            return bucket
    except Exception as e:
        print(f"获取 OSS Bucket 失败: {str(e)}")
    return None

async def download_and_upload_to_oss(image_url: str, use_proxy: bool = False) -> str:
    try:
        bucket = get_oss_bucket()
        if not bucket:
            print("OSS 不可用，返回原始 URL")
            return image_url
        
        async with get_proxy_client(timeout=60.0, use_proxy=use_proxy) as client:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = await client.get(image_url, headers=headers)
            response.raise_for_status()
            image_data = response.content
        
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        object_name = f"generated_images/{timestamp}_{unique_id}.png"
        
        bucket.put_object(object_name, image_data)
        
        oss_endpoint = os.getenv("OSS_ENDPOINT", "")
        oss_bucket_name = os.getenv("OSS_BUCKET_NAME", "")
        oss_endpoint = oss_endpoint.replace("https://", "").replace("http://", "")
        oss_url = f"https://{oss_bucket_name}.{oss_endpoint}/{object_name}"
        
        print(f"图片已保存到 OSS: {oss_url}")
        return oss_url
        
    except Exception as e:
        print(f"下载并上传图片失败: {str(e)}，返回原始 URL")
        return image_url

class BaseImageAPI:
    def __init__(self, api_key: str, api_url: str):
        self.api_key = api_key
        self.api_url = api_url
    
    async def generate_image(self, image_base64: str, prompt: str, negative_prompt: str = "", parameters: dict = None):
        raise NotImplementedError()

class NanoBananaAPI(BaseImageAPI):
    def __init__(self, model_type: str = "nanobanana"):
        self.model_type = model_type.lower()
        if self.model_type == "nanobanannanapro":
            self.model_name = NANO_BANANA_PRO_MODEL
        else:
            self.model_name = NANO_BANANA_MODEL
        
        api_key = NANO_BANANA_API_KEY
        self.use_proxy = USE_PROXY
        super().__init__(api_key, "")
    
    async def _download_image_as_pil(self, image_url: str):
        try:
            async with get_proxy_client(timeout=30.0, use_proxy=self.use_proxy) as client:
                response = await client.get(image_url)
                response.raise_for_status()
                from PIL import Image
                import io
                return Image.open(io.BytesIO(response.content))
        except Exception as e:
            raise ValueError(f"下载参考图失败: {str(e)}")
    
    async def _base64_to_pil(self, base64_data: str):
        try:
            from PIL import Image
            import io
            image_data = base64.b64decode(base64_data)
            return Image.open(io.BytesIO(image_data))
        except Exception as e:
            raise ValueError(f"转换图片失败: {str(e)}")
    
    async def generate_image(self, image_base64: str, prompt: str, negative_prompt: str = "", parameters: dict = None):
        parameters = parameters or {}
        generation_count = parameters.get("generation_count", 1)
        resolution = parameters.get("resolution", "1K")
        aspect_ratio = parameters.get("aspect_ratio", "1:1")
        
        gemini_aspect_ratios = ["1:1", "1:4", "1:8", "2:3", "3:2", "3:4", "4:1", "4:3", "4:5", "5:4", "8:1", "9:16", "16:9", "21:9", "auto"]
        gemini_resolutions = ["512px", "1K", "2K", "4K"]
        
        if aspect_ratio not in gemini_aspect_ratios:
            aspect_ratio = "1:1"
        if resolution not in gemini_resolutions:
            resolution = "1K"
        
        try:
            urls = []
            for i in range(generation_count):
                max_retries = 3 
                retry_delay = 1
                
                current_model = self.model_name
                
                for attempt in range(max_retries):
                    try:
                        contents = []
                        prompt_text = prompt if prompt and str(prompt).strip() else "A highly detailed, beautiful and high-quality image"
                        contents.append(prompt_text)
                        
                        # 准备原始官方需要的 PIL 图片参数
                        if image_base64:
                            if isinstance(image_base64, str):
                                pil_image = await self._download_image_as_pil(image_base64) if image_base64.startswith('http') else await self._base64_to_pil(image_base64)
                                contents.append(pil_image)
                            elif isinstance(image_base64, list):
                                for img in image_base64:
                                    pil_image = await self._download_image_as_pil(img) if img.startswith('http') else await self._base64_to_pil(img)
                                    contents.append(pil_image)
                        
                        response = None
                        grsai_success = False
                        
                        try:
                            print("[DEBUG] 尝试走【官方直连】通道...")
                            import asyncio # 引入异步机制
                            
                            # 🚀 恢复官方调用逻辑，加入安全策略放行
                            safety_settings = [
                                types.SafetySetting(category="HARM_CATEGORY_HARASSMENT", threshold="BLOCK_NONE"),
                                types.SafetySetting(category="HARM_CATEGORY_HATE_SPEECH", threshold="BLOCK_NONE"),
                                types.SafetySetting(category="HARM_CATEGORY_SEXUALLY_EXPLICIT", threshold="BLOCK_NONE"),
                                types.SafetySetting(category="HARM_CATEGORY_DANGEROUS_CONTENT", threshold="BLOCK_NONE"),
                            ]

                            client_official = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
                            
# 【新增防线一：3次重试与45秒硬超时】
                            max_retries = 3
                            for attempt in range(max_retries):
                                try:
                                    # 给请求加上 45 秒超时限制 (不要填120，会导致超过Worker全局的300秒)
                                    response = await asyncio.wait_for(
                                        client_official.aio.models.generate_content(
                                            model=current_model,
                                            contents=contents,
                                            config=types.GenerateContentConfig(
                                                response_modalities=['TEXT', 'IMAGE'],
                                                safety_settings=safety_settings,
                                                image_config=types.ImageConfig(
                                                    aspect_ratio=aspect_ratio,
                                                    image_size=resolution
                                                )
                                            )
                                        ),
                                        timeout=45.0  # <--- 修改这里，改成 45.0
                                    ) 
                                    break # 请求成功，跳出重试循环
                                except asyncio.TimeoutError:
                                    print(f"[WARN] 官方直连通道超时 (尝试 {attempt+1}/{max_retries})")
                                    if attempt == max_retries - 1:
                                        # 第三次还是超时，抛出异常让外层的 try-except 捕获，把任务标为失败
                                        raise Exception("官方直连通道网络超时，多次重试均失败")
                                    await asyncio.sleep(2) # 失败后休息2秒再试
                            print("[DEBUG] 🟢 官方直连通道生图成功！")
                            
                        except Exception as official_e:
                            error_str = str(official_e)
                            print(f"[WARN] 🔴 官方拉胯: {error_str}")
                            
                            # <--- 修改这行 if 判断，把 '超时' 和 'timeout' 加进去
                            if '503' in error_str or '429' in error_str or 'UNAVAILABLE' in error_str or '超时' in error_str or 'timeout' in error_str.lower():
                                print("[WARN] 🟡 触发压力感知，瞬间无缝切换至【Grsai 自定义排队接口】通道！")
                                
                                # 彻底清理环境变量污染
                                for var in['HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'http_proxy', 'https_proxy', 'all_proxy']:
                                    os.environ.pop(var, None)
                                
                                raw_base_url = os.getenv("GRSAI_BASE_URL", "https://api.grsai.com")
                                grsai_base_url = raw_base_url.strip('"\'').rstrip('/')
                                # 扒掉 v1beta 以适应专门的自定义接口 /v1/draw/...
                                if grsai_base_url.endswith('/v1beta'):
                                    grsai_base_url = grsai_base_url[:-7]
                                
                                grsai_api_key = os.getenv("GRSAI_API_KEY", "").strip('"\'')
                                
                                grsai_model_map = {
                                    "gemini-3-pro-image-preview": "nano-banana-pro",
                                    "gemini-2.5-flash-image": "nano-banana-2",
                                }
                                grsai_target_model = grsai_model_map.get(current_model, current_model)
                                
                                # 🔴 完全按照 Grsai 文档组装 JSON 报文
                                grsai_payload = {
                                    "model": grsai_target_model,
                                    "prompt": prompt_text,
                                    "aspectRatio": aspect_ratio,
                                    "imageSize": resolution,
                                    "webHook": "-1",       # 明确告知服务器我们要用轮询模式
                                    "shutProgress": True   # 关闭杂乱进度，直接等结果
                                }
                                
                                # 提取参考图 base64 并添加前缀
                                ref_urls = []
                                if image_base64:
                                    if isinstance(image_base64, str):
                                        ref_urls.append(image_base64 if image_base64.startswith('http') else f"data:image/png;base64,{image_base64}")
                                    elif isinstance(image_base64, list):
                                        for img in image_base64:
                                            ref_urls.append(img if img.startswith('http') else f"data:image/png;base64,{img}")
                                if ref_urls:
                                    grsai_payload["urls"] = ref_urls
                                
                                grsai_headers = {
                                    "Authorization": f"Bearer {grsai_api_key}",
                                    "Content-Type": "application/json"
                                }
                                
                                print(f"[DEBUG] 🟡 发起提交任务: {grsai_base_url}/v1/draw/nano-banana")
                                
                                # 使用脱离任何 SDK 的原生异步 Http 客户端 (彻底隔绝超时问题)
                                async with httpx.AsyncClient(timeout=60.0, verify=False) as client:
                                    # 步骤一：提交绘画任务
                                    submit_resp = await client.post(
                                        f"{grsai_base_url}/v1/draw/nano-banana",
                                        json=grsai_payload,
                                        headers=grsai_headers
                                    )
                                    submit_resp.raise_for_status()
                                    submit_data = submit_resp.json()
                                    
                                    if submit_data.get("code") != 0:
                                        raise ValueError(f"Grsai 接口报错: {submit_data.get('msg')} - {submit_data}")
                                    
                                    task_id = submit_data.get("data", {}).get("id")
                                    if not task_id:
                                        raise ValueError("Grsai 没有返回任务ID！")
                                    
                                    print(f"[DEBUG] 🟡 任务提交成功，任务ID: {task_id}，进入轮询等待...")
                                    
                                    # 步骤二：轮询排队进度 (每3秒查一次，最多等 120 秒)
                                    grsai_final_url = None
                                    for poll_count in range(40):
                                        await asyncio.sleep(3)
                                        poll_resp = await client.post(
                                            f"{grsai_base_url}/v1/draw/result",
                                            json={"id": task_id},
                                            headers=grsai_headers
                                        )
                                        if poll_resp.status_code != 200:
                                            continue
                                            
                                        poll_data = poll_resp.json()
                                        if poll_data.get("code") != 0:
                                            continue
                                            
                                        task_status = poll_data.get("data", {}).get("status")
                                        
                                        if task_status == "succeeded":
                                            results = poll_data.get("data", {}).get("results", [])
                                            if results:
                                                grsai_final_url = results[0].get("url")
                                                print(f"[DEBUG] 🟡 Grsai 生成大获全胜！拿到URL: {grsai_final_url}")
                                                break
                                        elif task_status == "failed":
                                            fail_reason = poll_data.get("data", {}).get("failure_reason", "未知")
                                            err_msg = poll_data.get("data", {}).get("error", "无")
                                            raise ValueError(f"Grsai 服务端生成失败: {fail_reason} ({err_msg})")
                                        else:
                                            progress = poll_data.get("data", {}).get("progress", 0)
                                            print(f"[DEBUG] 🟡 Grsai 画师正在疯狂赶稿中... 进度: {progress}%")
                                    
                                    if not grsai_final_url:
                                        raise ValueError("Grsai 生成超时 (排队超过120秒)")
                                    
                                    # 将拿到公网 URL 丢给 OSS 转存
                                    final_oss_url = await download_and_upload_to_oss(grsai_final_url, use_proxy=False)
                                    urls.append(final_oss_url)
                                    grsai_success = True
                            else:
                                raise official_e

                        # 如果 Grsai 跑通了，直接跳出 attempt 重试循环，准备画下一张
                        if grsai_success:
                            break
                        
                        # --- 以下是官方 SDK 正常解析的逻辑 ---
                        if response is None or not hasattr(response, 'parts') or not response.parts:
                            block_reason = getattr(response.prompt_feedback, 'block_reason', '未知原因') if hasattr(response, 'prompt_feedback') else '未知原因'
                            raise ValueError(f"API 拒绝生成 (原因: {block_reason})")
                        
                        bucket = get_oss_bucket()
                        img_found = False
                        
                        for part in response.parts:
                            img_bytes = None
                            if hasattr(part, 'inline_data') and part.inline_data:
                                img_bytes = part.inline_data.data
                            elif hasattr(part, 'image') and part.image:
                                img_bytes = part.image.image_bytes

                            if img_bytes:
                                img_found = True
                                if bucket:
                                    try:
                                        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                                        unique_id = str(uuid.uuid4())[:8]
                                        object_name = f"generated_images/{timestamp}_{unique_id}.png"
                                        bucket.put_object(object_name, img_bytes)
                                        oss_endpoint = os.getenv("OSS_ENDPOINT", "").replace("https://", "").replace("http://", "")
                                        oss_bucket_name = os.getenv("OSS_BUCKET_NAME", "")
                                        oss_url = f"https://{oss_bucket_name}.{oss_endpoint}/{object_name}"
                                        urls.append(oss_url)
                                    except Exception as oss_e:
                                        print(f"[ERROR] 上传 OSS 失败: {oss_e}")
                                        base64_img = base64.b64encode(img_bytes).decode('utf-8')
                                        urls.append(f"data:image/png;base64,{base64_img}")
                                else:
                                    base64_img = base64.b64encode(img_bytes).decode('utf-8')
                                    urls.append(f"data:image/png;base64,{base64_img}")
                                break 
                        
                        if not img_found:
                             raise ValueError("API 返回成功，但解析不到图片数据。")
                        
                        break
                        
                    except Exception as e:
                        error_detail = repr(e)
                        if "API 拒绝生成" in error_detail:
                            raise ValueError(error_detail)
                            
                        print(f"[ERROR] 尝试 {attempt+1} 失败: {error_detail}")
                        if attempt < max_retries - 1:
                            await asyncio.sleep(retry_delay)
                            continue
                        else:
                            raise ValueError(f"多次重试失败: {error_detail}")

            return urls
        except Exception as e:
            print(f"[ERROR] generate_image 整体执行失败: {str(e)}")
            raise e

class ImageAPIFactory:
    @staticmethod
    def get_api_client(model: str) -> BaseImageAPI:
        model = model.lower()
        if model == "nanobanana":
            return NanoBananaAPI(model_type="nanobanana")
        elif model == "nanobanannanapro":
            return NanoBananaAPI(model_type="nanobanannanapro")
        else:
            raise ValueError(f"不支持的模型: {model}")
