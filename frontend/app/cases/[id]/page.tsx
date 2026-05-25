"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import useSWR from "swr";

import { api, AuditEvent, Case, Checkpoint } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";
import { StatusPill } from "@/components/StatusPill";

export default function CaseDetail() {
  const { id } = useParams<{ id: string }>();
  const { data: kase } = useSWR<Case>(["case", id], () => api.getCase(id), {
    refreshInterval: 4000,
  });
  const { data: cps, mutate: mutateCps } = useSWR<Checkpoint[]>(
    ["case-cps", id],
    () => api.caseCheckpoints(id),
    { refreshInterval: 3000 },
  );
  const { data: events, mutate: mutateEvents } = useSWR<AuditEvent[]>(
    ["case-audit", id],
    () => api.caseAudit(id),
    { refreshInterval: 3000 },
  );

  const pending = (cps ?? []).find((c) => c.status === "pending");

  return (
    <div className="max-w-6xl">
      <header className="mb-6">
        <div className="text-xs font-mono text-gray-500">{id}</div>
        <h1 className="text-2xl font-semibold mt-1">{kase?.customer_name ?? "—"}</h1>
        <div className="flex items-center gap-3 mt-2 text-sm">
          <StatusPill status={kase?.status ?? "open"} />
          <RiskBadge band={kase?.risk_band ?? null} />
          {kase?.risk_total != null && (
            <span className="text-xs text-gray-500">score {kase.risk_total.toFixed(2)}/100</span>
          )}
          <span className="text-xs text-gray-500">
            current gate: {kase?.current_gate_key ?? "—"}
          </span>
        </div>
      </header>

      <div className="grid grid-cols-3 gap-6">
        <section className="col-span-2 space-y-6">
          {pending ? (
            <CheckpointPanel
              cp={pending}
              onDecided={() => {
                mutateCps();
                mutateEvents();
              }}
            />
          ) : (
            <div className="bg-white border border-sify-line rounded-lg p-6 text-sm text-gray-500">
              No pending checkpoint. Workflow may have completed or is between gates.
            </div>
          )}

          <div className="bg-white border border-sify-line rounded-lg">
            <header className="px-6 py-4 border-b border-sify-line">
              <h2 className="text-sm font-medium">All checkpoints</h2>
            </header>
            <ul className="divide-y divide-sify-line">
              {(cps ?? []).map((cp) => (
                <li key={cp.id} className="px-6 py-3 flex items-center justify-between">
                  <div>
                    <div className="text-sm">
                      <span className="font-mono text-xs text-gray-500 mr-2">
                        {cp.gate_key}
                      </span>
                      {cp.gate_title}
                    </div>
                    {cp.decision_notes && (
                      <div className="text-xs text-gray-500 mt-0.5">
                        {cp.decided_by}: “{cp.decision_notes}”
                      </div>
                    )}
                  </div>
                  <StatusPill status={cp.status} />
                </li>
              ))}
            </ul>
          </div>
        </section>

        <aside className="bg-white border border-sify-line rounded-lg">
          <header className="px-5 py-4 border-b border-sify-line flex items-center justify-between">
            <h2 className="text-sm font-medium">Audit trail</h2>
            <VerifyChain caseId={id} />
          </header>
          <ul className="divide-y divide-sify-line max-h-[70vh] overflow-y-auto">
            {(events ?? []).map((e) => (
              <li key={e.id} className="px-5 py-3 text-xs">
                <div className="flex justify-between gap-2 text-gray-500">
                  <span>{new Date(e.ts).toLocaleTimeString()}</span>
                  <span className="font-mono">{e.actor}</span>
                </div>
                <div className="font-medium mt-0.5">{e.action}</div>
                <div className="font-mono text-[10px] text-gray-400 truncate">
                  {e.hash.slice(0, 16)}…
                </div>
              </li>
            ))}
          </ul>
        </aside>
      </div>
    </div>
  );
}

function CheckpointPanel({
  cp,
  onDecided,
}: {
  cp: Checkpoint;
  onDecided: () => void;
}) {
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const act = async (decision: "approve" | "reject" | "escalate") => {
    setBusy(true);
    setError(null);
    try {
      await api.decide(cp.id, { decision, notes, analyst_id: "analyst:demo" });
      setNotes("");
      onDecided();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="bg-white border-2 border-sify-sea/40 rounded-lg p-6">
      <div className="flex items-center justify-between mb-2">
        <div>
          <div className="text-xs uppercase tracking-wide text-sify-sea">
            Awaiting your decision
          </div>
          <h2 className="text-lg font-semibold mt-1">
            Gate {cp.gate_key} — {cp.gate_title}
          </h2>
        </div>
        <StatusPill status={cp.status} />
      </div>
      <p className="text-sm text-gray-600 mb-4">{cp.summary}</p>

      <details className="bg-sify-mist rounded p-3 mb-4" open>
        <summary className="text-xs font-medium uppercase text-gray-600 cursor-pointer">
          Evidence
        </summary>
        <pre className="text-xs mt-3 overflow-x-auto whitespace-pre-wrap font-mono">
{JSON.stringify(cp.evidence, null, 2)}
        </pre>
      </details>

      <label className="block text-xs uppercase tracking-wide text-gray-600 mb-1">
        Decision notes (recorded in audit trail)
      </label>
      <textarea
        className="w-full border border-sify-line rounded px-3 py-2 text-sm"
        rows={3}
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        placeholder="e.g., Evidence reviewed; profile aligns with declared source of wealth"
      />

      {error && (
        <div className="mt-3 text-sm text-sify-crit bg-sify-crit/10 border border-sify-crit/30 rounded px-3 py-2">
          {error}
        </div>
      )}

      <div className="flex gap-2 mt-4">
        <button
          disabled={busy}
          onClick={() => act("approve")}
          className="bg-sify-ok text-white rounded px-4 py-2 text-sm font-medium hover:bg-sify-ok/90 disabled:opacity-50"
        >
          Approve & proceed
        </button>
        <button
          disabled={busy}
          onClick={() => act("escalate")}
          className="bg-sify-warn text-white rounded px-4 py-2 text-sm font-medium hover:bg-sify-warn/90 disabled:opacity-50"
        >
          Escalate
        </button>
        <button
          disabled={busy}
          onClick={() => act("reject")}
          className="bg-sify-crit text-white rounded px-4 py-2 text-sm font-medium hover:bg-sify-crit/90 disabled:opacity-50"
        >
          Reject
        </button>
      </div>
    </div>
  );
}

function VerifyChain({ caseId }: { caseId: string }) {
  const [result, setResult] = useState<{ ok: boolean; broken_at_event_id: number } | null>(null);
  return (
    <button
      onClick={async () => setResult(await api.verifyAudit(caseId))}
      className="text-xs text-sify-sea hover:underline"
    >
      {result ? (result.ok ? "✓ chain intact" : `✗ broken @${result.broken_at_event_id}`) : "Verify chain"}
    </button>
  );
}
