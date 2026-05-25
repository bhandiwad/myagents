"""Adverse media connector.

Real sources to wire later: Google News API, Bing News, Indian Express / The Hindu
archives, regulatory press releases (RBI, SEBI, MCA), court judgement databases.
"""

from __future__ import annotations

from blueprint.connectors import ConnectorResult

from ._fixtures import fixture


class AdverseMediaConnector:
    name = "adverse_media"

    async def search(self, *, name: str) -> ConnectorResult:
        records: list[dict] = fixture("adverse_media", "records", [])
        hits = [r for r in records if name.lower() in r.get("subject", "").lower()]
        return ConnectorResult(
            connector=self.name,
            query={"name": name},
            hits=hits,
            citations=[h.get("url", "") for h in hits if h.get("url")],
        )
