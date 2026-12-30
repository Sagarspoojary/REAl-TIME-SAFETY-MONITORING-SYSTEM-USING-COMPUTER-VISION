import React from "react";
import { Link } from "react-router-dom";

const FEATURES = [
  {
    title: "YOLOv12m / v8m Spatial Vision",
    desc: "Low-latency detection of individuals and weapons including knives, baseball bats, and scissors.",
    color: "rose",
    icon: "M15 12a3 3 0 11-6 0 3 3 0 016 0z M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z",
  },
  {
    title: "MoViNet Temporal Action",
    desc: "Causal streaming video convolutions evaluating 16-frame buffers to classify physical aggression.",
    color: "indigo",
    icon: "M13 10V3L4 14h7v7l9-11h-7z",
  },
  {
    title: "Live GPS Telemetry",
    desc: "HTML5 geolocation paired with OpenStreetMap reverse-geocoding for rapid responder dispatch.",
    color: "emerald",
    icon: "M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z M15 11a3 3 0 11-6 0 3 3 0 016 0z",
  },
  {
    title: "Instant SMTP Dispatch",
    desc: "Automated email alerts with evidence snapshots, threat confidence, and Google Maps links.",
    color: "amber",
    icon: "M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z",
  },
];

const COLOR_STYLES = {
  rose: "bg-rose-500/10 border-rose-500/30 text-rose-400 hover:border-rose-500/50",
  indigo: "bg-indigo-500/10 border-indigo-500/30 text-indigo-400 hover:border-indigo-500/50",
  emerald: "bg-emerald-500/10 border-emerald-500/30 text-emerald-400 hover:border-emerald-500/50",
  amber: "bg-amber-500/10 border-amber-500/30 text-amber-400 hover:border-amber-500/50",
};

export default function IntroPage({ user }) {
  const ctaTarget = user ? "/dashboard" : "/login";

  return (
    <div className="bg-slate-950 text-slate-100 min-h-screen flex flex-col">
      <header className="border-b border-slate-800/80 bg-slate-950/80 backdrop-blur sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-9 h-9 rounded-lg bg-rose-600/20 border border-rose-500/40 flex items-center justify-center text-rose-500">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth="2"
                  d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"
                />
              </svg>
            </div>
            <span className="text-xl font-bold tracking-tight text-white flex items-center">
              Sentinel<span className="text-rose-500">AI</span>
              <span className="ml-2.5 px-2 py-0.5 text-[10px] uppercase tracking-wider font-semibold bg-rose-500/10 text-rose-400 border border-rose-500/30 rounded-full">
                v3.0 Full-Stack
              </span>
            </span>
          </div>

          <div className="flex items-center space-x-4">
            <Link to={ctaTarget} className="text-sm font-medium text-slate-400 hover:text-white transition">
              {user ? "Dashboard" : "Sign In"}
            </Link>
            <Link
              to={ctaTarget}
              className="px-4 py-2 text-sm font-medium bg-rose-600 hover:bg-rose-500 text-white rounded-lg transition flex items-center space-x-1.5"
            >
              <span>Security Console</span>
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7l5 5m0 0l-5 5m5-5H6" />
              </svg>
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-1 flex flex-col items-center justify-center px-6 py-16 md:py-24 relative overflow-hidden">
        <div className="absolute -top-32 left-1/2 -translate-x-1/2 w-[700px] h-[350px] bg-rose-600/15 blur-[120px] rounded-full pointer-events-none" />
        <div className="absolute top-1/2 -left-48 w-[400px] h-[400px] bg-indigo-600/10 blur-[130px] rounded-full pointer-events-none" />

        <div className="max-w-4xl mx-auto text-center relative z-10">
          <div className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-full bg-slate-900 border border-slate-800 text-xs text-slate-300 mb-8">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span>3-Tier Architecture: React Frontend &bull; FastAPI Backend &bull; SQLite Database</span>
          </div>

          <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-white leading-tight">
            Autonomous Real-Time <br />
            <span className="bg-gradient-to-r from-rose-400 via-rose-500 to-amber-400 bg-clip-text text-transparent">
              Violence &amp; Threat Detection
            </span>
          </h1>

          <p className="mt-6 text-lg sm:text-xl text-slate-400 max-w-2xl mx-auto leading-relaxed">
            Security monitoring fusing spatial weapon detection with temporal action dynamics, live GPS telemetry, SQLite incident auditing, PDF reports, and instant SMTP alerts.
          </p>

          <div className="mt-10 flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link
              to={ctaTarget}
              className="w-full sm:w-auto px-8 py-4 rounded-xl bg-gradient-to-r from-rose-600 to-rose-500 hover:from-rose-500 hover:to-rose-400 text-white font-semibold text-base shadow-xl shadow-rose-950/60 border border-rose-400/30 transition flex items-center justify-center space-x-2"
            >
              <span>Launch Security Console</span>
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M14 5l7 7m0 0l-7 7m7-7H3" />
              </svg>
            </Link>
            <a
              href="#architecture"
              className="w-full sm:w-auto px-8 py-4 rounded-xl bg-slate-900/90 hover:bg-slate-800 text-slate-300 font-semibold text-base border border-slate-800 transition"
            >
              View Architecture
            </a>
          </div>
        </div>

        <div id="architecture" className="max-w-6xl mx-auto mt-24 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 w-full z-10">
          {FEATURES.map((item) => (
            <div
              key={item.title}
              className={`bg-slate-900/50 border border-slate-800/80 rounded-2xl p-6 transition group hover:bg-slate-900/80 ${COLOR_STYLES[item.color].split(" ").slice(3).join(" ")}`}
            >
              <div className={`w-12 h-12 rounded-xl border flex items-center justify-center mb-5 group-hover:scale-110 transition ${COLOR_STYLES[item.color].split(" ").slice(0, 3).join(" ")}`}>
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d={item.icon} />
                </svg>
              </div>
              <h3 className="text-lg font-bold text-white mb-2">{item.title}</h3>
              <p className="text-sm text-slate-400 leading-relaxed">{item.desc}</p>
            </div>
          ))}
        </div>
      </main>

      <footer className="border-t border-slate-900 bg-slate-950 py-8 px-6 text-center text-xs text-slate-500">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
          <div>SentinelAI &copy; 2026. Enterprise Threat Mitigation &amp; Video Intelligence.</div>
          <div className="flex space-x-4 text-slate-400">
            <Link to="/login" className="hover:text-rose-400 transition">Operator Login</Link>
            <span className="text-slate-700">&bull;</span>
            <span className="code-font text-slate-500">React &bull; FastAPI &bull; SQLite &bull; Firebase</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
