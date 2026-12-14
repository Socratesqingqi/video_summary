from contextlib import asynccontextmanager
import shutil
from app.core import config
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, summary, user  # 导入所有API路由
from app.core.database import engine, Base

# 导入所有模型以确保表被创建
from app.models.user import User  # 导入用户模型
from app.models.verification_code import VerificationCode  # 导入验证码模型
from app.models.profile import UserProfile  # 导入用户资料模型

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(
    lifespan=lifespan,
    title="视频转写与学习笔记生成系统",
    version="0.1.0",
    description="视频转写与学习笔记生成系统。",
    contact={
        "name": "Socratesqingqi",
        "url": "https://github.com/Socratesqingqi/video_summary",
    },
)

# CORS中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册子路由
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(summary.router, prefix="/api/summary", tags=["Summary"])
app.include_router(user.router, prefix="/api/user", tags=["User"])

@app.get("/")
def read_root():
    return {"msg": "Smart Video Summary API is running"}


@app.get("/health", tags=["Health"])
def health():
    """Report process readiness and prerequisites, never credential values.

    This is not an end-to-end cloud or database connectivity check.
    """
    cloud_values = (
        config.ALIYUN_AK_ID, config.ALIYUN_AK_SECRET, config.ALIYUN_APP_KEY,
        config.DASHSCOPE_API_KEY, config.OSS_ENDPOINT, config.OSS_BUCKET,
    )
    return {
        "status": "ok",
        "ffmpeg_available": shutil.which("ffmpeg") is not None,
        "cloud_configured": all(cloud_values),
    }
