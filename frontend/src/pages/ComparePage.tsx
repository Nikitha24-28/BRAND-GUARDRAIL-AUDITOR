import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiClient } from "../api/client";
import type { AuditRun, Finding } from "../api/types";
import { FindingCard } from "../components/FindingCard";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

function findingKey(f: Finding): string {
  return `${f.rule_id}::${f.ad_id ?? "none"}::${f.search_term_id ?? "none"}`;
}

export function ComparePage() {
  const [runs, setRuns] = useState<AuditRun[]>([]);
  const [runAId, setRunAId] = useState<number | "">("");
  const [runBId, setRunBId] = useState<number | "">("");
  const [findingsA, setFindingsA] = useState<Finding[]>([]);
  const [findingsB, setFindingsB] = useState<Finding[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiClient
      .listAudits()
      .then((list) => {
        setRuns(list);
        const pre = list.find((r) => r.mode === "pre");
        const post = list.find((r) => r.mode === "post");
        if (pre) setRunAId(pre.id);
        else if (list[1]) setRunAId(list[1].id);
        if (post) setRunBId(post.id);
        else if (list[0]) setRunBId(list[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load runs"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (runAId === "" || runBId === "") return;
    Promise.all([
      apiClient.getAuditFindings(runAId),
      apiClient.getAuditFindings(runBId),
    ])
      .then(([a, b]) => {
        setFindingsA(a);
        setFindingsB(b);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to compare runs"));
  }, [runAId, runBId]);

  const comparison = useMemo(() => {
    const mapA = new Map(findingsA.map((f) => [findingKey(f), f]));
    const mapB = new Map(findingsB.map((f) => [findingKey(f), f]));

    const newIssues: Finding[] = [];
    const unchangedIssues: Finding[] = [];
    for (const [k, f] of mapB.entries()) {
      if (mapA.has(k)) unchangedIssues.push(f);
      else newIssues.push(f);
    }
    const fixedIssues: Finding[] = [];
    for (const [k, f] of mapA.entries()) {
      if (!mapB.has(k)) fixedIssues.push(f);
    }
    return { newIssues, fixedIssues, unchangedIssues };
  }, [findingsA, findingsB]);

  if (loading) return <LoadingState message="Loading comparison..." />;
  if (error) return <ErrorState message={error} />;
  if (runs.length < 2) return <EmptyState message="Need at least two audit runs to compare." />;

  const runA = runs.find((r) => r.id === runAId);
  const runB = runs.find((r) => r.id === runBId);
  const scoreDelta =
    runA?.overall_score != null && runB?.overall_score != null
      ? runB.overall_score - runA.overall_score
      : null;

  const chartData = [
    { name: "New issues", count: comparison.newIssues.length },
    { name: "Fixed issues", count: comparison.fixedIssues.length },
    { name: "Unchanged", count: comparison.unchangedIssues.length },
  ];

  return (
    <div className="space-y-6">
      <div className="bg-white p-5 rounded-card border border-slate-200 shadow-card flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-lg font-semibold text-slate-900">Compare Audit Runs</h1>
          <p className="text-sm text-slate-500">
            See what changed between two runs (for example, before and after AI Max expansion).
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <select
            value={runAId}
            onChange={(e) => setRunAId(Number(e.target.value))}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5"
          >
            {runs.map((r) => (
              <option key={r.id} value={r.id}>
                Run #{r.id} ({r.mode.toUpperCase()} — {r.overall_score?.toFixed(1)})
              </option>
            ))}
          </select>
          <span className="text-slate-400">vs</span>
          <select
            value={runBId}
            onChange={(e) => setRunBId(Number(e.target.value))}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5"
          >
            {runs.map((r) => (
              <option key={r.id} value={r.id}>
                Run #{r.id} ({r.mode.toUpperCase()} — {r.overall_score?.toFixed(1)})
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white p-5 rounded-card border border-slate-200 shadow-card space-y-1">
          <div className="text-xs font-semibold uppercase text-slate-500">Score Change</div>
          <div className="text-2xl font-bold text-slate-900">
            {scoreDelta === null ? "—" : `${scoreDelta >= 0 ? "+" : ""}${scoreDelta.toFixed(1)}`}
          </div>
          <p className="text-xs text-slate-600">
            {comparison.newIssues.length} new problem{comparison.newIssues.length === 1 ? "" : "s"} appeared in Run #{runBId}.
          </p>
        </div>

        <div className="md:col-span-2 bg-white p-5 rounded-card border border-slate-200 shadow-card">
          <div className="h-44">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="space-y-3">
        <h2 className="text-base font-semibold text-slate-900">
          New issues ({comparison.newIssues.length})
        </h2>
        {comparison.newIssues.length === 0 ? (
          <EmptyState message="No new issues appeared." />
        ) : (
          comparison.newIssues.map((f) => (
            <div key={f.id} className="space-y-1">
              <FindingCard finding={f} />
              <div className="text-right">
                <Link
                  to={`/runs/${runBId}?rule=${encodeURIComponent(f.rule_id)}`}
                  className="text-xs font-medium text-accent hover:underline"
                >
                  View affected ad in Run #{runBId} →
                </Link>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
