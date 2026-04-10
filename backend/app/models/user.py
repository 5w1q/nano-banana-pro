from sqlalchemy import Column, String, DateTime, Boolean, Text
from sqlalchemy.sql import func
from app.core.db import Base
import uuid
import hashlib


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(64), nullable=False)
    is_admin = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    allowed_models = Column(Text, nullable=True)  # JSON 字符串，存储允许使用的模型列表
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    @staticmethod
    def hash_password(password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_password(self, password: str) -> bool:
        return self.password_hash == self.hash_password(password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "is_admin": self.is_admin,
            "is_active": self.is_active,
            "allowed_models": self.get_allowed_models(),
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
    
    def get_allowed_models(self):
        """获取用户允许使用的模型列表"""
        import json
        if not self.allowed_models:
            return None
        try:
            return json.loads(self.allowed_models)
        except:
            return None
    
    def set_allowed_models(self, models):
        """设置用户允许使用的模型列表"""
        import json
        if models is None:
            self.allowed_models = None
        else:
            self.allowed_models = json.dumps(models)
    
    def can_use_model(self, model_name):
        """检查用户是否可以使用指定模型"""
        # 管理员可以使用所有模型
        if self.is_admin:
            return True
        
        # 如果没有设置允许模型，默认允许使用所有模型
        allowed_models = self.get_allowed_models()
        if allowed_models is None:
            return True
        
        # 检查模型是否在允许列表中
        return model_name.lower() in [m.lower() for m in allowed_models]
