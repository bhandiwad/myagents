"""Model gateway — single seam where the LLM provider is selected.

Today: Anthropic Claude.
Tomorrow: Sify InfinitAI, customer-private cloud models, or any sovereign provider.
Verticals never import provider SDKs directly — they call `gateway.complete(...)`.
"""

from .base import GatewayMessage, GatewayResponse, ModelGateway
from .factory import get_gateway

__all__ = ["GatewayMessage", "GatewayResponse", "ModelGateway", "get_gateway"]
