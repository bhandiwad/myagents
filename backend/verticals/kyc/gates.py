"""Static definition of the 17 stagegates.

Mirrors vyayasan/kyc-analyst v1.0.0 STAGEGATE 1..17 (plus 8.5 for ICIJ).
The actual node implementations live in workflow.py; this file is the spec.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GateSpec:
    key: str                  # "1", "8.5", "17"
    node: str                 # LangGraph node name
    title: str
    description: str
    mandatory: bool = True
    requires_hitl: bool = True


GATES: list[GateSpec] = [
    GateSpec("1",   "gate_command_verification",      "Command Verification",
             "Confirm command, scope, jurisdiction."),
    GateSpec("2",   "gate_analyst_briefing",          "Analyst Briefing",
             "Brief analyst on workflow, expected duration, exit options."),
    GateSpec("3",   "gate_information_requirement",   "Information Requirement",
             "Confirm we have minimum required customer information.",
             mandatory=False),
    GateSpec("4",   "gate_case_folder_creation",      "Case Folder Creation",
             "Create numbered case folder (001-006) and write CASE_METADATA.md."),
    GateSpec("5",   "gate_customer_details_entry",    "Customer Details Entry",
             "Capture/confirm full customer profile."),
    GateSpec("6",   "gate_metadata_population",       "Metadata Population",
             "Populate case metadata in audit log + state."),
    GateSpec("7",   "gate_step0_commencement",        "Step 0 Commencement",
             "Confirm analyst is ready to start Step 0 independent verification."),
    GateSpec("8",   "gate_search1_adverse_media",     "Search 1 — Adverse Media",
             "Adverse media across 72+ sources."),
    GateSpec("8.5", "gate_search1_5_offshore",        "Search 1.5 — Offshore Entities",
             "ICIJ Offshore Leaks check.",
             mandatory=False),
    GateSpec("9",   "gate_search2_directorships",     "Search 2 — Directorships (MCA)",
             "MCA directorships — catches hidden business interests."),
    GateSpec("10",  "gate_search3_pep",               "Search 3 — PEP Status",
             "PEP databases — politically exposed person screening."),
    GateSpec("11",  "gate_search4_professional",      "Search 4 — Professional Background",
             "Verify employment / professional claims."),
    GateSpec("12",  "gate_search5_sanctions",         "Search 5 — Sanctions / Crime",
             "OFAC / UN / EU / UK / UAPA sanctions screening."),
    GateSpec("13",  "gate_verification_report",       "Step 0 Verification Report",
             "Compile Step 0 report with deterministic risk score."),
    GateSpec("14",  "gate_escalation",                "Escalation Processing",
             "If HIGH/CRITICAL or sanctions hit — escalate to senior management.",
             mandatory=False),
    GateSpec("15",  "gate_excel_report",              "Excel Report Generation",
             "4-sheet Excel dashboard (Exec, Directorships, Discrepancies, Risk)."),
    GateSpec("16",  "gate_pdf_report",                "PDF Report Generation",
             "17-section PDF compliance report.",
             mandatory=False),
    GateSpec("17",  "gate_case_finalisation",         "Case Finalisation",
             "Finalise case, lock audit trail, archive case folder."),
]

GATE_BY_KEY: dict[str, GateSpec] = {g.key: g for g in GATES}
GATE_BY_NODE: dict[str, GateSpec] = {g.node: g for g in GATES}
