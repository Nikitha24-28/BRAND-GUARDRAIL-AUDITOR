import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiClient } from "../api/client";
import type { AuditMode, AuditRun, Finding, Severity } from "../api/types";
import { GuidedTour } from "../components/GuidedTour";
import { OnboardingWizard } from "../components/OnboardingWizard";
import { ScoreBadge } from "../components/ScoreBadge";
import { SeverityBadge } from "../components/SeverityBadge";
import { ErrorState, LoadingState } from "../components/States";
import { getRuleContent } from "../content/rules_content";
import { useAdvertiser } from "../context/AdvertiserContext";

const SEVERITY_RANK: Record<Severity, number> = {
  critical: 4,
  high: 3,
  medium: 2,
  low: 1,
  info: 0,
};

const PROBLEM_GROUPS = [
  {
    key: "url",
    label: "Broken or wrong pages",
    classes: "bg-red-50 border-red-200 text-red-900",
  },
  {
    key: "brand",
    label: "Competitor or brand issues",
    classes: "bg-orange-50 border-orange-200 text-orange-900",
  },
  {
    key: "grounding",
    label: "Unsupported claims",
    classes: "bg-amber-50 border-amber-200 text-amber-900",
  },
  {
    key: "policy",
    label: "Policy and formatting",
    classes: "bg-sky-50 border-sky-200 text-sky-900",
  },
];

function getSafetyStatus(score: number | null): {
  title: string;
  bannerClasses: string;
} {
  if (score === null || score >= 85) {
    return {
      title: "Safe",
      bannerClasses: "bg-emerald-50 border-emerald-200 text-emerald-950",
    };
  }
  if (score >= 60) {
    return {
      title: "Needs attention",
      bannerClasses: "bg-amber-50 border-amber-200 text-amber-950",
    };
  }
  return {
    title: "At risk",
    bannerClasses: "bg-red-50 border-red-200 text-red-950",
  };
}

