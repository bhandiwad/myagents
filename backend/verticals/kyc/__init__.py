"""Sify KYC Analyst Agent — the first vertical demo.

Adapted from vyayasan/kyc-analyst (MIT). The original is a prompt-driven Claude-client
plugin; we re-implement it as a stateful LangGraph workflow with a dedicated HITL UI
and India-flavoured connectors.

Public surface:
  build_workflow()  — returns the compiled LangGraph workflow with HITL interrupts
  score_case(...)   — deterministic 4-factor risk score
  connectors        — namespace of mock India connectors (PEP, sanctions, MCA, ...)
"""
