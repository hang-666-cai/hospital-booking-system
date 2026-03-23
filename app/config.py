# ===== app/config.py =====

import os


class Config:
    """基础配置"""
    # 密钥（用于 JWT 签名）
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'hospital-booking-secret-key-2024'

    # 数据库配置
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'mysql+pymysql://root:123456@localhost:3306/hospital_booking?charset=utf8mb4'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # JWT 配置
    JWT_EXPIRATION_HOURS = 24  # Token 有效期 24 小时

    # 分页配置
    PER_PAGE_DEFAULT = 10
    PER_PAGE_MAX = 100


class DevelopmentConfig(Config):
    """开发环境"""
    DEBUG = True


class TestingConfig(Config):
    """测试环境"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:123456@localhost:3306/hospital_booking_test?charset=utf8mb4'


class ProductionConfig(Config):
    """生产环境"""
    DEBUG = False


config_map = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}