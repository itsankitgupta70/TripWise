"""Automated mocked tests for provider-specific HTTP 400 auth classification
(Gemini invalid API key), NVIDIA timeout cooldown, per-key connection testing,
and Hugging Face as the 5th LLM provider in the central fallback chain.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.deps import get_current_user
from app.main import create_app
from app.services import llm_service
from app.services.key_manager import get_key_registry
from app.services.llm_service import AllProvidersFailedError, _ProviderHTTPError


@pytest.fixture(autouse=True)
def _reset_pools() -> None:
    reg = get_key_registry()
    reg.clear_activity()
    for p in ("groq", "gemini", "openrouter", "nvidia_nim", "huggingface"):
        reg.reset_provider(p, [])


def test_gemini_http_400_invalid_key_marks_invalid_and_rotates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s = Settings(
        _env_file=None,
        groq_api_key="",
        gemini_api_keys="AIza_bad_1111,AIza_good_2222",
        openrouter_api_key="sk-or-backup-3333",
        nvidia_nim_api_key="",
        hf_token="",
    )
    calls: list[tuple[str, str]] = []

    def fake_dispatch(pc, messages, **kwargs):
        calls.append((pc.name, pc.api_key))
        if pc.api_key == "AIza_bad_1111":
            raise _ProviderHTTPError(
                'Request rejected (HTTP 400): API key not valid. Please pass a valid API key.',
                status_code=400,
            )
        return '{"ok":true}', pc.model, 60

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    resp = llm_service.call_llm_with_fallback("sys", "u", settings=s, agent_name="Food Agent")
    assert calls == [("gemini", "AIza_bad_1111"), ("gemini", "AIza_good_2222")]
    assert resp.provider == "gemini"
    snap = get_key_registry().get_pool("gemini").status_snapshot()
    assert snap["invalid_keys"] == 1
    assert snap["keys"][0]["last_error_category"] == "invalid_credentials"


def test_gemini_http_400_malformed_request_does_not_rotate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s = Settings(
        _env_file=None,
        groq_api_key="",
        gemini_api_keys="AIza_k1_1111,AIza_k2_2222",
        openrouter_api_key="sk-or-backup-3333",
        nvidia_nim_api_key="",
        hf_token="",
    )
    calls: list[tuple[str, str]] = []

    def fake_dispatch(pc, messages, **kwargs):
        calls.append((pc.name, pc.api_key))
        if pc.name == "gemini":
            raise _ProviderHTTPError("Request rejected (HTTP 400): Invalid JSON payload", status_code=400)
        return '{"ok":true}', pc.model, 55

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    resp = llm_service.call_llm_with_fallback("sys", "u", settings=s, agent_name="Food Agent")
    # Should NOT rotate to Gemini Key 2 for a malformed request!
    assert calls == [("gemini", "AIza_k1_1111"), ("openrouter", "sk-or-backup-3333")]
    assert resp.provider == "openrouter"
    snap = get_key_registry().get_pool("gemini").status_snapshot()
    assert snap["invalid_keys"] == 0


def test_nvidia_timeout_marks_temp_unavailable_and_rotates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s = Settings(
        _env_file=None,
        groq_api_key="",
        gemini_api_key="",
        openrouter_api_key="",
        nvidia_nim_api_keys="nvapi_slow_1111,nvapi_fast_2222",
        hf_token="",
    )
    calls: list[str] = []

    def fake_dispatch(pc, messages, **kwargs):
        calls.append(pc.api_key)
        if pc.api_key == "nvapi_slow_1111":
            raise RuntimeError("Timeout after 18700ms")
        return '{"ok":true}', pc.model, 120

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    resp = llm_service.call_llm_with_fallback("sys", "u", settings=s, agent_name="Activity Agent")
    assert calls == ["nvapi_slow_1111", "nvapi_fast_2222"]
    assert resp.provider == "nvidia_nim"
    snap = get_key_registry().get_pool("nvidia_nim").status_snapshot()
    assert snap["invalid_keys"] == 0
    assert snap["temporarily_unavailable_keys"] == 1


def test_huggingface_single_token_and_multi_token_rotation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s_single = Settings(
        _env_file=None,
        groq_api_key="",
        gemini_api_key="",
        openrouter_api_key="",
        nvidia_nim_api_key="",
        hf_token="hf_single_1111",
        hf_tokens="",
    )
    assert s_single.get_provider_keys("huggingface") == ["hf_single_1111"]

    s_multi = Settings(
        _env_file=None,
        groq_api_key="",
        gemini_api_key="",
        openrouter_api_key="",
        nvidia_nim_api_key="",
        hf_token="",
        hf_tokens="hf_bad_1111,hf_429_2222,hf_ok_3333",
    )
    calls: list[str] = []

    def fake_dispatch(pc, messages, **kwargs):
        calls.append(pc.api_key)
        if pc.api_key == "hf_bad_1111":
            raise _ProviderHTTPError("Authentication failed (HTTP 401)", status_code=401)
        if pc.api_key == "hf_429_2222":
            raise _ProviderHTTPError("Rate limit exceeded (HTTP 429)", status_code=429, retry_after=20)
        return '{"ok":true}', pc.model, 80

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    resp = llm_service.call_llm_with_fallback("sys", "u", settings=s_multi, agent_name="Budget Agent")
    assert calls == ["hf_bad_1111", "hf_429_2222", "hf_ok_3333"]
    assert resp.provider == "huggingface"
    assert "****3333" in resp.key_label


def test_fallback_order_reaches_huggingface_after_nvidia(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s = Settings(
        _env_file=None,
        groq_api_key="gsk_1",
        gemini_api_key="AIza_2",
        openrouter_api_key="sk-or-3",
        nvidia_nim_api_key="nvapi_4",
        hf_token="hf_5",
    )
    order_hit: list[str] = []

    def fake_dispatch(pc, messages, **kwargs):
        order_hit.append(pc.name)
        if pc.name != "huggingface":
            raise _ProviderHTTPError("Rate limit exceeded (HTTP 429)", status_code=429)
        return '{"ok":true}', pc.model, 95

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    resp = llm_service.call_llm_with_fallback("sys", "u", settings=s, agent_name="Supervisor Agent")
    assert order_hit == ["groq", "gemini", "openrouter", "nvidia_nim", "huggingface"]
    assert resp.provider == "huggingface"


def test_hf_invalid_model_does_not_invalidate_token(monkeypatch: pytest.MonkeyPatch) -> None:
    s = Settings(
        _env_file=None,
        groq_api_key="",
        gemini_api_key="",
        openrouter_api_key="",
        nvidia_nim_api_key="",
        hf_tokens="hf_k1_1111,hf_k2_2222",
    )

    def fake_dispatch(pc, messages, **kwargs):
        raise _ProviderHTTPError("Request rejected (HTTP 400): model not found", status_code=400)

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    with pytest.raises(AllProvidersFailedError):
        llm_service.call_llm_with_fallback("sys", "u", settings=s)
    snap = get_key_registry().get_pool("huggingface").status_snapshot()
    assert snap["invalid_keys"] == 0


def test_individual_key_testing_reports_every_key(monkeypatch: pytest.MonkeyPatch) -> None:
    s = Settings(
        _env_file=None,
        groq_api_keys="gsk_bad_1111,gsk_429_2222,gsk_ok_3333",
    )

    def fake_dispatch(pc, messages, **kwargs):
        if pc.api_key == "gsk_bad_1111":
            raise _ProviderHTTPError("Authentication failed (HTTP 401)", status_code=401)
        if pc.api_key == "gsk_429_2222":
            raise _ProviderHTTPError("Rate limit exceeded (HTTP 429)", status_code=429)
        return '{"status":"ok"}', pc.model, 45

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    res = llm_service.test_provider_connection("groq", s)
    assert res["success"] is True
    assert len(res["keys"]) == 3
    assert [k["status"] for k in res["keys"]] == [
        "Invalid credentials",
        "Rate limited",
        "Success",
    ]
    assert "gsk_bad_1111" not in str(res)


def test_provider_toggle_and_status_include_huggingface() -> None:
    app = create_app()
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(role="admin")
    client = TestClient(app)
    r_status = client.get("/api/v1/providers/status")
    assert r_status.status_code == 200
    assert "huggingface" in r_status.json()["priority_order"]

    r_off = client.post("/api/v1/providers/huggingface/toggle", json={"enabled": False})
    assert r_off.status_code == 200
    assert r_off.json()["enabled"] is False
    r_on = client.post("/api/v1/providers/huggingface/toggle", json={"enabled": True})
    assert r_on.status_code == 200
    assert r_on.json()["enabled"] is True
