import type { Finding } from "../api/types";
import { getRuleContent } from "../content/rules_content";
import { SeverityBadge } from "./SeverityBadge";

export function FindingCard({
  finding,
  adLabel,
}: {
  finding: Finding;
  adLabel?: string;
}) {
  const content = getRuleContent(finding.rule_id, finding.message, finding.suggested_fix);

  return (
    <div className="bg-white p-4 rounded-lg border border-slate-200 space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <SeverityBadge severity={finding.severity} />
          <h3 className="text-sm font-semibold text-slate-900">{content.title}</h3>
        </div>
        {adLabel && <span className="text-xs text-slate-500">{adLabel}</span>}
      </div>

      <div className="text-xs text-slate-700 space-y-1">
        <p>
          <span className="font-semibold text-slate-800">What we found:</span> {content.whatWeFound}
        </p>
        <p>
          <span className="font-semibold text-slate-800">Why it matters:</span>{" "}
          {content.whyItMatters}
        </p>
        <p>
          <span className="font-semibold text-slate-800">How to fix it:</span> {content.howToFix}
        </p>
      </div>

      <details className="pt-1 border-t border-slate-100 text-xs text-slate-600">
        <summary className="cursor-pointer font-medium text-slate-500 hover:text-slate-800">
          Advanced details
        </summary>
        <div className="mt-2 space-y-1.5">
          <div>
            <span className="font-semibold">Rule ID:</span>{" "}
            <span className="font-mono">{finding.rule_id}</span>
          </div>
          <div>
            <span className="font-semibold">Technical note:</span> {finding.message}
          </div>
          {finding.evidence && (
            <pre className="font-mono bg-slate-100 p-2 rounded overflow-x-auto text-slate-800">
              {finding.evidence}
            </pre>
          )}
        </div>
      </details>
    </div>
  );
}
