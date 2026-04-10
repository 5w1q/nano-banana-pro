#!/usr/bin/env python3
"""
创建或重置管理员账号（适用于当前项目所用的 SQLAlchemy DB）。

用法：
  python3 create_or_reset_admin.py --username admin --password 123456

默认用户名 admin，密码 123456。脚本使用 app.core.db 的 SessionLocal 与 app.models.user.User。
"""
import os
import uuid
import argparse
import hashlib
from dotenv import load_dotenv

from app.core.db import SessionLocal
from app.models.user import User


BASE_DIR = os.path.dirname(__file__)
load_dotenv(os.path.join(BASE_DIR, '.env'))


def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--username', default='admin')
    p.add_argument('--password', default='123456')
    args = p.parse_args()

    db = SessionLocal()
    try:
        u = db.query(User).filter(User.username == args.username).first()
        pw_hash = hash_password(args.password)
        if u:
            u.password_hash = pw_hash
            u.is_admin = True
            u.is_active = True
            print(f"Reset password for existing user '{args.username}'")
        else:
            new = User(id=str(uuid.uuid4()), username=args.username, password_hash=pw_hash, is_admin=True, is_active=True)
            db.add(new)
            print(f"Created admin user '{args.username}' with provided password")

        db.commit()
    finally:
        db.close()


if __name__ == '__main__':
    main()
