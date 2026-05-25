"""App-level DB models (Case + Document).

Blueprint owns AuditEvent + Checkpoint (cross-vertical). Verticals own their own
domain models if needed; KYC currently doesn't have any extra tables beyond Case.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum

from sqlmodel import Field, SQLModel


def _new_case_id() -> str:
    return f"KYC-{datetime.now(timezone.utc):%Y%m%d}-{uuid.uuid4().hex[:8].upper()}"


class CaseStatus(str, Enum):
    OPEN = "open"
    AWAITING_ANALYST = "awaiting_analyst"
    ESCALATED = "escalated"
    APPROVED = "approved"
    DECLINED = "declined"
    ARCHIVED = "archived"


class Case(SQLModel, table=True):
    __tablename__ = "cases"

    id: str = Field(default_factory=_new_case_id, primary_key=True)
    vertical: str = Field(default="kyc", index=True)
    customer_name: str = Field(index=True)
    customer_type: str
    status: CaseStatus = Field(default=CaseStatus.OPEN, index=True)
    risk_band: str | None = None
    risk_total: float | None = None
    current_gate_key: str | None = None
    assigned_to: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    # JSON blob of the LangGraph thread_id / workflow state pointer
    thread_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    workflow_state_json: str = Field(default="{}")


class Document(SQLModel, table=True):
    __tablename__ = "documents"

    id: int | None = Field(default=None, primary_key=True)
    case_id: str = Field(index=True)
    kind: str  # "pan" | "aadhaar" | "gst_cert" | "moa" | "coi" | "passport" | "other"
    filename: str
    storage_path: str
    extracted_text: str | None = None
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
