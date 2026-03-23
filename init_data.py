# ===== init_data.py =====

"""
初始化测试数据脚本
运行方式: python init_data.py
"""

from datetime import date, time, timedelta
from app import create_app, db
from app.models import User, Hospital, Department, Doctor, Schedule

app = create_app('development')


def init_data():
    with app.app_context():
        # 创建所有表
        db.create_all()

        # ===== 检查是否已有数据 =====
        if User.query.first():
            print("数据库已有数据，跳过初始化。如需重新初始化，请先清空数据库。")
            return

        print("开始初始化数据...")

        # ===== 1. 创建管理员 =====
        admin = User(
            username='admin',
            phone='13000000000',
            real_name='系统管理员',
            role='admin',
            status=1
        )
        admin.set_password('admin123')
        db.session.add(admin)

        # ===== 2. 创建测试用户 =====
        test_users = [
            {'username': 'zhangsan', 'phone': '13800138001', 'real_name': '张三',
             'id_card': '110101199001011234', 'gender': 1},
            {'username': 'lisi', 'phone': '13800138002', 'real_name': '李四',
             'id_card': '110101199202022345', 'gender': 2},
            {'username': 'wangwu', 'phone': '13800138003', 'real_name': '王五',
             'id_card': '110101199303033456', 'gender': 1},
        ]

        for u_data in test_users:
            user = User(
                username=u_data['username'],
                phone=u_data['phone'],
                real_name=u_data['real_name'],
                id_card=u_data['id_card'],
                gender=u_data['gender'],
                role='user',
                status=1
            )
            user.set_password('123456')
            db.session.add(user)

        # ===== 3. 创建医院 =====
        hospitals_data = [
            {
                'name': '北京协和医院',
                'level': '三甲',
                'address': '北京市东城区帅府园1号',
                'phone': '010-69156114',
                'description': '中国医学科学院北京协和医院是集医疗、教学、科研于一体的现代化综合三级甲等医院。'
            },
            {
                'name': '北京大学第一医院',
                'level': '三甲',
                'address': '北京市西城区西什库大街8号',
                'phone': '010-83572211',
                'description': '北京大学第一医院创建于1915年，是我国最早创办的国立医院。'
            },
            {
                'name': '朝阳区中心医院',
                'level': '三乙',
                'address': '北京市朝阳区工人体育场南路8号',
                'phone': '010-65935432',
                'description': '朝阳区中心医院是一所综合性医院。'
            },
        ]

        hospitals = []
        for h_data in hospitals_data:
            hospital = Hospital(**h_data, status=1)
            db.session.add(hospital)
            hospitals.append(hospital)

        db.session.flush()  # 获取 hospital.id

        # ===== 4. 创建科室 =====
        departments_data = [
            # 协和医院科室
            {'hospital': hospitals[0], 'name': '心内科', 'description': '心血管内科，诊治各种心血管疾病', 'sort_order': 1},
            {'hospital': hospitals[0], 'name': '呼吸内科', 'description': '呼吸系统疾病诊治', 'sort_order': 2},
            {'hospital': hospitals[0], 'name': '消化内科', 'description': '消化系统疾病诊治', 'sort_order': 3},
            {'hospital': hospitals[0], 'name': '骨科', 'description': '骨骼肌肉系统疾病诊治', 'sort_order': 4},
            {'hospital': hospitals[0], 'name': '神经内科', 'description': '神经系统疾病诊��', 'sort_order': 5},
            # 北大医院科室
            {'hospital': hospitals[1], 'name': '心内科', 'description': '心血管疾病诊疗', 'sort_order': 1},
            {'hospital': hospitals[1], 'name': '妇产科', 'description': '妇产科疾病诊疗', 'sort_order': 2},
            {'hospital': hospitals[1], 'name': '儿科', 'description': '儿童疾病诊疗', 'sort_order': 3},
            # 朝阳医院科室
            {'hospital': hospitals[2], 'name': '内科', 'description': '内科综合', 'sort_order': 1},
            {'hospital': hospitals[2], 'name': '外科', 'description': '外科综合', 'sort_order': 2},
        ]

        departments = []
        for d_data in departments_data:
            dept = Department(
                hospital_id=d_data['hospital'].id,
                name=d_data['name'],
                description=d_data['description'],
                sort_order=d_data['sort_order'],
                status=1
            )
            db.session.add(dept)
            departments.append(dept)

        db.session.flush()

        # ===== 5. 创建医生 =====
        doctors_data = [
            # 协和 - 心内科
            {'dept': departments[0], 'name': '张主任', 'title': '主任医师', 'specialty': '冠心病、高血压', 'fee': 100},
            {'dept': departments[0], 'name': '李副主任', 'title': '副主任医师', 'specialty': '心律失常、心力衰竭', 'fee': 80},
            {'dept': departments[0], 'name': '王医生', 'title': '主治医师', 'specialty': '心血管常见病', 'fee': 50},
            # 协和 - 呼吸内科
            {'dept': departments[1], 'name': '刘主任', 'title': '主任医师', 'specialty': '哮喘、慢阻肺', 'fee': 100},
            {'dept': departments[1], 'name': '赵医生', 'title': '主治医师', 'specialty': '肺炎、支气管炎', 'fee': 50},
            # 协和 - 消化内科
            {'dept': departments[2], 'name': '陈主任', 'title': '主任医师', 'specialty': '胃肠疾病', 'fee': 100},
            # 协和 - 骨科
            {'dept': departments[3], 'name': '孙主任', 'title': '主任医师', 'specialty': '关节置换', 'fee': 100},
            {'dept': departments[3], 'name': '周医生', 'title': '副主任医师', 'specialty': '脊柱外科', 'fee': 80},
            # 协和 - 神经内科
            {'dept': departments[4], 'name': '吴主任', 'title': '主任医师', 'specialty': '脑血管疾病', 'fee': 100},
            # 北大 - 心内科
            {'dept': departments[5], 'name': '郑教授', 'title': '主任医师', 'specialty': '介入治疗', 'fee': 120},
            # 北大 - 妇产科
            {'dept': departments[6], 'name': '钱主任', 'title': '主任医师', 'specialty': '高危妊娠', 'fee': 100},
            # 北大 - 儿科
            {'dept': departments[7], 'name': '许医生', 'title': '副主任医师', 'specialty': '小儿呼吸', 'fee': 60},
            # 朝阳 - 内科
            {'dept': departments[8], 'name': '何医生', 'title': '主治医师', 'specialty': '常见内科疾病', 'fee': 30},
            # 朝阳 - 外科
            {'dept': departments[9], 'name': '曹医生', 'title': '主治医师', 'specialty': '普通外科', 'fee': 30},
        ]

        doctors = []
        for doc_data in doctors_data:
            doctor = Doctor(
                department_id=doc_data['dept'].id,
                name=doc_data['name'],
                title=doc_data['title'],
                specialty=doc_data['specialty'],
                consultation_fee=doc_data['fee'],
                introduction=f"{doc_data['name']}，{doc_data['title']}，擅长{doc_data['specialty']}，从业多年经验丰富。",
                status=1
            )
            db.session.add(doctor)
            doctors.append(doctor)

        db.session.flush()

        # ===== 6. 创建排班（未来14天） =====
        print("创建排班数据（未来14天）...")

        today = date.today()
        time_slots = {
            'morning': (time(8, 0), time(12, 0)),
            'afternoon': (time(14, 0), time(17, 30)),
        }

        schedule_count = 0
        for doctor in doctors:
            for day_offset in range(1, 15):  # 未来14天
                work_date = today + timedelta(days=day_offset)

                # 周末排班概率低（只排上午）
                if work_date.weekday() >= 5:  # 周六日
                    periods = ['morning']
                else:
                    periods = ['morning', 'afternoon']

                for period in periods:
                    # 根据职称设置不同号源数
                    if doctor.title == '主任医师':
                        total_slots = 15
                    elif doctor.title == '副主任医师':
                        total_slots = 20
                    else:
                        total_slots = 30

                    start_t, end_t = time_slots[period]

                    schedule = Schedule(
                        doctor_id=doctor.id,
                        work_date=work_date,
                        time_period=period,
                        total_slots=total_slots,
                        booked_slots=0,
                        start_time=start_t,
                        end_time=end_t,
                        status=1
                    )
                    db.session.add(schedule)
                    schedule_count += 1

        # ===== 提交所有数据 =====
        try:
            db.session.commit()
            print(f"""
初始化完成！
- 管理员账号: admin / admin123
- 测试用户: zhangsan / 123456, lisi / 123456, wangwu / 123456
- 医院: {len(hospitals)} 家
- 科室: {len(departments)} 个
- 医生: {len(doctors)} 位
- 排班: {schedule_count} 条（未来14天）
            """)
        except Exception as e:
            db.session.rollback()
            print(f"初始化失败: {str(e)}")


if __name__ == '__main__':
    init_data()