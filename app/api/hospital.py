# ===== app/api/hospital.py =====

from flask import Blueprint, request
from app.models import Hospital
from app.utils import success_response, error_response, paginate_response

hospital_bp = Blueprint('hospital', __name__)


@hospital_bp.route('', methods=['GET'])
def get_hospital_list():
    """
    获取医院列表（支持搜索和分页）
    GET /api/hospitals?page=1&per_page=10&name=人民&level=三甲
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    name = request.args.get('name', '').strip()
    level = request.args.get('level', '').strip()

    # 限制每页最大数量
    per_page = min(per_page, 100)

    query = Hospital.query.filter(Hospital.status == 1)

    if name:
        query = query.filter(Hospital.name.like(f'%{name}%'))
    if level:
        query = query.filter(Hospital.level == level)

    query = query.order_by(Hospital.id.asc())

    return paginate_response(query, page, per_page, lambda h: h.to_dict())


@hospital_bp.route('/<int:hospital_id>', methods=['GET'])
def get_hospital_detail(hospital_id):
    """
    获取医院详情
    GET /api/hospitals/1
    """
    hospital = Hospital.query.get(hospital_id)

    if not hospital:
        return error_response("医院不存在", code=404)

    data = hospital.to_dict()
    # 附带科室列表
    data['departments'] = [
        dept.to_dict() for dept in hospital.departments.filter_by(status=1).all()
    ]

    return success_response(data=data)