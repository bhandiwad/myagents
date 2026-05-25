#!/usr/bin/env bash
# Push this project to https://github.com/bhandiwad/myagents
#
# Why this script exists:
# The Cowork sandbox can't authenticate to GitHub and its bash environment
# left a partial .git/ directory in this folder that the sandbox itself can't
# clean up. Running this script from your Mac terminal handles both.
#
# Usage:
#   cd ~/Documents/dev/agents
#   bash scripts/push_to_github.sh

set -euo pipefail

REPO="https://github.com/bhandiwad/myagents.git"
BRANCH="main"

cd "$(dirname "$0")/.."
echo "→ working in: $(pwd)"

if [[ -d .git ]]; then
  echo "→ removing sandbox-created .git/ (may prompt for password if perms differ)..."
  rm -rf .git || sudo rm -rf .git
fi

echo "→ git init..."
git init -b "$BRANCH" >/dev/null
git config user.email "pramod.bhandiwad@gmail.com"
git config user.name "Pramod"

echo "→ staging files..."
git add .
echo "  $(git status --short | wc -l | tr -d ' ') files staged"

echo "→ committing..."
git commit -m "Initial: Sify Agentic Blueprint + KYC Analyst Agent (demo #1)

- Shared blueprint layer: model gateway (Anthropic/InfinitAI-ready),
  hash-chained audit log, HITL checkpoint primitive, connector framework
- KYC vertical: 17-checkpoint LangGraph workflow, deterministic 4-factor
  risk scoring, India connectors (PEP, sanctions, MCA, CIBIL signal, GST,
  ICIJ offshore, adverse media)
- FastAPI backend with 16 routes; Next.js + Tailwind analyst console
- 4 seeded demo personas (clean salaried, SME, HNWI+PEP, sanctions case)
- Smoke tests for install verification and end-to-end workflow run
- Workflow design adapted from vyayasan/kyc-analyst (MIT)" >/dev/null

if git remote | grep -q '^origin$'; then
  git remote set-url origin "$REPO"
else
  git remote add origin "$REPO"
fi

echo "→ pushing to $REPO ..."
git push -u origin "$BRANCH"

echo ""
echo "✓ done — code is live at https://github.com/bhandiwad/myagents"
