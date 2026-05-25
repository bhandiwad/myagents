/**
 * Thin fetch client. All requests go through Next.js rewrite to the FastAPI backend.
 */

export type Case = {
  id: string;
  customer_name: string;
  customer_type: string;
  status: string;
  risk_band: string | null;
  risk_total: number | null;
  current_gate_key: string | null;
  assigned_to: string | null;
};

export type Checkpoint = {
  id: number;
  case_id: string;
  gate_key: string;
  gate_title: string;
  summary: string;
  evidence: Record<string, unknown>;
  status: "pending" | "approved" | "rejected" | "escalated";
  decision_notes: string;
  decided_by: string | null;
  decided_at: string | null;
};

export type AuditEvent = {
  id: number;
  case_id: string;
  ts: string;
  actor: string;
  action: string;
  payload: Record<string, unknown>;
  prev_hash: string;
  hash: string;
};

export const fetcher = async <T>(url: string, init?: RequestInit): Promise<T> => {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    throw new Error(`${res.status} ${res.statusText}: ${detail}`);
  }
  return (await res.json()) as T;
};

export const api = {
  listCases: () => fetcher<Case[]>("/api/cases"),
  getCase: (id: string) => fetcher<Case>(`/api/cases/${id}`),
  createCase: (body: Record<string, unknown>) =>
    fetcher<Case>("/api/cases", { method: "POST", body: JSON.stringify(body) }),
  queue: () => fetcher<Checkpoint[]>("/api/checkpoints/queue"),
  caseCheckpoints: (id: string) =>
    fetcher<Checkpoint[]>(`/api/checkpoints/by-case/${id}`),
  decide: (
    id: number,
    body: { decision: "approve" | "reject" | "escalate"; notes: string; analyst_id?: string }
  ) =>
    fetcher<Checkpoint>(`/api/checkpoints/${id}/decision`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  caseAudit: (id: string) => fetcher<AuditEvent[]>(`/api/audit/case/${id}`),
  verifyAudit: (id: string) =>
    fetcher<{ ok: boolean; broken_at_event_id: number }>(`/api/audit/case/${id}/verify`),
};
