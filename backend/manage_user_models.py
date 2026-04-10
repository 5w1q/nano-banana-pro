#!/usr/bin/env python3
"""
管理员工具：设置用户模型权限
"""

import os
import sys
import sqlite3
import json
from dotenv import load_dotenv

# 加载环境变量
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_path)

def get_database_path():
    """获取 SQLite 数据库路径"""
    db_path = os.path.join(os.path.dirname(__file__), 'app.db')
    return db_path

def list_users():
    """列出所有用户"""
    try:
        db_path = get_database_path()
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, username, is_admin, is_active, allowed_models FROM users ORDER BY created_at DESC")
        users = cursor.fetchall()
        
        print("\n用户列表:")
        print("-" * 80)
        print(f"{'ID':<36} {'用户名':<20} {'管理员':<8} {'状态':<8} {'允许模型'}")
        print("-" * 80)
        
        for user in users:
            user_id, username, is_admin, is_active, allowed_models = user
            status = "启用" if is_active else "禁用"
            admin_status = "是" if is_admin else "否"
            
            if allowed_models:
                try:
                    models = json.loads(allowed_models)
                    models_str = ", ".join(models)
                except:
                    models_str = "格式错误"
            else:
                models_str = "全部模型"
            
            print(f"{user_id:<36} {username:<20} {admin_status:<8} {status:<8} {models_str}")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ 获取用户列表失败: {e}")
        return []

def set_user_models(username, models):
    """设置用户允许使用的模型"""
    try:
        db_path = get_database_path()
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 检查用户是否存在
        cursor.execute("SELECT id, username FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        
        if not user:
            print(f"❌ 用户 '{username}' 不存在")
            return False
        
        user_id, username = user
        
        # 设置模型权限
        if models:
            models_json = json.dumps(models)
        else:
            models_json = None
        
        cursor.execute("UPDATE users SET allowed_models = ? WHERE id = ?", (models_json, user_id))
        conn.commit()
        
        print(f"✅ 用户 '{username}' 的模型权限已更新")
        
        if models:
            print(f"允许使用的模型: {', '.join(models)}")
        else:
            print("允许使用的模型: 全部模型")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ 设置模型权限失败: {e}")
        return False

def show_help():
    """显示帮助信息"""
    print("\n用户模型权限管理工具")
    print("=" * 50)
    print("用法:")
    print("  python manage_user_models.py list              - 列出所有用户")
    print("  python manage_user_models.py set 用户名 [模型1,模型2,...]  - 设置用户模型权限")
    print("  python manage_user_models.py set 用户名 all    - 允许使用所有模型")
    print("\n示例:")
    print("  python manage_user_models.py set testuser nanobanana,nanobanannanapro")
    print("  python manage_user_models.py set testuser all")
    print("\n可用模型:")
    print("  nanobanana      - Google Gemini 模型")
    print("  nanobanannanapro - Google Gemini Pro 模型")

def main():
    if len(sys.argv) < 2:
        show_help()
        return
    
    command = sys.argv[1].lower()
    
    if command == "list":
        list_users()
    elif command == "set":
        if len(sys.argv) < 3:
            print("❌ 请提供用户名")
            return
        
        username = sys.argv[2]
        
        if len(sys.argv) < 4 or sys.argv[3].lower() == "all":
            # 允许使用所有模型
            models = None
        else:
            # 解析模型列表
            models_str = sys.argv[3]
            models = [m.strip() for m in models_str.split(",")]
            
            # 验证模型名称
            valid_models = ["nanobanana", "nanobanannanapro"]
            invalid_models = [m for m in models if m not in valid_models]
            
            if invalid_models:
                print(f"❌ 无效模型: {', '.join(invalid_models)}")
                print(f"可用模型: {', '.join(valid_models)}")
                return
        
        set_user_models(username, models)
    else:
        print(f"❌ 未知命令: {command}")
        show_help()

if __name__ == "__main__":
    main()