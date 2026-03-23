# ===== app/models.py =====

from datetime import datetime, date, time
from werkzeug.security import generate_password_hash, check_password_hash
from app import db


class User(db.Model):
    """用户表"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False, comment='用户名')
    password_hash = db.Column(db.String(256), nullable=False, comment='密码哈希')
    real_name = db.Column(db.String(50), comment='真实姓名')
    phone = db.Column(db.String(20), unique=True, nullable=False, comment='手机号')
    id_card = db.Column(db.String(18), comment='身份证号')
    gender = db.Column(db.SmallInteger, default=0, comment='性别: 0未知 1男 2女')
    role = db.Column(db.String(20), default='user', comment='角色: user/admin')
    status = db.Column(db.SmallInteger, default=1, comment='状态: 0禁用 1正常')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')

    # 关联
    appointments = db.relationship('Appointment', backref='user', lazy='dynamic')

    def set_password(self, password):
        """设置密码（加密存储）"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """转字典（不包含密码）"""
        return {
            'id': self.id,
            'username': self.username,
            'real_name': self.real_name,
            'phone': self.phone,
            'id_card': self.id_card,
            'gender': self.gender,
            'role': self.role,
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
        }


class Hospital(db.Model):
    """医院表"""
    __tablename__ = 'hospitals'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False, comment='医院名称')
    level = db.Column(db.String(20), comment='医院等级: 三甲/三乙/二甲')
    address = db.Column(db.String(200), comment='地址')
    phone = db.Column(db.String(20), comment='联系电话')
    description = db.Column(db.Text, comment='简介')
    logo_url = db.Column(db.String(500), comment='Logo图片URL')
    status = db.Column(db.SmallInteger, default=1, comment='状态: 0下线 1上线')
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    # 关联
    departments = db.relationship('Department', backref='hospital', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'level': self.level,
            'address': self.address,
            'phone': self.phone,
            'description': self.description,
            'logo_url': self.logo_url,
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
        }


class Department(db.Model):
    """科室表"""
    __tablename__ = 'departments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    hospital_id = db.Column(db.Integer, db.ForeignKey('hospitals.id'), nullable=False, comment='所属医院')
    name = db.Column(db.String(50), nullable=False, comment='科室名称')
    description = db.Column(db.String(500), comment='科室简介')
    sort_order = db.Column(db.Integer, default=0, comment='排序')
    status = db.Column(db.SmallInteger, default=1, comment='状态: 0禁用 1正常')
    created_at = db.Column(db.DateTime, default=datetime.now)

    # 关联
    doctors = db.relationship('Doctor', backref='department', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'hospital_id': self.hospital_id,
            'hospital_name': self.hospital.name if self.hospital else None,
            'name': self.name,
            'description': self.description,
            'sort_order': self.sort_order,
            'status': self.status,
        }


class Doctor(db.Model):
    """医生表"""
    __tablename__ = 'doctors'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False, comment='所属科室')
    name = db.Column(db.String(50), nullable=False, comment='医生姓名')
    title = db.Column(db.String(50), comment='职称: 主任医师/副主任医师/主治医师/住院医师')
    specialty = db.Column(db.String(200), comment='擅长领域')
    introduction = db.Column(db.Text, comment='个人简介')
    avatar_url = db.Column(db.String(500), comment='头像URL')
    consultation_fee = db.Column(db.Numeric(10, 2), default=0.00, comment='挂号费(元)')
    status = db.Column(db.SmallInteger, default=1, comment='状态: 0停诊 1正常')
    created_at = db.Column(db.DateTime, default=datetime.now)

    # 关联
    schedules = db.relationship('Schedule', backref='doctor', lazy='dynamic')

    def to_dict(self):
        dept = self.department
        return {
            'id': self.id,
            'department_id': self.department_id,
            'department_name': dept.name if dept else None,
            'hospital_name': dept.hospital.name if dept and dept.hospital else None,
            'name': self.name,
            'title': self.title,
            'specialty': self.specialty,
            'introduction': self.introduction,
            'avatar_url': self.avatar_url,
            'consultation_fee': float(self.consultation_fee) if self.consultation_fee else 0,
            'status': self.status,
        }


class Schedule(db.Model):
    """排班表"""
    __tablename__ = 'schedules'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id'), nullable=False, comment='医生ID')
    work_date = db.Column(db.Date, nullable=False, comment='排班日期')
    time_period = db.Column(db.String(10), nullable=False, comment='时段: morning/afternoon')
    total_slots = db.Column(db.Integer, nullable=False, default=10, comment='总号源数')
    booked_slots = db.Column(db.Integer, default=0, comment='已预约数')
    start_time = db.Column(db.Time, comment='开始时间')
    end_time = db.Column(db.Time, comment='结束时间')
    status = db.Column(db.SmallInteger, default=1, comment='状态: 0停诊 1正常')
    created_at = db.Column(db.DateTime, default=datetime.now)

    # 联合唯一约束：同一医生同一天同一时段只能有一条排班
    __table_args__ = (
        db.UniqueConstraint('doctor_id', 'work_date', 'time_period', name='uq_doctor_date_period'),
    )

    @property
    def available_slots(self):
        """剩余号源"""
        return self.total_slots - self.booked_slots

    def to_dict(self):
        doctor = self.doctor
        return {
            'id': self.id,
            'doctor_id': self.doctor_id,
            'doctor_name': doctor.name if doctor else None,
            'doctor_title': doctor.title if doctor else None,
            'department_name': doctor.department.name if doctor and doctor.department else None,
            'hospital_name': doctor.department.hospital.name if doctor and doctor.department and doctor.department.hospital else None,
            'consultation_fee': float(doctor.consultation_fee) if doctor and doctor.consultation_fee else 0,
            'work_date': self.work_date.strftime('%Y-%m-%d') if self.work_date else None,
            'time_period': self.time_period,
            'time_period_text': '上午' if self.time_period == 'morning' else '下午',
            'total_slots': self.total_slots,
            'booked_slots': self.booked_slots,
            'available_slots': self.available_slots,
            'start_time': self.start_time.strftime('%H:%M') if self.start_time else None,
            'end_time': self.end_time.strftime('%H:%M') if self.end_time else None,
            'status': self.status,
        }


class Appointment(db.Model):
    """预约挂号表"""
    __tablename__ = 'appointments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    order_no = db.Column(db.String(32), unique=True, nullable=False, comment='订单号')
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='患者ID')
    schedule_id = db.Column(db.Integer, db.ForeignKey('schedules.id'), nullable=False, comment='排班ID')
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id'), nullable=False, comment='医生ID')
    patient_name = db.Column(db.String(50), nullable=False, comment='就诊人姓名')
    patient_phone = db.Column(db.String(20), nullable=False, comment='就诊人手机号')
    patient_id_card = db.Column(db.String(18), comment='就诊人身份证')
    appointment_date = db.Column(db.Date, nullable=False, comment='预约日期')
    time_period = db.Column(db.String(10), nullable=False, comment='时段')
    status = db.Column(db.SmallInteger, default=0, comment='状态: 0待就诊 1已就诊 2已取消 3已过期')
    amount = db.Column(db.Numeric(10, 2), default=0.00, comment='挂号费')
    cancel_reason = db.Column(db.String(200), comment='取消原因')
    remark = db.Column(db.String(500), comment='备注')
    created_at = db.Column(db.DateTime, default=datetime.now, comment='预约时间')
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    # 关联
    schedule = db.relationship('Schedule', backref='appointments')
    doctor = db.relationship('Doctor', backref='appointments')

    # 状态映射
    STATUS_MAP = {
        0: '待就诊',
        1: '已就诊',
        2: '已取消',
        3: '已过期'
    }

    def to_dict(self):
        doctor = self.doctor
        schedule = self.schedule
        return {
            'id': self.id,
            'order_no': self.order_no,
            'user_id': self.user_id,
            'schedule_id': self.schedule_id,
            'doctor_id': self.doctor_id,
            'doctor_name': doctor.name if doctor else None,
            'doctor_title': doctor.title if doctor else None,
            'department_name': doctor.department.name if doctor and doctor.department else None,
            'hospital_name': doctor.department.hospital.name if doctor and doctor.department and doctor.department.hospital else None,
            'patient_name': self.patient_name,
            'patient_phone': self.patient_phone,
            'patient_id_card': self.patient_id_card,
            'appointment_date': self.appointment_date.strftime('%Y-%m-%d') if self.appointment_date else None,
            'time_period': self.time_period,
            'time_period_text': '上午' if self.time_period == 'morning' else '下午',
            'status': self.status,
            'status_text': self.STATUS_MAP.get(self.status, '未知'),
            'amount': float(self.amount) if self.amount else 0,
            'cancel_reason': self.cancel_reason,
            'remark': self.remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
        }