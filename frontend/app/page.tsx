"use client";

import useSWR from "swr";
import Link from "next/link";

import { api, Case, Checkpoint } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";
import { StatusPill } from "@/components/StatusPill";

export default function Dashboard() {
  const { data: cases } = useSWR<Case[]>("cases", api.listCases, { refreshInterval: 5000 });
  const { data: queue } = useSWR<Checkpoint[]>("queue", api.queue, {
    refreshInterval: 3000,
  });

  const counts = (cases ?? []).reduce<Record<string, number>>((m, c) => {
    m[c.status] = (m[c.status] ?? 0) + 1;
    return m;
  }, {});

  return (
    <div className="max-w-5xl">
      <header className="mb-8">
        <h1 className="text-2xl font-semibold">Dashboard</h1>
        <p className="text-sm text-gray-500 mt-1">
          Sify KYC Analyst — regulated-sector agentic AI demo
        </p>
      </header>

      <section className="grid grid-cols-4 gap-4 mb-10">
        <KpiCard label="Cases in flight" value={cases?.length ?? "—"} />
        <KpiCard label="Awaiting analyst" value={counts.awaiting_analyst ?? 0} />
        <KpiCard label="Escalated" value={counts.escalated ?? 0} />
        <KpiCard label="Approved" value={counts.approved ?? 0} />
      </section>

      <section className="bg-white rounded-lg border border-sify-line p-6 mb-8">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-medium">Checkpoint queue</h2>
          <Link
            href="/queue"
            className="text-sm text-sify-sea hover:underline"
          >
            Open full queue →
          </Link>
        </div>
        {!queue?.length ? (
          <p className="text-sm text-gray-500">Queue is clear. New cases will appear here.</p>
        ) : (
          <ul className="divide-y divide-sify-line">
            {queue.slice(0, 6).map((cp) => (
              <li key={cp.id} className="py-3 flex items-center justify-between">
                <div>
                  <Link
                    href={`/cases/${cp.case_id}`}
                    className="text-sm font-medium text-sify-ink hover:text-sify-sea"
                  >
                    {cp.case_id}
                  </Link>
                  <div className="text-xs text-gray-500">
                    Gate {cp.gate_key} — {cp.gate_title}
                  </div>
                </div>
                <StatusPill status={cp.status} />
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="bg-white rounded-lg border border-sify-line p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-medium">Recent cases</h2>
          <Link href="/cases/new" className="text-sm text-sify-sea hover:underline">
            + Start new onboarding
          </Link>
        </div>
        {!cases?.length ? (
          <p className="text-sm text-gray-500">No cases yet.</p>
        ) : (
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase text-gray-500 border-b border-sify-line">
              <tr>
                <th className="py-2">Case ID</th>
                <th>Customer</th>
                <th>Type</th>
                <th>Status</th>
                <th>Risk</th>
                <th>Current gate</th>
              </tr>
            </thead>
            <tbody>
              {cases.slice(0, 10).map((c) => (
                <tr key={c.id} className="border-b border-sify-line/60">
                  <td className="py-3 font-mono text-xs">
                    <Link href={`/cases/${c.id}`} className="text-sify-sea hover:underline">
                      {c.id}
                    </Link>
                  </td>
                  <td>{c.customer_name}</td>
                  <td className="capitalize">{c.customer_type}</td>
                  <td>
                    <StatusPill status={c.status} />
                  </td>
                  <td>
                    <RiskBadge band={c.risk_band} />
                  </td>
                  <td className="text-gray-500">{c.current_gate_key ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}

function KpiCard({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="bg-white rounded-lg border border-sify-line p-5">
      <div className="text-xs uppercase tracking-wide text-gray-500">{label}</div>
      <div className="text-2xl font-semibold mt-2">{value}</div>
    </div>
  );
}
