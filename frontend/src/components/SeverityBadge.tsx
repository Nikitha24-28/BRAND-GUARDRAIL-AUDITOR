import type { Severity } from "../api/types";

const CONFIG: Record<Severity, { label: string; icon: string; classes: string }> = {
  critical: {
    label: "Fix now",
    icon: "!",
    classes: "bg-red-100 text-red-800 border-red-200",
  },
  high: {
    label: "Fix soon",
    icon: "▲",
    classes: "bg-orange-100 text-orange-800 border-orange-200",
  },
  medium: {
    label: "Review",
    icon: "●",
    classes: "bg-amber-100 text-amber-800 border-amber-200",
  },
  low: {
    label: "Minor tip",
    icon: "ℹ",
    classes: "bg-sky-100 text-sky-800 border-sky-200",
  },
  info: {
    label: "Note",
    icon: "•",
    classes: "bg-slate-100 text-slate-700 border-slate-200",
  },
};

export function SeverityBadge({ severity }: { severity: Severity }) {
  const item = CONFIG[severity] ?? CONFIG.info;
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium border ${item.classes}`}
    >
      <span aria-hidden="true">{item.icon}</span>
      <span>{item.label}</span>
    </span>
  );
}
