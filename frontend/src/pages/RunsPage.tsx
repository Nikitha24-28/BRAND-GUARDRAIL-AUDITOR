import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiClient } from "../api/client";
import type { AuditRun } from "../api/types";
import { ScoreBadge } from "../components/ScoreBadge";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { useAdvertiser } from "../context/AdvertiserContext";

export function RunsPage() {
  const { selectedId } = useAdvertiser();
  const [runs, setRuns] = useState<AuditRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    apiClient
      .listAudits()
      .then((data) => {
        if (active) setRuns(data);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load runs");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) return <LoadingState message="Loading audit runs..." />;
  if (error) return <ErrorState message={error} />;
  const visibleRuns = selectedId === "" ? runs : runs.filter((r) => r.advertiser_id === selectedId);
  if (visibleRuns.length === 0) return <EmptyState message="No audit runs found." />;

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold text-slate-900">Audit Runs</h1>
      <div className="bg-white rounded-card border border-slate-200 shadow-card overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500 sticky top-0">
            <tr>
              <th className="px-4 py-3">Run</th>
              <th className="px-4 py-3">Date</th>
              <th className="px-4 py-3">Mode</th>
              <th className="px-4 py-3">Score & Label</th>
              <th className="px-4 py-3">Findings</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {visibleRuns.map((run) => (
              <tr key={run.id} className="even:bg-slate-50/60 hover:bg-indigo-50/40 transition-colors">
                <td className="px-4 py-3 font-medium">
                  <Link to={`/runs/${run.id}`} className="text-indigo-600 hover:underline">
                    #{run.id}
                  </Link>
                </td>
                <td className="px-4 py-3 text-slate-600">
                  {new Date(run.started_at).toLocaleString()}
                </td>
                <td className="px-4 py-3 uppercase text-xs font-semibold text-slate-700">
                  {run.mode}
                </td>
                <td className="px-4 py-3">
                  <ScoreBadge score={run.overall_score} label={run.label} />
                </td>
                <td className="px-4 py-3 text-slate-700">
                  {run.summary?.total_findings ?? 0}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
