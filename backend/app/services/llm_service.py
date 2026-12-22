"""Centralized multi-provider LLM service with automatic fallback and JSON validation.

Supports:
- Groq (OpenAI-compatible chat completions)
- Google Gemini (native v1beta generateContent API via x-goog-api-key header)
- OpenRouter (OpenAI-compatible chat completions)
- NVIDIA NIM (OpenAI-compatible chat completions)

Security: API keys are read strictly from backend Settings (.env) and NEVER
logged, serialized to API responses, or included in URLs or exception messages.
"""

from __future__ import annotations

import json
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import Settings, get_settings
from app.services.key_manager import PROVIDER_DISPLAY_NAMES, get_key_registry

logger = logging.getLogger("tripwise.llm")

T = TypeVar("T", bound=BaseModel)

PROVIDER_ENDPOINTS: dict[str, str] = {
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/models",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    "nvidia_nim": "https://integrate.api.nvidia.com/v1/chat/completions",
    "cloudflare": "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions",
    "sambanova": "https://api.sambanova.ai/v1/chat/completions",
    "cohere": "https://api.cohere.com/compatibility/v1/chat/completions",
    "bytez": "https://api.bytez.com/models/v2/openai/v1/chat/completions",
    "huggingface": "https://router.huggingface.co/v1/chat/completions",
}


def _resolve_provider_endpoint(
    provider_name: str, cfg: Settings, api_key: str | None = None
) -> str | None:
    """Resolve dynamic provider endpoints (Cloudflare account ID / SambaNova / Cohere / Bytez)."""
    name = provider_name.strip().lower()
    if name == "cloudflare":
        acct = (
            cfg.get_cloudflare_account_for_token(api_key)
            if api_key
            else (cfg.cloudflare_account_id or "").strip()
        )
        if not acct:
            return None
        return PROVIDER_ENDPOINTS["cloudflare"].format(account_id=acct)
    if name == "sambanova":
        if not cfg.sambanova_enabled:
            return None
        base = (cfg.sambanova_base_url or "https://api.sambanova.ai/v1").strip().rstrip("/")
        return f"{base}/chat/completions"
    if name == "cohere":
        if not cfg.cohere_enabled:
            return None
        base = (cfg.cohere_base_url or "https://api.cohere.com/compatibility/v1").strip().rstrip("/")
        return f"{base}/chat/completions"
    if name == "bytez":
        if not cfg.bytez_enabled:
            return None
        base = (cfg.bytez_base_url or "https://api.bytez.com/models/v2/openai/v1").strip().rstrip("/")
        return f"{base}/chat/completions"
    return PROVIDER_ENDPOINTS.get(name)

DEFAULT_TIMEOUT_SECONDS = 18.0
TEST_TIMEOUT_SECONDS = 18.0


@dataclass(frozen=True)
class ProviderConfig:
    name: str
    api_key: str
    model: str
    endpoint: str


@dataclass
class FallbackEvent:
    provider: str
    model: str
    reason: str
    latency_ms: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model": self.model,
            "reason": self.reason,
            "latency_ms": self.latency_ms,
        }


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str
    latency_ms: int
    fallback_events: list[FallbackEvent] = field(default_factory=list)
    key_label: str = ""


class AllProvidersFailedError(RuntimeError):
    """Raised when every configured LLM provider fails (never triggers fake fallback)."""

    def __init__(self, message: str, attempts: list[FallbackEvent]) -> None:
        super().__init__(message)
        self.attempts = attempts


def _redact(text: str, secret: str) -> str:
    if secret and secret in text:
        return text.replace(secret, "[REDACTED]")
    return text


def _is_reasoning_model(model: str) -> bool:
    m = (model or "").lower()
    return "gpt-oss" in m or "reasoning" in m or "r1" in m