export function DashboardPage() {
  const { advertisers, selectedId: selectedAdvId, setSelectedId: setSelectedAdvId } = useAdvertiser();
  const [mode, setMode] = useState<AuditMode>("post");
  const [runs, setRuns] = useState<AuditRun[]>([]);
  const [latestFindings, setLatestFindings] = useState<Finding[]>([]);
  const [postOnlyRules, setPostOnlyRules] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [showWizard, setShowWizard] = useState(false);
  const [showTour, setShowTour] = useState(() => localStorage.getItem("bga_tour_done") !== "1");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    apiClient
      .listAudits()
      .then((allRuns) => {
        if (active) setRuns(allRuns);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load dashboard");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const advRuns = runs.filter((r) => selectedAdvId === "" || r.advertiser_id === selectedAdvId);
  const latestRun = advRuns[0];
  const latestPre = advRuns.find((r) => r.mode === "pre");
  const latestPost = advRuns.find((r) => r.mode === "post");

  useEffect(() => {
    if (!latestRun) {
      setLatestFindings([]);
      return;
    }
    let active = true;
    apiClient
      .getAuditFindings(latestRun.id)
      .then((data) => {
        if (active) setLatestFindings(data);
      })
      .catch(() => {
        if (active) setLatestFindings([]);
      });
    return () => {
      active = false;
    };
  }, [latestRun?.id]);

  useEffect(() => {
    if (!latestPre || !latestPost) {
      setPostOnlyRules([]);
      return;
    }
    let active = true;
    Promise.all([
      apiClient.getAuditFindings(latestPre.id),
      apiClient.getAuditFindings(latestPost.id),
    ])
      .then(([preFindings, postFindings]) => {
        if (!active) return;
        const preSet = new Set(preFindings.map((f) => f.rule_id));
        const onlyPost = Array.from(
          new Set(postFindings.map((f) => f.rule_id).filter((id) => !preSet.has(id)))
        ).sort();
        setPostOnlyRules(onlyPost);
      })
      .catch(() => {
        if (active) setPostOnlyRules([]);
      });
    return () => {
      active = false;
    };
  }, [latestPre?.id, latestPost?.id]);

  async function handleRunAudit() {
    if (selectedAdvId === "") return;
    setRunning(true);
    setError(null);
    try {
      const created = await apiClient.runAudit(selectedAdvId, mode);
      setRuns((prev) => [created, ...prev]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run audit");
    } finally {
      setRunning(false);
    }
  }

  const affectedAdCount = useMemo(() => {
    const ids = new Set(
      latestFindings.map((f) => f.ad_id).filter((id): id is number => id !== null)
    );
    return ids.size;
  }, [latestFindings]);

  const fixFirstList = useMemo(() => {
    const byRule = new Map<
      string,
      { ruleId: string; severity: Severity; adIds: Set<number>; sample: Finding }
    >();
    for (const f of latestFindings) {
      const existing = byRule.get(f.rule_id);
      if (!existing) {
        const adIds = new Set<number>();
        if (f.ad_id !== null) adIds.add(f.ad_id);
        byRule.set(f.rule_id, {
          ruleId: f.rule_id,
          severity: f.severity,
          adIds,
          sample: f,
        });
      } else {
        if (f.ad_id !== null) existing.adIds.add(f.ad_id);
        if (SEVERITY_RANK[f.severity] > SEVERITY_RANK[existing.severity]) {
          existing.severity = f.severity;
        }
      }
    }
    return Array.from(byRule.values())
      .sort((a, b) => {
        const sevDiff = SEVERITY_RANK[b.severity] - SEVERITY_RANK[a.severity];
        if (sevDiff !== 0) return sevDiff;
        return b.adIds.size - a.adIds.size;
      })
      .slice(0, 5);
  }, [latestFindings]);

  if (loading) return <LoadingState message="Loading dashboard..." />;

  const safety = getSafetyStatus(latestRun?.overall_score ?? null);
  const categoryData = PROBLEM_GROUPS.map((g) => ({
    category: g.label,
    count: latestRun?.summary?.by_category?.[g.key] ?? 0,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 bg-white p-4 rounded-lg border border-slate-200">
        <div>
          <h1 className="text-lg font-semibold text-slate-900">Account Safety Overview</h1>
          <p className="text-sm text-slate-500">
            Check if your ads are safe, what to fix first, and why.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={selectedAdvId}
            onChange={(e) => {
              if (e.target.value) setSelectedAdvId(Number(e.target.value));
            }}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
          >
            {advertisers.length === 0 && <option value="">No advertisers</option>}
            {advertisers.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name} ({a.domain})
              </option>
            ))}
          </select>

          <select
            value={mode}
            onChange={(e) => setMode(e.target.value as AuditMode)}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
          >
            <option value="pre">Pre-expansion</option>
            <option value="post">Post-expansion</option>
          </select>

          <button
            type="button"
            onClick={() => setShowWizard(true)}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Setup Wizard
          </button>

          <button
            type="button"
            onClick={handleRunAudit}
            disabled={running || selectedAdvId === ""}
            className="inline-flex items-center gap-2 rounded-md bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {running && (
              <span className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
            )}
            {running ? "Running..." : "Run Audit"}
          </button>
        </div>
      </div>

      {advertisers.length > 1 && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {advertisers.map((adv) => {
            const advLatest = runs.find((r) => r.advertiser_id === adv.id);
            const isSelected = adv.id === selectedAdvId;
            return (
              <button
                key={adv.id}
                type="button"
                onClick={() => setSelectedAdvId(adv.id)}
                className={`text-left p-4 rounded-card border transition-colors flex items-center justify-between ${
                  isSelected
                    ? "bg-indigo-50/60 border-accent shadow-card"
                    : "bg-white border-slate-200 hover:bg-slate-50"
                }`}
              >
                <div>
                  <div className="font-semibold text-slate-900">{adv.name}</div>
                  <div className="text-xs text-slate-500">{adv.domain}</div>
                </div>
                {advLatest ? (
                  <ScoreBadge score={advLatest.overall_score} label={advLatest.label} />
                ) : (
                  <span className="text-xs text-slate-400">No runs</span>
                )}
              </button>
            );
          })}
        </div>
      )}

      {error && <ErrorState message={error} />}

      {!latestRun ? (
        <div className="bg-white p-8 rounded-lg border border-slate-200 text-center space-y-2">
          <h2 className="text-base font-semibold text-slate-900">No audit has run yet</h2>
          <p className="text-sm text-slate-500">
            Select your advertiser above and click <strong>Run Audit</strong> to check your ads and landing pages.
          </p>
        </div>
      ) : (
        <>
          {/* 1. Is my account safe? */}
          <div className={`p-6 rounded-lg border ${safety.bannerClasses} flex flex-wrap items-center justify-between gap-4`}>
            <div className="space-y-1">
              <div className="text-xs font-semibold uppercase tracking-wide opacity-75">
                Is my account safe? ({latestRun.mode === "pre" ? "Pre-expansion" : "Post-expansion"})
              </div>
              <div className="flex items-baseline gap-3">
                <span className="text-2xl font-bold">{safety.title}</span>
                <span className="text-lg font-semibold">
                  Score: {latestRun.overall_score?.toFixed(1) ?? "—"}/100
                </span>
              </div>
              <p className="text-sm">
                {latestFindings.length === 0
                  ? "Great news — all audited ads passed every guardrail check!"
                  : `${affectedAdCount} ad${affectedAdCount === 1 ? "" : "s"} have problems that could waste budget or break policy.`}
              </p>
            </div>
            <Link
              to={`/runs/${latestRun.id}`}
              className="rounded-md bg-white/90 px-4 py-2 text-sm font-medium text-slate-900 border border-slate-300 hover:bg-white"
            >
              Inspect Full Report
            </Link>
          </div>

          {latestFindings.length === 0 ? (
            <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-6 text-center space-y-1">
              <h2 className="text-base font-semibold text-emerald-900">Clean Audit!</h2>
              <p className="text-sm text-emerald-800">
                No broken pages, competitor mentions, or ungrounded claims were found.
              </p>
            </div>
          ) : (
            <>
              {/* 2. What should I fix first? */}
              <div className="bg-white p-5 rounded-lg border border-slate-200 space-y-3">
                <h2 className="text-base font-semibold text-slate-900">Fix these first</h2>
                <div className="divide-y divide-slate-100">
                  {fixFirstList.map((item) => {
                    const content = getRuleContent(
                      item.ruleId,
                      item.sample.message,
                      item.sample.suggested_fix
                    );
                    return (
                      <div
                        key={item.ruleId}
                        className="py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3"
                      >
                        <div className="space-y-1">
                          <div className="flex items-center gap-2">
                            <SeverityBadge severity={item.severity} />
                            <span className="text-sm font-semibold text-slate-900">
                              {content.title}
                            </span>
                          </div>
                          <p className="text-xs text-slate-500">
                            Affects {item.adIds.size} ad{item.adIds.size === 1 ? "" : "s"} — {content.howToFix}
                          </p>
                        </div>
                        <Link
                          to={`/runs/${latestRun.id}?rule=${encodeURIComponent(item.ruleId)}`}
                          className="shrink-0 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                        >
                          See affected ads
                        </Link>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* 3. Why? Grouped by problem type */}
              <div className="space-y-3">
                <h2 className="text-base font-semibold text-slate-900">Why? Problems by type</h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                  {PROBLEM_GROUPS.map((g) => (
                    <div key={g.key} className={`p-4 rounded-lg border ${g.classes}`}>
                      <div className="text-2xl font-bold">
                        {latestRun.summary?.by_category?.[g.key] ?? 0}
                      </div>
                      <div className="text-sm font-medium mt-1">{g.label}</div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="bg-white p-5 rounded-lg border border-slate-200">
                <h2 className="text-sm font-semibold text-slate-900 mb-4">Issues by Problem Type</h2>
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={categoryData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="category" tick={{ fontSize: 12 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </>
          )}

          {(latestPre || latestPost) && (
            <div className="bg-white p-5 rounded-lg border border-slate-200 space-y-3">
              <h2 className="text-sm font-semibold text-slate-900">Pre vs Post Expansion</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                <div className="p-3 rounded bg-slate-50 border border-slate-200">
                  <span className="text-xs uppercase text-slate-500 block">Pre-Expansion</span>
                  <span className="font-semibold">
                    {latestPre ? `${latestPre.overall_score?.toFixed(1)} (${latestPre.label})` : "No pre run"}
                  </span>
                </div>
                <div className="p-3 rounded bg-slate-50 border border-slate-200">
                  <span className="text-xs uppercase text-slate-500 block">Post-Expansion</span>
                  <span className="font-semibold">
                    {latestPost ? `${latestPost.overall_score?.toFixed(1)} (${latestPost.label})` : "No post run"}
                  </span>
                </div>
              </div>
              {postOnlyRules.length > 0 && (
                <p className="text-xs text-slate-600">
                  New issues introduced in Post mode:{" "}
                  <span className="font-mono">{postOnlyRules.join(", ")}</span>
                </p>
              )}
            </div>
          )}
        </>
      )}
      <div className="bg-white p-5 rounded-card border border-slate-200 shadow-card space-y-3">
        <h2 className="text-sm font-semibold text-slate-900">How it works</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
            <div className="font-semibold text-slate-900">1. Add your rules</div>
            <p className="text-xs text-slate-600 mt-1">
              Set your brand names, competitors, and pages to avoid.
            </p>
          </div>
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
            <div className="font-semibold text-slate-900">2. We check your ads & pages</div>
            <p className="text-xs text-slate-600 mt-1">
              We fetch every landing page and compare it against your ad copy.
            </p>
          </div>
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
            <div className="font-semibold text-slate-900">3. You get a fix list</div>
            <p className="text-xs text-slate-600 mt-1">
              See plain-English issues ranked by what to fix first.
            </p>
          </div>
        </div>
      </div>

      {showWizard && (
        <OnboardingWizard
          onClose={() => setShowWizard(false)}
          onComplete={() => setShowWizard(false)}
        />
      )}
      {showTour && <GuidedTour onClose={() => setShowTour(false)} />}
    </div>
  );
}
