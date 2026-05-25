"""Sanctions screening connector.

Real sources to wire later: OFAC SDN, UN Consolidated, EU Consolidated, UK HMT,
MHA UAPA list, RBI sanctions notifications.
"""

from __future__ import annotations

from rapidfuzz import fuzz

from blueprint.connectors import ConnectorResult

from ._fixtures import fixture


class SanctionsConnector:
    name = "sanctions"

    async def search(self, *, name: str) -> ConnectorResult:
        records: list[dict] = fixture("sanctions", "records", [])
        hits: list[dict] = []
        for r in records:
            score = fuzz.WRatio(name.lower(), r["name"].lower())
            if score >= 88:
                hits.append({**r, "match_score": score})
        return ConnectorResult(
            connector=self.name,
            query={"name": name},
            hits=hits,
            citations=[h.get("source", "") for h in hits if h.get("source")],
        )
