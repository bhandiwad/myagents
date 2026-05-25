"""Anthropic Claude implementation of the ModelGateway protocol."""

from __future__ import annotations

from typing import Any

from anthropic import AsyncAnthropic

from .base import GatewayMessage, GatewayResponse


class AnthropicGateway:
    provider = "anthropic"

    def __init__(self, api_key: str, model: str) -> None:
        self.model = model
        self._client = AsyncAnthropic(api_key=api_key)

    async def complete(
        self,
        messages: list[GatewayMessage],
        *,
        system: str | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.2,
        extra: dict[str, Any] | None = None,
    ) -> GatewayResponse:
        # Anthropic expects system separately; user/assistant pairs in messages.
        anthropic_messages = [
            {"role": m.role, "content": m.content}
            for m in messages
            if m.role in ("user", "assistant")
        ]
        # If any system message slipped through messages[], promote it.
        if system is None:
            sys_msgs = [m.content for m in messages if m.role == "system"]
            system = "\n\n".join(sys_msgs) if sys_msgs else None

        resp = await self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system or "",
            messages=anthropic_messages,
            **(extra or {}),
        )

        text = "".join(
            block.text for block in resp.content if getattr(block, "type", None) == "text"
        )
        return GatewayResponse(
            text=text,
            model=resp.model,
            provider=self.provider,
            usage={
                "input_tokens": resp.usage.input_tokens,
                "output_tokens": resp.usage.output_tokens,
            },
        )
