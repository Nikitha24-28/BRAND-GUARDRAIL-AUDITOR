import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import type { RuleMeta } from "../api/types";
import { SeverityBadge } from "../components/SeverityBadge";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

export function RulesPage() {
  const [rules, setRules] = useState<RuleMeta[]>([]);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiClient
      .listRules()
      .then(setRules)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load rules"))
      .finally(() => setLoading(false));
  }, []);

  const categories = useMemo(
    () => Array.from(new Set(rules.map((r) => r.category))).sort(),
    [rules]
  );

  const grouped = useMemo(() => {
    const q = search.trim().toLowerCase();
    const filtered = rules.filter((r) => {
      if (categoryFilter && r.category !== categoryFilter) return false;
      if (!q) return true;
      return (
        r.id.toLowerCase().includes(q) ||
        r.name.toLowerCase().includes(q) ||
        r.description.toLowerCase().includes(q)
      );
    });
    const map: Record<string, RuleMeta[]> = {};
    for (const r of filtered) {
      if (!map[r.category]) map[r.category] = [];
      map[r.category].push(r);
    }
    return map;
  }, [rules, search, categoryFilter]);

  if (loading) return <LoadingState message="Loading rules..." />;
  if (error) return <ErrorState message={error} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-lg font-semibold text-slate-900">Guardrail Rules ({rules.length})</h1>
        <div className="flex flex-wrap gap-3">
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search rules..."
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
          />
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
      </div>

      {Object.keys(grouped).length === 0 ? (
        <EmptyState message="No rules match your filter." />
      ) : (
        Object.entries(grouped).map(([category, items]) => (
          <div key={category} className="bg-white rounded-lg border border-slate-200 overflow-hidden">
            <div className="px-4 py-2.5 bg-slate-50 border-b border-slate-200 text-xs font-semibold uppercase text-slate-600">
              {category} ({items.length})
            </div>
            <table className="min-w-full divide-y divide-slate-100 text-sm">
              <tbody className="divide-y divide-slate-100">
                {items.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-slate-800 w-28">
                      {r.id}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-900 w-56">{r.name}</td>
                    <td className="px-4 py-3 w-28">
                      <SeverityBadge severity={r.severity} />
                    </td>
                    <td className="px-4 py-3 text-slate-600">{r.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))
      )}
    </div>
  );
}
