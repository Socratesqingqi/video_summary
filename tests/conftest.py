import os
import tempfile

# Tests must never read real cloud credentials or write to the user's database.
_temp = tempfile.TemporaryDirectory(prefix="video-summary-tests-")
os.environ["DATABASE_URL"] = "sqlite:///" + _temp.name.replace("\\", "/") + "/test.db"
os.environ["SECRET_KEY"] = "test-only-not-a-real-secret"
for name in (
    "ALIYUN_AK_ID", "ALIYUN_AK_SECRET", "ALIYUN_APP_KEY", "DASHSCOPE_API_KEY",
    "OSS_ACCESS_KEY_ID", "OSS_ACCESS_KEY_SECRET", "OSS_APP_KEY",
    "OSS_ENDPOINT", "OSS_BUCKET", "OSS_PUBLIC_DOMAIN",
):
    os.environ[name] = ""


def pytest_sessionfinish(session, exitstatus):
    # Windows keeps pooled SQLite connections open until explicitly disposed.
    from app.core.database import engine
    engine.dispose()
    _temp.cleanup()
