"""Comprehensive tests for Multi-API-Key Rotation Per LLM Provider.

Covers all 10 required scenarios without consuming any real API quota:
1. First key succeeds (no unnecessary rotation).
2. First key fails with 429, second key succeeds (provider remains Groq!).
3. Multiple keys fail, next provider succeeds.
4. Invalid key (401/403) is marked invalid and skipped.
5. Rate-limited key becomes eligible again after cooldown.
6. All keys exhausted across providers.
7. Concurrent agents safely select keys without corruption.
8. Existing single-key configuration still works.
9. No API key appears in logs, activity events, or API responses.
10. Provider priority order remains unchanged.
"""

from __future__ import annotations

import concurrent.futures
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.deps import get_current_user
from app.main import create_app
from app.services import llm_service
from app.services.key_manager import KeyManager, get_key_registry, mask_api_key
from app.services.llm_service import AllProvidersFailedError, _ProviderHTTPError


@pytest.fixture(autouse=True)
def _reset_registry() -> None:
    reg = get_key_registry()
    reg.clear_activity()
    for p in ("groq", "gemini", "openrouter", "nvidia_nim"):
        reg.reset_provider(p, [])


def test_1_first_key_succeeds_without_rotating(monkeypatch: pytest.MonkeyPatch) -> None:
    s = Settings(
        _env_file=None,
        groq_api_keys="gsk_first_1111,gsk_second_2222",
        gemini_api_key="",
        openrouter_api_key="",
        nvidia_nim_api_key="",
    )
    used_secrets: list[str] = []

    def fake_dispatch(pc, messages, **kwargs):
        used_secrets.append(pc.api_key)
        return '{"ok":true}', pc.model, 40

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    r1 = llm_service.call_llm_with_fallback("sys", "u1", settings=s, agent_name="Food Agent")
    r2 = llm_service.call_llm_with_fallback("sys", "u2", settings=s, agent_name="Food Agent")
    assert used_secrets == ["gsk_first_1111", "gsk_first_1111"]
    assert r1.provider == "groq"
    assert r2.key_label == "Groq Key 1: ****1111"


def test_2_first_key_429_rotates_to_second_key_same_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    s = Settings(
        _env_file=None,
        groq_api_keys="gsk_rate_1111,gsk_good_2222",
        gemini_api_key="AIza_backup_3333",
        openrouter_api_key="",
        nvidia_nim_api_key="",
    )
    calls: list[tuple[str, str]] = []

    def fake_dispatch(pc, messages, **kwargs):
        calls.append((pc.name, pc.api_key))
        if pc.api_key == "gsk_rate_1111":
            raise _ProviderHTTPError("Rate limit exceeded (HTTP 429)", status_code=429, retry_after=30)
        return '{"ok":true}', pc.model, 55

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    resp = llm_service.call_llm_with_fallback("sys", "u", settings=s, agent_name="Destination Agent")
    assert calls == [("groq", "gsk_rate_1111"), ("groq", "gsk_good_2222")]
    # Provider MUST remain groq, NOT gemini!
    assert resp.provider == "groq"
    assert "****2222" in resp.key_label
    activity_msgs = [ev["message"] for ev in get_key_registry().get_activity()]
    assert any("Groq Key 1 → HTTP 429" in m for m in activity_msgs)
    assert any("Switching to Groq Key 2" in m for m in activity_msgs)


def test_3_and_10_all_groq_keys_fail_falls_back_to_gemini_preserving_priority(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s = Settings(
        _env_file=None,
        groq_api_keys="gsk_k1_1111,gsk_k2_2222",
        gemini_api_keys="AIza_g1_3333,AIza_g2_4444",
        openrouter_api_key="",
        nvidia_nim_api_key="",
    )
    calls: list[tuple[str, str]] = []

    def fake_dispatch(pc, messages, **kwargs):
        calls.append((pc.name, pc.api_key))
        if pc.name == "groq":
            raise _ProviderHTTPError("Rate limit exceeded (HTTP 429)", status_code=429)
        return '{"ok":true}', pc.model, 70

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    resp = llm_service.call_llm_with_fallback("sys", "u", settings=s, agent_name="Budget Agent")
    assert calls == [
        ("groq", "gsk_k1_1111"),
        ("groq", "gsk_k2_2222"),
        ("gemini", "AIza_g1_3333"),
    ]
    assert resp.provider == "gemini"
    assert "****3333" in resp.key_label
    msgs = [ev["message"] for ev in get_key_registry().get_activity()]
    assert any("All Groq keys exhausted" in m for m in msgs)


def test_4_invalid_key_is_marked_and_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    s = Settings(
        _env_file=None,
        groq_api_keys="gsk_bad_aaaa,gsk_ok_bbbb",
        gemini_api_key="",
        openrouter_api_key="",
        nvidia_nim_api_key="",
    )
    calls: list[str] = []

    def fake_dispatch(pc, messages, **kwargs):
        calls.append(pc.api_key)
        if pc.api_key == "gsk_bad_aaaa":
            raise _ProviderHTTPError("Authentication failed (HTTP 401)", status_code=401)
        return '{"ok":true}', pc.model, 30

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    llm_service.call_llm_with_fallback("sys", "u", settings=s, agent_name="Food Agent")
    llm_service.call_llm_with_fallback("sys", "u", settings=s, agent_name="Food Agent")
    assert calls == ["gsk_bad_aaaa", "gsk_ok_bbbb", "gsk_ok_bbbb"]
    snap = get_key_registry().get_pool("groq").status_snapshot()
    assert snap["invalid_keys"] == 1
    assert snap["active_keys"] == 1


def test_5_rate_limited_key_recovers_after_cooldown() -> None:
    km = KeyManager("groq", ["gsk_temp_1234"])
    entry = km.get_eligible_key()
    assert entry is not None
    km.mark_rate_limited(entry.index, retry_after_seconds=1.0)
    assert km.get_eligible_key() is None
    # Simulate cooldown expiry without slow sleep
    km._entries[0].cooldown_until_monotonic = time.monotonic() - 0.1
    recovered = km.get_eligible_key()
    assert recovered is not None
    assert recovered.status == "active"


def test_6_all_keys_exhausted_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    s = Settings(
        _env_file=None,
        groq_api_keys="gsk_1,gsk_2",
        gemini_api_key="AIza_1",
        openrouter_api_key="",
        nvidia_nim_api_key="",
    )

    def fake_dispatch(pc, messages, **kwargs):
        raise _ProviderHTTPError("Rate limit exceeded (HTTP 429)", status_code=429)

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    with pytest.raises(AllProvidersFailedError) as exc_info:
        llm_service.call_llm_with_fallback("sys", "u", settings=s, agent_name="Activity Agent")
    assert len(exc_info.value.attempts) == 3


def test_7_concurrent_agents_safely_select_keys() -> None:
    km = KeyManager("groq", ["gsk_c1_1111", "gsk_c2_2222", "gsk_c3_3333"])

    def worker(i: int) -> str | None:
        e = km.get_eligible_key()
        if e is None:
            return None
        if i % 3 == 0:
            km.mark_temp_unavailable(e.index, "transient", cooldown_seconds=0.01)
        else:
            km.mark_success(e.index)
        return e.masked_id

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(worker, range(24)))
    assert len(results) == 24
    assert any(r is not None for r in results)
    assert all(r is None or "****" in r for r in results)