def _extract_error_detail(resp: httpx.Response, secret: str) -> str:
    """Safely extract upstream error message and failed_generation (redacted)."""
    try:
        body = resp.json()
    except ValueError:
        return ""
    if not isinstance(body, dict):
        return ""
    err = body.get("error")
    if isinstance(err, dict):
        msg = str(err.get("message") or "")
        failed_gen = err.get("failed_generation")
        parts = []
        if msg:
            parts.append(_redact(msg[:180], secret))
        if failed_gen:
            fg_preview = _redact(str(failed_gen).replace("\n", " ")[:180], secret)
            parts.append(f"failed_generation={fg_preview}")
        return ": " + " | ".join(parts) if parts else ""
    if isinstance(err, str):
        return f": {_redact(err[:180], secret)}"
    detail = body.get("detail")
    if isinstance(detail, str):
        return f": {_redact(detail[:180], secret)}"
    return ""


def _parse_retry_after(resp: httpx.Response) -> float | None:
    raw = resp.headers.get("Retry-After") or resp.headers.get("retry-after")
    if not raw:
        return None
    try:
        return max(1.0, float(raw.strip()))
    except ValueError:
        return None


class _ProviderHTTPError(RuntimeError):
    def __init__(self, message: str, *, status_code: int | None = None, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retry_after = retry_after


def get_provider_model(provider: str, settings: Settings | None = None) -> str:
    cfg = settings or get_settings()
    name = provider.strip().lower()
    model_map = {
        "groq": cfg.groq_model,
        "gemini": cfg.gemini_model,
        "openrouter": cfg.openrouter_model,
        "nvidia_nim": cfg.nvidia_nim_model,
        "cloudflare": cfg.cloudflare_model,
        "sambanova": cfg.sambanova_model,
        "cohere": cfg.cohere_model,
        "bytez": cfg.bytez_model,
        "huggingface": cfg.hf_model,
    }
    base_model = (model_map.get(name, "") or "").strip()
    if name == "huggingface":
        hf_prov = (cfg.hf_provider or "auto").strip()
        if hf_prov and hf_prov.lower() != "auto" and ":" not in base_model:
            return f"{base_model}:{hf_prov}"
    return base_model


def _is_auth_error(provider_name: str, status_code: int | None, reason: str) -> bool:
    """Provider-specific auth failure classifier.

    - HTTP 401/403 is always invalid credentials.
    - Gemini returns HTTP 400 with "API key not valid" for invalid keys — mark invalid and rotate!
    - Hugging Face HTTP 400 with invalid/expired token text — mark invalid and rotate!
    - Other HTTP 400 (malformed request, invalid model) return False (never rotate needlessly).
    """
    lower = (reason or "").lower()
    if status_code in (401, 403) or "http 401" in lower or "http 403" in lower or "authentication failed" in lower:
        return True
    if status_code == 400 or "http 400" in lower:
        if provider_name == "gemini" and any(
            tok in lower
            for tok in ("api key not valid", "invalid api key", "api_key_invalid", "invalid key")
        ):
            return True
        if provider_name == "huggingface" and any(
            tok in lower
            for tok in ("invalid token", "invalid api key", "unauthorized", "expired token")
        ):
            return True
    return False


def get_provider_config(provider: str, settings: Settings | None = None) -> ProviderConfig | None:
    cfg = settings or get_settings()
    name = provider.strip().lower()
    if name not in PROVIDER_ENDPOINTS:
        return None
    keys = cfg.get_provider_keys(name)
    pool = get_key_registry().get_pool(name, keys)
    if not pool.has_keys():
        return None
    entry = pool.get_eligible_key()
    secret = pool.peek_secret(entry.index) if entry is not None else ""
    if not secret:
        # Pool has keys configured even if all are currently cooling down / invalid
        return ProviderConfig(
            name=name,
            api_key="",
            model=get_provider_model(name, cfg),
            endpoint=PROVIDER_ENDPOINTS[name],
        )
    return ProviderConfig(
        name=name,
        api_key=secret,
        model=get_provider_model(name, cfg),
        endpoint=PROVIDER_ENDPOINTS[name],
    )


def get_configured_providers(
    settings: Settings | None = None,
    only_provider: str | None = None,
    *,
    log_skipped: bool = False,
) -> list[ProviderConfig]:
    cfg = settings or get_settings()
    order = [only_provider.strip().lower()] if only_provider else cfg.provider_priority_list
    providers: list[ProviderConfig] = []
    for name in order:
        pc = get_provider_config(name, cfg)
        if pc is not None:
            providers.append(pc)
        elif log_skipped:
            logger.info("LLM provider skipped | provider=%s reason=missing_api_key", name)
    return providers


def _extract_json_text(raw: str) -> str:
    text = raw.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        return fenced.group(1).strip()
    start_obj = text.find("{")
    end_obj = text.rfind("}")
    if start_obj != -1 and end_obj != -1 and end_obj > start_obj:
        return text[start_obj : end_obj + 1]
    start_arr = text.find("[")
    end_arr = text.rfind("]")
    if start_arr != -1 and end_arr != -1 and end_arr > start_arr:
        return text[start_arr : end_arr + 1]
    return text


def _call_gemini_native(
    pc: ProviderConfig,
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.25,
    max_tokens: int = 1800,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    force_json: bool = False,
) -> tuple[str, str, int]:
    """Call Google Gemini native v1beta generateContent endpoint (key in header, not URL)."""
    system_parts: list[str] = []
    user_parts: list[dict[str, str]] = []
    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if role == "system":
            system_parts.append(content)
        else:
            user_parts.append({"text": content})

    gen_cfg: dict[str, Any] = {
        "temperature": temperature,
        "maxOutputTokens": max_tokens,
    }
    if force_json:
        gen_cfg["responseMimeType"] = "application/json"

    payload: dict[str, Any] = {
        "contents": [{"role": "user", "parts": user_parts or [{"text": "Ping"}]}],
        "generationConfig": gen_cfg,
    }
    if system_parts:
        payload["systemInstruction"] = {"parts": [{"text": "\n".join(system_parts)}]}

    url = f"{pc.endpoint.rstrip('/')}/{pc.model}:generateContent"
    headers = {
        "x-goog-api-key": pc.api_key,
        "Content-Type": "application/json",
    }

    t0 = time.perf_counter()
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
    except httpx.TimeoutException as exc:
        ms = int((time.perf_counter() - t0) * 1000)
        raise RuntimeError(f"Timeout after {ms}ms") from exc
    except httpx.RequestError as exc:
        raise RuntimeError(_redact(f"Network error: {type(exc).__name__}", pc.api_key)) from exc

    ms = int((time.perf_counter() - t0) * 1000)

    if resp.status_code in (401, 403):
        raise _ProviderHTTPError(f"Authentication failed (HTTP {resp.status_code})", status_code=resp.status_code)
    if resp.status_code == 429:
        raise _ProviderHTTPError(
            "Rate limit exceeded (HTTP 429)",
            status_code=429,
            retry_after=_parse_retry_after(resp),
        )
    if resp.status_code >= 500:
        raise _ProviderHTTPError(f"Provider server error (HTTP {resp.status_code})", status_code=resp.status_code)
    if resp.status_code >= 400:
        detail = _extract_error_detail(resp, pc.api_key)
        raise _ProviderHTTPError(f"Request rejected (HTTP {resp.status_code}){detail}", status_code=resp.status_code)

    try:
        data = resp.json()
    except ValueError as exc:
        raise RuntimeError("Provider returned invalid JSON envelope") from exc

    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError("Provider returned empty candidates list")
    parts = ((candidates[0].get("content") or {}).get("parts")) or []
    content = "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict))
    if not content.strip():
        raise RuntimeError("Provider returned empty content")

    actual_model = str(data.get("modelVersion") or pc.model)
    return content, actual_model, ms


def _call_openai_compatible(
    pc: ProviderConfig,
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.3,
    max_tokens: int = 1800,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    force_json: bool = False,
) -> tuple[str, str, int]:
    """Perform one HTTP call to an OpenAI-compatible chat completions endpoint."""
    headers: dict[str, str] = {
        "Authorization": f"Bearer {pc.api_key}",
        "Content-Type": "application/json",
    }
    if pc.name == "openrouter":
        headers["HTTP-Referer"] = "http://localhost:3000"
        headers["X-Title"] = "TripWise AI"

    effective_max_tokens = max(max_tokens, 2000) if _is_reasoning_model(pc.model) else max_tokens

    payload: dict[str, Any] = {
        "model": pc.model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": effective_max_tokens,
    }
    # Reasoning models on Groq/HF (e.g. openai/gpt-oss-120b) perform cleaner and avoid
    # HTTP 400 json_validate_failed truncation when guided by prompt + Pydantic validation.
    if force_json and pc.name == "openrouter":
        payload["response_format"] = {"type": "json_object"}
    elif force_json and pc.name in {"groq", "huggingface"} and not _is_reasoning_model(pc.model):
        payload["response_format"] = {"type": "json_object"}

    t0 = time.perf_counter()
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(pc.endpoint, headers=headers, json=payload)
    except httpx.TimeoutException as exc:
        ms = int((time.perf_counter() - t0) * 1000)
        raise RuntimeError(f"Timeout after {ms}ms") from exc
    except httpx.RequestError as exc:
        raise RuntimeError(_redact(f"Network error: {type(exc).__name__}", pc.api_key)) from exc

    ms = int((time.perf_counter() - t0) * 1000)

    if resp.status_code in (401, 403):
        raise _ProviderHTTPError(f"Authentication failed (HTTP {resp.status_code})", status_code=resp.status_code)
    if resp.status_code == 429:
        raise _ProviderHTTPError(
            "Rate limit exceeded (HTTP 429)",
            status_code=429,
            retry_after=_parse_retry_after(resp),
        )
    if resp.status_code >= 500:
        raise _ProviderHTTPError(f"Provider server error (HTTP {resp.status_code})", status_code=resp.status_code)
    if resp.status_code >= 400:
        detail = _extract_error_detail(resp, pc.api_key)
        raise _ProviderHTTPError(f"Request rejected (HTTP {resp.status_code}){detail}", status_code=resp.status_code)

    try:
        data = resp.json()
    except ValueError as exc:
        raise RuntimeError("Provider returned invalid JSON envelope") from exc

    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("Provider returned empty choices list")
    content = (choices[0].get("message") or {}).get("content") or ""
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("Provider returned empty content")

    actual_model = str(data.get("model") or pc.model)
    return content, actual_model, ms


def _dispatch_provider_call(
    pc: ProviderConfig,
    messages: list[dict[str, str]],
    *,
    temperature: float,
    max_tokens: int,
    timeout: float,
    force_json: bool,
) -> tuple[str, str, int]:
    if pc.name == "gemini":
        return _call_gemini_native(
            pc,
            messages,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            force_json=force_json,
        )
    return _call_openai_compatible(
        pc,
        messages,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=timeout,
        force_json=force_json,
    )


def call_llm_with_fallback(
    system_prompt: str,
    user_prompt: str,
    *,
    settings: Settings | None = None,
    only_provider: str | None = None,
    agent_name: str = "System",
    temperature: float = 0.25,
    max_tokens: int = 1800,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    force_json: bool = True,
) -> LLMResponse:
    """Call configured LLM providers in strict priority order with per-provider key rotation.

    Key rotation (within ONE provider) and provider fallback (across providers) are kept
    strictly separate: if Groq Key 1 hits 429 and Groq Key 2 succeeds, `provider` is `groq`.
    """
    cfg = settings or get_settings()
    registry = get_key_registry()
    order = [only_provider.strip().lower()] if only_provider else cfg.provider_priority_list

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    attempts: list[FallbackEvent] = []
    any_provider_configured = False

    for p_idx, provider_name in enumerate(order):
        if provider_name not in PROVIDER_ENDPOINTS:
            continue
        endpoint = _resolve_provider_endpoint(provider_name, cfg)
        if endpoint is None:
            logger.info("LLM provider skipped | provider=%s reason=missing_endpoint_or_disabled", provider_name)
            continue
        configured_entries = cfg.get_provider_key_entries(provider_name)
        pool = registry.get_pool(provider_name, configured_entries=configured_entries)
        if not pool.is_enabled():
            logger.info("LLM provider skipped | provider=%s reason=disabled", provider_name)
            continue
        if not pool.has_keys():
            logger.info("LLM provider skipped | provider=%s reason=missing_api_key", provider_name)
            continue
        any_provider_configured = True

        display = PROVIDER_DISPLAY_NAMES.get(provider_name, provider_name)
        model_name = get_provider_model(provider_name, cfg)
        tried_indices: set[int] = set()
        key_attempt_num = 0
        max_key_attempts = 6

        while key_attempt_num < max_key_attempts:
            entry = pool.get_eligible_key(exclude_indices=tried_indices)
            if entry is None:
                break
            secret = pool.peek_secret(entry.index)
            if not secret:
                tried_indices.add(entry.index)
                continue

            tried_indices.add(entry.index)
            key_attempt_num += 1
            key_endpoint = _resolve_provider_endpoint(provider_name, cfg, api_key=secret) or endpoint
            pc = ProviderConfig(
                name=provider_name,
                api_key=secret,
                model=model_name,
                endpoint=key_endpoint,
            )
            t0 = time.perf_counter()
            try:
                content, actual_model, ms = _dispatch_provider_call(
                    pc,
                    messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timeout=timeout,
                    force_json=force_json,
                )
                pool.mark_success(entry.index)
                registry.record_activity(
                    agent_name=agent_name,
                    provider=provider_name,
                    key_label=entry.masked_id,
                    attempt=key_attempt_num,
                    outcome="success",
                    status_or_error="HTTP 200",
                    latency_ms=ms,
                    message=f"[{agent_name}] Request successful ({entry.short_label} · {ms}ms)",
                )
                return LLMResponse(
                    content=content,
                    provider=provider_name,
                    model=actual_model,
                    latency_ms=ms,
                    fallback_events=attempts,
                    key_label=entry.masked_id,
                )
            except Exception as exc:
                ms = int((time.perf_counter() - t0) * 1000)
                reason = _redact(str(exc), secret)
                lower = reason.lower()
                status_code = exc.status_code if isinstance(exc, _ProviderHTTPError) else None
                retry_after = exc.retry_after if isinstance(exc, _ProviderHTTPError) else None

                is_429 = status_code == 429 or "http 429" in lower or "rate limit" in lower
                is_auth = _is_auth_error(provider_name, status_code, reason)
                is_bad_request = (not is_auth) and (
                    status_code in (400, 404, 410)
                    or "http 400" in lower
                    or "http 404" in lower
                    or "http 410" in lower
                )

                attempts.append(
                    FallbackEvent(
                        provider=provider_name,
                        model=model_name,
                        reason=f"{entry.short_label}: {reason}",
                        latency_ms=ms,
                    )
                )

                if is_429:
                    pool.mark_rate_limited(entry.index, retry_after_seconds=retry_after, reason=reason)
                    registry.record_activity(
                        agent_name=agent_name,
                        provider=provider_name,
                        key_label=entry.masked_id,
                        attempt=key_attempt_num,
                        outcome="failed",
                        status_or_error="HTTP 429",
                        latency_ms=ms,
                        message=f"[{agent_name}] {entry.short_label} → HTTP 429",
                    )
                    next_entry = pool.get_eligible_key(exclude_indices=tried_indices)
                    if next_entry is not None:
                        registry.record_activity(
                            agent_name=agent_name,
                            provider=provider_name,
                            key_label=next_entry.masked_id,
                            attempt=key_attempt_num + 1,
                            outcome="switch",
                            status_or_error="key_rotation",
                            latency_ms=None,
                            message=f"[{agent_name}] Switching to {next_entry.short_label}",
                        )
                    continue

                if is_auth:
                    pool.mark_invalid(entry.index, reason=reason)
                    registry.record_activity(
                        agent_name=agent_name,
                        provider=provider_name,
                        key_label=entry.masked_id,
                        attempt=key_attempt_num,
                        outcome="failed",
                        status_or_error=f"HTTP {status_code or 401}",
                        latency_ms=ms,
                        message=f"[{agent_name}] {entry.short_label} → marked invalid ({reason[:80]})",
                    )
                    continue

                if is_bad_request:
                    # Do NOT rotate keys on malformed request / invalid model — move to next provider.
                    registry.record_activity(
                        agent_name=agent_name,
                        provider=provider_name,
                        key_label=entry.masked_id,
                        attempt=key_attempt_num,
                        outcome="failed",
                        status_or_error=f"HTTP {status_code or 400}",
                        latency_ms=ms,
                        message=f"[{agent_name}] {entry.short_label} → request/model error (no key rotation): {reason[:80]}",
                    )
                    break

                # Temporary error (5xx / timeout / connection error) -> rotate key with bounded retries
                pool.mark_temp_unavailable(entry.index, reason=reason)
                registry.record_activity(
                    agent_name=agent_name,
                    provider=provider_name,
                    key_label=entry.masked_id,
                    attempt=key_attempt_num,
                    outcome="failed",
                    status_or_error=f"HTTP {status_code}" if status_code else "timeout/temp_error",
                    latency_ms=ms,
                    message=f"[{agent_name}] {entry.short_label} → temporary error: {reason[:80]}",
                )
                continue

        # All keys for this provider failed -> log exhaustion and fall back to next provider
        if p_idx < len(order) - 1:
            next_provider = order[p_idx + 1]
            next_display = PROVIDER_DISPLAY_NAMES.get(next_provider, next_provider)
            registry.record_activity(
                agent_name=agent_name,
                provider=provider_name,
                key_label=f"{display} Pool",
                attempt=key_attempt_num,
                outcome="fallback",
                status_or_error="provider_exhausted",
                latency_ms=None,
                message=f"[{agent_name}] All {display} keys exhausted — falling back to {next_display}",
            )

    if not any_provider_configured:
        raise AllProvidersFailedError(
            "No LLM provider API keys are configured in backend/.env.",
            attempts=[],
        )

    summary = "; ".join(f"{a.provider}: {a.reason}" for a in attempts)
    raise AllProvidersFailedError(
        f"All configured LLM providers failed ({summary}).",
        attempts=attempts,
    )


def generate_structured_json(
    system_prompt: str,
    user_prompt: str,
    schema_cls: type[T],
    *,
    settings: Settings | None = None,
    only_provider: str | None = None,
    agent_name: str = "System",
    max_tokens: int = 2000,
) -> tuple[T, LLMResponse]:
    """Call LLM and validate JSON against a Pydantic schema with 1 bounded repair attempt."""
    schema_hint = json.dumps(schema_cls.model_json_schema(), ensure_ascii=True)
    full_system = (
        f"{system_prompt}\n"
        "Respond with ONLY valid JSON matching this JSON Schema (no markdown, no prose):\n"
        f"{schema_hint}"
    )

    resp = call_llm_with_fallback(
        full_system,
        user_prompt,
        settings=settings,
        only_provider=only_provider,
        agent_name=agent_name,
        force_json=True,
        max_tokens=max_tokens,
    )
    all_fallbacks = list(resp.fallback_events)
    total_ms = resp.latency_ms

    last_error = ""
    raw_content = resp.content
    for repair_idx in range(2):
        extracted = _extract_json_text(raw_content)
        try:
            parsed = json.loads(extracted)
            validated = schema_cls.model_validate(parsed)
            resp.fallback_events = all_fallbacks
            resp.latency_ms = total_ms
            return validated, resp
        except (json.JSONDecodeError, ValidationError) as exc:
            last_error = str(exc)[:300]
            if repair_idx == 1:
                break
            logger.warning(
                "Malformed JSON from %s/%s (%s); attempting 1 repair call",
                resp.provider,
                resp.model,
                last_error[:120],
            )
            repair_resp = call_llm_with_fallback(
                "Fix the JSON so it strictly matches the required schema. Return ONLY valid JSON.",
                f"Schema:\n{schema_hint}\n\nInvalid output:\n{raw_content[:2500]}\n\nValidation error:\n{last_error}",
                settings=settings,
                only_provider=only_provider,
                agent_name=f"{agent_name} (JSON Repair)",
                force_json=True,
                max_tokens=max_tokens,
                temperature=0.0,
            )
            raw_content = repair_resp.content
            total_ms += repair_resp.latency_ms
            all_fallbacks.extend(repair_resp.fallback_events)

    raise ValueError(
        f"LLM ({resp.provider}/{resp.model}) returned invalid structured JSON after repair attempt: {last_error}"
    )


def test_provider_connection(
    provider: str,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Test EVERY configured key individually for one provider (zero secrets exposed)."""
    cfg = settings or get_settings()
    name = provider.strip().lower()
    registry = get_key_registry()
    pool = registry.get_pool(name, configured_entries=cfg.get_provider_key_entries(name))
    model_name = get_provider_model(name, cfg)
    entries = pool.list_all_entries_snapshot()
    if not entries:
        return {
            "provider": name,
            "configured": False,
            "success": False,
            "model": model_name or None,
            "latency_ms": None,
            "key_label": None,
            "error": "No API keys configured in backend/.env.",
            "keys": [],
        }

    key_results: list[dict[str, Any]] = []
    first_ok: dict[str, Any] | None = None
    endpoint = _resolve_provider_endpoint(name, cfg)
    if endpoint is None:
        return {
            "provider": name,
            "configured": False,
            "success": False,
            "model": model_name or None,
            "latency_ms": None,
            "key_label": None,
            "error": "Missing CLOUDFLARE_ACCOUNT_ID or provider disabled in backend/.env.",
            "keys": [],
        }
    for idx, short_label, masked_id, source in entries:
        secret = pool.peek_secret(idx)
        key_endpoint = _resolve_provider_endpoint(name, cfg, api_key=secret) or endpoint
        pc = ProviderConfig(
            name=name,
            api_key=secret,
            model=model_name,
            endpoint=key_endpoint,
        )
        t0 = time.perf_counter()
        try:
            content, actual_model, ms = _dispatch_provider_call(
                pc,
                [
                    {"role": "system", "content": 'Reply with ONLY valid JSON: {"status": "ok"}'},
                    {"role": "user", "content": "Ping"},
                ],
                temperature=0.0,
                max_tokens=250,
                timeout=TEST_TIMEOUT_SECONDS,
                force_json=True,
            )
            pool.mark_success(idx)
            kr = {
                "index": idx,
                "label": short_label,
                "masked_id": masked_id,
                "source": source,
                "success": True,
                "status": "Success",
                "model": actual_model,
                "latency_ms": ms,
                "reply_preview": content.strip()[:60],
                "error": None,
            }
            if first_ok is None:
                first_ok = kr
        except Exception as exc:
            ms = int((time.perf_counter() - t0) * 1000)
            reason = _redact(str(exc), secret)
            lower = reason.lower()
            status_code = exc.status_code if isinstance(exc, _ProviderHTTPError) else None
            retry_after = exc.retry_after if isinstance(exc, _ProviderHTTPError) else None
            if _is_auth_error(name, status_code, reason):
                pool.mark_invalid(idx, reason=reason)
                st_label = "Invalid credentials"
            elif status_code == 410 or "http 410" in lower:
                st_label = "Model deprecated"
            elif status_code == 402 or "http 402" in lower:
                st_label = "Billing required"
            elif status_code == 429 or "http 429" in lower or "rate limit" in lower:
                pool.mark_rate_limited(idx, retry_after_seconds=retry_after, reason=reason)
                st_label = "Rate limited"
            elif "timeout" in lower or "network error" in lower or (status_code and status_code >= 500):
                # Do NOT permanently invalidate healthy keys on temporary network/timeout errors!
                pool.mark_temp_unavailable(idx, reason=reason, category="timeout")
                st_label = "Temporarily unavailable"
            else:
                st_label = "Request/model error"
            kr = {
                "index": idx,
                "label": short_label,
                "masked_id": masked_id,
                "source": source,
                "success": False,
                "status": st_label,
                "model": model_name,
                "latency_ms": ms,
                "reply_preview": None,
                "error": reason[:200],
            }
        key_results.append(kr)

    if first_ok is not None:
        return {
            "provider": name,
            "configured": True,
            "success": True,
            "model": first_ok["model"],
            "latency_ms": first_ok["latency_ms"],
            "key_label": first_ok["masked_id"],
            "reply_preview": first_ok["reply_preview"],
            "error": None,
            "keys": key_results,
        }

    return {
        "provider": name,
        "configured": True,
        "success": False,
        "model": model_name,
        "latency_ms": key_results[0]["latency_ms"] if key_results else None,
        "key_label": None,
        "reply_preview": None,
        "error": "; ".join(f"{k['label']}: {k['status']}" for k in key_results),
        "keys": key_results,
    }
