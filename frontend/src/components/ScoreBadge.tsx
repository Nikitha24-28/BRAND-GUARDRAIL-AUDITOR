export function ScoreBadge({
  score,
  label,
}: {
  score: number | null;
  label?: string | null;
}) {
  const computedLabel =
    label ?? (score === null ? "unknown" : score >= 85 ? "pass" : score >= 60 ? "warning" : "fail");

  const color =
    computedLabel === "pass"
      ? "bg-emerald-100 text-emerald-800 border-emerald-200"
      : computedLabel === "warning"
        ? "bg-amber-100 text-amber-800 border-amber-200"
        : "bg-red-100 text-red-800 border-red-200";

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${color}`}>
      <span>{score !== null ? score.toFixed(1) : "—"}</span>
      <span className="uppercase">{computedLabel}</span>
    </span>
  );
}
