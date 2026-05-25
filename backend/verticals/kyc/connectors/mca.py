"""MCA (Ministry of Corporate Affairs) directorships connector.

Catches hidden business interests — the highest-value Step 0 check for SME / HNWI
onboarding in India. Real source: MCA21 / DIN lookup.
"""

from __future__ import annotations

from blueprint.connectors import ConnectorResult

from ._fixtures import fixture


class MCADirectorshipsConnector:
    name = "mca_directorships"

    async def search(self, *, name: str, din: str | None = None) -> ConnectorResult:
        records: list[dict] = fixture("mca", "records", [])
        hits = [
            r
            for r in records
            if (din and r.get("din") == din)
            or r.get("director_name", "").lower() == name.lower()
        ]
        return ConnectorResult(
            connector=self.name,
            query={"name": name, "din": din},
            hits=hits,
            citations=[f"mca://din/{h.get('din')}" for h in hits if h.get("din")],
        )
