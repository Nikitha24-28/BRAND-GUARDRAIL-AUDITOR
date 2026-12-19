import { useNavigate } from "react-router-dom";

const TERMS = [
  {
    term: "AI Max (for Search)",
    definition:
      "A Google Ads feature that uses AI to expand matched search queries, rewrite headlines/descriptions, and choose different landing pages.",
  },
  {
    term: "Expansion (Pre vs Post)",
    definition:
      "Pre-expansion audits only your original, human-written ads. Post-expansion audits AI-generated ad variations and expanded search terms too.",
  },
  {
    term: "Final URL",
    definition:
      "The actual web page address where a shopper lands after clicking your ad.",
  },
  {
    term: "Search Term",
    definition:
      "The exact words a person typed into Google that triggered your ad to appear.",
  },
  {
    term: "Grounding",
    definition:
      "Checking that every price, discount, or offer promised in your ad actually appears on the landing page.",
  },
];

export function GlossaryPage() {
  const navigate = useNavigate();

  function handleRestartTour() {
    localStorage.removeItem("bga_tour_done");
    navigate("/");
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-lg font-semibold text-slate-900">Help & Marketing Glossary</h1>
          <p className="text-sm text-slate-500">
            Plain-English definitions for terms used across Brand Guardrail Auditor.
          </p>
        </div>
        <button
          type="button"
          onClick={handleRestartTour}
          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          Restart Guided Tour
        </button>
      </div>
      <div className="bg-white rounded-card border border-slate-200 shadow-card divide-y divide-slate-100">
        {TERMS.map((item) => (
          <div key={item.term} className="p-4 space-y-1">
            <h2 className="text-sm font-semibold text-slate-900">{item.term}</h2>
            <p className="text-sm text-slate-600">{item.definition}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
