"""Thread-safe in-memory Multi-API-Key Manager per LLM provider.

Architecture note:
- Uses one isolated KeyManager pool per provider (never mixes keys across providers).
- State is in-memory for the current single-instance FastAPI deployment (not shared
  across multiple worker processes; no Redis dependency required).
- NEVER logs, serializes, or returns raw API keys — only masked IDs (`Groq Key 1: ****abcd`).
"""

from __future__ import annotations

import logging
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

logger = logging.getLogger("tripwise.llm.keys")

KeyStatus = Literal["active", "rate_limited", "invalid", "temporarily_unavailable"]

DEFAULT_RATE_LIMIT_COOLDOWN_SEC = 60.0
DEFAULT_TEMP_UNAVAILABLE_COOLDOWN_SEC = 15.0
MAX_ACTIVITY_LOG_ENTRIES = 200

PROVIDER_DISPLAY_NAMES: dict[str, str] = {
    "groq": "Groq",
    "gemini": "Gemini",
    "openrouter": "OpenRouter",
    "nvidia_nim": "NVIDIA NIM",
    "cloudflare": "Cloudflare Workers AI",
    "sambanova": "SambaNova Cloud",
    "cohere": "Cohere",
    "bytez": "Bytez",
    "huggingface": "Hugging Face",
}


def mask_api_key(raw_key: str) -> str:
    """Return only the last 4 characters masked (e.g. '****abcd')."""
    clean = (raw_key or "").strip()
    if len(clean) <= 4:
        return "****"
    return f"****{clean[-4:]}"


def _iso_now() -> str:
    return datetime.now(UTC).isoformat()


@dataclass
class KeyEntry:
    provider: str
    index: int  # 1-based display index
    _secret: str = field(repr=False)
    source: str = "single"  # csv | numbered | single | runtime
    status: KeyStatus = "active"
    consecutive_failures: int = 0
    last_used_at: str | None = None
    last_success_at: str | None = None
    cooldown_until_monotonic: float | None = None
    cooldown_until_iso: str | None = None
    last_error: str | None = None
    last_error_category: str | None = None  # invalid_credentials | rate_limited | timeout | server_error | request_error

    @property
    def short_label(self) -> str:
        display = PROVIDER_DISPLAY_NAMES.get(self.provider, self.provider)
        return f"{display} Key {self.index}"

    @property
    def masked_id(self) -> str:
        return f"{self.short_label}: {mask_api_key(self._secret)}"

    def to_status_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "label": self.short_label,
            "masked_id": self.masked_id,
            "source": self.source,
            "status": self.status,
            "consecutive_failures": self.consecutive_failures,
            "last_used_at": self.last_used_at,
            "last_success_at": self.last_success_at,
            "cooldown_until": self.cooldown_until_iso,
            "last_error": self.last_error,
            "last_error_category": self.last_error_category,
        }


@dataclass
class KeyActivityEvent:
    timestamp: str
    agent_name: str
    provider: str
    key_label: str
    attempt: int
    outcome: str  # success | failed | switch | fallback
    status_or_error: str
    latency_ms: int | None
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "agent_name": self.agent_name,
            "provider": self.provider,
            "key_label": self.key_label,
            "attempt": self.attempt,
            "outcome": self.outcome,
            "status_or_error": self.status_or_error,
            "latency_ms": self.latency_ms,
            "message": self.message,
        }


