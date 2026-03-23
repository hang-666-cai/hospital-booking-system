# ===== app/api/__init__.py =====

def register_blueprints(app):
    """注册所有蓝图"""
    from app.api.auth import auth_bp
    from app.api.hospital import hospital_bp
    from app.api.department import department_bp
    from app.api.doctor import doctor_bp
    from app.api.schedule import schedule_bp
    from app.api.appointment import appointment_bp
    from app.api.admin import admin_bp

    # 用户端接口 - /api 前缀
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(hospital_bp, url_prefix='/api/hospitals')
    app.register_blueprint(department_bp, url_prefix='/api/departments')
    app.register_blueprint(doctor_bp, url_prefix='/api/doctors')
    app.register_blueprint(schedule_bp, url_prefix='/api/schedules')
    app.register_blueprint(appointment_bp, url_prefix='/api/appointments')

    # 管理端接口 - /api/admin 前缀
    app.register_blueprint(admin_bp, url_prefix='/api/admin')