import React from "react";
import { api, apiUrl } from "../api/client.js";

export default function IncidentTable({ incidents, loading, onRefresh, onPreviewSnapshot }) {
  async function handleDeleteOne(id) {
    if (!window.confirm(`Permanently delete Incident #${id} and its snapshot?`)) return;
    await api.deleteIncident(id);
    onRefresh();
  }

  async function handleClearAll() {
    if (!window.confirm("Permanently clear all incident logs and snapshots from the database?")) return;
    await api.clearIncidents();
    onRefresh();
  }

  return (
    <div className="bg-slate-900/40 border border-slate-800/80 rounded-2xl p-6">
      <div className="flex items-center justify-between pb-4 border-b border-slate-800 mb-4">
        <div className="flex items-center space-x-2">
          <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
          <h2 className="text-sm font-bold uppercase tracking-wider text-white">
            Live Incident Audit Registry
          </h2>
        </div>

        <div className="flex items-center space-x-3 text-xs text-slate-500">
          <span className="flex items-center space-x-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
            <span>Auto-Refreshing (5s)</span>
          </span>
          <button
            type="button"
            onClick={handleClearAll}
            className="px-2.5 py-1 rounded bg-slate-900 hover:bg-rose-950 text-slate-400 hover:text-rose-400 border border-slate-800 transition flex items-center space-x-1"
          >
            <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="2"
                d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
              />
            </svg>
            <span>Clear Logs</span>
          </button>
          <button
            type="button"
            onClick={onRefresh}
            title="Refresh Now"
            className="text-slate-400 hover:text-white transition p-1"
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
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs text-slate-300">
          <thead className="bg-slate-950/80 text-slate-400 border-b border-slate-800 uppercase text-[10px] tracking-wider">
            <tr>
              <th className="py-3 px-3 font-semibold">Ref ID</th>
              <th className="py-3 px-3 font-semibold">Timestamp</th>
              <th className="py-3 px-3 font-semibold">Source</th>
              <th className="py-3 px-3 font-semibold">Confidence</th>
              <th className="py-3 px-3 font-semibold">Weapon</th>
              <th className="py-3 px-3 font-semibold">GPS Location</th>
              <th className="py-3 px-3 font-semibold">Evidence Snapshot</th>
              <th className="py-3 px-3 font-semibold text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {loading ? (
              <tr>
                <td colSpan="8" className="py-8 text-center text-slate-500">
                  Loading incidents from SQLite registry...
                </td>
              </tr>
            ) : incidents.length === 0 ? (
              <tr>
                <td colSpan="8" className="py-8 text-center text-slate-500">
                  No threat incidents recorded yet.
                </td>
              </tr>
            ) : (
              incidents.map((inc) => {
                const confPct = `${(parseFloat(inc.confidence) * 100).toFixed(1)}%`;
                const snapshotUrl = inc.snapshot_path
                  ? apiUrl(`/${inc.snapshot_path.replace(/^\//, "")}`)
                  : null;
                return (
                  <tr key={inc.id} className="hover:bg-slate-900/50 transition">
                    <td className="py-3 px-3 font-semibold text-white code-font">#{inc.id}</td>
                    <td className="py-3 px-3 text-slate-300 text-[11px] whitespace-nowrap">
                      {inc.timestamp}
                    </td>
                    <td className="py-3 px-3">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-medium border ${
                          inc.source.includes("Webcam")
                            ? "bg-indigo-500/10 text-indigo-400 border-indigo-500/30"
                            : "bg-purple-500/10 text-purple-400 border-purple-500/30"
                        }`}
                      >
                        {inc.source}
                      </span>
                    </td>
                    <td className="py-3 px-3 font-bold text-rose-400 code-font">{confPct}</td>
                    <td className="py-3 px-3">
                      {inc.weapon ? (
                        <span className="px-2 py-0.5 rounded bg-rose-500/10 text-rose-400 border border-rose-500/30 font-semibold">
                          {inc.weapon.toUpperCase()}
                        </span>
                      ) : (
                        <span className="text-slate-500">None</span>
                      )}
                    </td>
                    <td className="py-3 px-3 text-[11px] max-w-[220px]">
                      <div className="truncate text-slate-300" title={inc.address || ""}>
                        {inc.address || "Unavailable"}
                      </div>
                      {inc.latitude != null && inc.longitude != null && (
                        <a
                          href={`https://www.google.com/maps?q=${inc.latitude},${inc.longitude}`}
                          target="_blank"
                          rel="noreferrer"
                          className="text-rose-400 hover:text-rose-300 underline underline-offset-2 inline-flex items-center space-x-1 mt-0.5"
                        >
                          <span>View Map</span>
                        </a>
                      )}
                    </td>
                    <td className="py-3 px-3">
                      {snapshotUrl ? (
                        <button
                          type="button"
                          onClick={() =>
                            onPreviewSnapshot({
                              src: snapshotUrl,
                              title: `Incident #${inc.id} Snapshot`,
                              meta: `${inc.timestamp} • ${confPct}`,
                            })
                          }
                          className="group relative inline-block rounded overflow-hidden border border-slate-700 w-14 h-9 bg-black"
                        >
                          <img
                            src={snapshotUrl}
                            alt={`Incident ${inc.id}`}
                            className="w-full h-full object-cover group-hover:scale-110 transition"
                          />
                        </button>
                      ) : (
                        <span className="text-slate-600 text-[10px]">No Snapshot</span>
                      )}
                    </td>
                    <td className="py-3 px-3 text-right space-x-1.5 whitespace-nowrap">
                      <a
                        href={api.incidentPdfUrl(inc.id)}
                        download
                        className="inline-flex items-center space-x-1 px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 border border-slate-700 text-[11px] text-slate-300 transition"
                      >
                        <span>PDF</span>
                      </a>
                      <button
                        type="button"
                        onClick={() => handleDeleteOne(inc.id)}
                        title="Delete Incident"
                        className="inline-flex items-center p-1 rounded bg-slate-900 hover:bg-rose-950 text-slate-500 hover:text-rose-400 border border-slate-800 transition"
                      >
                        <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth="2"
                            d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                          />
                        </svg>
                      </button>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
