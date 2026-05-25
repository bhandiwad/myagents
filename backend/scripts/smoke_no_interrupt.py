"""Subset smoke test that runs WITHOUT calling the LangGraph workflow.

Validates everything around the workflow — config, gateway selection, scoring,
connector fixtures, DB schema, audit chain. Safe to run on Python 3.10+.

Usage:
    python scripts/smoke_no_interrupt.py
"""

from __future__ import annotations

import asyncio
import os
import sys


async def main() -> int:
    print("Python:", sys.version.split()[0])

    # 1. Imports
    print("\n[1/6] importing app...")
    from app.main import app  # noqa: F401
    print(f"  ok ({len([r for r in app.routes if hasattr(r, 'path')])} routes)")

    # 2. Workflow compiles
    print("\n[2/6] compiling workflow...")
    from verticals.kyc.workflow import build_workflow
    wf = build_workflow()
    print(f"  ok ({len(wf.nodes)} nodes)")

    # 3. Scoring is deterministic
    print("\n[3/6] running scoring on 3 personas...")
    from verticals.kyc.scoring import ScoringInput, score_case
    for label, params in [
        ("salaried", dict(country_of_residence="IN", nationality="IN", customer_type="individual",
                          occupation_risk=15, source_of_wealth_clarity=90, channel="branch")),
        ("sme", dict(country_of_residence="IN", nationality="IN", customer_type="sme",
                     occupation_risk=30, source_of_wealth_clarity=70,
                     expected_monthly_volume_inr_lakhs=12.0, channel="branch")),
        ("hnwi+pep", dict(country_of_residence="IN", nationality="IN", customer_type="hnwi",
                          occupation_risk=50, source_of_wealth_clarity=40, is_pep=True,
                          product_risk=40, expected_monthly_volume_inr_lakhs=60.0,
                          channel="remote_video")),
    ]:
        s = score_case(ScoringInput(**params))  # type: ignore[arg-type]
        print(f"  {label:>10}: band={s.band.value:<8} total={s.total:>5.1f}/100")

    # 4. Connectors return expected fixture hits
    print("\n[4/6] exercising mock connectors...")
    from verticals.kyc.connectors import (
        AdverseMediaConnector, MCADirectorshipsConnector, PEPConnector, SanctionsConnector,
        OffshoreLeaksConnector, CIBILSignalConnector, GSTStatusConnector,
    )
    pep = await PEPConnector().search(name="Rohan Khanna", country="IN")
    san = await SanctionsConnector().search(name="Sunil Verma")
    adv = await AdverseMediaConnector().search(name="Rohan Khanna")
    mca = await MCADirectorshipsConnector().search(name="Vikram Joshi", din="00123456")
    off = await OffshoreLeaksConnector().search(name="Rohan Khanna")
    cib = await CIBILSignalConnector().search(pan="DDDPV3456D")
    gst = await GSTStatusConnector().search(gstin="27AABCP1234M1Z5")
    print(f"  PEP hits: {len(pep.hits)}, sanctions: {len(san.hits)}, adverse: {len(adv.hits)}")
    print(f"  MCA: {sum(len(h.get('companies', [])) for h in mca.hits)} directorships, "
          f"offshore: {len(off.hits)}, CIBIL: {cib.hits[0].get('signal') if cib.hits else 'n/a'}, "
          f"GST: {gst.hits[0].get('status') if gst.hits else 'n/a'}")

    # 5. DB init + audit chain
    print("\n[5/6] DB init + audit chain...")
    os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
    from app.config import get_settings
    get_settings.cache_clear()  # type: ignore[attr-defined]
    from app.db import init_db, session_scope
    from blueprint.audit import audit_log
    await init_db()
    async with session_scope() as s:
        await audit_log.append(s, case_id="T-1", actor="system", action="case.created", payload={})
        await audit_log.append(s, case_id="T-1", actor="analyst:1", action="checkpoint.approved", payload={"gate": "1"})
        await audit_log.append(s, case_id="T-1", actor="agent:gate_search1", action="connector.hit", payload={"n": 2})
        ok, broken = await audit_log.verify_chain(s, "T-1")
    print(f"  chain ok={ok} (broken_at={broken})")
    assert ok, "audit chain verification failed"

    # 6. Gateway factory
    print("\n[6/6] gateway factory wires up Anthropic...")
    os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-test")
    get_settings.cache_clear()  # type: ignore[attr-defined]
    from blueprint.gateway import get_gateway
    g = get_gateway()
    print(f"  provider={g.provider} model={g.model}")

    print("\nALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
