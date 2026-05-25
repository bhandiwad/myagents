"""GST status connector.

Real source: GSTN public search (https://services.gst.gov.in). Useful for SME
verification — registered/active/cancelled, principal place of business, tax filing
cadence.
"""

from __future__ import annotations

from blueprint.connectors import ConnectorResult

from ._fixtures import fixture


class GSTStatusConnector:
    name = "gst_status"

    async def search(self, *, gstin: str) -> ConnectorResult:
        records: dict[str, dict] = fixture("gst", "by_gstin", {})
        rec = records.get(gstin.upper())
        return ConnectorResult(
            connector=self.name,
            query={"gstin": gstin},
            hits=[rec] if rec else [],
            citations=[f"gst://gstin/{gstin.upper()}"] if rec else [],
        )
