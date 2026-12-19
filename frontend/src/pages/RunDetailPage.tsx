import { Fragment, useEffect, useMemo, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { apiClient } from "../api/client";
import type { AuditRun, AuditedAd, Finding, PageSnapshot, Severity } from "../api/types";
import { FindingCard } from "../components/FindingCard";
import { InfoTooltip } from "../components/InfoTooltip";
import { ScoreBadge } from "../components/ScoreBadge";
import { SeverityBadge } from "../components/SeverityBadge";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

type Tab = "ads" | "search_terms" | "pages";
const SEVERITIES: Severity[] = ["critical", "high", "medium", "low", "info"];

export function RunDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [searchParams] = useSearchParams();
  const runId = Number(id);

  const [run, setRun] = useState<AuditRun | null>(null);
  const [ads, setAds] = useState<AuditedAd[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [pages, setPages] = useState<PageSnapshot[]>([]);
  const [tab, setTab] = useState<Tab>("ads");
  const [expandedAdId, setExpandedAdId] = useState<number | null>(null);
  const [sortAsc, setSortAsc] = useState(true);
  const [severityFilter, setSeverityFilter] = useState<string>("");
  const [ruleFilter, setRuleFilter] = useState<string>(searchParams.get("rule") ?? "");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [r, a, f, p] = await Promise.all([
          apiClient.getAudit(runId),
          apiClient.getAuditAds(runId),
          apiClient.getAuditFindings(runId),
          apiClient.getAuditPages(runId),
        ]);
        if (!active) return;
        setRun(r);
        setAds(a);
        setFindings(f);
        setPages(p);
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load run details");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [runId]);

  const ruleIds = useMemo(
    () => Array.from(new Set(findings.map((f) => f.rule_id))).sort(),
    [findings]
  );

  const filteredAds = useMemo(() => {
    const matchingAdIds = new Set(
      findings
        .filter((f) => {
          if (severityFilter && f.severity !== severityFilter) return false;
          if (ruleFilter && f.rule_id !== ruleFilter) return false;
          return true;
        })
        .map((f) => f.ad_id)
        .filter((v): v is number => v !== null)
    );

    const list =
      severityFilter || ruleFilter ? ads.filter((item) => matchingAdIds.has(item.ad.id)) : [...ads];

    return list.sort((a, b) => (sortAsc ? a.score - b.score : b.score - a.score));
  }, [ads, findings, severityFilter, ruleFilter, sortAsc]);

  const searchTermFindings = useMemo(
    () => findings.filter((f) => f.search_term_id !== null),
    [findings]
  );

  if (loading) return <LoadingState message="Loading audit run..." />;
  if (error) return <ErrorState message={error} />;
  if (!run) return <EmptyState message="Audit run not found." />;

  function handleCopySummary() {
    if (!run) return;
    const modeText = run.mode === "pre" ? "Before expansion" : "After expansion";
    const text = [
      `Brand Guardrail Audit #${run.id} (${modeText})`,
      `Date: ${new Date(run.started_at).toLocaleString()}`,
      `Score: ${run.overall_score ?? "—"}/100 (${run.label ?? ""})`,
      `Total findings: ${run.summary?.total_findings ?? findings.length}`,
    ].join("\n");
    navigator.clipboard?.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  const baseUrl = import.meta.env.VITE_API_URL || "http://localhost:8000";

  return (
    <div className="space-y-6">
      <div className="bg-white p-5 rounded-card border border-slate-200 shadow-card flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-lg font-semibold text-slate-900">
            Audit Run #{run.id} ({run.mode.toUpperCase()})
          </h1>
          <p className="text-xs text-slate-500">
            Started {new Date(run.started_at).toLocaleString()} | Config v{run.config_version}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <ScoreBadge score={run.overall_score} label={run.label} />
          <a
            href={`${baseUrl}/audits/${run.id}/export.html`}
            target="_blank"
            rel="noreferrer"
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Export HTML
          </a>
          <a
            href={`${baseUrl}/audits/${run.id}/export.csv`}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Export CSV
          </a>
          <button
            type="button"
            onClick={handleCopySummary}
            className="rounded-lg bg-accent px-3 py-1.5 text-xs font-medium text-white hover:bg-accent-hover"
          >
            {copied ? "Copied!" : "Copy summary"}
          </button>
        </div>
      </div>

      <div className="border-b border-slate-200 flex gap-6 text-sm">
        {(
          [
            { key: "ads", label: `Ads (${ads.length})` },
            ...(run.mode === "post"
              ? [{ key: "search_terms", label: `Search Terms (${searchTermFindings.length})` }]
              : []),
            { key: "pages", label: `Pages (${pages.length})` },
          ] as Array<{ key: Tab; label: string }>
        ).map((t) => (
          <button
            key={t.key}
            type="button"
            onClick={() => setTab(t.key)}
            className={`pb-2.5 border-b-2 font-medium ${
              tab === t.key
                ? "border-indigo-600 text-indigo-600"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "ads" && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              <option value="">All severities</option>
              {SEVERITIES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <select
              value={ruleFilter}
              onChange={(e) => setRuleFilter(e.target.value)}
              className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              <option value="">All rules</option>
              {ruleIds.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={() => setSortAsc((prev) => !prev)}
              className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm hover:bg-slate-50"
            >
              Score: {sortAsc ? "Low → High" : "High → Low"}
            </button>
          </div>

          <div className="bg-white rounded-lg border border-slate-200 overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-medium uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Campaign</th>
                  <th className="px-4 py-3">First Headline</th>
                  <th className="px-4 py-3">
                    Final URL
                    <InfoTooltip text="The web page address where shoppers land after clicking your ad." />
                  </th>
                  <th className="px-4 py-3">Score</th>
                  <th className="px-4 py-3">Findings</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredAds.map(({ ad, score, finding_counts }) => {
                  const isExpanded = expandedAdId === ad.id;
                  const adFindings = findings.filter((f) => f.ad_id === ad.id && f.search_term_id === null);
                  return (
                    <Fragment key={ad.id}>
                      <tr
                        onClick={() => setExpandedAdId(isExpanded ? null : ad.id)}
                        className="cursor-pointer hover:bg-slate-50"
                      >
                        <td className="px-4 py-3 font-medium text-slate-900">{ad.campaign}</td>
                        <td className="px-4 py-3 text-slate-700">{ad.headlines[0] ?? "—"}</td>
                        <td className="px-4 py-3 text-slate-500 font-mono text-xs">{ad.final_url}</td>
                        <td className="px-4 py-3">
                          <ScoreBadge score={score} />
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex flex-wrap gap-1">
                            {SEVERITIES.filter((s) => (finding_counts[s] ?? 0) > 0).map((s) => (
                              <span key={s} className="inline-flex items-center gap-1">
                                <SeverityBadge severity={s} />
                                <span className="text-xs text-slate-600">{finding_counts[s]}</span>
                              </span>
                            ))}
                          </div>
                        </td>
                      </tr>
                      {isExpanded && (
                        <tr>
                          <td colSpan={5} className="bg-slate-50 px-6 py-4">
                            {adFindings.length === 0 ? (
                              <p className="text-sm text-slate-500">No findings for this ad.</p>
                            ) : (
                              <div className="space-y-3">
                                {adFindings.map((f) => (
                                  <FindingCard
                                    key={f.id}
                                    finding={f}
                                    adLabel={`${ad.campaign} — ${ad.headlines[0] ?? ""}`}
                                  />
                                ))}
                              </div>
                            )}
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "search_terms" && (
        <div className="space-y-3">
          {searchTermFindings.length === 0 ? (
            <EmptyState message="No search term findings in this run." />
          ) : (
            searchTermFindings.map((f) => <FindingCard key={f.id} finding={f} />)
          )}
        </div>
      )}

      {tab === "pages" && (
        <div className="bg-white rounded-lg border border-slate-200 overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-medium uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">URL</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Redirects</th>
                <th className="px-4 py-3">Load (ms)</th>
                <th className="px-4 py-3">Flags</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {pages.map((p) => (
                <tr key={p.id}>
                  <td className="px-4 py-3 font-mono text-xs text-slate-700">{p.url}</td>
                  <td className="px-4 py-3">{p.status_code ?? "—"}</td>
                  <td className="px-4 py-3">{p.redirect_chain.length}</td>
                  <td className="px-4 py-3">{p.load_ms ?? "—"}</td>
                  <td className="px-4 py-3 text-xs space-x-2">
                    {p.noindex && (
                      <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800">noindex</span>
                    )}
                    {p.error && (
                      <span className="px-2 py-0.5 rounded bg-red-100 text-red-800">{p.error}</span>
                    )}
                    {!p.noindex && !p.error && <span className="text-slate-400">OK</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
