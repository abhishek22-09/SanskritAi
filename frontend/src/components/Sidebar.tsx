import { useState } from "react";
import { NavLink } from "react-router-dom";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard" },
  { to: "/library", label: "Shloka Library" },
  { to: "/analyzer", label: "Pronunciation Analyzer" },
  { to: "/results", label: "Results" },
];

export default function Sidebar() {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <>
      {/* Mobile top bar */}
      <header className="md:hidden flex items-center justify-between bg-[#0d2818] text-white px-4 py-3 shadow">
        <div>
          <p className="text-sm font-semibold tracking-wide">
            Sanskrit Shloka Analyzer
          </p>
          <p className="text-xs text-emerald-200/80">AI Pronunciation Coach</p>
        </div>
        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          className="rounded-md border border-emerald-700 px-3 py-1.5 text-xs font-medium hover:bg-[#163d26]"
        >
          {mobileOpen ? "Close" : "Menu"}
        </button>
      </header>

      {/* Sidebar */}
      <aside
        className={`${
          mobileOpen ? "block" : "hidden"
        } md:flex md:w-64 md:flex-col md:shrink-0 bg-[#0d2818] text-white min-h-0 md:min-h-screen`}
      >
        <div className="px-6 py-6 border-b border-white/10">
          <h1 className="text-lg font-semibold leading-snug">
            Sanskrit Shloka
          </h1>
          <p className="text-xs text-[#52b788] font-medium mt-0.5">
            Pronunciation Analyzer
          </p>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `block rounded-lg px-4 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-[#52b788] text-[#0d2818] font-semibold"
                    : "text-emerald-50/85 hover:bg-[#163d26] hover:text-white"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="px-6 py-4 border-t border-white/10 text-xs text-emerald-100/60">
          Local PyTorch ASR + Librosa
        </div>
      </aside>
    </>
  );
}
