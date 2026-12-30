import React from "react";

export default function Navbar({ user, activeTab, onTabChange, gps, onRefreshGps, onLogout }) {
  const gpsDotColor =
    gps.status === "ok"
      ? "bg-emerald-400"
      : gps.status === "pending"
      ? "bg-amber-400 animate-pulse"
      : gps.status === "error"
      ? "bg-rose-500"
      : "bg-slate-500";

  return (
    <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between gap-4">
        <div className="flex items-center space-x-6">
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 rounded-lg bg-rose-600/20 border border-rose-500/40 flex items-center justify-center text-rose-500">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth="2"
                  d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"
                />
              </svg>
            </div>
            <span className="text-lg font-bold text-white tracking-tight">
              Sentinel<span className="text-rose-500">AI</span>
            </span>
          </div>

          <div className="flex items-center bg-slate-950 p-1 rounded-xl border border-slate-800">
            <button
              type="button"
              onClick={() => onTabChange("webcam")}
              className={`px-3.5 py-1.5 text-xs rounded-lg transition flex items-center space-x-1.5 ${
                activeTab === "webcam"
                  ? "font-semibold bg-rose-600 text-white shadow-sm"
                  : "font-medium text-slate-400 hover:text-white"
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-emerald-400" />
              <span>Live Webcam</span>
            </button>
            <button
              type="button"
              onClick={() => onTabChange("upload")}
              className={`px-3.5 py-1.5 text-xs rounded-lg transition flex items-center space-x-1.5 ${
                activeTab === "upload"
                  ? "font-semibold bg-rose-600 text-white shadow-sm"
                  : "font-medium text-slate-400 hover:text-white"
              }`}
            >
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth="2"
                  d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                />
              </svg>
              <span>Video Forensics</span>
            </button>
          </div>
        </div>

        <div className="flex items-center space-x-4">
          <div className="hidden md:flex items-center space-x-2 px-3 py-1 rounded-lg bg-slate-950 border border-slate-800 text-xs">
            <span className={`w-2 h-2 rounded-full ${gpsDotColor}`} />
            <div className="flex flex-col text-right">
              <span className="text-[11px] font-medium text-slate-300 max-w-[200px] truncate" title={gps.address}>
                {gps.address}
              </span>
              <span className="text-[10px] text-slate-500 code-font">{gps.coords}</span>
            </div>
            <button
              type="button"
              onClick={onRefreshGps}
              title="Refresh GPS Location"
              className="ml-1 p-1 hover:text-white text-slate-400 transition"
            >
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth="2"
                  d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                />
              </svg>
            </button>
          </div>

          <div className="hidden sm:flex items-center space-x-3 text-right">
            <div>
              <div className="text-xs font-semibold text-white">{user?.name || "Security Operator"}</div>
              <div className="text-[11px] text-slate-400">{user?.email}</div>
            </div>
            <span
              className={`px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider rounded-full border ${
                user?.provider === "google"
                  ? "bg-blue-500/10 text-blue-400 border-blue-500/30"
                  : "bg-emerald-500/10 text-emerald-400 border-emerald-500/30"
              }`}
            >
              {user?.provider || "local"}
            </span>
          </div>

          <button
            type="button"
            onClick={onLogout}
            className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-rose-950 hover:text-rose-400 border border-slate-700 text-xs font-medium text-slate-300 transition flex items-center space-x-1.5"
          >
            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="2"
                d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"
              />
            </svg>
            <span>Logout</span>
          </button>
        </div>
      </div>
    </header>
  );
}
