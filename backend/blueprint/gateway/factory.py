"""Gateway selection. Add new providers here (InfinitAI, sovereign models, OpenAI…)."""

from __future__ import annotations

from functools import lru_cache

from app.config import get_settings

from .anthropic_gateway import AnthropicGateway
from .base import ModelGateway


@lru_cache
def get_gateway() -> ModelGateway:
    settings = get_settings()
    provider = settings.sify_gateway_provider.lower()

    if provider == "anthropic":
        return AnthropicGateway(
            api_key=settings.anthropic_api_key,
            model=settings.sify_gateway_model,
        )

    # Future: infinitai, openai, sovereign-azure, sovereign-private
    raise ValueError(
        f"Unknown SIFY_GATEWAY_PROVIDER={provider!r}. "
        "Add an implementation in blueprint/gateway/ and register it here."
    )
