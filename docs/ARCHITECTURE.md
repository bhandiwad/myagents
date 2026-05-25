# Architecture

## Layered view

```
┌─────────────────────────────────────────────────────────────┐
│ Frontend                                                    │
│ Next.js + Tailwind  · Analyst console · HITL queue · Audit  │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST + SSE
┌──────────────────────────┴──────────────────────────────────┐
│ Backend (FastAPI)                                           │
│  /cases  /workflows  /checkpoints  /audit  /docs            │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────┐
│ Verticals                                                   │
│  kyc/      (17-checkpoint workflow + risk scoring)          │
│  tender/   (planned)                                        │
│  credit/   (planned)                                        │
└──────────────────────────┬──────────────────────────────────┘
                           │ depends on
┌──────────────────────────┴──────────────────────────────────┐
│ Blueprint (shared)                                          │
│  gateway/    Model gateway (InfinitAI abstraction)          │
│  hitl/       Checkpoint primitive + state machine helpers   │
│  audit/      Append-only audit log (SQLite, then Postgres)  │
│  connectors/ Pluggable connectors (PEP, MCA, CIBIL, GST…)   │
│  ingestion/  Document parsing (Docling, PyMuPDF, OCR)       │
└─────────────────────────────────────────────────────────────┘
```

## Key design decisions

**1. LangGraph as the runtime.**
The kyc-analyst base is a *prompt-driven plugin* — long markdown system prompts that depend on Claude pausing at the right moments. That's fragile in production. We re-implement it as a stateful LangGraph workflow where each of the 17 stagegates is a real node, and HITL pauses are real `interrupt()` calls. State is persisted so a case can be resumed days later by a different analyst.

**2. Model gateway, not direct SDK calls.**
All LLM calls go through `blueprint.gateway`. Today it wraps Anthropic. Tomorrow it points at Sify InfinitAI, a customer-private cloud model, or any approved sovereign model. No vertical knows or cares which model is behind the gateway.

**3. Mock connectors with a real interface.**
For the demo, the India connectors (PEP, CERSAI sanctions stub, MCA officer search, CIBIL signal, GST/PAN status, adverse media) return fixture data. The interface is shaped exactly as a real connector would be, so swapping mocks for real APIs later is a one-file change per connector.

**4. Audit log is the source of truth.**
Every checkpoint decision, every LLM call, every connector hit gets a row in the audit log. The PDF report at the end is generated *from* the audit log — not written separately. This is the regulator-friendly story.

**5. Frontend is HITL-first.**
The analyst console doesn't just show output. Its primary screen is the **checkpoint queue**: "you have 3 cases waiting on you, at these specific gates." The analyst's job is the approval loop.

## Data model (sketch)

```
Case
  id, customer_id, status, risk_band, created_at, assigned_to
  workflow_state (JSON, LangGraph checkpoint)

Customer
  id, type (individual|sme|hnwi), name, country, jurisdiction, kyc_profile

Document
  id, case_id, kind (passport|pan|gst_cert|moa|coi|...), uri, ocr_text, extracted

Checkpoint
  id, case_id, gate_number (1..17), status (pending|approved|rejected|escalated)
  evidence_blob, decided_by, decided_at, decision_notes

AuditEvent
  id, case_id, ts, actor (system|analyst), action, payload (JSON), prev_hash, hash
```

## Stagegate enforcement

Each stagegate node in the LangGraph workflow:
1. Gathers evidence (connector calls, LLM extraction, doc parsing).
2. Writes evidence to the case state + audit log.
3. Creates a Checkpoint row with `status=pending`.
4. Calls `interrupt()` to pause the workflow.
5. Resumes only when the analyst's POST to `/checkpoints/{id}` lands.

Approval keywords (`proceed`, `confirm`, `approve-decision`, `escalate`) carry over from the kyc-analyst convention so the audit trail is consistent with the original spec.
