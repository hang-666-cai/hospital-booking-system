# ===== app/api/admin.py =====

import re
from datetime import date, time, datetime
from flask import Blueprint, request
from app import db
from app.models import User, Hospital, Department, Doctor, Schedule, Appointment
from app.utils import (
    success_response, error_response, admin_required,
    paginate_response, generate_token
)

admin_bp = Blueprint('admin', __name__)


# ==================== 管理员登录 ====================

@admin_bp.route('/login', methods=['POST'])
def admin_login():
    """
    管理员登录
    POST /api/admin/login
    Body: {"username": "admin", "password": "admin123"}
    """
    data = request.get_json()

    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    if not username or not password:
        return error_response("用户名和密码不能为空")

    user = User.query.filter_by(username=username, role='admin').first()

    if not user:
        return error_response("管理员账号不存在", code=401)
    if not user.check_password(password):
        return error_response("密码错误", code=401)

    token = generate_token(user.id, 'admin')

    return success_response(
        data={'token': token, 'user': user.to_dict()},
        msg="登录成功"
    )


# ==================== 医院管理 ====================

@admin_bp.route('/hospitals', methods=['GET'])
@admin_required
def admin_get_hospitals():
    """
    查询医院列表（管理端，含下线医院）
    GET /api/admin/hospitals?page=1&per_page=10&name=
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    name = request.args.get('name', '').strip()
    status = request.args.get('status', type=int)

    query = Hospital.query

    if name:
        query = query.filter(Hospital.name.like(f'%{name}%'))
    if status is not None:
        query = query.filter(Hospital.status == status)

    query = query.order_by(Hospital.id.asc())

    return paginate_response(query, page, per_page, lambda h: h.to_dict())


@admin_bp.route('/hospitals', methods=['POST'])
@admin_required
def admin_add_hospital():
    """
    添加医院
    POST /api/admin/hospitals
    Body: {
        "name": "北京协和医院",
        "level": "三甲",
        "address": "北京市东城区帅府园1号",
        "phone": "010-69156114",
        "description": "..."
    }
    """
    data = request.get_json()

    name = data.get('name', '').strip()
    if not name:
        return error_response("医院名称不能为空")

    if Hospital.query.filter_by(name=name).first():
        return error_response("医院名称已存在")

    hospital = Hospital(
        name=name,
        level=data.get('level', ''),
        address=data.get('address', ''),
        phone=data.get('phone', ''),
        description=data.get('description', ''),
        logo_url=data.get('logo_url', ''),
        status=data.get('status', 1)
    )

    try:
        db.session.add(hospital)
        db.session.commit()
        return success_response(data=hospital.to_dict(), msg="添加成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"添加失败: {str(e)}")


@admin_bp.route('/hospitals/<int:hospital_id>', methods=['PUT'])
@admin_required
def admin_update_hospital(hospital_id):
    """
    修改医院
    PUT /api/admin/hospitals/1
    """
    hospital = Hospital.query.get(hospital_id)
    if not hospital:
        return error_response("医院不存在", code=404)

    data = request.get_json()

    if 'name' in data:
        name = data['name'].strip()
        if not name:
            return error_response("医院名称不能为空")
        existing = Hospital.query.filter(
            Hospital.name == name, Hospital.id != hospital_id
        ).first()
        if existing:
            return error_response("医院名称已存在")
        hospital.name = name

    if 'level' in data:
        hospital.level = data['level']
    if 'address' in data:
        hospital.address = data['address']
    if 'phone' in data:
        hospital.phone = data['phone']
    if 'description' in data:
        hospital.description = data['description']
    if 'logo_url' in data:
        hospital.logo_url = data['logo_url']
    if 'status' in data:
        hospital.status = data['status']

    try:
        db.session.commit()
        return success_response(data=hospital.to_dict(), msg="修改成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"修改失败: {str(e)}")


@admin_bp.route('/hospitals/<int:hospital_id>', methods=['DELETE'])
@admin_required
def admin_delete_hospital(hospital_id):
    """
    删除医院
    DELETE /api/admin/hospitals/1
    """
    hospital = Hospital.query.get(hospital_id)
    if not hospital:
        return error_response("医院不存在", code=404)

    # 检查是否有关联数据
    dept_count = Department.query.filter_by(hospital_id=hospital_id).count()
    if dept_count > 0:
        return error_response(f"该医院下有 {dept_count} 个科室，请先删除科室")

    try:
        db.session.delete(hospital)
        db.session.commit()
        return success_response(msg="删除成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"删除失败: {str(e)}")


# ==================== 科室管理 ====================

@admin_bp.route('/departments', methods=['GET'])
@admin_required
def admin_get_departments():
    """查询科室列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    hospital_id = request.args.get('hospital_id', type=int)
    name = request.args.get('name', '').strip()

    query = Department.query
    if hospital_id:
        query = query.filter(Department.hospital_id == hospital_id)
    if name:
        query = query.filter(Department.name.like(f'%{name}%'))

    query = query.order_by(Department.hospital_id.asc(), Department.sort_order.asc())

    return paginate_response(query, page, per_page, lambda d: d.to_dict())


