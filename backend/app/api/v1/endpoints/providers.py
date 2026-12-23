"""Real LLM provider status, multi-key pool management, and connection tests.

Security: Raw API keys are NEVER returned in any API response or logged.
Only masked identifiers (e.g. `Groq Key 1: ****abcd`) are exposed.
State is in-memory for a single FastAPI worker instance.
"""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.deps import require_admin
from app.services.key_manager import get_key_registry
from app.services.llm_service import get_provider_model, test_provider_connection

router = APIRouter(
    prefix="/providers",
    tags=["providers"],
    dependencies=[Depends(require_admin)],
)

ProviderName = Literal[
    "groq",
    "gemini",
    "openrouter",
    "nvidia_nim",
    "cloudflare",
    "cohere",
    "sambanova",
    "bytez",
    "huggingface",
]


class ProviderTestRequest(BaseModel):
    provider: ProviderName | None = None


class AddProviderKeyRequest(BaseModel):
    provider: ProviderName
    api_key: str = Field(min_length=6, max_length=300)


class ToggleProviderRequest(BaseModel):
    enabled: bool


@router.get("/status")
def get_providers_status() -> dict:
    """Return provider status, masked key-pool counts, and recent key-rotation activity."""
    settings = get_settings()
    registry = get_key_registry()
    providers = []
    for name in settings.provider_priority_list:
        pool = registry.get_pool(name, configured_entries=settings.get_provider_key_entries(name))
        snapshot = pool.status_snapshot()
        providers.append(
            {
                "provider": name,
                "display_name": snapshot["display_name"],
                "enabled": snapshot["enabled"],
                "configured": snapshot["total_keys"] > 0,
                "model": get_provider_model(name, settings),
                "key_pool": snapshot,
            }
        )
    return {
        "priority_order": settings.provider_priority_list,
        "state_scope": "in_memory_single_instance",
        "providers": providers,
        "activity_log": registry.get_activity(limit=40),
    }


@router.post("/keys", status_code=status.HTTP_201_CREATED)
def add_provider_key(payload: AddProviderKeyRequest) -> dict:
    """Add a runtime API key to a provider's in-memory pool (returns masked ID only)."""
    settings = get_settings()
    pool = get_key_registry().get_pool(
        payload.provider, settings.get_provider_keys(payload.provider)
    )
    try:
        masked_entry = pool.add_key(payload.api_key)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    return {"provider": payload.provider, "key": masked_entry}


@router.delete("/keys/{provider}/{key_index}", status_code=status.HTTP_200_OK)
def remove_provider_key(provider: ProviderName, key_index: int) -> dict:
    """Remove a key by its 1-based pool index from a provider's in-memory pool."""
    settings = get_settings()
    pool = get_key_registry().get_pool(provider, settings.get_provider_keys(provider))
    removed = pool.remove_key(key_index)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Key index not found in provider pool.",
        )
    return {"provider": provider, "removed_index": key_index}


@router.post("/{provider}/toggle", status_code=status.HTTP_200_OK)
def toggle_provider(provider: ProviderName, payload: ToggleProviderRequest) -> dict:
    """Enable or disable a provider in the in-memory fallback chain."""
    settings = get_settings()
    pool = get_key_registry().get_pool(
        provider, configured_entries=settings.get_provider_key_entries(provider)
    )
    pool.set_enabled(payload.enabled)
    return {"provider": provider, "enabled": pool.is_enabled()}


@router.post("/test")
def run_provider_test(payload: ProviderTestRequest) -> dict:
    """Send a real minimal JSON prompt to every key of one or all configured providers.

    Returns HTTP 200 with per-provider/per-key diagnostics (`success: false` and exact
    status category like `Model deprecated` or `Billing required` when upstream fails).
    """
    settings = get_settings()
    targets = [payload.provider] if payload.provider else settings.provider_priority_list
    results = [test_provider_connection(name, settings) for name in targets]
    failed_count = sum(1 for r in results if not r.get("success"))
    return {
        "all_healthy": failed_count == 0,
        "failed_count": failed_count,
        "results": results,
    }
