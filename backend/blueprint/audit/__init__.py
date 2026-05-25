"""Append-only, hash-chained audit log.

Every checkpoint decision, every LLM call, every connector hit is logged.
The PDF / Excel report is generated *from* this log — not written separately.
Hash chain = tampering detection.
"""

from .log import AuditEvent, AuditLog, audit_log

__all__ = ["AuditEvent", "AuditLog", "audit_log"]
