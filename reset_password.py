# ===== reset_password.py（覆盖之前的版本） =====

from app import create_app, db
from app.models import User, Hospital, Department, Doctor, Schedule, Appointment

app = create_app('development')

with app.app_context():
    # 1. 重置密码
    for username, pwd in [('zhangsan', '123456'), ('lisi', '123456'),
                          ('wangwu', '123456'), ('admin', 'admin123')]:
        user = User.query.filter_by(username=username).first()
        if user:
            user.set_password(pwd)
            print(f"✅ {username} 密码已重置")

    # 2. 清理所有预约
    count = Appointment.query.delete()
    print(f"✅ 删除了 {count} 条预约记录")

    # 3. 重置排班号源
    Schedule.query.update({Schedule.booked_slots: 0})
    print("✅ 重置了所有排班号源")

    # 4. 删除测试创建的用户
    count = User.query.filter(
        User.username.like('auto_test%') |
        User.username.like('postman%')
    ).delete(synchronize_session=False)
    print(f"✅ 删除了 {count} 个测试用户")

    # 5. 删除测试创建的医院（及其关联的科室、医生、排班）
    test_hospitals = Hospital.query.filter(
        Hospital.name.like('%测试%') |
        Hospital.name.like('%链路%') |
        Hospital.name.like('%Postman%') |
        Hospital.name.like('%修改%')
    ).all()

    for h in test_hospitals:
        # 删除该医院下的排班
        for dept in h.departments.all():
            for doc in dept.doctors.all():
                Schedule.query.filter_by(doctor_id=doc.id).delete()
                db.session.delete(doc)
            db.session.delete(dept)
        db.session.delete(h)
    print(f"✅ 删除了 {len(test_hospitals)} 个测试医院及关联数据")

    # 6. 删除测试创建的医生
    Doctor.query.filter(
        Doctor.name.like('%测试%')
    ).delete(synchronize_session=False)

    # 7. 删除测试创建的科室
    Department.query.filter(
        Department.name.like('%测试%')
    ).delete(synchronize_session=False)

    db.session.commit()

    # 8. 打印当前数据状态
    print(f"\n当前数据库状态:")
    print(f"  用户: {User.query.count()} 个")
    print(f"  医院: {Hospital.query.count()} 个")
    print(f"  科室: {Department.query.count()} 个")
    print(f"  医生: {Doctor.query.count()} 个")
    print(f"  排班: {Schedule.query.count()} 条")
    print(f"  预约: {Appointment.query.count()} 条")
    print(f"\n🎉 数据库清理完成！")