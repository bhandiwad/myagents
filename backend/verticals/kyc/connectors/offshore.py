"""Offshore leaks connector (ICIJ-style).

Real source: ICIJ Offshore Leaks Database, Panama/Paradise/Pandora Papers.
For the demo we check a simple fixture of names.
"""

from __future__ import annotations

from rapidfuzz import fuzz

from blueprint.connectors import ConnectorResult

from ._fixtures import fixture


class OffshoreLeaksConnector:
    name = "offshore_leaks"

    async def search(self, *, name: str) -> ConnectorResult:
        records: list[dict] = fixture("offshore", "records", [])
        hits: list[dict] = []
        for r in records:
            score = fuzz.WRatio(name.lower(), r["name"].lower())
            if score >= 90:
                hits.append({**r, "match_score": score})
        return ConnectorResult(
            connector=self.name,
            query={"name": name},
            hits=hits,
            citations=[h.get("source", "") for h in hits if h.get("source")],
        )
