import sys
import uuid

# 1. 强行指定路径
sys.path.append('/opt/nano-banana-pro/backend')

from app.core.db import engine, SessionLocal, Base
from app.models.user import User

def fix():
    print("🚀 第一步：正在强行同步 MySQL 表结构...")
    # 这步会自动建出 users 和 tasks 表
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        print("🚀 第二步：注入管理员账号...")
        # 👑 核心：直接调用它自己的方法加密！
        pwd = User.hash_password("123456")

        user = db.query(User).filter(User.username == "王宗宇").first()
        if user:
            user.password_hash = pwd
            print("💡 账号已存在，密码已强制重置为: 123456")
        else:
            new_user = User(
                id=str(uuid.uuid4()),
                username="王宗宇",
                password_hash=pwd,
                is_admin=True,
                is_active=True
            )
            db.add(new_user)
            print("✅ 账号 [王宗宇] 注入成功！密码: 123456")

        db.commit()
    except Exception as e:
        print(f"❌ 报错: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    fix()
