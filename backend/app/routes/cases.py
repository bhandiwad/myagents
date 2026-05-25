"""Case CRUD + workflow start."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlmodel import select

from app.db import session_scope
from app.models import Case, CaseStatus
from app.workflow_runner import start_run
from blueprint.audit import audit_log
from verticals.kyc.state import CustomerProfile, KYCState

router = APIRouter(prefix="/api/cases", tags=["cases"])


class NewCaseRequest(BaseModel):
    customer_type: Literal["individual", "sme", "hnwi", "corporate"]
    full_name: str
    nationality: str = "IN"
    country_of_residence: str = "IN"
    pan: str | None = None
    gstin: str | None = None
    cin: str | None = None
    din: str | None = None
    occupation: str | None = None
    declared_source_of_wealth: str | None = None
    expected_monthly_volume_inr_lakhs: float = 1.0
    channel: Literal["branch", "remote_video", "remote_aadhaar", "agent_assisted"] = "branch"
    assigned_to: str | None = None


class CaseResponse(BaseModel):
    id: str
    customer_name: str
    customer_type: str
    status: str
    risk_band: str | None
    risk_total: float | None
    current_gate_key: str | None
    assigned_to: str | None

    @classmethod
    def from_orm_(cls, c: Case) -> "CaseResponse":
        return cls(
            id=c.id,
            customer_name=c.customer_name,
            customer_type=c.customer_type,
            status=c.status.value,
            risk_band=c.risk_band,
            risk_total=c.risk_total,
            current_gate_key=c.current_gate_key,
            assigned_to=c.assigned_to,
        )


@router.get("", response_model=list[CaseResponse])
async def list_cases() -> list[CaseResponse]:
    async with session_scope() as s:
        rows = (await s.execute(select(Case).order_by(Case.created_at.desc()))).scalars().all()  # type: ignore[arg-type]
        return [CaseResponse.from_orm_(c) for c in rows]


@router.post("", response_model=CaseResponse, status_code=201)
async def create_case(req: NewCaseRequest) -> CaseResponse:
    async with session_scope() as s:
        case = Case(
            customer_name=req.full_name,
            customer_type=req.customer_type,
            assigned_to=req.assigned_to,
            status=CaseStatus.AWAITING_ANALYST,
        )
        s.add(case)
        await s.flush()

        await audit_log.append(
            s,
            case_id=case.id,
            actor=f"analyst:{req.assigned_to or 'system'}",
            action="case.created",
            payload={"customer_type": req.customer_type},
        )

        initial_state = KYCState(
            case_id=case.id,
            customer=CustomerProfile(
                case_id=case.id,
                customer_type=req.customer_type,
                full_name=req.full_name,
                nationality=req.nationality,
                country_of_residence=req.country_of_residence,
                pan=req.pan,
                gstin=req.gstin,
                cin=req.cin,
                din=req.din,
                occupation=req.occupation,
                declared_source_of_wealth=req.declared_source_of_wealth,
                expected_monthly_volume_inr_lakhs=req.expected_monthly_volume_inr_lakhs,
                channel=req.channel,
            ),
        )

        first_cp = await start_run(
            s, case_id=case.id, thread_id=case.thread_id, initial_state=initial_state
        )
        if first_cp:
            case.current_gate_key = first_cp.gate_key
        await s.flush()
        return CaseResponse.from_orm_(case)


@router.get("/{case_id}", response_model=CaseResponse)
async def get_case(case_id: str) -> CaseResponse:
    async with session_scope() as s:
        case = await s.get(Case, case_id)
        if not case:
            raise HTTPException(status_code=404, detail="case not found")
        return CaseResponse.from_orm_(case)
