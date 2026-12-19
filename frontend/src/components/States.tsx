export function LoadingState({ message = "Loading..." }: { message?: string }) {
  return (
    <div className="space-y-4" aria-busy="true" aria-label={message}>
      <div className="h-24 rounded-card bg-white border border-slate-200 p-5 shadow-card animate-pulse">
        <div className="h-4 w-40 bg-slate-200 rounded mb-3" />
        <div className="h-6 w-64 bg-slate-200 rounded" />
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[1, 2, 3, 4].map((n) => (
          <div
            key={n}
            className="h-24 rounded-card bg-white border border-slate-200 p-4 shadow-card animate-pulse"
          >
            <div className="h-6 w-12 bg-slate-200 rounded mb-2" />
            <div className="h-4 w-28 bg-slate-200 rounded" />
          </div>
        ))}
      </div>
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="p-4 text-sm text-red-800 bg-red-50 border border-red-200 rounded-card shadow-card"
    >
      {message}
    </div>
  );
}

export function EmptyState({ message = "No data available." }: { message?: string }) {
  return (
    <div className="p-8 text-center text-sm text-slate-500 border border-slate-200 rounded-card bg-white shadow-card">
      {message}
    </div>
  );
}
