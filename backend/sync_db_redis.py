#!/usr/bin/env python3
"""
把数据库（SQLAlchemy）中含图片但状态为 queued/processing 的任务标记为 succeeded，并同步到 Redis。

用法：
  python3 sync_db_redis.py

此脚本会读取 backend/.env 中的 Redis 配置和 SQLALCHEMY 的 DATABASE_URL（通过 app.core.db 的 SessionLocal 连接），
安全地更新符合条件的每一行，并把对应的 Redis hash（task:<id>）里的 status 和 image_urls 同步。
"""
import os
import json
from dotenv import load_dotenv

from app.core.db import SessionLocal
from app.models.task import Task
import redis


BASE_DIR = os.path.dirname(__file__)
load_dotenv(os.path.join(BASE_DIR, '.env'))

REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', '6379'))
REDIS_DB = int(os.getenv('REDIS_DB', '0'))


def main():
    r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True)
    db = SessionLocal()
    try:
        tasks = db.query(Task).filter(Task.status.in_(['queued', 'processing'])).all()
        updated = 0
        for t in tasks:
            # 只处理确实有图片的记录
            if not t.image_urls:
                continue
            s = t.image_urls.strip()
            if s in ('', '[]', 'null', '""'):
                continue

            print(f"Fixing task {t.id}: status {t.status} -> succeeded")
            t.status = 'succeeded'
            db.add(t)

            # 同步到 Redis
            try:
                mapping = {
                    'status': 'succeeded',
                    'image_urls': t.image_urls or '',
                    'image_url': t.image_url or ''
                }
                r.hset(f"task:{t.id}", mapping=mapping)
            except Exception as e:
                print(f"Warning: failed to update redis for task {t.id}: {e}")

            updated += 1

        db.commit()
        print(f"Done. Updated {updated} tasks.")
    finally:
        db.close()


if __name__ == '__main__':
    main()
