import sys
from app import app
from config.db import init_database


def start_server():
    """启动服务器"""
    try:
        print("启动 VSCode 本地服务...")

        # 初始化数据库
        if not init_database():
            print("服务启动失败：数据库初始化错误")
            return

        print(f"服务地址: http://127.0.0.1:5000")
        app.run(host='127.0.0.1', port=5000, debug=False)
    except Exception as e:
        print(f"启动服务失败: {e}")
        sys.exit(1)

if __name__ == '__main__':
    start_server()
