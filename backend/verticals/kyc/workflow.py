"""LangGraph workflow for the 17-checkpoint KYC onboarding.

Each STAGEGATE in vyayasan/kyc-analyst becomes a real node here. Where the original
plugin paused by waiting for trigger keywords in a Claude chat, we use LangGraph's
`interrupt()` to suspend until the analyst's HTTP POST resumes us.

The workflow is intentionally linear (gate 1 → 2 → … → 17, with optional skips at
14 / 16). LangGraph's checkpointer persists state so a case can sit idle for days
and resume on the right gate.
"""

from __future__ import annotations

from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from blueprint.gateway import get_gateway, GatewayMessage

from .connectors import (
    AdverseMediaConnector,
    CIBILSignalConnector,
    GSTStatusConnector,
    MCADirectorshipsConnector,
    OffshoreLeaksConnector,
    PEPConnector,
    SanctionsConnector,
)
from .gates import GATE_BY_KEY
from .scoring import ScoringInput, score_case
from .state import KYCState, SearchFinding


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _hitl_pause(state: KYCState, gate_key: str, evidence: dict[str, Any]) -> dict[str, Any]:
    """Suspend the workflow until the analyst decides on this gate.

    The FastAPI layer creates the Checkpoint row and audit-logs `checkpoint.created`
    immediately before invoking the graph; we just call `interrupt()` to pause and
    return the decision payload to the next node.
    """
    spec = GATE_BY_KEY[gate_key]
    return interrupt(
        {
            "case_id": state.case_id,
            "gate_key": gate_key,
            "gate_title": spec.title,
            "summary": spec.description,
            "evidence": evidence,
        }
    )


# ---------------------------------------------------------------------------
# Stagegate node implementations
# ---------------------------------------------------------------------------


async def gate_command_verification(state: KYCState) -> dict[str, Any]:
    decision = _hitl_pause(
        state,
        "1",
        {
            "command": "kyc.onboard",
            "scope": state.customer.customer_type,
            "jurisdiction": state.customer.country_of_residence,
        },
    )
    return {"stage": "briefing", "_last_decision": decision}


async def gate_analyst_briefing(state: KYCState) -> dict[str, Any]:
    decision = _hitl_pause(
        state,
        "2",
        {
            "expected_duration_min": 25,
            "checkpoints_remaining": 16,
            "exit_options": ["abandon", "escalate-now", "save-draft"],
        },
    )
    return {"stage": "info_gathered", "_last_decision": decision}


async def gate_information_requirement(state: KYCState) -> dict[str, Any]:
    cust = state.customer
    missing = [
        f for f in ("full_name", "date_of_birth", "nationality", "country_of_residence")
        if not getattr(cust, f)
    ]
    if cust.customer_type in ("sme", "corporate") and not cust.cin:
        missing.append("cin")
    if cust.customer_type in ("sme", "corporate") and not cust.gstin:
        missing.append("gstin")
    if not cust.pan:
        missing.append("pan")

    decision = _hitl_pause(state, "3", {"missing_fields": missing, "complete": not missing})
    return {"stage": "case_folder_built", "_last_decision": decision}


async def gate_case_folder_creation(state: KYCState) -> dict[str, Any]:
    # The FastAPI layer actually creates the folder on disk; here we just confirm.
    decision = _hitl_pause(
        state,
        "4",
        {"folder_template": "KYC-{date}-ONB-{surname}-{seq}", "subfolders": "001-006"},
    )
    return {"stage": "customer_entered", "_last_decision": decision}


async def gate_customer_details_entry(state: KYCState) -> dict[str, Any]:
    decision = _hitl_pause(state, "5", {"customer": state.customer.model_dump()})
    return {"stage": "metadata_populated", "_last_decision": decision}


async def gate_metadata_population(state: KYCState) -> dict[str, Any]:
    decision = _hitl_pause(
        state,
        "6",
        {
            "case_id": state.case_id,
            "metadata_fields": ["jurisdiction", "customer_type", "expected_volume", "channel"],
        },
    )
    return {"stage": "step0_started", "_last_decision": decision}


async def gate_step0_commencement(state: KYCState) -> dict[str, Any]:
    decision = _hitl_pause(
        state,
        "7",
        {"about_to_run": ["adverse_media", "offshore_leaks", "mca", "pep", "professional", "sanctions"]},
    )
    return {"stage": "step0_started", "_last_decision": decision}


# ---- Search 1: Adverse Media ------------------------------------------------


def _summarise_severity(hits: list[dict[str, Any]], field: str = "severity") -> str:
    if not hits:
        return "clear"
    levels = {"positive": 0, "info": 1, "low": 2, "medium": 3, "high": 4, "critical": 5}
    worst = max((levels.get(h.get(field, "info"), 1) for h in hits), default=1)
    return next(k for k, v in levels.items() if v == worst)


