# ===== run.py（性能测试时改成这样） =====

from app import create_app

app = create_app('development')

if __name__ == '__main__':
    # 性能测试时关闭 debug，开多线程
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)