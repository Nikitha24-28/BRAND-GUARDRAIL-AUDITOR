import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiClient } from "../api/client";
import type { AdIn } from "../api/types";

export function OnboardingWizard({
  onClose,
  onComplete,
}: {
  onClose: () => void;
  onComplete: () => void;
}) {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [brandName, setBrandName] = useState("");
  const [domain, setDomain] = useState("");
  const [brandTerms, setBrandTerms] = useState("");
  const [competitors, setCompetitors] = useState("");
  const [excludedUrls, setExcludedUrls] = useState("/careers, /admin");
  const [adsJson, setAdsJson] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleTryDemo() {
    setBusy(true);
    setError(null);
    try {
      const advs = await apiClient.listAdvertisers();
      const demo = advs.find((a) => a.name === "StrideLab") ?? advs[0];
      if (!demo) {
        throw new Error("No demo advertiser found. Run scripts/seed_demo.py first.");
      }
      const run = await apiClient.runAudit(demo.id, "post");
      onComplete();
      navigate(`/runs/${run.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run demo");
    } finally {
      setBusy(false);
    }
  }

  async function handleFinish() {
    if (!brandName.trim() || !domain.trim()) {
      setError("Please enter your brand name and website.");
      setStep(1);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const adv = await apiClient.createAdvertiser({
        name: brandName.trim(),
        domain: domain.trim(),
      });
      await apiClient.upsertConfig(adv.id, {
        advertiser_name: adv.name,
        domain: adv.domain,
        category: "general",
        brand_terms: brandTerms
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        competitor_terms: competitors
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        excluded_url_patterns: excludedUrls
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        allowed_domains: [adv.domain],
        banned_phrases: [],
        required_disclaimers: {},
      });

      if (adsJson.trim()) {
        const parsed = JSON.parse(adsJson) as AdIn[];
        await apiClient.bulkCreateAds(adv.id, parsed);
        const run = await apiClient.runAudit(adv.id, "post");
        onComplete();
        navigate(`/runs/${run.id}`);
        return;
      }
      onComplete();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Setup failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
      <div className="bg-white rounded-card border border-slate-200 shadow-xl max-w-lg w-full p-6 space-y-5">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wider text-accent">
            Setup Wizard — Step {step} of 4
          </span>
          <button
            type="button"
            onClick={onClose}
            className="text-slate-400 hover:text-slate-700 text-sm"
          >
            ✕
          </button>
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-800">
            {error}
          </div>
        )}

        {step === 1 && (
          <div className="space-y-3">
            <h2 className="text-lg font-semibold text-slate-900">1. Name your brand and website</h2>
            <p className="text-sm text-slate-600">
              Tell us which brand you are protecting and the main website domain your ads should point to.
            </p>
            <input
              type="text"
              value={brandName}
              onChange={(e) => setBrandName(e.target.value)}
              placeholder="Brand name (e.g., StrideLab)"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              placeholder="Website domain (e.g., stridelab.com)"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        )}

        {step === 2 && (
          <div className="space-y-3">
            <h2 className="text-lg font-semibold text-slate-900">2. Add brand and competitor names</h2>
            <p className="text-sm text-slate-600">
              We use these to catch misspelled brand names and flag competitor mentions in your ads.
            </p>
            <input
              type="text"
              value={brandTerms}
              onChange={(e) => setBrandTerms(e.target.value)}
              placeholder="Brand terms, comma-separated (e.g., StrideLab, Stride Lab)"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              value={competitors}
              onChange={(e) => setCompetitors(e.target.value)}
              placeholder="Competitors, comma-separated (e.g., Nike, Adidas, Hoka)"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        )}

        {step === 3 && (
          <div className="space-y-3">
            <h2 className="text-lg font-semibold text-slate-900">3. Pages or URL patterns to avoid</h2>
            <p className="text-sm text-slate-600">
              List any parts of your website that paid ads should never send traffic to.
            </p>
            <input
              type="text"
              value={excludedUrls}
              onChange={(e) => setExcludedUrls(e.target.value)}
              placeholder="e.g., /careers, /admin, /login"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        )}

        {step === 4 && (
          <div className="space-y-3">
            <h2 className="text-lg font-semibold text-slate-900">4. Upload ads or try the demo</h2>
            <p className="text-sm text-slate-600">
              Paste your ads JSON array below, or click <strong>Try the demo</strong> to explore with sample StrideLab data.
            </p>
            <textarea
              rows={4}
              value={adsJson}
              onChange={(e) => setAdsJson(e.target.value)}
              placeholder='Optional: [{"campaign":"Core","ad_group":"Brand","headlines":["..."],"descriptions":["..."],"final_url":"https://...","source":"original"}]'
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs font-mono"
            />
            <button
              type="button"
              onClick={handleTryDemo}
              disabled={busy}
              className="w-full rounded-lg border border-accent text-accent bg-accent-soft px-4 py-2 text-sm font-medium hover:bg-indigo-100"
            >
              {busy ? "Loading demo..." : "Try the demo (StrideLab)"}
            </button>
          </div>
        )}

        <div className="flex items-center justify-between pt-2 border-t border-slate-100">
          <button
            type="button"
            onClick={() => setStep((s) => Math.max(1, s - 1))}
            disabled={step === 1 || busy}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-700 disabled:opacity-40"
          >
            Back
          </button>
          {step < 4 ? (
            <button
              type="button"
              onClick={() => setStep((s) => s + 1)}
              className="rounded-lg bg-accent px-4 py-1.5 text-sm font-medium text-white hover:bg-accent-hover"
            >
              Next
            </button>
          ) : (
            <button
              type="button"
              onClick={handleFinish}
              disabled={busy}
              className="rounded-lg bg-accent px-4 py-1.5 text-sm font-medium text-white hover:bg-accent-hover disabled:opacity-50"
            >
              {busy ? "Saving..." : "Finish Setup"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
