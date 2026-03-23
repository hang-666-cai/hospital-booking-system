# ===== app/api/auth.py =====

import re
from flask import Blueprint, request
from app import db
from app.models import User
from app.utils import success_response, error_response, generate_token, login_required

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
def register():
    """
    用户注册
    POST /api/auth/register
    Body: {
        "username": "zhangsan",
        "password": "123456",
        "phone": "13800138000",
        "real_name": "张三"   (可选)
    }
    """
    data = request.get_json()

    if not data:
        return error_response("请求参数不能为空")

    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    phone = data.get('phone', '').strip()
    real_name = data.get('real_name', '').strip()

    # ===== 参数校验 =====
    if not username:
        return error_response("用户名不能为空")
    if len(username) < 3 or len(username) > 20:
        return error_response("用户名长度需在3-20个字符之间")
    if not password:
        return error_response("密码不能为空")
    if len(password) < 6 or len(password) > 20:
        return error_response("密码���度需在6-20个字符之间")
    if not phone:
        return error_response("手机号不能为空")
    if not re.match(r'^1[3-9]\d{9}$', phone):
        return error_response("手机号格式不正确")

    # ===== 唯一性检查 =====
    if User.query.filter_by(username=username).first():
        return error_response("用户名已存在")
    if User.query.filter_by(phone=phone).first():
        return error_response("手机号已注册")

    # ===== 创建用户 =====
    user = User(
        username=username,
        phone=phone,
        real_name=real_name,
        role='user',
        status=1
    )
    user.set_password(password)

    try:
        db.session.add(user)
        db.session.commit()
        return success_response(data={'user_id': user.id}, msg="注册成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"注册失败: {str(e)}", code=500)


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    用户登录
    POST /api/auth/login
    Body: {
        "username": "zhangsan",
        "password": "123456"
    }
    """
    data = request.get_json()

    if not data:
        return error_response("请求参数不能为空")

    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    if not username:
        return error_response("用户名不能为空")
    if not password:
        return error_response("密码不能为空")

    # 查找用户（支持用户名或手机号登录）
    user = User.query.filter(
        (User.username == username) | (User.phone == username)
    ).first()

    if not user:
        return error_response("用户不存在", code=401)

    if user.status == 0:
        return error_response("账号已被禁用，请联系管理员", code=403)

    if not user.check_password(password):
        return error_response("密码错误", code=401)

    # 生成 Token
    token = generate_token(user.id, user.role)

    return success_response(
        data={
            'token': token,
            'user': user.to_dict()
        },
        msg="登录成功"
    )


@auth_bp.route('/profile', methods=['GET'])
@login_required
def get_profile():
    """
    获取当前用户信息
    GET /api/auth/profile
    Headers: Authorization: Bearer <token>
    """
    user = User.query.get(request.user_id)
    if not user:
        return error_response("用户不存在", code=404)

    return success_response(data=user.to_dict())


@auth_bp.route('/profile', methods=['PUT'])
@login_required
def update_profile():
    """
    修改个人信息
    PUT /api/auth/profile
    Body: {
        "real_name": "张三",
        "phone": "13800138000",
        "id_card": "110101199001011234",
        "gender": 1
    }
    """
    data = request.get_json()
    user = User.query.get(request.user_id)

    if not user:
        return error_response("用户不存在", code=404)

    # 更新字段
    if 'real_name' in data:
        user.real_name = data['real_name']
    if 'phone' in data:
        phone = data['phone'].strip()
        if phone and phone != user.phone:
            if not re.match(r'^1[3-9]\d{9}$', phone):
                return error_response("手机号格式不正确")
            if User.query.filter(User.phone == phone, User.id != user.id).first():
                return error_response("手机号已被使用")
            user.phone = phone
    if 'id_card' in data:
        id_card = data['id_card'].strip()
        if id_card and not re.match(r'^\d{17}[\dXx]$', id_card):
            return error_response("身份证号格式不正确")
        user.id_card = id_card
    if 'gender' in data:
        if data['gender'] not in [0, 1, 2]:
            return error_response("性别参数错误")
        user.gender = data['gender']

    try:
        db.session.commit()
        return success_response(data=user.to_dict(), msg="修改成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"修改失败: {str(e)}")


@auth_bp.route('/change-password', methods=['PUT'])
@login_required
def change_password():
    """
    修改密码
    PUT /api/auth/change-password
    Body: {
        "old_password": "123456",
        "new_password": "654321"
    }
    """
    data = request.get_json()
    user = User.query.get(request.user_id)

    old_password = data.get('old_password', '')
    new_password = data.get('new_password', '')

    if not old_password:
        return error_response("原密码不能为空")
    if not new_password:
        return error_response("新密码不能为空")
    if len(new_password) < 6 or len(new_password) > 20:
        return error_response("新密码长度需在6-20个字符之间")
    if not user.check_password(old_password):
        return error_response("原密码错误")
    if old_password == new_password:
        return error_response("新密码不能与原密码相同")

    user.set_password(new_password)

    try:
        db.session.commit()
        return success_response(msg="密码修改成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"修改失败: {str(e)}")