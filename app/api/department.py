# ===== app/api/department.py =====

from flask import Blueprint, request
from app.models import Department
from app.utils import success_response, error_response

department_bp = Blueprint('department', __name__)


@department_bp.route('', methods=['GET'])
def get_department_list():
    """
    获取科室列表
    GET /api/departments?hospital_id=1
    """
    hospital_id = request.args.get('hospital_id', type=int)

    if not hospital_id:
        return error_response("hospital_id 不能为空")

    departments = Department.query.filter_by(
        hospital_id=hospital_id,
        status=1
    ).order_by(Department.sort_order.asc()).all()

    return success_response(
        data=[dept.to_dict() for dept in departments]
    )


@department_bp.route('/<int:dept_id>', methods=['GET'])
def get_department_detail(dept_id):
    """
    获取科室详情（含医生列表）
    GET /api/departments/1
    """
    dept = Department.query.get(dept_id)

    if not dept:
        return error_response("科室不存在", code=404)

    data = dept.to_dict()
    data['doctors'] = [
        doc.to_dict() for doc in dept.doctors.filter_by(status=1).all()
    ]

    return success_response(data=data)