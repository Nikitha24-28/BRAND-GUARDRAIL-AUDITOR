import { useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type { Advertiser, AdvertiserCategory, GuardrailConfig } from "../api/types";
import { ErrorState, LoadingState } from "../components/States";

function TagInput({
  label,
  values,
  onChange,
  placeholder,
}: {
  label: string;
  values: string[];
  onChange: (next: string[]) => void;
  placeholder?: string;
}) {
  const [draft, setDraft] = useState("");

  function addTag() {
    const trimmed = draft.trim();
    if (!trimmed || values.includes(trimmed)) {
      setDraft("");
      return;
    }
    onChange([...values, trimmed]);
    setDraft("");
  }

  return (
    <div className="space-y-1.5">
      <label className="block text-xs font-medium uppercase text-slate-600">{label}</label>
      <div className="flex flex-wrap gap-1.5 p-2 rounded-md border border-slate-300 bg-white min-h-[40px]">
        {values.map((tag) => (
          <span
            key={tag}
            className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-indigo-50 text-indigo-800 text-xs font-medium"
          >
            {tag}
            <button
              type="button"
              onClick={() => onChange(values.filter((v) => v !== tag))}
              className="text-indigo-500 hover:text-indigo-900"
            >
              ×
            </button>
          </span>
        ))}
        <input
          type="text"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              addTag();
            }
          }}
          placeholder={placeholder ?? "Type and press Enter"}
          className="flex-1 min-w-[140px] text-sm outline-none"
        />
      </div>
    </div>
  );
}

export function ConfigPage() {
  const [advertisers, setAdvertisers] = useState<Advertiser[]>([]);
  const [selectedAdvId, setSelectedAdvId] = useState<number | "">("");
  const [config, setConfig] = useState<GuardrailConfig | null>(null);
  const [history, setHistory] = useState<GuardrailConfig[]>([]);

  const [category, setCategory] = useState<AdvertiserCategory>("general");
  const [brandTerms, setBrandTerms] = useState<string[]>([]);
  const [competitorTerms, setCompetitorTerms] = useState<string[]>([]);
  const [excludedPatterns, setExcludedPatterns] = useState<string[]>([]);
  const [allowedDomains, setAllowedDomains] = useState<string[]>([]);
  const [bannedPhrases, setBannedPhrases] = useState<string[]>([]);
  const [disclaimers, setDisclaimers] = useState<Record<string, string>>({});

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    apiClient
      .listAdvertisers()
      .then((advs) => {
        setAdvertisers(advs);
        if (advs.length > 0) setSelectedAdvId(advs[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load advertisers"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (selectedAdvId === "") return;
    setError(null);
    apiClient
      .getConfig(selectedAdvId)
      .then((cfg) => {
        setConfig(cfg);
        setHistory([cfg]);
        setCategory(cfg.category);
        setBrandTerms(cfg.brand_terms);
        setCompetitorTerms(cfg.competitor_terms);
        setExcludedPatterns(cfg.excluded_url_patterns);
        setAllowedDomains(cfg.allowed_domains);
        setBannedPhrases(cfg.banned_phrases);
        setDisclaimers(cfg.required_disclaimers);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load config"));
  }, [selectedAdvId]);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    if (selectedAdvId === "") return;
    if (allowedDomains.length === 0) {
      setToast({ type: "error", text: "At least one allowed domain is required." });
      return;
    }
    const adv = advertisers.find((a) => a.id === selectedAdvId);
    setSaving(true);
    setToast(null);
    try {
      const saved = await apiClient.upsertConfig(selectedAdvId, {
        advertiser_name: adv?.name ?? "Advertiser",
        domain: adv?.domain ?? allowedDomains[0],
        category,
        brand_terms: brandTerms,
        competitor_terms: competitorTerms,
        excluded_url_patterns: excludedPatterns,
        allowed_domains: allowedDomains,
        banned_phrases: bannedPhrases,
        required_disclaimers: disclaimers,
      });
      setConfig(saved);
      setHistory((prev) => [saved, ...prev]);
      setToast({ type: "success", text: `Saved guardrail config v${saved.version}.` });
    } catch (err) {
      setToast({
        type: "error",
        text: err instanceof Error ? err.message : "Failed to save config",
      });
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <LoadingState message="Loading configuration..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-lg font-semibold text-slate-900">Guardrail Configuration</h1>
          <p className="text-sm text-slate-500">
            {config ? `Active version: v${config.version}` : "Edit advertiser guardrails."}
          </p>
        </div>
        <select
          value={selectedAdvId}
          onChange={(e) => setSelectedAdvId(e.target.value ? Number(e.target.value) : "")}
          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
        >
          {advertisers.map((a) => (
            <option key={a.id} value={a.id}>
              {a.name} ({a.domain})
            </option>
          ))}
        </select>
      </div>

      {error && <ErrorState message={error} />}

      {toast && (
        <div
          className={`p-3 rounded-md text-sm border ${
            toast.type === "success"
              ? "bg-emerald-50 text-emerald-800 border-emerald-200"
              : "bg-red-50 text-red-800 border-red-200"
          }`}
        >
          {toast.text}
        </div>
      )}

      <form onSubmit={handleSave} className="bg-white p-6 rounded-lg border border-slate-200 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium uppercase text-slate-600 mb-1">
              Category
            </label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value as AdvertiserCategory)}
              className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="general">general</option>
              <option value="finance">finance</option>
              <option value="health">health</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium uppercase text-slate-600 mb-1">
              Required Disclaimer ({category})
            </label>
            <input
              type="text"
              value={disclaimers[category] ?? ""}
              onChange={(e) => setDisclaimers({ ...disclaimers, [category]: e.target.value })}
              placeholder={`Disclaimer text for ${category} pages`}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <TagInput label="Brand Terms" values={brandTerms} onChange={setBrandTerms} />
        <TagInput label="Competitor Terms" values={competitorTerms} onChange={setCompetitorTerms} />
        <TagInput label="Allowed Domains" values={allowedDomains} onChange={setAllowedDomains} />
        <TagInput
          label="Excluded URL Patterns"
          values={excludedPatterns}
          onChange={setExcludedPatterns}
        />
        <TagInput label="Banned Phrases" values={bannedPhrases} onChange={setBannedPhrases} />

        <div className="pt-2">
          <button
            type="submit"
            disabled={saving || selectedAdvId === ""}
            className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {saving ? "Saving..." : "Save New Version"}
          </button>
        </div>
      </form>

      {history.length > 0 && (
        <div className="bg-white p-5 rounded-lg border border-slate-200">
          <h2 className="text-sm font-semibold text-slate-900 mb-3">Version History</h2>
          <ul className="divide-y divide-slate-100 text-sm">
            {history.map((h) => (
              <li key={h.version} className="py-2 flex items-center justify-between">
                <span className="font-mono font-medium">v{h.version}</span>
                <span className="text-slate-500">
                  {h.category} | {new Date(h.created_at).toLocaleString()}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
