# ===== app/utils.py =====

import jwt
import datetime
from functools import wraps
from flask import request, current_app, jsonify


def success_response(data=None, msg="操作成功", code=200):
    """统一成功响应格式"""
    response = {
        "code": code,
        "msg": msg,
        "data": data
    }
    return jsonify(response), 200


def error_response(msg="操作失败", code=400, http_status=200):
    """统一错误响应格式"""
    response = {
        "code": code,
        "msg": msg,
        "data": None
    }
    return jsonify(response), http_status


def paginate_response(query, page, per_page, schema_func):
    """
    统一分页响应
    query: SQLAlchemy 查询对象
    page: 当前页码
    per_page: 每页数量
    schema_func: 序列化函数（把模型对象转成字典）
    """
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return success_response(data={
        "list": [schema_func(item) for item in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages
    })


def generate_token(user_id, role='user'):
    """生成 JWT Token"""
    payload = {
        'user_id': user_id,
        'role': role,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(
            hours=current_app.config['JWT_EXPIRATION_HOURS']
        ),
        'iat': datetime.datetime.utcnow()
    }
    token = jwt.encode(
        payload,
        current_app.config['SECRET_KEY'],
        algorithm='HS256'
    )
    return token


def verify_token(token):
    """验证 JWT Token"""
    try:
        payload = jwt.decode(
            token,
            current_app.config['SECRET_KEY'],
            algorithms=['HS256']
        )
        return payload
    except jwt.ExpiredSignatureError:
        return None  # Token 过期
    except jwt.InvalidTokenError:
        return None  # Token 无效


def login_required(f):
    """登录验证装饰器（用户端）"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '')

        if token.startswith('Bearer '):
            token = token[7:]

        if not token:
            return error_response("未登录，请先登录", code=401, http_status=401)

        payload = verify_token(token)
        if payload is None:
            return error_response("Token 无效或已过期，请重新登录", code=401, http_status=401)

        # 把用户信息存到 request 上下文
        request.user_id = payload['user_id']
        request.user_role = payload.get('role', 'user')

        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """管理员权限验证装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '')

        if token.startswith('Bearer '):
            token = token[7:]

        if not token:
            return error_response("未登录", code=401, http_status=401)

        payload = verify_token(token)
        if payload is None:
            return error_response("Token 无效或已过期", code=401, http_status=401)

        if payload.get('role') != 'admin':
            return error_response("无权限，需要管理员角色", code=403, http_status=403)

        request.user_id = payload['user_id']
        request.user_role = payload['role']

        return f(*args, **kwargs)
    return decorated