"""CIBIL signal connector (demo placeholder).

We do NOT pull a real CIBIL score in the demo — that requires consented commercial
access. We expose a coarse signal (CLEAN / FLAGGED / DEFAULTER) so the workflow
can demonstrate the integration shape.
"""

from __future__ import annotations

from blueprint.connectors import ConnectorResult

from ._fixtures import fixture


class CIBILSignalConnector:
    name = "cibil_signal"

    async def search(self, *, pan: str) -> ConnectorResult:
        records: dict[str, dict] = fixture("cibil", "by_pan", {})
        rec = records.get(pan.upper())
        hits = [rec] if rec else []
        return ConnectorResult(
            connector=self.name,
            query={"pan": pan},
            hits=hits,
            citations=[f"cibil://pan/{pan.upper()}"] if rec else [],
        )