async def _gate_search1_adverse_media_async(state: KYCState) -> dict[str, Any]:
    conn = AdverseMediaConnector()
    result = await conn.search(name=state.customer.full_name)
    sev = _summarise_severity(result.hits)
    finding = SearchFinding(
        connector=conn.name,
        hit_count=len(result.hits),
        summary=f"{len(result.hits)} adverse-media hit(s); worst severity={sev}",
        severity=sev if sev in ("clear", "info", "low", "medium", "high", "critical") else "info",
        evidence=result.hits,
        citations=result.citations,
    )
    findings = {**state.findings, "search1_adverse_media": finding}
    decision = _hitl_pause(state, "8", {"finding": finding.model_dump()})
    return {"findings": findings, "_last_decision": decision}


# ---- Search 1.5: Offshore Leaks --------------------------------------------


async def gate_search1_5_offshore(state: KYCState) -> dict[str, Any]:
    conn = OffshoreLeaksConnector()
    result = await conn.search(name=state.customer.full_name)
    sev = "high" if result.hits else "clear"
    finding = SearchFinding(
        connector=conn.name,
        hit_count=len(result.hits),
        summary=f"{len(result.hits)} offshore-leaks hit(s)",
        severity=sev,
        evidence=result.hits,
        citations=result.citations,
    )
    findings = {**state.findings, "search1_5_offshore": finding}
    decision = _hitl_pause(state, "8.5", {"finding": finding.model_dump()})
    return {"findings": findings, "_last_decision": decision}


# ---- Search 2: Directorships (MCA) -----------------------------------------


async def gate_search2_directorships(state: KYCState) -> dict[str, Any]:
    conn = MCADirectorshipsConnector()
    result = await conn.search(name=state.customer.full_name, din=state.customer.din)
    company_count = sum(len(h.get("companies", [])) for h in result.hits)
    finding = SearchFinding(
        connector=conn.name,
        hit_count=company_count,
        summary=f"{company_count} active/historical directorship(s)",
        severity="info" if company_count else "clear",
        evidence=result.hits,
        citations=result.citations,
    )
    findings = {**state.findings, "search2_directorships": finding}
    decision = _hitl_pause(state, "9", {"finding": finding.model_dump()})
    return {"findings": findings, "_last_decision": decision}


# ---- Search 3: PEP ---------------------------------------------------------


async def gate_search3_pep(state: KYCState) -> dict[str, Any]:
    conn = PEPConnector()
    result = await conn.search(
        name=state.customer.full_name, country=state.customer.country_of_residence
    )
    finding = SearchFinding(
        connector=conn.name,
        hit_count=len(result.hits),
        summary="PEP match" if result.hits else "Not PEP",
        severity="high" if result.hits else "clear",
        evidence=result.hits,
        citations=result.citations,
    )
    findings = {**state.findings, "search3_pep": finding}
    decision = _hitl_pause(state, "10", {"finding": finding.model_dump()})
    return {"findings": findings, "_last_decision": decision}


# ---- Search 4: Professional background (LLM-assisted) ----------------------


async def gate_search4_professional(state: KYCState) -> dict[str, Any]:
    cust = state.customer
    gateway = get_gateway()
    prompt = (
        f"You are a KYC analyst assistant. Given the declared profile below, list "
        f"the top 3 verification steps to confirm the professional background "
        f"using only publicly available Indian sources (LinkedIn, company website, "
        f"MCA, news). Be concise. Output JSON list with fields: step, source, "
        f"why_it_matters.\n\n"
        f"Declared profile:\n{cust.model_dump_json(indent=2)}"
    )
    try:
        resp = await gateway.complete(
            messages=[GatewayMessage(role="user", content=prompt)],
            system="You are a careful, citation-first KYC analyst working under MLR/PMLA. Never invent facts.",
            max_tokens=512,
            temperature=0.1,
        )
        steps_text = resp.text
    except Exception as e:  # noqa: BLE001
        steps_text = f"(LLM unavailable in this run: {e})"

    finding = SearchFinding(
        connector="professional_background_llm",
        hit_count=0,
        summary="LLM-suggested verification steps (analyst executes manually)",
        severity="info",
        evidence=[{"steps": steps_text}],
        citations=[],
    )
    findings = {**state.findings, "search4_professional": finding}
    decision = _hitl_pause(state, "11", {"finding": finding.model_dump()})
    return {"findings": findings, "_last_decision": decision}


# ---- Search 5: Sanctions ---------------------------------------------------


async def gate_search5_sanctions(state: KYCState) -> dict[str, Any]:
    conn = SanctionsConnector()
    result = await conn.search(name=state.customer.full_name)
    finding = SearchFinding(
        connector=conn.name,
        hit_count=len(result.hits),
        summary="SANCTIONS HIT" if result.hits else "No sanctions match",
        severity="critical" if result.hits else "clear",
        evidence=result.hits,
        citations=result.citations,
    )
    findings = {**state.findings, "search5_sanctions": finding}
    decision = _hitl_pause(state, "12", {"finding": finding.model_dump()})
    return {"findings": findings, "_last_decision": decision}


# ---- Gate 13: Verification report + risk scoring ---------------------------


