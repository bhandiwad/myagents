"""PEP (Politically Exposed Person) connector.

Real sources to wire later: EveryPolitician, Wikidata, OpenSanctions PEP set,
Election Commission of India member databases.
"""

from __future__ import annotations

from rapidfuzz import fuzz

from blueprint.connectors import ConnectorResult

from ._fixtures import fixture


class PEPConnector:
    name = "pep"

    async def search(self, *, name: str, country: str | None = None) -> ConnectorResult:
        records: list[dict] = fixture("pep", "records", [])
        hits: list[dict] = []
        for r in records:
            score = fuzz.WRatio(name.lower(), r["name"].lower())
            if score >= 88 and (country is None or r.get("country") == country):
                hits.append({**r, "match_score": score})
        return ConnectorResult(
            connector=self.name,
            query={"name": name, "country": country},
            hits=hits,
            citations=[h.get("source", "") for h in hits if h.get("source")],
        )