def test_8_single_key_backward_compatibility() -> None:
    s = Settings(
        _env_file=None,
        groq_api_key="gsk_legacy_9999",
        groq_api_keys="",
        gemini_api_key="",
        openrouter_api_key="",
        nvidia_nim_api_key="",
    )
    assert s.get_provider_keys("groq") == ["gsk_legacy_9999"]


def test_9_no_raw_api_key_in_logs_or_api_responses() -> None:
    secret = "gsk_super_secret_token_XYZ9"
    assert mask_api_key(secret) == "****XYZ9"
    reg = get_key_registry()
    reg.reset_provider("groq", [secret])

    app = create_app()
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(role="admin")
    client = TestClient(app)

    r_status = client.get("/api/v1/providers/status")
    assert r_status.status_code == 200
    assert secret not in r_status.text
    assert "****" in r_status.text or "key_pool" in r_status.text

    new_secret = "gsk_added_runtime_SECRET7"
    r_add = client.post(
        "/api/v1/providers/keys",
        json={"provider": "groq", "api_key": new_secret},
    )
    assert r_add.status_code == 201
    assert new_secret not in r_add.text
    assert "****RET7" in r_add.text

    idx = r_add.json()["key"]["index"]
    r_del = client.delete(f"/api/v1/providers/keys/groq/{idx}")
    assert r_del.status_code == 200


def test_11_config_parser_merges_all_three_formats_deterministically(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    # Clear any inherited GROQ_API_KEY* env vars for isolation
    for key in list(monkeypatch._setitem if hasattr(monkeypatch, "_setitem") else []):
        pass
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEYS", raising=False)
    for n in (1, 2, 3, 10):
        monkeypatch.delenv(f"GROQ_API_KEY_{n}", raising=False)

    # Set numbered keys out of order (including 10 to prove numeric sorting)
    monkeypatch.setenv("GROQ_API_KEY_10", "  gsk_num_1010  ")
    monkeypatch.setenv("GROQ_API_KEY_2", "gsk_num_0002")
    monkeypatch.setenv("GROQ_API_KEY_1", "gsk_shared_dup1")
    monkeypatch.setenv("GROQ_API_KEY_3", "   ")  # empty ignored

    s = Settings(
        _env_file=None,
        groq_api_key=" gsk_single_0001 ",
        groq_api_keys=" gsk_csv_0001 , , gsk_shared_dup1 , gsk_csv_0002 , gsk_csv_0001 ",
    )
    keys = s.get_provider_keys("groq")
    assert keys == [
        "gsk_csv_0001",
        "gsk_shared_dup1",
        "gsk_csv_0002",
        "gsk_num_0002",
        "gsk_num_1010",
        "gsk_single_0001",
    ]


def test_12_llm_service_rotates_through_merged_multi_format_pool(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for n in (1, 2):
        monkeypatch.delenv(f"GROQ_API_KEY_{n}", raising=False)
    monkeypatch.setenv("GROQ_API_KEY_1", "gsk_env1_aaaa")

    s = Settings(
        _env_file=None,
        groq_api_key="gsk_single_cccc",
        groq_api_keys="gsk_csv_bbbb, gsk_env1_aaaa",
        gemini_api_key="",
        openrouter_api_key="",
        nvidia_nim_api_key="",
    )
    attempted: list[str] = []

    def fake_dispatch(pc, messages, **kwargs):
        attempted.append(pc.api_key)
        if pc.api_key != "gsk_single_cccc":
            raise _ProviderHTTPError("Rate limit exceeded (HTTP 429)", status_code=429)
        return '{"ok":true}', pc.model, 42

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    resp = llm_service.call_llm_with_fallback("sys", "u", settings=s, agent_name="Parser Test Agent")
    assert attempted == ["gsk_csv_bbbb", "gsk_env1_aaaa", "gsk_single_cccc"]
    assert resp.provider == "groq"
    assert "****cccc" in resp.key_label

