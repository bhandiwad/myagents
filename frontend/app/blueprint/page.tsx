export default function BlueprintPage() {
  return (
    <div className="max-w-4xl prose prose-sm">
      <h1 className="text-2xl font-semibold mb-2">Sify Agentic Blueprint</h1>
      <p className="text-sm text-gray-600">
        One platform, three regulated-sector verticals. Today: KYC. Coming next:
        Tender Intelligence and Credit Memo.
      </p>

      <div className="grid grid-cols-3 gap-4 mt-8">
        <Tile name="Model gateway" color="bg-sify-sea/10 text-sify-sea">
          Single seam for InfinitAI / sovereign / commercial LLMs.
        </Tile>
        <Tile name="HITL primitive" color="bg-sify-warn/10 text-sify-warn">
          Every gate pauses for explicit analyst approval.
        </Tile>
        <Tile name="Audit log" color="bg-sify-ok/10 text-sify-ok">
          Hash-chained, tamper-evident. The PDF is generated from it.
        </Tile>
        <Tile name="Connector framework" color="bg-sify-ink/5 text-sify-ink">
          Mock + real implementations behind one protocol.
        </Tile>
        <Tile name="Document ingestion" color="bg-sify-ink/5 text-sify-ink">
          PDF / image OCR / structured extraction.
        </Tile>
        <Tile name="LangGraph runtime" color="bg-sify-ink/5 text-sify-ink">
          Workflows resumable across days and analysts.
        </Tile>
      </div>

      <h2 className="text-lg font-semibold mt-10">Vertical roadmap</h2>
      <ul className="text-sm mt-2 space-y-2">
        <li><strong>KYC Analyst</strong> — 17 checkpoints, 4-factor risk scoring, India connectors. Shipping in this demo.</li>
        <li><strong>Tender Intelligence</strong> — Government / PSU RFP evaluation with compliance matrix, gap analysis, evaluator memo. Next.</li>
        <li><strong>Credit Memo</strong> — SME loan appraisal with bank-grade CAM in minutes. After.</li>
      </ul>
    </div>
  );
}

function Tile({ name, color, children }: { name: string; color: string; children: React.ReactNode }) {
  return (
    <div className="border border-sify-line rounded-lg p-4 bg-white">
      <div className={`inline-block text-xs px-2 py-0.5 rounded font-medium ${color}`}>
        {name}
      </div>
      <p className="text-sm text-gray-600 mt-2">{children}</p>
    </div>
  );
}
