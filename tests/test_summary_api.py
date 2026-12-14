from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api import summary


@pytest.fixture
def api(monkeypatch):
    summary.tasks.clear()
    calls = []
    class FakeThread:
        def __init__(self, **kwargs):
            calls.append(kwargs)
        def start(self):
            pass  # Do not make any external requests in API tests.
    monkeypatch.setattr(summary, "threading", SimpleNamespace(Thread=FakeThread))
    for key in ("ALIYUN_AK_ID", "ALIYUN_AK_SECRET", "ALIYUN_APP_KEY",
                "DASHSCOPE_API_KEY", "OSS_ENDPOINT", "OSS_BUCKET"):
        monkeypatch.setattr(summary, key, "test-value")
    monkeypatch.setattr(summary, "MAX_UPLOAD_BYTES", 16)
    monkeypatch.setattr(summary, "to_mp3_bytes", lambda *args: b"fake-mp3")
    monkeypatch.setattr(summary, "upload_bytes_and_get_url", lambda *a, **k: "https://example.invalid/audio")
    monkeypatch.setattr(summary, "fileTrans", lambda *a: {"Result": {"Sentences": [{"Text": "测试转写"}]}})
    monkeypatch.setattr(summary, "summarize_text", lambda **k: "# 测试笔记")
    app = FastAPI()
    app.include_router(summary.router, prefix="/api/summary")
    with TestClient(app) as client:
        yield client, calls
    summary.tasks.clear()


def upload(client, name="demo.mp4", content=b"video"):
    return client.post("/api/summary/start", files={"file": (name, content, "video/mp4")})


@pytest.mark.parametrize("name", ["demo.mp4", "demo.MOV", "demo.avi", "demo.mkv", "demo.webm"])
def test_supported_extensions_queue_a_task(api, name):
    client, calls = api
    response = upload(client, name)
    assert response.status_code == 200
    task_id = response.json()["task_id"]
    assert len(calls) == 1
    state = client.get("/api/summary/status", params={"task_id": task_id}).json()
    assert state["status"] == "queued"
    assert state["summary"] is None


@pytest.mark.parametrize("name", ["script.py", "movie.mp4.exe", "no-extension"])
def test_invalid_extension(api, name):
    client, calls = api
    assert upload(client, name).status_code == 415
    assert calls == []


def test_empty_upload(api):
    client, calls = api
    assert upload(client, content=b"").status_code == 400
    assert calls == []


def test_oversize_upload(api):
    client, calls = api
    assert upload(client, content=b"x" * 17).status_code == 413
    assert calls == []


def test_exact_size_limit_is_allowed(api):
    client, _ = api
    assert upload(client, content=b"x" * 16).status_code == 200


def test_missing_cloud_configuration(api, monkeypatch):
    client, calls = api
    monkeypatch.setattr(summary, "DASHSCOPE_API_KEY", "")
    response = upload(client)
    assert response.status_code == 503
    assert "DASHSCOPE_API_KEY" in response.json()["detail"]
    assert calls == []


def test_transcode_failure_does_not_queue(api, monkeypatch):
    client, calls = api
    def fail(*args):
        raise RuntimeError("test conversion failure")
    monkeypatch.setattr(summary, "to_mp3_bytes", fail)
    assert upload(client).status_code == 500
    assert calls == []
    assert summary.tasks == {}


@pytest.mark.parametrize("endpoint,method", [("status", "get"), ("cancel", "post")])
def test_unknown_task(api, endpoint, method):
    client, _ = api
    response = getattr(client, method)(f"/api/summary/{endpoint}", params={"task_id": "unknown"})
    assert response.status_code == 404


def test_cancel_queued_task(api):
    client, _ = api
    task_id = upload(client).json()["task_id"]
    assert client.post("/api/summary/cancel", params={"task_id": task_id}).status_code == 200
    summary._run_task(task_id, "https://example.invalid/audio")
    assert summary.tasks[task_id]["status"] == "cancelled"
    assert summary.tasks[task_id]["summary"] is None


def test_worker_success(api):
    client, _ = api
    task_id = upload(client).json()["task_id"]
    summary._run_task(task_id, "https://example.invalid/audio")
    state = summary.tasks[task_id]
    assert state["status"] == "done"
    assert state["progress"] == 100
    assert state["transcript"] == "测试转写"
    assert state["summary"] == "# 测试笔记"


@pytest.mark.parametrize("empty", [None, "", "   "])
def test_empty_model_summary_is_a_failed_task(api, monkeypatch, empty):
    client, _ = api
    task_id = upload(client).json()["task_id"]
    monkeypatch.setattr(summary, "summarize_text", lambda **k: empty)
    summary._run_task(task_id, "https://example.invalid/audio")
    assert summary.tasks[task_id]["status"] == "error"
    assert summary.tasks[task_id]["summary"] is None
    assert "总结生成失败" in summary.tasks[task_id]["error"]


def test_empty_transcript_does_not_call_model(api, monkeypatch):
    client, _ = api
    task_id = upload(client).json()["task_id"]
    monkeypatch.setattr(summary, "fileTrans", lambda *a: {"Result": {"Sentences": []}})
    def unexpected(**kwargs):
        pytest.fail("Model should not be called with empty transcript")
    monkeypatch.setattr(summary, "summarize_text", unexpected)
    summary._run_task(task_id, "https://example.invalid/audio")
    assert summary.tasks[task_id]["status"] == "error"
    assert "有效语音" in summary.tasks[task_id]["error"]
