"""Sify Agentic Blueprint — shared platform layer.

Reused across verticals (kyc, tender, credit). Contains:
- gateway/    Model gateway (single seam where InfinitAI / sovereign models plug in)
- hitl/       Checkpoint primitive + state machine helpers for HITL pauses
- audit/      Append-only, hash-chained audit log
- connectors/ Pluggable connector framework with mock + real implementations
- ingestion/  Document parsing (PDF, image OCR, structured extraction)
"""
