#!/usr/bin/env python3
"""
创建测试用户并设置模型权限
"""

import sqlite3
import uuid
import hashlib
import json
from datetime import datetime

def create_test_user():
    """创建测试用户"""
    db_path = "app.db"
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 检查用户是否已存在
        cursor.execute("SELECT id FROM users WHERE username = ?", ("testuser",))
        existing = cursor.fetchone()
        
        if existing:
            print("测试用户已存在")
            user_id = existing[0]
        else:
            # 创建新用户
            user_id = str(uuid.uuid4())
            username = "testuser"
            password = "test123"
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            is_admin = False
            is_active = True
            created_at = datetime.now()
            
            cursor.execute("""
                INSERT INTO users (id, username, password_hash, is_admin, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, username, password_hash, is_admin, is_active, created_at))
            
            conn.commit()
            print(f"✅ 测试用户已创建: {username}")
        
        # 设置模型权限 - 允许使用所有模型
        allowed_models = ["nanobanana", "nanobanannanapro"]
        models_json = json.dumps(allowed_models)
        
        cursor.execute("UPDATE users SET allowed_models = ? WHERE id = ?", (models_json, user_id))
        conn.commit()
        
        print(f"✅ 用户模型权限已设置: {', '.join(allowed_models)}")
        
        # 显示用户信息
        cursor.execute("SELECT username, is_admin, is_active, allowed_models FROM users WHERE id = ?", (user_id,))
        user = cursor.fetchone()
        
        if user:
            username, is_admin, is_active, allowed_models = user
            print(f"\n用户信息:")
            print(f"  用户名: {username}")
            print(f"  管理员: {'是' if is_admin else '否'}")
            print(f"  状态: {'启用' if is_active else '禁用'}")
            
            if allowed_models:
                models = json.loads(allowed_models)
                print(f"  允许模型: {', '.join(models)}")
            else:
                print(f"  允许模型: 全部模型")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ 创建测试用户失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("创建测试用户并设置模型权限...")
    create_test_user()
    print("\n测试用户创建完成！")