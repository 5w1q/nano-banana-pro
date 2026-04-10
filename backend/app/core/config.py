import os
from dotenv import load_dotenv
from redis import ConnectionPool

# 确保从正确的路径加载 .env 文件
# 文件在 backend/.env，当前文件在 backend/app/core/config.py
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(env_path)

class RedisConfig:
    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB = int(os.getenv("REDIS_DB", "0"))
    
    @staticmethod
    def get_connection_pool(max_connections: int = 50) -> ConnectionPool:
        return ConnectionPool(
            host=RedisConfig.REDIS_HOST,
            port=RedisConfig.REDIS_PORT,
            db=RedisConfig.REDIS_DB,
            max_connections=max_connections,
            decode_responses=False
        )

class WorkerConfig:
    TURBO_MAX_CONCURRENT = int(os.getenv("TURBO_MAX_CONCURRENT", "10"))
    SEEDREAM_RATE_LIMIT = int(os.getenv("SEEDREAM_RATE_LIMIT", "2"))
    SEEDREAM_RETRY_ATTEMPTS = int(os.getenv("SEEDREAM_RETRY_ATTEMPTS", "3"))
    SEEDREAM_RETRY_DELAY = int(os.getenv("SEEDREAM_RETRY_DELAY", "5"))
