# ===== init_perf_data.py =====
"""
性能测试数据准备脚本
创建100个测试用户 + 确保有足够的排班号源
"""

from datetime import date, time, timedelta
from app import create_app, db
from app.models import User, Schedule, Doctor

app = create_app('development')


def init_performance_data():
    with app.app_context():

        # ===== 1. 创建100个压测用户 =====
        print("创建压测用户...")
        created_count = 0
        for i in range(1, 101):
            username = f"perf_user_{i:03d}"
            phone = f"139{i:08d}"

            # 跳过已存在的
            if User.query.filter_by(username=username).first():
                continue

            user = User(
                username=username,
                phone=phone,
                real_name=f"压测用户{i}",
                role='user',
                status=1
            )
            user.set_password('123456')
            db.session.add(user)
            created_count += 1

        db.session.commit()
        print(f"创建了 {created_count} 个压测用户")

        # ===== 2. 确保未来排班有足够号源 =====
        print("调整排班号源...")
        tomorrow = date.today() + timedelta(days=1)
        future_schedules = Schedule.query.filter(
            Schedule.work_date >= tomorrow,
            Schedule.status == 1
        ).all()

        for schedule in future_schedules:
            # 把号源调大，够压测用
            if schedule.total_slots < 200:
                schedule.total_slots = 200
                schedule.booked_slots = 0

        db.session.commit()
        print(f"已调整 {len(future_schedules)} 条排班的号源为200")

        # ===== 3. 清理之前的压测预约数据 =====
        from app.models import Appointment
        deleted = Appointment.query.filter(
            Appointment.patient_name.like('压测%')
        ).delete(synchronize_session=False)
        db.session.commit()
        print(f"清理了 {deleted} 条旧压测预约数据")

        # ===== 4. 打印压测信息 =====
        user_count = User.query.filter(User.username.like('perf_user_%')).count()
        schedule_count = Schedule.query.filter(
            Schedule.work_date >= tomorrow,
            Schedule.status == 1
        ).count()

        print(f"""
========================================
性能测试数据准备完成！
├── 压测用户: {user_count} 个
│   账号格式: perf_user_001 ~ perf_user_100
│   统一密码: 123456
├── 可用排班: {schedule_count} 条
│   号源数: 每个排班200个号
└── 旧数据已清理
========================================
        """)


if __name__ == '__main__':
    init_performance_data()