def _build_scoring_input(state: KYCState) -> ScoringInput:
    cust = state.customer
    is_pep = bool(state.findings.get("search3_pep") and state.findings["search3_pep"].hit_count)
    return ScoringInput(
        country_of_residence=cust.country_of_residence,
        nationality=cust.nationality,
        customer_type=cust.customer_type,
        occupation_risk=50 if cust.customer_type in ("hnwi", "corporate") else 20,
        source_of_wealth_clarity=60 if cust.declared_source_of_wealth else 30,
        is_pep=is_pep,
        product_risk=40 if cust.customer_type == "hnwi" else 20,
        expected_monthly_volume_inr_lakhs=cust.expected_monthly_volume_inr_lakhs,
        channel=cust.channel,
    )


async def gate_verification_report(state: KYCState) -> dict[str, Any]:
    scoring_input = _build_scoring_input(state)
    breakdown = score_case(scoring_input)
    evidence = {
        "score_breakdown": breakdown.model_dump(),
        "findings_summary": {
            k: {"hit_count": v.hit_count, "severity": v.severity, "summary": v.summary}
            for k, v in state.findings.items()
        },
    }
    decision = _hitl_pause(state, "13", evidence)
    return {
        "score_total": breakdown.total,
        "score_band": breakdown.band.value,
        "score_breakdown": breakdown.model_dump(),
        "_last_decision": decision,
    }


# ---- Gate 14: Escalation (conditional) -------------------------------------


async def gate_escalation(state: KYCState) -> dict[str, Any]:
    needs_escalation = (
        state.score_band in ("HIGH", "CRITICAL")
        or any(
            f.severity == "critical" or f.connector == "sanctions" and f.hit_count > 0
            for f in state.findings.values()
        )
    )
    decision = _hitl_pause(
        state,
        "14",
        {
            "needs_escalation": needs_escalation,
            "risk_band": state.score_band,
            "trigger_findings": [
                k for k, f in state.findings.items() if f.severity in ("high", "critical")
            ],
        },
    )
    return {"_last_decision": decision}


async def gate_excel_report(state: KYCState) -> dict[str, Any]:
    decision = _hitl_pause(
        state,
        "15",
        {"sheets": ["Executive Summary", "Directorships", "Discrepancies", "Risk Assessment"]},
    )
    return {
        "excel_report_path": f"data/case-folders/{state.case_id}/report.xlsx",
        "_last_decision": decision,
    }


async def gate_pdf_report(state: KYCState) -> dict[str, Any]:
    decision = _hitl_pause(
        state,
        "16",
        {"sections": 17, "renderer": "fpdf2"},
    )
    return {
        "pdf_report_path": f"data/case-folders/{state.case_id}/report.pdf",
        "_last_decision": decision,
    }


async def gate_case_finalisation(state: KYCState) -> dict[str, Any]:
    final = (
        "decline"
        if state.score_band == "CRITICAL"
        else "escalate"
        if state.score_band == "HIGH"
        else "proceed"
    )
    decision = _hitl_pause(
        state,
        "17",
        {
            "proposed_decision": final,
            "score_total": state.score_total,
            "score_band": state.score_band,
        },
    )
    return {"final_decision": final, "stage": "finalised", "_last_decision": decision}


# ---------------------------------------------------------------------------
# Graph wiring
# ---------------------------------------------------------------------------

_NODE_SEQUENCE = [
    ("gate_command_verification", gate_command_verification),
    ("gate_analyst_briefing", gate_analyst_briefing),
    ("gate_information_requirement", gate_information_requirement),
    ("gate_case_folder_creation", gate_case_folder_creation),
    ("gate_customer_details_entry", gate_customer_details_entry),
    ("gate_metadata_population", gate_metadata_population),
    ("gate_step0_commencement", gate_step0_commencement),
    ("gate_search1_adverse_media", _gate_search1_adverse_media_async),
    ("gate_search1_5_offshore", gate_search1_5_offshore),
    ("gate_search2_directorships", gate_search2_directorships),
    ("gate_search3_pep", gate_search3_pep),
    ("gate_search4_professional", gate_search4_professional),
    ("gate_search5_sanctions", gate_search5_sanctions),
    ("gate_verification_report", gate_verification_report),
    ("gate_escalation", gate_escalation),
    ("gate_excel_report", gate_excel_report),
    ("gate_pdf_report", gate_pdf_report),
    ("gate_case_finalisation", gate_case_finalisation),
]


def build_workflow(checkpointer=None):
    """Compile the KYC LangGraph workflow.

    Pass a checkpointer (e.g., AsyncPostgresSaver in prod) to make state durable
    across process restarts. Default MemorySaver is fine for the demo.
    """
    builder = StateGraph(KYCState)
    for name, node in _NODE_SEQUENCE:
        builder.add_node(name, node)

    builder.add_edge(START, _NODE_SEQUENCE[0][0])
    for (a, _), (b, _) in zip(_NODE_SEQUENCE, _NODE_SEQUENCE[1:]):
        builder.add_edge(a, b)
    builder.add_edge(_NODE_SEQUENCE[-1][0], END)

    return builder.compile(checkpointer=checkpointer or MemorySaver())