class KeyManager:
    """Concurrency-safe key pool for a SINGLE LLM provider."""

    def __init__(self, provider: str, keys: list[str] | None = None) -> None:
        self.provider = provider
        self.enabled: bool = True
        self._lock = threading.Lock()
        self._entries: list[KeyEntry] = []
        self._current_index: int | None = None
        self._next_index: int = 1
        self._source_fingerprint: tuple[str, ...] = ()
        if keys:
            self.sync_from_config(keys)

    def sync_from_config_with_sources(self, entries: list[tuple[str, str]]) -> None:
        """Load `(key, source)` pairs from config only when the configured list changes."""
        cleaned: list[tuple[str, str]] = []
        seen: set[str] = set()
        for k, src in entries:
            c = (k or "").strip()
            if c and c not in seen:
                seen.add(c)
                cleaned.append((c, src or "single"))
        fp = tuple(k for k, _ in cleaned)
        with self._lock:
            if fp == self._source_fingerprint:
                return
            self._entries = [
                KeyEntry(provider=self.provider, index=i + 1, _secret=key, source=src)
                for i, (key, src) in enumerate(cleaned)
            ]
            self._next_index = len(self._entries) + 1
            self._current_index = self._entries[0].index if self._entries else None
            self._source_fingerprint = fp

    def sync_from_config(self, keys: list[str]) -> None:
        """Load keys from config only when the configured list changes."""
        self.sync_from_config_with_sources([(k, "single") for k in keys])

    def set_enabled(self, enabled: bool) -> None:
        with self._lock:
            self.enabled = bool(enabled)

    def is_enabled(self) -> bool:
        with self._lock:
            return self.enabled

    def list_all_entries_snapshot(self) -> list[tuple[int, str, str, str]]:
        """Return `(index, short_label, masked_id, source)` for individual testing."""
        with self._lock:
            return [(e.index, e.short_label, e.masked_id, e.source) for e in self._entries]

    def _recover_expired_locked(self) -> None:
        now_m = time.monotonic()
        for entry in self._entries:
            if (
                entry.status in {"rate_limited", "temporarily_unavailable"}
                and entry.cooldown_until_monotonic is not None
                and now_m >= entry.cooldown_until_monotonic
            ):
                entry.status = "active"
                entry.cooldown_until_monotonic = None
                entry.cooldown_until_iso = None
                entry.last_error = None
                logger.info("Key recovered from cooldown | %s", entry.masked_id)

    def _find_locked(self, index: int) -> KeyEntry | None:
        for entry in self._entries:
            if entry.index == index:
                return entry
        return None

    def get_eligible_key(self, exclude_indices: set[int] | None = None) -> KeyEntry | None:
        """Select the current active key (no rotation on success), or next eligible key."""
        excluded = exclude_indices or set()
        with self._lock:
            self._recover_expired_locked()
            # Stick with current active key if valid and not excluded
            if self._current_index is not None and self._current_index not in excluded:
                cur = self._find_locked(self._current_index)
                if cur is not None and cur.status == "active":
                    cur.last_used_at = _iso_now()
                    return cur
            for entry in self._entries:
                if entry.status == "active" and entry.index not in excluded:
                    self._current_index = entry.index
                    entry.last_used_at = _iso_now()
                    return entry
            return None

    def peek_secret(self, index: int) -> str:
        with self._lock:
            entry = self._find_locked(index)
            return entry._secret if entry else ""

    def mark_success(self, index: int) -> None:
        with self._lock:
            entry = self._find_locked(index)
            if entry is None:
                return
            entry.status = "active"
            entry.consecutive_failures = 0
            entry.last_success_at = _iso_now()
            entry.cooldown_until_monotonic = None
            entry.cooldown_until_iso = None
            entry.last_error = None
            entry.last_error_category = None
            self._current_index = entry.index

    def mark_rate_limited(self, index: int, retry_after_seconds: float | None = None, reason: str = "HTTP 429") -> float:
        cooldown = (
            max(1.0, min(600.0, float(retry_after_seconds)))
            if retry_after_seconds is not None
            else DEFAULT_RATE_LIMIT_COOLDOWN_SEC
        )
        with self._lock:
            entry = self._find_locked(index)
            if entry is None:
                return cooldown
            entry.status = "rate_limited"
            entry.consecutive_failures += 1
            entry.cooldown_until_monotonic = time.monotonic() + cooldown
            entry.cooldown_until_iso = datetime.fromtimestamp(
                time.time() + cooldown, tz=UTC
            ).isoformat()
            entry.last_error = reason[:180]
            entry.last_error_category = "rate_limited"
            if self._current_index == index:
                self._current_index = None
            return cooldown

    def mark_invalid(self, index: int, reason: str = "HTTP 401/403") -> None:
        with self._lock:
            entry = self._find_locked(index)
            if entry is None:
                return
            entry.status = "invalid"
            entry.consecutive_failures += 1
            entry.cooldown_until_monotonic = None
            entry.cooldown_until_iso = None
            entry.last_error = reason[:180]
            entry.last_error_category = "invalid_credentials"
            if self._current_index == index:
                self._current_index = None

    def mark_temp_unavailable(
        self,
        index: int,
        reason: str = "Temporary error",
        cooldown_seconds: float = DEFAULT_TEMP_UNAVAILABLE_COOLDOWN_SEC,
        category: str = "timeout",
    ) -> None:
        with self._lock:
            entry = self._find_locked(index)
            if entry is None:
                return
            entry.status = "temporarily_unavailable"
            entry.consecutive_failures += 1
            entry.cooldown_until_monotonic = time.monotonic() + cooldown_seconds
            entry.cooldown_until_iso = datetime.fromtimestamp(
                time.time() + cooldown_seconds, tz=UTC
            ).isoformat()
            entry.last_error = reason[:180]
            entry.last_error_category = category
            if self._current_index == index:
                self._current_index = None

    def add_key(self, raw_key: str) -> dict[str, Any]:
        clean = (raw_key or "").strip()
        if not clean:
            raise ValueError("API key cannot be empty.")
        with self._lock:
            for existing in self._entries:
                if existing._secret == clean:
                    raise ValueError("This key is already present in the provider pool.")
            entry = KeyEntry(provider=self.provider, index=self._next_index, _secret=clean, source="runtime")
            self._next_index += 1
            self._entries.append(entry)
            if self._current_index is None:
                self._current_index = entry.index
            return entry.to_status_dict()

    def remove_key(self, index: int) -> bool:
        with self._lock:
            for i, entry in enumerate(self._entries):
                if entry.index == index:
                    del self._entries[i]
                    if self._current_index == index:
                        self._current_index = self._entries[0].index if self._entries else None
                    return True
            return False

    def has_keys(self) -> bool:
        with self._lock:
            return len(self._entries) > 0

    def status_snapshot(self) -> dict[str, Any]:
        with self._lock:
            self._recover_expired_locked()
            counts = {"active": 0, "rate_limited": 0, "invalid": 0, "temporarily_unavailable": 0}
            last_success: str | None = None
            current_masked: str | None = None
            for e in self._entries:
                counts[e.status] = counts.get(e.status, 0) + 1
                if e.last_success_at and (last_success is None or e.last_success_at > last_success):
                    last_success = e.last_success_at
                if self._current_index == e.index:
                    current_masked = e.masked_id
            return {
                "provider": self.provider,
                "display_name": PROVIDER_DISPLAY_NAMES.get(self.provider, self.provider),
                "enabled": self.enabled,
                "total_keys": len(self._entries),
                "active_keys": counts["active"],
                "rate_limited_keys": counts["rate_limited"],
                "invalid_keys": counts["invalid"],
                "temporarily_unavailable_keys": counts["temporarily_unavailable"],
                "current_key": current_masked,
                "last_success_at": last_success,
                "keys": [e.to_status_dict() for e in self._entries],
            }


