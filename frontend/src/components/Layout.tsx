import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { useAdvertiser } from "../context/AdvertiserContext";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard" },
  { to: "/runs", label: "Audits" },
  { to: "/compare", label: "Compare" },
  { to: "/config", label: "Settings" },
  { to: "/rules", label: "Rules" },
  { to: "/glossary", label: "Help" },
];

export function Layout() {
  const { advertisers, selectedId, setSelectedId } = useAdvertiser();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navLinks = (
    <nav className="space-y-1 px-3 py-4">
      {NAV_ITEMS.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.to === "/"}
          onClick={() => setMobileOpen(false)}
          className={({ isActive }) =>
            `block px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
              isActive
                ? "bg-accent-soft text-accent"
                : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            }`
          }
        >
          {item.label}
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="min-h-screen bg-canvas text-slate-900 flex">
      {/* Desktop Left Sidebar */}
      <aside className="hidden md:flex md:w-60 md:flex-col bg-white border-r border-slate-200 shrink-0">
        <div className="h-16 px-5 flex items-center gap-2.5 border-b border-slate-200">
          <div className="w-8 h-8 rounded-lg bg-accent text-white flex items-center justify-center font-bold text-sm">
            BG
          </div>
          <span className="font-bold text-slate-900 tracking-tight text-sm">
            Brand Guardrail
          </span>
        </div>
        {navLinks}
      </aside>

      {/* Mobile / Tablet Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex md:hidden">
          <div
            className="fixed inset-0 bg-slate-900/30"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative w-60 bg-white h-full border-r border-slate-200 z-50">
            <div className="h-16 px-5 flex items-center justify-between border-b border-slate-200">
              <span className="font-bold text-slate-900 text-sm">Brand Guardrail</span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="text-slate-500 hover:text-slate-800 text-sm"
              >
                ✕
              </button>
            </div>
            {navLinks}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-white border-b border-slate-200 px-4 sm:px-8 flex items-center justify-between sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="md:hidden rounded-lg border border-slate-200 px-2.5 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
              aria-label="Open navigation"
            >
              ☰
            </button>
            <span className="text-sm font-medium text-slate-500 hidden sm:inline">
              Advertiser:
            </span>
            {advertisers.length > 0 ? (
              <select
                aria-label="Select advertiser"
                value={selectedId}
                onChange={(e) => setSelectedId(Number(e.target.value))}
                className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-semibold text-slate-800"
              >
                {advertisers.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name} ({a.domain})
                  </option>
                ))}
              </select>
            ) : (
              <span className="text-xs text-slate-400">No advertisers</span>
            )}
          </div>
          <span className="text-xs text-slate-400 hidden sm:inline">
            AI Max Guardrail Auditor
          </span>
        </header>

        <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-8 py-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
