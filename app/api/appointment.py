# ===== app/api/appointment.py =====

import uuid
from datetime import date, datetime, timedelta
from flask import Blueprint, request
from app import db
from app.models import Appointment, Schedule, Doctor, User
from app.utils import success_response, error_response, login_required, paginate_response

appointment_bp = Blueprint('appointment', __name__)


def generate_order_no():
    """生成订单号: 年月日时分秒 + 6位随机数"""
    now = datetime.now().strftime('%Y%m%d%H%M%S')
    random_part = uuid.uuid4().hex[:6].upper()
    return f"APT{now}{random_part}"


@appointment_bp.route('', methods=['POST'])
@login_required
def create_appointment():
    """
    预约挂号
    POST /api/appointments
    Headers: Authorization: Bearer <token>
    Body: {
        "schedule_id": 1,
        "patient_name": "张三",
        "patient_phone": "13800138000",
        "patient_id_card": "110101199001011234",   (可选)
        "remark": "头疼三天"                       (可选)
    }
    """
    data = request.get_json()

    if not data:
        return error_response("请求参数不能为空")

    schedule_id = data.get('schedule_id')
    patient_name = data.get('patient_name', '').strip()
    patient_phone = data.get('patient_phone', '').strip()
    patient_id_card = data.get('patient_id_card', '').strip()
    remark = data.get('remark', '').strip()

    # ===== 参数校验 =====
    if not schedule_id:
        return error_response("排班ID不能为空")
    if not patient_name:
        return error_response("就诊人姓名不能为空")
    if not patient_phone:
        return error_response("就诊人手机号不能为空")

    # ===== 查询排班信息 =====
    schedule = Schedule.query.get(schedule_id)

    if not schedule:
        return error_response("排班不存在", code=404)
    if schedule.status != 1:
        return error_response("该排班已停诊")
    if schedule.work_date < date.today():
        return error_response("不能预约过去的日期")

    # ===== 检查号源 =====
    if schedule.available_slots <= 0:
        return error_response("号源已满，请选择其他时段")

    # ===== 检查是否重复预约 =====
    existing = Appointment.query.filter(
        Appointment.user_id == request.user_id,
        Appointment.schedule_id == schedule_id,
        Appointment.status.in_([0, 1])  # 待就诊或已就诊
    ).first()

    if existing:
        return error_response("您已预约该时段，请勿重复预约")

    # 同一天同一科室不能重复预约
    doctor = Doctor.query.get(schedule.doctor_id)
    same_day_appointment = Appointment.query.join(Schedule).join(Doctor).filter(
        Appointment.user_id == request.user_id,
        Appointment.appointment_date == schedule.work_date,
        Doctor.department_id == doctor.department_id,
        Appointment.status == 0
    ).first()

    if same_day_appointment:
        return error_response("同一天同一科室只能预约一次")

    # ===== 创建预约 =====
    appointment = Appointment(
        order_no=generate_order_no(),
        user_id=request.user_id,
        schedule_id=schedule_id,
        doctor_id=schedule.doctor_id,
        patient_name=patient_name,
        patient_phone=patient_phone,
        patient_id_card=patient_id_card,
        appointment_date=schedule.work_date,
        time_period=schedule.time_period,
        amount=doctor.consultation_fee if doctor else 0,
        status=0,
        remark=remark
    )

    # 扣减号源
    schedule.booked_slots += 1

    try:
        db.session.add(appointment)
        db.session.commit()
        return success_response(
            data=appointment.to_dict(),
            msg="预约成功"
        )
    except Exception as e:
        db.session.rollback()
        return error_response(f"预约失败: {str(e)}", code=500)


@appointment_bp.route('', methods=['GET'])
@login_required
def get_my_appointments():
    """
    查看我的预约列表
    GET /api/appointments?page=1&per_page=10&status=0
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    status = request.args.get('status', type=int)

    per_page = min(per_page, 100)

    query = Appointment.query.filter(Appointment.user_id == request.user_id)

    if status is not None:
        query = query.filter(Appointment.status == status)

    query = query.order_by(Appointment.created_at.desc())

    return paginate_response(query, page, per_page, lambda a: a.to_dict())


@appointment_bp.route('/<int:appointment_id>', methods=['GET'])
@login_required
def get_appointment_detail(appointment_id):
    """
    查看预约详情
    GET /api/appointments/1
    """
    appointment = Appointment.query.get(appointment_id)

    if not appointment:
        return error_response("预约记录不存在", code=404)

    # 只能查看自己的预约（防止越权）
    if appointment.user_id != request.user_id and request.user_role != 'admin':
        return error_response("无权查看此预约记录", code=403)

    return success_response(data=appointment.to_dict())


@appointment_bp.route('/<int:appointment_id>/cancel', methods=['PUT'])
@login_required
def cancel_appointment(appointment_id):
    """
    取消预约
    PUT /api/appointments/1/cancel
    Body: {
        "cancel_reason": "临时有事"   (可选)
    }
    """
    appointment = Appointment.query.get(appointment_id)

    if not appointment:
        return error_response("预约记录不存在", code=404)

    # 只能取消自己的预约
    if appointment.user_id != request.user_id:
        return error_response("无权取消此预约", code=403)

    # 状态检查
    if appointment.status != 0:
        status_text = Appointment.STATUS_MAP.get(appointment.status, '未知')
        return error_response(f"当前状态为「{status_text}」，无法取消")

    # 时间检查：就诊日当天不能取消（可根据业务调整）
    if appointment.appointment_date <= date.today():
        return error_response("就诊当天及之后无法取消，请联系医院")

    # 获取取消原因
    data = request.get_json() or {}
    cancel_reason = data.get('cancel_reason', '用户主动取消')

    # 更新状态
    appointment.status = 2  # 已取消
    appointment.cancel_reason = cancel_reason

    # 释放号源
    schedule = Schedule.query.get(appointment.schedule_id)
    if schedule and schedule.booked_slots > 0:
        schedule.booked_slots -= 1

    try:
        db.session.commit()
        return success_response(msg="取消成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"取消失败: {str(e)}", code=500)