class KeyPoolRegistry:
    """Process-wide registry holding one isolated KeyManager per provider + bounded activity log."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._pools: dict[str, KeyManager] = {}
        self._activity: deque[KeyActivityEvent] = deque(maxlen=MAX_ACTIVITY_LOG_ENTRIES)

    def get_pool(
        self,
        provider: str,
        configured_keys: list[str] | None = None,
        configured_entries: list[tuple[str, str]] | None = None,
    ) -> KeyManager:
        key = provider.strip().lower()
        with self._lock:
            pool = self._pools.get(key)
            if pool is None:
                pool = KeyManager(key)
                self._pools[key] = pool
        if configured_entries is not None:
            pool.sync_from_config_with_sources(configured_entries)
        elif configured_keys is not None:
            pool.sync_from_config(configured_keys)
        return pool

    def reset_provider(self, provider: str, keys: list[str] | None = None) -> KeyManager:
        """Create a fresh isolated pool (used mainly in unit tests)."""
        key = provider.strip().lower()
        pool = KeyManager(key, keys)
        with self._lock:
            self._pools[key] = pool
        return pool

    def record_activity(
        self,
        *,
        agent_name: str,
        provider: str,
        key_label: str,
        attempt: int,
        outcome: str,
        status_or_error: str,
        latency_ms: int | None,
        message: str,
    ) -> None:
        event = KeyActivityEvent(
            timestamp=_iso_now(),
            agent_name=agent_name,
            provider=provider,
            key_label=key_label,
            attempt=attempt,
            outcome=outcome,
            status_or_error=status_or_error,
            latency_ms=latency_ms,
            message=message,
        )
        with self._lock:
            self._activity.appendleft(event)
        logger.info("%s", message)

    def get_activity(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            return [ev.to_dict() for ev in list(self._activity)[:limit]]

    def clear_activity(self) -> None:
        with self._lock:
            self._activity.clear()


_registry = KeyPoolRegistry()


def get_key_registry() -> KeyPoolRegistry:
    return _registry
