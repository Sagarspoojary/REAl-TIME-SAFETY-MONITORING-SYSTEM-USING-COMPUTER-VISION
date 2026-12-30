import React, { useEffect, useRef, useState } from "react";
import { api } from "../api/client.js";

export default function VideoForensics({ onAnalysisComplete }) {
  const fileInputRef = useRef(null);
  const pollRef = useRef(null);
  const [file, setFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [job, setJob] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  function clearFileSelection() {
    setFile(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  function startPolling(jobId) {
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = setInterval(async () => {
      try {
        const status = await api.getUploadStatus(jobId);
        setJob(status);
        if (status.status === "completed" || status.status === "error") {
          clearInterval(pollRef.current);
          pollRef.current = null;
          setSubmitting(false);
          if (status.status === "completed" && onAnalysisComplete) {
            onAnalysisComplete();
          }
        }
      } catch (err) {
        console.warn("Polling notice:", err);
      }
    }, 1500);
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (!file) return;
    setError("");
    setMessage("");
    setSubmitting(true);
    setJob({
      status: "processing",
      frames_processed: 0,
      max_confidence: 0,
      weapon: null,
      violence_detected: false,
    });

    try {
      const data = await api.uploadVideo(file);
      startPolling(data.job_id);
    } catch (err) {
      setError(err.message || "Upload failed");
      setSubmitting(false);
      setJob(null);
    }
  }

  async function handleDeleteUploads() {
    if (!window.confirm("Permanently delete all uploaded video files from the server?")) return;
    setError("");
    setMessage("");
    try {
      const data = await api.clearUploads();
      clearFileSelection();
      setJob(null);
      setMessage(`Deleted ${data.deleted_files} uploaded video file(s) from backend/uploads/.`);
    } catch (err) {
      setError(err.message || "Failed to delete uploads.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="bg-slate-900/40 border border-slate-800/80 rounded-2xl p-6">
        <div className="flex items-center justify-between pb-4 border-b border-slate-800 mb-6">
          <div className="flex items-center space-x-2">
            <svg className="w-5 h-5 text-rose-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="2"
                d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
              />
            </svg>
            <h2 className="text-sm font-bold uppercase tracking-wider text-white">
              Video Forensic Scanner
            </h2>
          </div>
          <span className="text-xs text-slate-500">Supports .mp4, .avi, .mkv, .mov</span>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
            {error}
          </div>
        )}
        {message && (
          <div className="mb-4 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs">
            {message}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div
            onClick={() => fileInputRef.current?.click()}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              if (e.dataTransfer.files.length > 0) setFile(e.dataTransfer.files[0]);
            }}
            className={`border-2 border-dashed rounded-xl p-8 text-center bg-slate-950/40 transition cursor-pointer flex flex-col items-center justify-center ${
              dragging ? "border-rose-500" : "border-slate-800 hover:border-rose-500/60"
            }`}
          >
            <svg className="w-10 h-10 text-slate-500 mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="1.5"
                d="M9 13h6m-3-3v6m5 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              />
            </svg>
            <p className="text-sm font-medium text-slate-300">
              Click to browse or drag &amp; drop surveillance video
            </p>
            <div className="flex items-center space-x-2 mt-1">
              <span className="text-xs text-rose-400 font-semibold">
                {file ? file.name : "No file chosen"}
              </span>
              {file && (
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    clearFileSelection();
                  }}
                  className="text-xs px-2 py-0.5 rounded bg-slate-800 hover:bg-rose-950 text-slate-400 hover:text-rose-400 border border-slate-700 transition"
                >
                  Remove
                </button>
              )}
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept=".mp4,.avi,.mkv,.mov"
              className="hidden"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </div>

          <div className="flex items-center justify-between">
            <button
              type="button"
              onClick={handleDeleteUploads}
              className="px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-rose-950 hover:text-rose-400 border border-slate-800 text-slate-400 text-xs font-medium transition flex items-center space-x-1.5"
            >
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth="2"
                  d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                />
              </svg>
              <span>Delete Server Uploads</span>
            </button>

            <button
              type="submit"
              disabled={!file || submitting}
              className="px-6 py-2.5 rounded-xl bg-rose-600 hover:bg-rose-500 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-semibold shadow-lg shadow-rose-950/50 transition flex items-center space-x-2"
            >
              {submitting && (
                <span className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              )}
              <span>{submitting ? "Analyzing Video Frames..." : "Submit for Forensic Analysis"}</span>
            </button>
          </div>
        </form>
      </div>

      {job && (
        <div className="bg-slate-900/40 border border-slate-800/80 rounded-2xl p-6">
          <div className="flex items-center justify-between pb-4 border-b border-slate-800 mb-6">
            <h3 className="text-sm font-bold uppercase tracking-wider text-white">
              Forensic Analysis Report
            </h3>
            <span
              className={`px-2.5 py-1 text-xs font-semibold rounded-full border ${
                job.status === "completed"
                  ? job.violence_detected
                    ? "bg-rose-500/20 text-rose-400 border-rose-500/40"
                    : "bg-emerald-500/20 text-emerald-400 border-emerald-500/40"
                  : job.status === "error"
                  ? "bg-rose-500/20 text-rose-400 border-rose-500/40"
                  : "bg-amber-500/10 text-amber-400 border-amber-500/30"
              }`}
            >
              {job.status === "completed"
                ? job.violence_detected
                  ? "VIOLENCE DETECTED"
                  : "ANALYSIS COMPLETE: SAFE"
                : job.status === "error"
                ? "ANALYSIS ERROR"
                : "Inference In Progress"}
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-xs">
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800">
              <span className="text-slate-500 uppercase text-[10px] font-semibold block mb-1">
                Frames Analyzed
              </span>
              <span className="text-lg font-bold text-white code-font">{job.frames_processed}</span>
            </div>
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800">
              <span className="text-slate-500 uppercase text-[10px] font-semibold block mb-1">
                Peak Confidence
              </span>
              <span className="text-lg font-bold text-white code-font">
                {((job.max_confidence || 0) * 100).toFixed(1)}%
              </span>
            </div>
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800">
              <span className="text-slate-500 uppercase text-[10px] font-semibold block mb-1">
                Detected Weapon
              </span>
              <span className="text-lg font-bold text-slate-300">
                {job.weapon ? job.weapon.toUpperCase() : "None"}
              </span>
            </div>
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800">
              <span className="text-slate-500 uppercase text-[10px] font-semibold block mb-1">
                Detection Verdict
              </span>
              <span
                className={`text-base font-bold ${
                  job.status === "completed"
                    ? job.violence_detected
                      ? "text-rose-500"
                      : "text-emerald-400"
                    : "text-slate-400"
                }`}
              >
                {job.status === "completed"
                  ? job.violence_detected
                    ? "ALERT: Violence Detected"
                    : "STATUS: Safe (No Threat)"
                  : job.status === "error"
                  ? `Error: ${job.error || "Failed"}`
                  : "Analyzing..."}
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
