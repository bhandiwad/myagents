# Sify Agentic Blueprint

A reusable platform for building agentic AI demos in regulated sectors (BFSI, Government, PSU).

This repo currently contains the **first vertical demo**: the **Sify KYC Analyst Agent**.
Two more verticals are planned on the same blueprint:
- **Sify Tender Intelligence Agent** (Government / PSU RFP evaluation)
- **Sify Credit Memo Agent** (SME loan credit appraisal)

## Why a shared blueprint

All three demos need the same plumbing:

```
LangGraph runtime  →  Docling / PyMuPDF ingestion  →  Qdrant + OpenSearch (RAG)
                  →  InfinitAI model gateway       →  HITL approval + audit trail
                  →  React console on CloudInfinit
```

So we build it once, in `blueprint/`, and each vertical (`verticals/kyc/`, future `verticals/tender/`, `verticals/credit/`) plugs into it. That's the real Sify pitch: not "we forked three GitHub repos" but "we have a repeatable agentic platform for regulated sectors."

## Repo layout

```
sify-agentic-blueprint/
├── blueprint/                # Shared platform code (reused across verticals)
│   ├── gateway/              # Model gateway (InfinitAI abstraction)
│   ├── audit/                # Append-only audit log
│   ├── hitl/                 # Human-in-the-loop checkpoint primitive
│   ├── connectors/           # Connector framework (sanctions, MCA, CIBIL, GST...)
│   └── ingestion/            # Document parsing (Docling / PyMuPDF)
├── verticals/
│   └── kyc/                  # Sify KYC Analyst Agent (demo #1)
│       ├── workflow.py       # 17-checkpoint LangGraph workflow
│       ├── prompts/          # Per-checkpoint prompts (ported from kyc-analyst)
│       ├── scoring.py        # Deterministic 4-factor risk scoring
│       └── connectors/       # KYC-specific connectors (PEP, sanctions, CKYC)
├── backend/                  # FastAPI app exposing the workflow
│   ├── main.py
│   ├── routes/
│   └── pyproject.toml
├── frontend/                 # Next.js + Tailwind analyst console
│   ├── app/
│   └── package.json
├── seeds/                    # Demo customer fixtures
│   └── kyc/
└── reference/                # Reference repos (kyc-analyst, etc.) — gitignored
```

## Quickstart

See **[QUICKSTART.md](./QUICKSTART.md)** for the 5-minute setup. TL;DR:

```bash
# Backend (Python 3.11+ required)
cd backend && python3 -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env                          # paste ANTHROPIC_API_KEY
python scripts/smoke_no_interrupt.py          # verify install
python scripts/smoke_workflow.py              # full workflow smoke
uvicorn app.main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend && npm install && npm run dev     # http://localhost:3000
```

## Demo storyline (KYC, demo #1)

1. Analyst creates a new onboarding case (Indian SME customer).
2. Upload KYC documents (PAN, GST cert, CoI, MoA, director list).
3. The agent runs Step 0 — 6 independent searches (PEP, sanctions, adverse media, directorships, professional background, ICIJ-style offshore leaks).
4. At each of the 17 checkpoints, the workflow pauses and waits for the analyst's explicit approval in the console.
5. The agent computes a deterministic 4-factor risk score (Geo 30% / Customer 35% / Product 25% / Channel 10%).
6. Analyst approves the final decision; the case is finalised with an immutable audit trail and PDF report.

## Credits

The KYC vertical's workflow design (17 checkpoints, 4-factor scoring, Step 0 verification) is adapted from [vyayasan/kyc-analyst](https://github.com/vyayasan/kyc-analyst) (MIT). We re-implement the prompt-driven Claude-client plugin as a stateful LangGraph workflow with a dedicated HITL UI and India-flavoured connectors.
