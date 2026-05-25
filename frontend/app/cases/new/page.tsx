"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { api } from "@/lib/api";

const SEEDS: Record<string, Record<string, unknown>> = {
  "Standard SME (Prakash Industries)": {
    customer_type: "sme",
    full_name: "Vikram Joshi",
    nationality: "IN",
    country_of_residence: "IN",
    pan: "BBBPJ5678B",
    gstin: "27AABCP1234M1Z5",
    cin: "U17110MH2014PTC256789",
    din: "00123456",
    occupation: "Managing Director, Prakash Industries Pvt Ltd",
    declared_source_of_wealth:
      "Business income from manufacturing; declared retained earnings",
    expected_monthly_volume_inr_lakhs: 12,
    channel: "branch",
  },
  "HNWI with PEP findings (Rohan Khanna)": {
    customer_type: "hnwi",
    full_name: "Rohan Khanna",
    nationality: "IN",
    country_of_residence: "IN",
    pan: "CCCPK9012C",
    din: "00765432",
    occupation: "Director, Khanna Holdings Pvt Ltd",
    declared_source_of_wealth:
      "Real estate development; inherited family business",
    expected_monthly_volume_inr_lakhs: 60,
    channel: "remote_video",
  },
  "Sanctions escalation case (Sunil Verma)": {
    customer_type: "individual",
    full_name: "Sunil Verma",
    nationality: "IN",
    country_of_residence: "IN",
    pan: "DDDPV3456D",
    occupation: "Trading consultant",
    declared_source_of_wealth: "Commodity trading commissions",
    expected_monthly_volume_inr_lakhs: 8,
    channel: "remote_aadhaar",
  },
  "Clean salaried individual (Aarav Mehta)": {
    customer_type: "individual",
    full_name: "Aarav Mehta",
    nationality: "IN",
    country_of_residence: "IN",
    pan: "AAAPM1234A",
    occupation: "Senior Software Engineer",
    declared_source_of_wealth: "Salary",
    expected_monthly_volume_inr_lakhs: 2,
    channel: "branch",
  },
};

export default function NewCasePage() {
  const router = useRouter();
  const [picked, setPicked] = useState<string>(Object.keys(SEEDS)[0]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async () => {
    setSubmitting(true);
    setError(null);
    try {
      const c = await api.createCase({ ...SEEDS[picked], assigned_to: "analyst:demo" });
      router.push(`/cases/${c.id}`);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e));
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl">
      <header className="mb-8">
        <h1 className="text-2xl font-semibold">Start new onboarding</h1>
        <p className="text-sm text-gray-500 mt-1">
          For the demo we ship 4 pre-built customer profiles. Pick one and the
          17-checkpoint workflow starts immediately.
        </p>
      </header>

      <div className="bg-white border border-sify-line rounded-lg p-6">
        <label className="block text-sm font-medium mb-3">Customer profile</label>
        <div className="space-y-2">
          {Object.entries(SEEDS).map(([label, body]) => (
            <label
              key={label}
              className={`flex items-start gap-3 rounded border px-4 py-3 cursor-pointer transition-colors ${
                picked === label
                  ? "border-sify-sea bg-sify-sea/5"
                  : "border-sify-line hover:bg-sify-mist/60"
              }`}
            >
              <input
                type="radio"
                name="profile"
                checked={picked === label}
                onChange={() => setPicked(label)}
                className="mt-1"
              />
              <div>
                <div className="text-sm font-medium">{label}</div>
                <div className="text-xs text-gray-500 mt-0.5">
                  {String(body.customer_type)} · {String(body.channel)} · expected ₹
                  {String(body.expected_monthly_volume_inr_lakhs)} lakhs/mo
                </div>
              </div>
            </label>
          ))}
        </div>

        {error && (
          <div className="mt-4 text-sm text-sify-crit bg-sify-crit/10 border border-sify-crit/30 rounded px-3 py-2">
            {error}
          </div>
        )}

        <div className="mt-6 flex justify-end">
          <button
            onClick={submit}
            disabled={submitting}
            className="bg-sify-sea text-white rounded px-5 py-2 text-sm font-medium hover:bg-sify-sea/90 disabled:opacity-50"
          >
            {submitting ? "Starting workflow…" : "Start onboarding"}
          </button>
        </div>
      </div>
    </div>
  );
}
