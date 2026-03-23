# ===== app/__init__.py =====

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from app.config import config_map

db = SQLAlchemy()
migrate = Migrate()


def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config_map[config_name])
    app.json.ensure_ascii = False

    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app)

    # Swagger API 文档
    try:
        from flasgger import Swagger
        swagger_config = {
            "headers": [],
            "specs": [{"endpoint": 'apispec', "route": '/apispec.json'}],
            "static_url_path": "/flasgger_static",
            "swagger_ui": True,
            "specs_route": "/docs/"
        }
        swagger_template = {
            "info": {
                "title": "智慧医疗预约挂号平台 API",
                "description": "预约挂号系统接口文档",
                "version": "1.0.0"
            }
        }
        Swagger(app, config=swagger_config, template=swagger_template)
    except ImportError:
        pass  # 没装 flasgger 也能正常运行

    # 注册蓝图
    from app.api import register_blueprints
    register_blueprints(app)

    # 错误处理
    register_error_handlers(app)

    # 首页
    @app.route('/')
    def index():
        return '''
        <!DOCTYPE html>
        <html>
        <head><title>智慧医疗预约挂号平台</title>
        <style>
            body{font-family:Arial,sans-serif;max-width:800px;margin:50px auto;padding:20px;background:#f5f5f5}
            h1{color:#2c3e50;border-bottom:3px solid #3498db;padding-bottom:15px}
            .card{background:white;border-radius:8px;padding:20px;margin:15px 0;box-shadow:0 2px 8px rgba(0,0,0,0.1)}
            a{color:#3498db;text-decoration:none;font-weight:bold}
            a:hover{text-decoration:underline}
            code{background:#ecf0f1;padding:2px 6px;border-radius:3px}
            .method{display:inline-block;padding:2px 8px;border-radius:4px;color:white;font-size:12px;font-weight:bold;margin-right:8px}
            .get{background:#27ae60}.post{background:#2980b9}.put{background:#f39c12}.delete{background:#e74c3c}
        </style></head>
        <body>
            <h1>🏥 智慧医疗预约挂号平台</h1>
            <div class="card">
                <h2>📖 快速入口</h2>
                <p>🔗 <a href="/docs/">Swagger API 文档</a></p>
                <p>🔗 <a href="/api/hospitals">医院列表</a></p>
                <p>🔗 <a href="/api/doctors?department_id=1">医生列表</a></p>
            </div>
            <div class="card">
                <h2>👤 测试账号</h2>
                <p><b>患者：</b>zhangsan / 123456</p>
                <p><b>管理员：</b>admin / admin123</p>
            </div>
            <div class="card">
                <h2>📋 用户端 API</h2>
                <p><span class="method post">POST</span><code>/api/auth/login</code> 登录</p>
                <p><span class="method get">GET</span><code>/api/hospitals</code> 医院列表</p>
                <p><span class="method get">GET</span><code>/api/schedules?doctor_id=1</code> 排班</p>
                <p><span class="method post">POST</span><code>/api/appointments</code> 预约挂号 🔒</p>
            </div>
            <div class="card">
                <h2>⚙️ 管理端 API</h2>
                <p><span class="method post">POST</span><code>/api/admin/login</code> 管理员登录</p>
                <p><span class="method get">GET</span><code>/api/admin/statistics/overview</code> 统计 🔒</p>
            </div>
        </body></html>
        '''

    return app


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(error):
        return {'code': 404, 'msg': '接口不存在', 'data': None}, 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return {'code': 405, 'msg': '请求方法不允许', 'data': None}, 405

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return {'code': 500, 'msg': '服务器内部错误', 'data': None}, 500