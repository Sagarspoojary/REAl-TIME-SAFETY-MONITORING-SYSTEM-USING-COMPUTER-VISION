import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client.js";
import Navbar from "../components/Navbar.jsx";
import WebcamMonitor from "../components/WebcamMonitor.jsx";
import VideoForensics from "../components/VideoForensics.jsx";
import IncidentTable from "../components/IncidentTable.jsx";
import SnapshotModal from "../components/SnapshotModal.jsx";

export default function DashboardPage({ user, onLogout }) {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState("webcam");
  const [incidents, setIncidents] = useState([]);
  const [loadingIncidents, setLoadingIncidents] = useState(true);
  const [gps, setGps] = useState({
    status: "pending",
    address: "Acquiring GPS...",
    coords: "-- , --",
  });
  const [modalSnapshot, setModalSnapshot] = useState(null);

  const fetchIncidents = useCallback(async () => {
    try {
      const data = await api.listIncidents(15);
      setIncidents(data.incidents || []);
    } catch (err) {
      if (err.status === 401) {
        onLogout();
        navigate("/login", { replace: true });
      }
    } finally {
      setLoadingIncidents(false);
    }
  }, [navigate, onLogout]);

  const acquireGps = useCallback(() => {
    if (!navigator.geolocation) {
      setGps({ status: "error", address: "Geolocation unsupported", coords: "Offline" });
      return;
    }

    setGps({ status: "pending", address: "Acquiring GPS...", coords: "-- , --" });
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const lat = pos.coords.latitude;
        const lon = pos.coords.longitude;
        try {
          const data = await api.updateGps(lat, lon);
          setGps({
            status: "ok",
            address: data.address || `${lat.toFixed(4)}, ${lon.toFixed(4)}`,
            coords: `${lat.toFixed(4)}° N, ${lon.toFixed(4)}° E`,
          });
        } catch {
          setGps({
            status: "error",
            address: "GPS sync failed",
            coords: `${lat.toFixed(4)}, ${lon.toFixed(4)}`,
          });
        }
      },
      () => {
        setGps({ status: "denied", address: "GPS Permission Denied", coords: "Location Offline" });
      },
      { enableHighAccuracy: true, timeout: 8000 }
    );
  }, []);

  useEffect(() => {
    acquireGps();
    fetchIncidents();
    const timer = setInterval(fetchIncidents, 5000);
    return () => clearInterval(timer);
  }, [acquireGps, fetchIncidents]);

  async function handleLogout() {
    try {
      await api.logout();
    } finally {
      onLogout();
      navigate("/login", { replace: true });
    }
  }

  return (
    <div className="bg-slate-950 text-slate-100 min-h-screen flex flex-col">
      <Navbar
        user={user}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        gps={gps}
        onRefreshGps={acquireGps}
        onLogout={handleLogout}
      />

      <main className="flex-1 max-w-7xl w-full mx-auto p-6 space-y-6">
        <div className="p-3.5 rounded-xl bg-slate-900/60 border border-slate-800 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <span className="relative flex h-2.5 w-2.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500" />
            </span>
            <span className="text-xs text-slate-300 font-medium">
              Dual-Model Threat Engine Operational &bull; Live GPS &amp; SMTP Alerting Active &bull; Auto-Audit Enabled
            </span>
          </div>
          <div className="text-[11px] text-slate-500 code-font">3-Tier Architecture</div>
        </div>

        {activeTab === "webcam" ? (
          <WebcamMonitor />
        ) : (
          <VideoForensics onAnalysisComplete={fetchIncidents} />
        )}

        <IncidentTable
          incidents={incidents}
          loading={loadingIncidents}
          onRefresh={fetchIncidents}
          onPreviewSnapshot={setModalSnapshot}
        />
      </main>

      <SnapshotModal snapshot={modalSnapshot} onClose={() => setModalSnapshot(null)} />
    </div>
  );
}
