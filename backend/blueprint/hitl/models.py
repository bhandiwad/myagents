"""HITL checkpoint data model.

`gate_key` is a vertical-agnostic identifier. KYC uses "1".."17", future
verticals (tender, credit) get their own scheme. The framework doesn't care.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from sqlmodel import Field, SQLModel


class CheckpointStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ESCALATED = "escalated"


class CheckpointDecision(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"
    ESCALATE = "escalate"


class Checkpoint(SQLModel, table=True):
    __tablename__ = "checkpoints"

    id: int | None = Field(default=None, primary_key=True)
    case_id: str = Field(index=True)
    vertical: str = Field(index=True)  # "kyc" | "tender" | "credit"
    gate_key: str = Field(index=True)  # e.g., "1", "8.5", "13"
    gate_title: str
    summary: str  # short, human-readable
    evidence_json: str = Field(default="{}")  # rendered to the UI
    status: CheckpointStatus = Field(default=CheckpointStatus.PENDING)
    decision_notes: str = Field(default="")
    decided_by: str | None = None
    decided_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