@admin_bp.route('/departments', methods=['POST'])
@admin_required
def admin_add_department():
    """
    添加科室
    POST /api/admin/departments
    Body: {"hospital_id": 1, "name": "内科", "description": "...", "sort_order": 1}
    """
    data = request.get_json()

    hospital_id = data.get('hospital_id')
    name = data.get('name', '').strip()

    if not hospital_id:
        return error_response("所属医院不能为空")
    if not name:
        return error_response("科室名称不能为空")

    if not Hospital.query.get(hospital_id):
        return error_response("所属医院不存在")

    existing = Department.query.filter_by(hospital_id=hospital_id, name=name).first()
    if existing:
        return error_response("该医院已有同名科室")

    dept = Department(
        hospital_id=hospital_id,
        name=name,
        description=data.get('description', ''),
        sort_order=data.get('sort_order', 0),
        status=data.get('status', 1)
    )

    try:
        db.session.add(dept)
        db.session.commit()
        return success_response(data=dept.to_dict(), msg="添加成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"添加失败: {str(e)}")


@admin_bp.route('/departments/<int:dept_id>', methods=['PUT'])
@admin_required
def admin_update_department(dept_id):
    """修改科室"""
    dept = Department.query.get(dept_id)
    if not dept:
        return error_response("科室不存在", code=404)

    data = request.get_json()

    if 'name' in data:
        name = data['name'].strip()
        if not name:
            return error_response("科室名称不能为空")
        existing = Department.query.filter(
            Department.hospital_id == dept.hospital_id,
            Department.name == name,
            Department.id != dept_id
        ).first()
        if existing:
            return error_response("同医院已有同名科室")
        dept.name = name
    if 'description' in data:
        dept.description = data['description']
    if 'sort_order' in data:
        dept.sort_order = data['sort_order']
    if 'status' in data:
        dept.status = data['status']

    try:
        db.session.commit()
        return success_response(data=dept.to_dict(), msg="修改成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"修改失败: {str(e)}")


@admin_bp.route('/departments/<int:dept_id>', methods=['DELETE'])
@admin_required
def admin_delete_department(dept_id):
    """删除科室"""
    dept = Department.query.get(dept_id)
    if not dept:
        return error_response("科室不存在", code=404)

    doctor_count = Doctor.query.filter_by(department_id=dept_id).count()
    if doctor_count > 0:
        return error_response(f"该科室下有 {doctor_count} 位医生，请先删除医生")

    try:
        db.session.delete(dept)
        db.session.commit()
        return success_response(msg="删除成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"删除失败: {str(e)}")


# ==================== 医生管理 ====================

@admin_bp.route('/doctors', methods=['GET'])
@admin_required
def admin_get_doctors():
    """查询医生列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    department_id = request.args.get('department_id', type=int)
    name = request.args.get('name', '').strip()
    title = request.args.get('title', '').strip()

    query = Doctor.query
    if department_id:
        query = query.filter(Doctor.department_id == department_id)
    if name:
        query = query.filter(Doctor.name.like(f'%{name}%'))
    if title:
        query = query.filter(Doctor.title == title)

    query = query.order_by(Doctor.id.asc())

    return paginate_response(query, page, per_page, lambda d: d.to_dict())


@admin_bp.route('/doctors', methods=['POST'])
@admin_required
def admin_add_doctor():
    """
    添加医生
    POST /api/admin/doctors
    Body: {
        "department_id": 1,
        "name": "李医生",
        "title": "主任医师",
        "specialty": "心血管疾病",
        "introduction": "从业20年...",
        "consultation_fee": 50.00
    }
    """
    data = request.get_json()

    department_id = data.get('department_id')
    name = data.get('name', '').strip()

    if not department_id:
        return error_response("所属科室不能为空")
    if not name:
        return error_response("医生姓名不能为空")
    if not Department.query.get(department_id):
        return error_response("所属科室不存在")

    consultation_fee = data.get('consultation_fee', 0)
    try:
        consultation_fee = float(consultation_fee)
        if consultation_fee < 0:
            return error_response("挂号费不能为负数")
    except (TypeError, ValueError):
        return error_response("挂号费格式错误")

    doctor = Doctor(
        department_id=department_id,
        name=name,
        title=data.get('title', ''),
        specialty=data.get('specialty', ''),
        introduction=data.get('introduction', ''),
        avatar_url=data.get('avatar_url', ''),
        consultation_fee=consultation_fee,
        status=data.get('status', 1)
    )

    try:
        db.session.add(doctor)
        db.session.commit()
        return success_response(data=doctor.to_dict(), msg="添加成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"添加失败: {str(e)}")


@admin_bp.route('/doctors/<int:doctor_id>', methods=['PUT'])
@admin_required
def admin_update_doctor(doctor_id):
    """修改医生"""
    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return error_response("医生不存在", code=404)

    data = request.get_json()

    if 'name' in data:
        name = data['name'].strip()
        if not name:
            return error_response("医生姓名不能为空")
        doctor.name = name
    if 'department_id' in data:
        if not Department.query.get(data['department_id']):
            return error_response("科室不存在")
        doctor.department_id = data['department_id']
    if 'title' in data:
        doctor.title = data['title']
    if 'specialty' in data:
        doctor.specialty = data['specialty']
    if 'introduction' in data:
        doctor.introduction = data['introduction']
    if 'avatar_url' in data:
        doctor.avatar_url = data['avatar_url']
    if 'consultation_fee' in data:
        try:
            fee = float(data['consultation_fee'])
            if fee < 0:
                return error_response("挂号费不能为负数")
            doctor.consultation_fee = fee
        except (TypeError, ValueError):
            return error_response("挂号费格式错误")
    if 'status' in data:
        doctor.status = data['status']

    try:
        db.session.commit()
        return success_response(data=doctor.to_dict(), msg="修改成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"修改失败: {str(e)}")


@admin_bp.route('/doctors/<int:doctor_id>', methods=['DELETE'])
@admin_required
def admin_delete_doctor(doctor_id):
    """删除医生"""
    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return error_response("医生不存在", code=404)

    schedule_count = Schedule.query.filter_by(doctor_id=doctor_id).count()
    if schedule_count > 0:
        return error_response(f"该医生有 {schedule_count} 条排班记录，请先删除排班")

    try:
        db.session.delete(doctor)
        db.session.commit()
        return success_response(msg="删除成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"删除失败: {str(e)}")


# ==================== 排班管理 ====================

@admin_bp.route('/schedules', methods=['GET'])
@admin_required
def admin_get_schedules():
    """
    查询排班列表
    GET /api/admin/schedules?doctor_id=1&start_date=2024-01-15&end_date=2024-01-21
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    doctor_id = request.args.get('doctor_id', type=int)
    department_id = request.args.get('department_id', type=int)
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')

    query = Schedule.query

    if doctor_id:
        query = query.filter(Schedule.doctor_id == doctor_id)
    if department_id:
        query = query.join(Doctor).filter(Doctor.department_id == department_id)
    if start_date:
        try:
            query = query.filter(Schedule.work_date >= date.fromisoformat(start_date))
        except ValueError:
            return error_response("start_date 格式错误")
    if end_date:
        try:
            query = query.filter(Schedule.work_date <= date.fromisoformat(end_date))
        except ValueError:
            return error_response("end_date 格式错误")

    query = query.order_by(Schedule.work_date.asc(), Schedule.time_period.asc())

    return paginate_response(query, page, per_page, lambda s: s.to_dict())


@admin_bp.route('/schedules', methods=['POST'])
@admin_required
def admin_add_schedule():
    """
    添加排班
    POST /api/admin/schedules
    Body: {
        "doctor_id": 1,
        "work_date": "2024-01-15",
        "time_period": "morning",
        "total_slots": 20,
        "start_time": "08:00",
        "end_time": "12:00"
    }
    """
    data = request.get_json()

    doctor_id = data.get('doctor_id')
    work_date_str = data.get('work_date', '')
    time_period = data.get('time_period', '')
    total_slots = data.get('total_slots', 10)

    # 参数校验
    if not doctor_id:
        return error_response("医生ID不能为空")
    if not work_date_str:
        return error_response("排班日期不能为空")
    if time_period not in ['morning', 'afternoon']:
        return error_response("时段只能是 morning(上午) 或 afternoon(下午)")

    if not Doctor.query.get(doctor_id):
        return error_response("医生不存在")

    try:
        work_date = date.fromisoformat(work_date_str)
    except ValueError:
        return error_response("日期格式错误，应为 YYYY-MM-DD")

    if work_date < date.today():
        return error_response("不能添加过去日期的排班")

    try:
        total_slots = int(total_slots)
        if total_slots <= 0:
            return error_response("号源数必须大于0")
        if total_slots > 200:
            return error_response("号源数不能超过200")
    except (TypeError, ValueError):
        return error_response("号源数格式错误")

    # 检查重复排班
    existing = Schedule.query.filter_by(
        doctor_id=doctor_id,
        work_date=work_date,
        time_period=time_period
    ).first()

    if existing:
        return error_response("该医生在此日期此时段已有排班")

    # 解析时间
    start_time = None
    end_time = None
    if data.get('start_time'):
        try:
            parts = data['start_time'].split(':')
            start_time = time(int(parts[0]), int(parts[1]))
        except (ValueError, IndexError):
            return error_response("start_time 格式错误，应为 HH:MM")
    if data.get('end_time'):
        try:
            parts = data['end_time'].split(':')
            end_time = time(int(parts[0]), int(parts[1]))
        except (ValueError, IndexError):
            return error_response("end_time 格式错误，应为 HH:MM")

    schedule = Schedule(
        doctor_id=doctor_id,
        work_date=work_date,
        time_period=time_period,
        total_slots=total_slots,
        booked_slots=0,
        start_time=start_time,
        end_time=end_time,
        status=1
    )

    try:
        db.session.add(schedule)
        db.session.commit()
        return success_response(data=schedule.to_dict(), msg="添加成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"添加失败: {str(e)}")


@admin_bp.route('/schedules/<int:schedule_id>', methods=['PUT'])
@admin_required
def admin_update_schedule(schedule_id):
    """修改排班"""
    schedule = Schedule.query.get(schedule_id)
    if not schedule:
        return error_response("排班不存在", code=404)

    data = request.get_json()

    if 'total_slots' in data:
        try:
            new_total = int(data['total_slots'])
            if new_total <= 0:
                return error_response("号源数必须大于0")
            if new_total < schedule.booked_slots:
                return error_response(
                    f"号源数不能少于已预约数({schedule.booked_slots})"
                )
            schedule.total_slots = new_total
        except (TypeError, ValueError):
            return error_response("号源数格式错误")

    if 'status' in data:
        if data['status'] == 0 and schedule.booked_slots > 0:
            return error_response("该排班已有预约，不能停诊")
        schedule.status = data['status']

    if 'start_time' in data and data['start_time']:
        try:
            parts = data['start_time'].split(':')
            schedule.start_time = time(int(parts[0]), int(parts[1]))
        except (ValueError, IndexError):
            return error_response("start_time 格式错误")

    if 'end_time' in data and data['end_time']:
        try:
            parts = data['end_time'].split(':')
            schedule.end_time = time(int(parts[0]), int(parts[1]))
        except (ValueError, IndexError):
            return error_response("end_time 格式错误")

    try:
        db.session.commit()
        return success_response(data=schedule.to_dict(), msg="修改成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"修改失败: {str(e)}")


@admin_bp.route('/schedules/<int:schedule_id>', methods=['DELETE'])
@admin_required
def admin_delete_schedule(schedule_id):
    """删除排班"""
    schedule = Schedule.query.get(schedule_id)
    if not schedule:
        return error_response("排班不存在", code=404)

    if schedule.booked_slots > 0:
        return error_response(
            f"该排班已有 {schedule.booked_slots} 个预约，不能删除"
        )

    try:
        db.session.delete(schedule)
        db.session.commit()
        return success_response(msg="删除成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"删除失败: {str(e)}")


# ==================== 订单管理 ====================

@admin_bp.route('/appointments', methods=['GET'])
@admin_required
def admin_get_appointments():
    """
    查询所有预约订单
    GET /api/admin/appointments?page=1&status=0&patient_name=张&doctor_id=1&date=2024-01-15
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    status = request.args.get('status', type=int)
    patient_name = request.args.get('patient_name', '').strip()
    doctor_id = request.args.get('doctor_id', type=int)
    order_no = request.args.get('order_no', '').strip()
    appointment_date = request.args.get('date', '').strip()

    query = Appointment.query

    if status is not None:
        query = query.filter(Appointment.status == status)
    if patient_name:
        query = query.filter(Appointment.patient_name.like(f'%{patient_name}%'))
    if doctor_id:
        query = query.filter(Appointment.doctor_id == doctor_id)
    if order_no:
        query = query.filter(Appointment.order_no.like(f'%{order_no}%'))
    if appointment_date:
        try:
            query = query.filter(Appointment.appointment_date == date.fromisoformat(appointment_date))
        except ValueError:
            return error_response("日期格式错误")

    query = query.order_by(Appointment.created_at.desc())

    return paginate_response(query, page, per_page, lambda a: a.to_dict())


@admin_bp.route('/appointments/<int:appointment_id>/status', methods=['PUT'])
@admin_required
def admin_update_appointment_status(appointment_id):
    """
    修改预约状态（管理员）
    PUT /api/admin/appointments/1/status
    Body: {"status": 1}  # 0待就诊 1已就诊 2已取消 3已过期
    """
    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        return error_response("预约不存在", code=404)

    data = request.get_json()
    new_status = data.get('status')

    if new_status not in [0, 1, 2, 3]:
        return error_response("状态值无效，可选: 0待就诊 1已就诊 2已取消 3已过期")

    old_status = appointment.status

    # 取消时释放号源
    if new_status == 2 and old_status == 0:
        schedule = Schedule.query.get(appointment.schedule_id)
        if schedule and schedule.booked_slots > 0:
            schedule.booked_slots -= 1

    appointment.status = new_status

    if new_status == 2:
        appointment.cancel_reason = data.get('cancel_reason', '管理员取消')

    try:
        db.session.commit()
        return success_response(data=appointment.to_dict(), msg="状态更新成功")
    except Exception as e:
        db.session.rollback()
        return error_response(f"更新失败: {str(e)}")


# ==================== 数据统计 ====================

@admin_bp.route('/statistics/overview', methods=['GET'])
@admin_required
def admin_statistics_overview():
    """
    数据统计概览
    GET /api/admin/statistics/overview
    """
    today = date.today()

    # 今日预约数
    today_appointments = Appointment.query.filter(
        Appointment.appointment_date == today
    ).count()

    # 今日新增预约
    today_new = Appointment.query.filter(
        db.func.date(Appointment.created_at) == today
    ).count()

    # 总预约数
    total_appointments = Appointment.query.count()

    # 各状态统计
    status_stats = db.session.query(
        Appointment.status,
        db.func.count(Appointment.id)
    ).group_by(Appointment.status).all()

    status_data = {
        Appointment.STATUS_MAP.get(status, '未知'): count
        for status, count in status_stats
    }

    # 总用户数
    total_users = User.query.filter_by(role='user').count()

    # 总医生数
    total_doctors = Doctor.query.count()

    # 总医院数
    total_hospitals = Hospital.query.count()

    return success_response(data={
        'today_appointments': today_appointments,
        'today_new_appointments': today_new,
        'total_appointments': total_appointments,
        'status_statistics': status_data,
        'total_users': total_users,
        'total_doctors': total_doctors,
        'total_hospitals': total_hospitals,
    })


@admin_bp.route('/statistics/daily', methods=['GET'])
@admin_required
def admin_statistics_daily():
    """
    每日预约统计（最近7天）
    GET /api/admin/statistics/daily?days=7
    """
    days = request.args.get('days', 7, type=int)
    days = min(days, 30)

    today = date.today()
    start_date = today - __import__('datetime').timedelta(days=days - 1)

    daily_stats = db.session.query(
        Appointment.appointment_date,
        db.func.count(Appointment.id)
    ).filter(
        Appointment.appointment_date >= start_date,
        Appointment.appointment_date <= today
    ).group_by(
        Appointment.appointment_date
    ).order_by(
        Appointment.appointment_date.asc()
    ).all()

    result = [
        {
            'date': d.strftime('%Y-%m-%d'),
            'count': c
        }
        for d, c in daily_stats
    ]

    return success_response(data=result)


# ==================== 用户管理 ====================

@admin_bp.route('/users', methods=['GET'])
@admin_required
def admin_get_users():
    """查询用户列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    username = request.args.get('username', '').strip()
    phone = request.args.get('phone', '').strip()
    status = request.args.get('status', type=int)

    query = User.query

    if username:
        query = query.filter(User.username.like(f'%{username}%'))
    if phone:
        query = query.filter(User.phone.like(f'%{phone}%'))
    if status is not None:
        query = query.filter(User.status == status)

    query = query.order_by(User.id.asc())

    return paginate_response(query, page, per_page, lambda u: u.to_dict())


@admin_bp.route('/users/<int:user_id>/status', methods=['PUT'])
@admin_required
def admin_update_user_status(user_id):
    """
    启用/禁用用户
    PUT /api/admin/users/1/status
    Body: {"status": 0}  # 0禁用 1正常
    """
    user = User.query.get(user_id)
    if not user:
        return error_response("用户不存在", code=404)

    if user.role == 'admin':
        return error_response("不能修改管理员状态")

    data = request.get_json()
    new_status = data.get('status')

    if new_status not in [0, 1]:
        return error_response("状态值无效")

    user.status = new_status

    try:
        db.session.commit()
        status_text = "启用" if new_status == 1 else "禁用"
        return success_response(msg=f"用户已{status_text}")
    except Exception as e:
        db.session.rollback()
        return error_response(f"操作失败: {str(e)}")