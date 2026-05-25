"""Connector framework.

A Connector is a typed wrapper around an external data source. Two-tier design:

  ConnectorProtocol  ← typed interface
       ↑
  MockConnector       ← fixture-based, for demos and tests
  RealConnector       ← real API (UIDAI/CKYC/CERSAI/MCA/CIBIL/GST/...)

The vertical never knows which one is wired up — only that the contract is honoured.
This keeps the demo runnable without secrets, and lets prod swap in real APIs later.
"""

from .base import ConnectorResult, ConnectorProtocol

__all__ = ["ConnectorResult", "ConnectorProtocol"]
