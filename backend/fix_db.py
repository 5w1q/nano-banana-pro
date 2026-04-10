import sqlite3

db_path = '/opt/nano-banana-pro/backend/app.db'
old_url = 'sayi-nanobanana-pro.oss-ap-southeast-1.aliyuncs.com'
new_url = 'img.sayhi-ai-nanobanana.asia'

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 针对 tasks 表的两个关键字段进行替换
    targets = [('tasks', 'image_url'), ('tasks', 'image_urls')]

    print(f"🚀 开始精准替换...")
    for table, column in targets:
        sql = f"UPDATE {table} SET {column} = REPLACE({column}, ?, ?) WHERE {column} LIKE ?"
        cursor.execute(sql, (old_url, new_url, f"%{old_url}%"))
        print(f"✅ {table} 表的 {column} 字段处理完成，影响行数: {cursor.rowcount}")

    conn.commit()
    conn.close()
    print("✨ 数据库“整容”成功！")
except Exception as e:
    print(f"❌ 出错了: {e}")
