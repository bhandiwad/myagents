# Quickstart

Get the demo running on macOS in about 5 minutes.

## Prerequisites

- **Python 3.11+** (LangGraph's `interrupt()` requires it in async contexts — 3.10 is not enough)
- **Node 20+** with npm
- An **Anthropic API key** (for the LLM-assisted Step 0 search; the rest of the workflow runs without it)

Check what you have:

```bash
python3 --version    # need 3.11+
node --version       # need 20+
```

## 1. Backend

```bash
cd backend

# fresh venv
python3 -m venv .venv
source .venv/bin/activate

# install
pip install -e .

# config
cp .env.example .env
# edit .env, paste your ANTHROPIC_API_KEY

# verify everything links up (no LangGraph workflow run — just config / connectors / DB / scoring)
python scripts/smoke_no_interrupt.py

# full end-to-end (drives the 17-checkpoint workflow with auto-approval)
python scripts/smoke_workflow.py

# run the API
uvicorn app.main:app --reload --port 8000
```

You should see `Application startup complete.` and `http://localhost:8000/docs` will render the OpenAPI UI.

## 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:3000>.

## 3. Drive the demo

1. Click **+ Start new onboarding**.
2. Pick one of the 4 seeded customer profiles. Recommended for the wow-moment: **HNWI with PEP findings (Rohan Khanna)** — this trips multiple Step 0 checks.
3. The case opens at Gate 1, awaiting your approval. Click **Approve & proceed**.
4. Walk through gates 1 → 17. As you cross gate 13 (verification report), the 4-factor risk score appears.
5. Look at the **Audit trail** on the right at any point. Click **Verify chain** at the top — the hash chain should report `✓ chain intact`. Tamper with `data/sify.db` directly if you want to see it report broken.

## 4. The story for the CXO room

While the workflow is running, point at:

- **Right column (audit trail)** — every LLM call, every connector hit, every approval is hashed and chained. This is what regulators want.
- **Center (HITL panel)** — the workflow *will not move* without an explicit analyst decision. Not silence-approval. Not timeout-approval.
- **Gate 13** — the score is deterministic. Same inputs → same number, same band. Show-your-math compliance, not black-box ML.
- **Sidebar → Platform tab** — three verticals on one platform. KYC today, Tender and Credit next, same blueprint.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Called get_config outside of a runnable context` | You're on Python 3.10. Upgrade to 3.11+. |
| Frontend can't reach backend | Backend must be on port 8000. Override with `SIFY_BACKEND_URL` env var when running `npm run dev`. |
| LLM-related node hangs | Set `ANTHROPIC_API_KEY` in `backend/.env` or the LLM-assisted gate (#11) will print an `LLM unavailable` note and continue. |
| Risk band looks wrong | Check `seeds/kyc/connector_fixtures.json` — PEP/sanctions hits drive the score upward via gate 13. |
