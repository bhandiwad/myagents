"""HITL checkpoint review + decision."""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlmodel import select

from app.db import session_scope
from app.models import Case, CaseStatus
from app.workflow_runner import resume_run
from blueprint.hitl.models import Checkpoint, CheckpointDecision, CheckpointStatus

router = APIRouter(prefix="/api/checkpoints", tags=["checkpoints"])


class CheckpointView(BaseModel):
    id: int
    case_id: str
    gate_key: str
    gate_title: str
    summary: str
    evidence: dict
    status: str
    decision_notes: str
    decided_by: str | None
    decided_at: str | None

    @classmethod
    def from_orm_(cls, cp: Checkpoint) -> "CheckpointView":
        return cls(
            id=cp.id or 0,
            case_id=cp.case_id,
            gate_key=cp.gate_key,
            gate_title=cp.gate_title,
            summary=cp.summary,
            evidence=json.loads(cp.evidence_json or "{}"),
            status=cp.status.value,
            decision_notes=cp.decision_notes,
            decided_by=cp.decided_by,
            decided_at=cp.decided_at.isoformat() if cp.decided_at else None,
        )


class DecisionRequest(BaseModel):
    decision: CheckpointDecision
    notes: str = ""
    analyst_id: str = "analyst:demo"


@router.get("/queue", response_model=list[CheckpointView])
async def queue() -> list[CheckpointView]:
    async with session_scope() as s:
        rows = (
            await s.execute(
                select(Checkpoint)
                .where(Checkpoint.status == CheckpointStatus.PENDING)
                .order_by(Checkpoint.created_at.asc())  # type: ignore[arg-type]
            )
        ).scalars().all()
        return [CheckpointView.from_orm_(cp) for cp in rows]


@router.get("/by-case/{case_id}", response_model=list[CheckpointView])
async def by_case(case_id: str) -> list[CheckpointView]:
    async with session_scope() as s:
        rows = (
            await s.execute(
                select(Checkpoint)
                .where(Checkpoint.case_id == case_id)
                .order_by(Checkpoint.id.asc())  # type: ignore[arg-type]
            )
        ).scalars().all()
        return [CheckpointView.from_orm_(cp) for cp in rows]


@router.post("/{checkpoint_id}/decision", response_model=CheckpointView)
async def decide(checkpoint_id: int, req: DecisionRequest) -> CheckpointView:
    async with session_scope() as s:
        cp = await s.get(Checkpoint, checkpoint_id)
        if not cp:
            raise HTTPException(404, "checkpoint not found")
        if cp.status != CheckpointStatus.PENDING:
            raise HTTPException(409, f"already decided ({cp.status.value})")

        from datetime import datetime, timezone

        cp.status = {
            CheckpointDecision.APPROVE: CheckpointStatus.APPROVED,
            CheckpointDecision.REJECT: CheckpointStatus.REJECTED,
            CheckpointDecision.ESCALATE: CheckpointStatus.ESCALATED,
        }[req.decision]
        cp.decided_by = req.analyst_id
        cp.decided_at = datetime.now(timezone.utc)
        cp.decision_notes = req.notes
        await s.flush()

        # Resume the workflow.
        case = await s.get(Case, cp.case_id)
        if not case:
            raise HTTPException(500, "owning case missing")

        next_cp = await resume_run(
            s,
            case_id=case.id,
            thread_id=case.thread_id,
            decision=req.decision.value,
            notes=req.notes,
            actor=req.analyst_id,
        )

        if next_cp:
            case.current_gate_key = next_cp.gate_key
            case.status = CaseStatus.AWAITING_ANALYST
        else:
            case.current_gate_key = None
            case.status = CaseStatus.APPROVED
        await s.flush()
        return CheckpointView.from_orm_(cp)
