import React, { useState } from "react";
import { api } from "../api/client.js";

export default function WebcamMonitor() {
  const [streaming, setStreaming] = useState(false);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="lg:col-span-2 bg-slate-900/40 border border-slate-800/80 rounded-2xl p-6 flex flex-col justify-between">
        <div className="flex items-center justify-between pb-4 border-b border-slate-800">
          <div className="flex items-center space-x-2">
            <span
              className={`w-2.5 h-2.5 rounded-full ${
                streaming ? "bg-emerald-400 animate-pulse" : "bg-slate-600"
              }`}
            />
            <h2 className="text-sm font-bold uppercase tracking-wider text-white">
              Live Camera Telemetry Feed
            </h2>
          </div>
          <span className="text-xs text-slate-500 code-font">640x480 &bull; MJPEG Stream</span>
        </div>

        <div className="my-4 relative bg-black rounded-xl overflow-hidden min-h-[380px] flex items-center justify-center border border-slate-800/90 shadow-2xl">
          {streaming ? (
            <img
              src={api.videoFeedUrl()}
              className="w-full h-auto max-h-[500px] object-contain"
              alt="Live Security Stream"
            />
          ) : (
            <div className="flex flex-col items-center justify-center text-center p-8">
              <div className="w-16 h-16 rounded-2xl bg-slate-800/60 border border-slate-700/60 flex items-center justify-center text-slate-500 mb-4">
                <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth="2"
                    d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"
                  />
                </svg>
              </div>
              <p className="text-sm font-medium text-slate-300">Camera Telemetry Standby</p>
              <p className="text-xs text-slate-500 max-w-sm mt-1">
                Click &quot;Start Camera&quot; to activate the webcam stream with real-time YOLO bounding boxes, MoViNet temporal scoring, and automated SMTP alerts.
              </p>
            </div>
          )}
        </div>

        <div className="pt-4 border-t border-slate-800/80 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <button
              type="button"
              onClick={() => setStreaming((s) => !s)}
              className={`px-5 py-2.5 text-xs font-semibold rounded-xl transition flex items-center space-x-2 ${
                streaming
                  ? "bg-slate-800 hover:bg-slate-700 text-slate-200"
                  : "bg-rose-600 hover:bg-rose-500 text-white shadow-lg shadow-rose-950/60"
              }`}
            >
              <span>{streaming ? "Stop Camera" : "Start Camera"}</span>
            </button>
            <span className="text-xs text-slate-400">
              {streaming ? "Camera active • Inference streaming" : "Device offline"}
            </span>
          </div>
          <div className="text-[11px] text-slate-500 code-font">Hardware: WebCam 0</div>
        </div>
      </div>

      <div className="bg-slate-900/40 border border-slate-800/80 rounded-2xl p-6 flex flex-col justify-between">
        <div>
          <div className="flex items-center justify-between pb-4 border-b border-slate-800 mb-4">
            <h2 className="text-sm font-bold uppercase tracking-wider text-white">
              Active Dispatch Protocol
            </h2>
            <span className="w-2 h-2 rounded-full bg-rose-500 animate-pulse" />
          </div>
          <div className="space-y-4 text-xs">
            <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800/80">
              <div className="text-slate-500 uppercase tracking-wider text-[10px] font-semibold mb-1">
                Emergency SMTP Dispatch
              </div>
              <p className="text-slate-300 leading-relaxed text-[11px]">
                When violence is detected, a snapshot is stored in <code className="code-font">backend/static/snapshots/</code> and emailed via SMTP with a Google Maps link.
              </p>
            </div>
            <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800/80">
              <div className="text-slate-500 uppercase tracking-wider text-[10px] font-semibold mb-1">
                Cooldown Throttling
              </div>
              <p className="text-slate-300 leading-relaxed text-[11px]">
                30-second alert cooldown guard prevents duplicate alerts during sustained incidents.
              </p>
            </div>
            <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800/80">
              <div className="text-slate-500 uppercase tracking-wider text-[10px] font-semibold mb-1">
                Decision Fusion Rule
              </div>
              <p className="text-slate-300 leading-relaxed code-font text-[11px]">
                is_violent = bool(weapon) || (person &gt;= 1 &amp;&amp; prob &gt; 0.75)
              </p>
            </div>
          </div>
        </div>
        <div className="mt-6 pt-4 border-t border-slate-800 text-[11px] text-slate-500">
          Background daemon dispatch keeps MJPEG streaming smooth.
        </div>
      </div>
    </div>
  );
}
