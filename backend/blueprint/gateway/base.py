"""Provider-agnostic gateway protocol.

Verticals always talk to this interface. Concrete providers (Anthropic, InfinitAI,
sovereign models) implement it.
"""

from __future__ import annotations

from typing import Any, Literal, Protocol

from pydantic import BaseModel

Role = Literal["system", "user", "assistant"]


class GatewayMessage(BaseModel):
    role: Role
    content: str


class GatewayResponse(BaseModel):
    text: str
    model: str
    provider: str
    usage: dict[str, Any] = {}
    raw: dict[str, Any] | None = None


class ModelGateway(Protocol):
    """Every provider implements this."""

    provider: str
    model: str

    async def complete(
        self,
        messages: list[GatewayMessage],
        *,
        system: str | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.2,
        extra: dict[str, Any] | None = None,
    ) -> GatewayResponse:
        ...
