"""Append-only audit log with rolling hash chain.

Schema is intentionally generic so all three verticals (kyc / tender / credit) write
to the same table. `payload` is JSON for arbitrary per-event detail.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from sqlmodel import Field, SQLModel, select
from sqlmodel.ext.asyncio.session import AsyncSession


class AuditEvent(SQLModel, table=True):
    __tablename__ = "audit_events"

    id: int | None = Field(default=None, primary_key=True)
    case_id: str = Field(index=True)
    ts: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)
    actor: str  # "system" | "analyst:<id>" | "agent:<node>"
    action: str  # e.g., "checkpoint.approved", "llm.call", "connector.pep.hit"
    payload_json: str = Field(default="{}")
    prev_hash: str = Field(default="")
    hash: str = Field(default="")


def _ts_canonical(ts: datetime) -> str:
    """Canonical, tz-stable string form that survives SQLite round-trips.

    SQLite stores datetimes as ISO strings but drops tzinfo. We force UTC and
    strip tzinfo so both the append-side and verify-side see identical bytes.
    """
    if ts.tzinfo is not None:
        ts = ts.astimezone(timezone.utc).replace(tzinfo=None)
    # microsecond precision matches Python's default isoformat output
    return ts.isoformat(timespec="microseconds")


def _compute_hash(prev_hash: str, ts: datetime, actor: str, action: str, payload_json: str) -> str:
    body = f"{prev_hash}|{_ts_canonical(ts)}|{actor}|{action}|{payload_json}"
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


class AuditLog:
    """Single entry point for writing audit events.

    Verticals should never instantiate this directly — use the `audit_log` singleton.
    """

    async def append(
        self,
        session: AsyncSession,
        *,
        case_id: str,
        actor: str,
        action: str,
        payload: dict[str, Any] | None = None,
    ) -> AuditEvent:
        # Find prev hash for this case (rolling chain per case).
        result = await session.execute(
            select(AuditEvent)
            .where(AuditEvent.case_id == case_id)
            .order_by(AuditEvent.id.desc())  # type: ignore[arg-type]
            .limit(1)
        )
        prev: AuditEvent | None = result.scalar_one_or_none()
        prev_hash = prev.hash if prev else ""

        ts = datetime.now(timezone.utc)
        payload_json = json.dumps(payload or {}, default=str, sort_keys=True)
        event_hash = _compute_hash(prev_hash, ts, actor, action, payload_json)

        evt = AuditEvent(
            case_id=case_id,
            ts=ts,
            actor=actor,
            action=action,
            payload_json=payload_json,
            prev_hash=prev_hash,
            hash=event_hash,
        )
        session.add(evt)
        await session.flush()
        return evt

    async def verify_chain(self, session: AsyncSession, case_id: str) -> tuple[bool, int]:
        """Returns (ok, broken_at_event_id_or_-1).

        Recomputes every hash; if any mismatch, the chain has been tampered with.
        """
        result = await session.execute(
            select(AuditEvent)
            .where(AuditEvent.case_id == case_id)
            .order_by(AuditEvent.id.asc())  # type: ignore[arg-type]
        )
        events = result.scalars().all()
        prev_hash = ""
        for e in events:
            expected = _compute_hash(prev_hash, e.ts, e.actor, e.action, e.payload_json)
            if expected != e.hash or e.prev_hash != prev_hash:
                return (False, e.id or -1)
            prev_hash = e.hash
        return (True, -1)


audit_log = AuditLog()
