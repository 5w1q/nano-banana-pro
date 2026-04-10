from fastapi import APIRouter, UploadFile, File, HTTPException, Body
import redis
import os
import uuid
import base64
from datetime import datetime
from dotenv import load_dotenv

# 确保从正确的路径加载 .env 文件
# 文件在 backend/.env，当前文件在 backend/app/api/upload.py
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(env_path)

router = APIRouter()

# 配置阿里云 OSS
oss_endpoint = os.getenv("OSS_ENDPOINT")
oss_access_key_id = os.getenv("OSS_ACCESS_KEY_ID")
oss_access_key_secret = os.getenv("OSS_ACCESS_KEY_SECRET")
oss_bucket_name = os.getenv("OSS_BUCKET_NAME")

# OSS 客户端（延迟初始化）
bucket = None
oss_enabled = False

def init_oss():
    global bucket, oss_enabled
    if oss_endpoint and oss_access_key_id and oss_access_key_secret and oss_bucket_name:
        try:
            import oss2
            auth = oss2.Auth(oss_access_key_id, oss_access_key_secret)
            bucket = oss2.Bucket(auth, oss_endpoint, oss_bucket_name)
            oss_enabled = True
            print("OSS 初始化成功")
        except Exception as e:
            print(f"OSS 初始化失败: {str(e)}")
            oss_enabled = False
    else:
        print("OSS 配置不完整，OSS 功能将不可用")
        oss_enabled = False

def setup_lifecycle_rule():
    """
    设置 OSS 生命周期规则，自动删除 temp_images 目录下的文件
    文件将在 3 天后自动删除
    """
    if not oss_enabled or not bucket:
        print("OSS 未启用，跳过生命周期规则设置")
        return
    
    try:
        import oss2
        rule = oss2.models.LifecycleRule(
            id='delete_temp_images',
            prefix='temp_images/',
            status='Enabled',
            expiration=oss2.models.LifecycleExpiration(days=3)
        )
        lifecycle_rule = oss2.models.BucketLifecycle([rule])
        bucket.put_bucket_lifecycle(lifecycle_rule)
        print("OSS 生命周期规则设置成功：temp_images/ 目录下的文件将在 3 天后自动删除")
    except Exception as e:
        print(f"设置 OSS 生命周期规则失败: {str(e)}")

# 启动时初始化 OSS
init_oss()
setup_lifecycle_rule()

@router.post("/upload-image")
async def upload_image(file: UploadFile = File(...)):
    """
    Upload image to OSS and return URL
    
    - **file**: Image file to upload
    """
    if not oss_enabled or not bucket:
        raise HTTPException(status_code=503, detail="OSS 服务未配置，请先在 .env 文件中配置 OSS 参数")
    
    try:
        import oss2
        # 生成唯一文件名
        file_extension = file.filename.split('.')[-1] if '.' in file.filename else 'png'
        unique_filename = f"{uuid.uuid4()}.{file_extension}"
        
        # 上传到 OSS
        object_name = f"temp_images/{unique_filename}"
        result = bucket.put_object(object_name, file.file)
        
        if result.status != 200:
            raise HTTPException(status_code=500, detail="Failed to upload image to OSS")
        
        # 生成访问 URL
        file_url = f"https://{oss_bucket_name}.{oss_endpoint.replace('https://', '')}/{object_name}"
        
        return {
            "url": file_url,
            "filename": unique_filename
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload image: {str(e)}")

@router.post("/upload-image-base64")
async def upload_image_base64(image_data: str = Body(...)):
    """
    Upload base64 image to OSS and return URL
    
    - **image_data**: Base64 encoded image data
    """
    if not oss_enabled or not bucket:
        raise HTTPException(status_code=503, detail="OSS 服务未配置，请先在 .env 文件中配置 OSS 参数")
    
    try:
        import oss2
        # 解码 base64
        image_bytes = base64.b64decode(image_data)
        
        # 生成唯一文件名
        unique_filename = f"{uuid.uuid4()}.png"
        
        # 上传到 OSS
        object_name = f"temp_images/{unique_filename}"
        result = bucket.put_object(object_name, image_bytes)
        
        if result.status != 200:
            raise HTTPException(status_code=500, detail="Failed to upload image to OSS")
        
        # 生成访问 URL
        file_url = f"https://{oss_bucket_name}.{oss_endpoint.replace('https://', '')}/{object_name}"
        
        return {
            "url": file_url,
            "filename": unique_filename
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload image: {str(e)}")
