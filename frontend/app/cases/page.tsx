"use client";

import Link from "next/link";
import useSWR from "swr";

import { api, Case } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";
import { StatusPill } from "@/components/StatusPill";

export default function CasesList() {
  const { data: cases } = useSWR<Case[]>("cases", api.listCases, { refreshInterval: 5000 });
  return (
    <div className="max-w-6xl">
      <header className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Cases</h1>
          <p className="text-sm text-gray-500 mt-1">All KYC onboarding cases.</p>
        </div>
        <Link
          href="/cases/new"
          className="bg-sify-sea text-white rounded px-4 py-2 text-sm font-medium hover:bg-sify-sea/90"
        >
          + New onboarding
        </Link>
      </header>
      <div className="bg-white border border-sify-line rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-sify-mist text-left text-xs uppercase text-gray-500">
            <tr>
              <th className="px-4 py-3">Case ID</th>
              <th>Customer</th>
              <th>Type</th>
              <th>Status</th>
              <th>Risk</th>
              <th>Gate</th>
              <th>Assigned</th>
            </tr>
          </thead>
          <tbody>
            {(cases ?? []).map((c) => (
              <tr key={c.id} className="border-t border-sify-line/60 hover:bg-sify-mist/40">
                <td className="px-4 py-3 font-mono text-xs">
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
                <td className="text-gray-500">{c.assigned_to ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!cases?.length && (
          <div className="text-center text-sm text-gray-500 py-12">
            No cases yet. Start one to see the workflow in action.
          </div>
        )}
      </div>
    </div>
  );
}
