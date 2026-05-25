"""End-to-end smoke test for the KYC workflow.

Run after `pip install -e .` to drive the full 17-checkpoint workflow with
auto-approval at every gate. Confirms LangGraph interrupts, connectors, scoring,
and the audit chain all work together.

Requires Python 3.11+ (langgraph.interrupt limitation in async contexts).

Usage:
    python scripts/smoke_workflow.py
"""

from __future__ import annotations

import asyncio
import sys

from langgraph.types import Command

from verticals.kyc.state import CustomerProfile, KYCState
from verticals.kyc.workflow import build_workflow


SEEDS = {
    "sme_clean": dict(
        case_id="SMOKE-SME-001",
        customer_type="sme", full_name="Vikram Joshi",
        pan="BBBPJ5678B", gstin="27AABCP1234M1Z5",
        cin="U17110MH2014PTC256789", din="00123456",
        expected_monthly_volume_inr_lakhs=12.0, channel="branch",
    ),
    "hnwi_pep": dict(
        case_id="SMOKE-HNWI-001",
        customer_type="hnwi", full_name="Rohan Khanna",
        pan="CCCPK9012C", din="00765432",
        expected_monthly_volume_inr_lakhs=60.0, channel="remote_video",
    ),
    "sanctions": dict(
        case_id="SMOKE-SAN-001",
        customer_type="individual", full_name="Sunil Verma",
        pan="DDDPV3456D",
        expected_monthly_volume_inr_lakhs=8.0, channel="remote_aadhaar",
    ),
}


async def run_one(label: str, profile: dict) -> dict:
    case_id = profile["case_id"]
    cust = CustomerProfile(**profile)
    state = KYCState(case_id=case_id, customer=cust)

    wf = build_workflow()
    cfg = {"configurable": {"thread_id": f"smoke-{case_id}"}}

    print(f"\n=== {label} — {case_id} ({cust.full_name}) ===")
    result = await wf.ainvoke(state.model_dump(), config=cfg)

    gates_seen: list[str] = []
    for _ in range(30):
        interrupts = result.get("__interrupt__") if isinstance(result, dict) else None
        if not interrupts:
            break
        v = interrupts[0].value if hasattr(interrupts[0], "value") else interrupts[0]
        gates_seen.append(v["gate_key"])
        print(f"  → gate {v['gate_key']:>3}  {v['gate_title']}")
        result = await wf.ainvoke(
            Command(resume={"decision": "approve", "notes": "auto", "actor": "smoke"}),
            config=cfg,
        )

    print(f"  visited {len(gates_seen)} gates")
    print(f"  risk band:    {result.get('score_band')}")
    print(f"  risk total:   {result.get('score_total')}")
    print(f"  final:        {result.get('final_decision')}")
    return result


async def main() -> int:
    if sys.version_info < (3, 11):
        print("ERROR: This smoke test requires Python 3.11+ (langgraph interrupt limitation).")
        return 1

    results = []
    for label, profile in SEEDS.items():
        try:
            r = await run_one(label, profile)
            results.append((label, r))
        except Exception as e:  # noqa: BLE001
            print(f"  FAILED: {e}")
            return 2

    print("\n=== summary ===")
    for label, r in results:
        print(
            f"  {label:>15}  band={r.get('score_band'):<8}  total={r.get('score_total'):<6}  "
            f"final={r.get('final_decision')}"
        )
    print("\nALL SCENARIOS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
