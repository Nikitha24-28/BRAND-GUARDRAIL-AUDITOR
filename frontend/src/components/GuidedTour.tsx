import { useState } from "react";

const TOUR_STEPS = [
  {
    title: "1. Account Safety Banner",
    body: "See at a glance whether your account is Safe, Needs attention, or At risk, along with your overall score.",
  },
  {
    title: "2. Fix These First",
    body: "Your top 5 highest-impact issues ranked by severity. Click 'See affected ads' to jump straight to the problem.",
  },
  {
    title: "3. Pre vs Post Expansion",
    body: "Compare your original ads against AI Max expanded ads and search terms to spot new risks.",
  },
];

export function GuidedTour({ onClose }: { onClose: () => void }) {
  const [idx, setIdx] = useState(0);
  const current = TOUR_STEPS[idx];

  function handleDone() {
    localStorage.setItem("bga_tour_done", "1");
    onClose();
  }

  return (
    <div className="fixed bottom-5 right-5 z-50 max-w-sm w-full bg-slate-900 text-white rounded-card p-4 shadow-xl border border-slate-700 space-y-3">
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-indigo-300">
          Quick Tour ({idx + 1}/{TOUR_STEPS.length})
        </span>
        <button
          type="button"
          onClick={handleDone}
          className="text-slate-400 hover:text-white text-xs"
        >
          Skip
        </button>
      </div>
      <h3 className="text-sm font-semibold">{current.title}</h3>
      <p className="text-xs text-slate-300 leading-relaxed">{current.body}</p>
      <div className="flex justify-end gap-2">
        {idx < TOUR_STEPS.length - 1 ? (
          <button
            type="button"
            onClick={() => setIdx((i) => i + 1)}
            className="rounded-md bg-accent px-3 py-1 text-xs font-medium text-white hover:bg-accent-hover"
          >
            Next
          </button>
        ) : (
          <button
            type="button"
            onClick={handleDone}
            className="rounded-md bg-emerald-600 px-3 py-1 text-xs font-medium text-white hover:bg-emerald-700"
          >
            Got it
          </button>
        )}
      </div>
    </div>
  );
}
