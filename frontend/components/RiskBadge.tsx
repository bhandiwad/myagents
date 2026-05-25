import clsx from "clsx";

export function RiskBadge({ band }: { band: string | null }) {
  if (!band) return <span className="text-xs text-gray-400">unscored</span>;
  const color = {
    LOW: "bg-sify-ok/15 text-sify-ok",
    MEDIUM: "bg-yellow-100 text-yellow-800",
    HIGH: "bg-sify-warn/20 text-sify-warn",
    CRITICAL: "bg-sify-crit/15 text-sify-crit",
  }[band] || "bg-gray-100 text-gray-600";
  return (
    <span className={clsx("inline-block rounded px-2 py-0.5 text-xs font-medium", color)}>
      {band}
    </span>
  );
}
