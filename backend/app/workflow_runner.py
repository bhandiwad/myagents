"""Glue between the FastAPI routes and the LangGraph workflow.

Responsibilities:
- Hold a single compiled workflow instance (process-wide).
- Start a new run for a case (creates a thread_id).
- Resume a run when an analyst approves/rejects/escalates a checkpoint.
- Translate LangGraph interrupts into Checkpoint DB rows + audit events.
"""

from __future__ import annotations

import json
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from blueprint.audit import audit_log
from blueprint.hitl.models import Checkpoint, CheckpointStatus
from verticals.kyc.gates import GATE_BY_KEY
from verticals.kyc.state import KYCState
from verticals.kyc.workflow import build_workflow


# In-memory checkpointer is fine for the demo. Swap to AsyncPostgresSaver for prod.
_checkpointer = MemorySaver()
_workflow = build_workflow(checkpointer=_checkpointer)


def _config(thread_id: str) -> dict[str, Any]:
    return {"configurable": {"thread_id": thread_id}}


async def _persist_checkpoint(
    session: AsyncSession, case_id: str, vertical: str, interrupt_value: dict[str, Any]
) -> Checkpoint:
    gate_key = interrupt_value["gate_key"]
    spec = GATE_BY_KEY[gate_key]
    cp = Checkpoint(
        case_id=case_id,
        vertical=vertical,
        gate_key=gate_key,
        gate_title=spec.title,
        summary=interrupt_value.get("summary", spec.description),
        evidence_json=json.dumps(interrupt_value.get("evidence", {}), default=str),
        status=CheckpointStatus.PENDING,
    )
    session.add(cp)
    await audit_log.append(
        session,
        case_id=case_id,
        actor=f"agent:{spec.node}",
        action="checkpoint.created",
        payload={"gate_key": gate_key, "evidence_keys": list(interrupt_value.get("evidence", {}).keys())},
    )
    await session.flush()
    return cp


async def start_run(
    session: AsyncSession, *, case_id: str, thread_id: str, initial_state: KYCState
) -> Checkpoint | None:
    """Kick off a fresh workflow run; persist the first interrupt as a Checkpoint."""
    await audit_log.append(
        session, case_id=case_id, actor="system", action="case.workflow.started", payload={}
    )
    result = await _workflow.ainvoke(initial_state.model_dump(), config=_config(thread_id))
    interrupts = result.get("__interrupt__") if isinstance(result, dict) else None
    if not interrupts:
        await audit_log.append(
            session, case_id=case_id, actor="system", action="case.workflow.completed", payload={}
        )
        return None
    first = interrupts[0].value if hasattr(interrupts[0], "value") else interrupts[0]
    return await _persist_checkpoint(session, case_id, "kyc", first)


async def resume_run(
    session: AsyncSession,
    *,
    case_id: str,
    thread_id: str,
    decision: str,
    notes: str,
    actor: str,
) -> Checkpoint | None:
    """Resume the workflow with the analyst's decision. Returns the next pending checkpoint."""
    await audit_log.append(
        session,
        case_id=case_id,
        actor=actor,
        action=f"checkpoint.{decision}",
        payload={"notes": notes},
    )
    result = await _workflow.ainvoke(
        Command(resume={"decision": decision, "notes": notes, "actor": actor}),
        config=_config(thread_id),
    )
    interrupts = result.get("__interrupt__") if isinstance(result, dict) else None
    if not interrupts:
        await audit_log.append(
            session, case_id=case_id, actor="system", action="case.workflow.completed", payload={}
        )
        return None
    nxt = interrupts[0].value if hasattr(interrupts[0], "value") else interrupts[0]
    return await _persist_checkpoint(session, case_id, "kyc", nxt)


async def get_pending_checkpoint(session: AsyncSession, case_id: str) -> Checkpoint | None:
    result = await session.execute(
        select(Checkpoint)
        .where(Checkpoint.case_id == case_id)
        .where(Checkpoint.status == CheckpointStatus.PENDING)
        .order_by(Checkpoint.id.desc())  # type: ignore[arg-type]
        .limit(1)
    )
    return result.scalar_one_or_none()
