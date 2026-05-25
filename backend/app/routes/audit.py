"""Audit log viewer + tamper verification."""

from __future__ import annotations

import json

from fastapi import APIRouter
from pydantic import BaseModel
from sqlmodel import select

from app.db import session_scope
from blueprint.audit import audit_log
from blueprint.audit.log import AuditEvent

router = APIRouter(prefix="/api/audit", tags=["audit"])


class AuditEventView(BaseModel):
    id: int
    case_id: str
    ts: str
    actor: str
    action: str
    payload: dict
    prev_hash: str
    hash: str

    @classmethod
    def from_orm_(cls, e: AuditEvent) -> "AuditEventView":
        return cls(
            id=e.id or 0,
            case_id=e.case_id,
            ts=e.ts.isoformat(),
            actor=e.actor,
            action=e.action,
            payload=json.loads(e.payload_json or "{}"),
            prev_hash=e.prev_hash,
            hash=e.hash,
        )


@router.get("/case/{case_id}", response_model=list[AuditEventView])
async def case_trail(case_id: str) -> list[AuditEventView]:
    async with session_scope() as s:
        rows = (
            await s.execute(
                select(AuditEvent)
                .where(AuditEvent.case_id == case_id)
                .order_by(AuditEvent.id.asc())  # type: ignore[arg-type]
            )
        ).scalars().all()
        return [AuditEventView.from_orm_(e) for e in rows]


@router.get("/case/{case_id}/verify")
async def verify_chain(case_id: str) -> dict:
    async with session_scope() as s:
        ok, broken_id = await audit_log.verify_chain(s, case_id)
        return {"ok": ok, "broken_at_event_id": broken_id}
