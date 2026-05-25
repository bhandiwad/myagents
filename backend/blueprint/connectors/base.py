"""Generic connector contract."""

from __future__ import annotations

from typing import Any, Protocol

from pydantic import BaseModel


class ConnectorResult(BaseModel):
    """Standard shape every connector returns.

    `hits` is the structured payload; `citations` are URLs/document references the
    vertical can show to the analyst and embed in the audit log.
    """

    connector: str
    query: dict[str, Any]
    hits: list[dict[str, Any]] = []
    citations: list[str] = []
    raw: dict[str, Any] | None = None
    mock: bool = True  # set False on real connectors


class ConnectorProtocol(Protocol):
    name: str

    async def search(self, **query: Any) -> ConnectorResult:
        ...
