from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from app.services import summarize_service as service


@pytest.fixture
def provider(monkeypatch, tmp_path):
    monkeypatch.setenv("DASHSCOPE_API_KEY", "test-only-key")
    path = tmp_path / "transcript.txt"
    path.write_text("这是用于测试的转写文本。", encoding="utf-8")
    upload = Mock(return_value="https://example.invalid/summary.md")
    monkeypatch.setattr(service, "upload_bytes_and_get_url", upload)
    call = Mock(return_value=SimpleNamespace(status_code=200, output={"text": "# 笔记"}))
    monkeypatch.setattr(service.Generation, "call", call)
    return path, upload, call


def test_valid_model_summary_is_saved(provider):
    path, upload, call = provider
    assert service.summarize_text(str(path)) == "# 笔记"
    call.assert_called_once()
    upload.assert_called_once()
    assert upload.call_args.args[0] == "# 笔记".encode("utf-8")


@pytest.mark.parametrize("output", [{}, {"text": ""}, {"text": "  "}, None])
def test_malformed_model_success_is_not_saved(provider, output):
    path, upload, call = provider
    call.return_value = SimpleNamespace(status_code=200, output=output)
    with pytest.raises(RuntimeError, match="有效总结"):
        service.summarize_text(str(path))
    upload.assert_not_called()


@pytest.mark.parametrize("code", ["DataInspectionFailed", "InvalidApiKey"])
def test_provider_rejection_is_not_a_successful_summary(provider, code):
    path, upload, call = provider
    call.return_value = SimpleNamespace(status_code=400, code=code)
    with pytest.raises(RuntimeError):
        service.summarize_text(str(path))
    upload.assert_not_called()


def test_empty_transcript_does_not_call_cloud(provider):
    path, upload, call = provider
    path.write_text("  ", encoding="utf-8")
    with pytest.raises(ValueError, match="为空"):
        service.summarize_text(str(path))
    call.assert_not_called()
    upload.assert_not_called()


def test_missing_model_key_does_not_call_cloud(provider, monkeypatch):
    path, upload, call = provider
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    with pytest.raises(ValueError, match="DASHSCOPE_API_KEY"):
        service.summarize_text(str(path))
    call.assert_not_called()
    upload.assert_not_called()
