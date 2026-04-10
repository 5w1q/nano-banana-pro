from sqlalchemy import Column, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.sql import func
from app.core.db import Base
import uuid


class Task(Base):
    __tablename__ = "tasks"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    prompt = Column(Text, nullable=False)
    model_name = Column(String(50), nullable=False, default="nanobanana")
    status = Column(String(20), nullable=False, default="queued")  # queued, processing, succeeded, failed
    image_url = Column(Text, nullable=True)  # 兼容旧数据，存储第一张图片
    image_urls = Column(Text, nullable=True)  # 新字段，存储所有图片 URL 的 JSON 数组
    expired_at = Column(DateTime(timezone=True), nullable=True)  # 图片过期标记时间，N+1天后清理
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def to_dict(self):
        import json
        image_urls_list = None
        if self.image_urls:
            try:
                image_urls_list = json.loads(self.image_urls)
            except:
                pass
        
        return {
            "id": self.id,
            "user_id": self.user_id,
            "prompt": self.prompt,
            "model_name": self.model_name,
            "status": self.status,
            "image_url": self.image_url,
            "image_urls": image_urls_list,
            "expired_at": self.expired_at.isoformat() if self.expired_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
