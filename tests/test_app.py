from fastapi.testclient import TestClient
from sqlalchemy import inspect

from app.main import app
from app.core import config
from app.core.database import engine


def test_application_starts_with_local_sqlite():
    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        assert {"users", "user_profiles", "verification_codes"}.issubset(inspect(engine).get_table_names())


def test_health_exposes_flags_not_credentials(monkeypatch):
    monkeypatch.setattr(config, "ALIYUN_AK_SECRET", "DO-NOT-EXPOSE-THIS")
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["cloud_configured"] is False
    assert isinstance(response.json()["ffmpeg_available"], bool)
    assert "DO-NOT-EXPOSE-THIS" not in response.text


def test_maintainer_metadata():
    with TestClient(app) as client:
        metadata = client.get("/openapi.json").json()["info"]
    assert metadata["contact"]["name"] == "Socratesqingqi"
    assert metadata["contact"]["url"] == "https://github.com/Socratesqingqi/video_summary"
    assert metadata["description"] == "视频转写与学习笔记生成系统。"


def test_untrusted_browser_origin_is_not_allowed():
    with TestClient(app) as client:
        response = client.options("/api/summary/start", headers={
            "Origin": "https://untrusted.invalid", "Access-Control-Request-Method": "POST",
        })
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
