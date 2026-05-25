"""KYC workflow state — the LangGraph `State` for the 17-checkpoint workflow."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field

CaseStage = Literal[
    "created",
    "briefing",
    "info_gathered",
    "case_folder_built",
    "customer_entered",
    "metadata_populated",
    "step0_started",
    "search1_done",
    "search1_5_done",
    "search2_done",
    "search3_done",
    "search4_done",
    "search5_done",
    "verification_report_built",
    "escalation_processed",
    "excel_generated",
    "pdf_generated",
    "finalised",
]


class CustomerProfile(BaseModel):
    case_id: str
    customer_type: Literal["individual", "sme", "hnwi", "corporate"]
    full_name: str
    aliases: list[str] = []
    date_of_birth: str | None = None  # YYYY-MM-DD
    nationality: str = "IN"
    country_of_residence: str = "IN"

    # India-specific identifiers
    pan: str | None = None
    aadhaar_masked: str | None = None  # only last 4 digits ever stored
    gstin: str | None = None
    cin: str | None = None
    din: str | None = None

    # Profile
    occupation: str | None = None
    employer: str | None = None
    declared_source_of_wealth: str | None = None
    expected_monthly_volume_inr_lakhs: float = 1.0
    channel: Literal["branch", "remote_video", "remote_aadhaar", "agent_assisted"] = "branch"


class SearchFinding(BaseModel):
    connector: str
    hit_count: int
    summary: str
    severity: Literal["clear", "info", "low", "medium", "high", "critical"] = "info"
    evidence: list[dict[str, Any]] = []
    citations: list[str] = []
    completed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class KYCState(BaseModel):
    """The state object that flows through the LangGraph workflow.

    LangGraph will checkpoint this between gates so a case can pause for days waiting
    on an analyst, then resume with full context.
    """

    case_id: str
    stage: CaseStage = "created"
    customer: CustomerProfile

    # Step 0 findings, keyed by search name
    findings: dict[str, SearchFinding] = {}

    # Risk
    score_total: float | None = None
    score_band: str | None = None
    score_breakdown: dict[str, Any] | None = None

    # Audit cursor (last audit event id we know about, for resume)
    last_audit_event_id: int | None = None

    # Final decision
    final_decision: Literal["proceed", "escalate", "decline"] | None = None
    case_folder_path: str | None = None
    pdf_report_path: str | None = None
    excel_report_path: str | None = None


def reducer_merge(_a: dict, b: dict) -> dict:
    """Trivial merge reducer used for findings dict in LangGraph State."""
    return b


# Annotated alias used when registering the State in build_workflow
KYCStateAnnotated = Annotated[KYCState, "kyc"]
