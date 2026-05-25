"use client";

import Link from "next/link";
import useSWR from "swr";

import { api, Checkpoint } from "@/lib/api";

export default function QueuePage() {
  const { data: cps } = useSWR<Checkpoint[]>("queue", api.queue, { refreshInterval: 3000 });

  return (
    <div className="max-w-5xl">
      <header className="mb-6">
        <h1 className="text-2xl font-semibold">Checkpoint queue</h1>
        <p className="text-sm text-gray-500 mt-1">
          Every pending HITL gate, across all open cases.
        </p>
      </header>

      <div className="bg-white border border-sify-line rounded-lg overflow-hidden">
        {!cps?.length ? (
          <div className="px-6 py-12 text-center text-sm text-gray-500">Queue is clear.</div>
        ) : (
          <ul className="divide-y divide-sify-line">
            {cps.map((cp) => (
              <li key={cp.id} className="px-6 py-4 flex items-center justify-between">
                <div>
                  <Link
                    href={`/cases/${cp.case_id}`}
                    className="text-sm font-mono text-sify-sea hover:underline"
                  >
                    {cp.case_id}
                  </Link>
                  <div className="text-sm font-medium mt-1">
                    Gate {cp.gate_key} — {cp.gate_title}
                  </div>
                  <div className="text-xs text-gray-500 mt-0.5">{cp.summary}</div>
                </div>
                <Link
                  href={`/cases/${cp.case_id}`}
                  className="text-sm text-sify-sea hover:underline"
                >
                  Review →
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
