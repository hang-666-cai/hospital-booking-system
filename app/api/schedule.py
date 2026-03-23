# ===== app/api/schedule.py =====

from datetime import date, timedelta
from flask import Blueprint, request
from app.models import Schedule, Doctor
from app.utils import success_response, error_response

schedule_bp = Blueprint('schedule', __name__)


@schedule_bp.route('', methods=['GET'])
def get_schedule_list():
    """
    查询排班信息
    GET /api/schedules?doctor_id=1&department_id=1&hospital_id=1&start_date=2024-01-15&end_date=2024-01-21
    """
    doctor_id = request.args.get('doctor_id', type=int)
    department_id = request.args.get('department_id', type=int)
    hospital_id = request.args.get('hospital_id', type=int)
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')

    query = Schedule.query.filter(Schedule.status == 1)

    # 按医生查询
    if doctor_id:
        query = query.filter(Schedule.doctor_id == doctor_id)

    # 按科室查询
    if department_id:
        query = query.join(Doctor).filter(Doctor.department_id == department_id)

    # 按医院查询
    if hospital_id:
        from app.models import Department
        query = query.join(Doctor).join(Department).filter(Department.hospital_id == hospital_id)

    # 日期范围（默认查未来7天）
    if start_date:
        try:
            start = date.fromisoformat(start_date)
        except ValueError:
            return error_response("start_date 格式错误，应为 YYYY-MM-DD")
    else:
        start = date.today()

    if end_date:
        try:
            end = date.fromisoformat(end_date)
        except ValueError:
            return error_response("end_date 格式错误，应为 YYYY-MM-DD")
    else:
        end = start + timedelta(days=7)

    query = query.filter(
        Schedule.work_date >= start,
        Schedule.work_date <= end
    )

    query = query.order_by(Schedule.work_date.asc(), Schedule.time_period.asc())

    schedules = query.all()

    return success_response(
        data=[s.to_dict() for s in schedules]
    )


@schedule_bp.route('/<int:schedule_id>', methods=['GET'])
def get_schedule_detail(schedule_id):
    """
    获取排班详情
    GET /api/schedules/1
    """
    schedule = Schedule.query.get(schedule_id)

    if not schedule:
        return error_response("排班不存在", code=404)

    return success_response(data=schedule.to_dict())