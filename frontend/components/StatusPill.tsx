import clsx from "clsx";

export function StatusPill({ status }: { status: string }) {
  const color =
    {
      open: "bg-gray-100 text-gray-700",
      awaiting_analyst: "bg-sify-sea/10 text-sify-sea",
      escalated: "bg-sify-warn/15 text-sify-warn",
      approved: "bg-sify-ok/15 text-sify-ok",
      declined: "bg-sify-crit/15 text-sify-crit",
      archived: "bg-gray-200 text-gray-500",
      pending: "bg-sify-sea/10 text-sify-sea",
      rejected: "bg-sify-crit/15 text-sify-crit",
    }[status] || "bg-gray-100 text-gray-600";
  return (
    <span className={clsx("inline-block rounded px-2 py-0.5 text-xs font-medium", color)}>
      {status.replace(/_/g, " ")}
    </span>
  );
}
