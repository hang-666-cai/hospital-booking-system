# ===== run_prod.py（性能测试专用启动脚本） =====

from waitress import serve
from app import create_app

app = create_app('development')

if __name__ == '__main__':
    print("性能测试服务器启动: http://127.0.0.1:5000")
    serve(app, host='0.0.0.0', port=5000, threads=8)