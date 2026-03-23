# ===== app/api/doctor.py =====

from flask import Blueprint, request
from app.models import Doctor, Department
from app.utils import success_response, error_response, paginate_response

doctor_bp = Blueprint('doctor', __name__)


@doctor_bp.route('', methods=['GET'])
def get_doctor_list():
    """
    获取医生列表
    GET /api/doctors?department_id=1&name=张&title=主任医师&page=1&per_page=10
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    department_id = request.args.get('department_id', type=int)
    hospital_id = request.args.get('hospital_id', type=int)
    name = request.args.get('name', '').strip()
    title = request.args.get('title', '').strip()

    per_page = min(per_page, 100)

    query = Doctor.query.filter(Doctor.status == 1)

    if department_id:
        query = query.filter(Doctor.department_id == department_id)
    if hospital_id:
        query = query.join(Department).filter(Department.hospital_id == hospital_id)
    if name:
        query = query.filter(Doctor.name.like(f'%{name}%'))
    if title:
        query = query.filter(Doctor.title == title)

    query = query.order_by(Doctor.id.asc())

    return paginate_response(query, page, per_page, lambda d: d.to_dict())


@doctor_bp.route('/<int:doctor_id>', methods=['GET'])
def get_doctor_detail(doctor_id):
    """
    获取医生详情
    GET /api/doctors/1
    """
    doctor = Doctor.query.get(doctor_id)

    if not doctor:
        return error_response("医生不存在", code=404)

    return success_response(data=doctor.to_dict())