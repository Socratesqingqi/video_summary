from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import DATABASE_URL, SQL_ECHO

# 创建数据库引擎
engine = create_engine(
    DATABASE_URL,
    echo=SQL_ECHO,  # 默认不记录包含个人信息的SQL参数
    pool_pre_ping=True,  # 连接前测试数据库连接
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite:") else {},
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建基础模型类
Base = declarative_base()

# 获取数据库会话的依赖函数
def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
