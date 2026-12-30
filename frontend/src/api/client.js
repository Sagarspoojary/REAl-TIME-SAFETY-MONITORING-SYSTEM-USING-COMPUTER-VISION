const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

export function apiUrl(path) {
  return `${API_BASE}${path}`;
}

async function request(path, options = {}) {
  const res = await fetch(apiUrl(path), {
    credentials: "include",
    ...options,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      detail = data.detail || data.message || detail;
    } catch {
      // keep default message
    }
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }

  return res.json();
}

export const api = {
  health: () => request("/api/health"),

  // Auth
  sessionLogin: (idToken) =>
    request("/api/auth/session-login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id_token: idToken }),
    }),
  me: () => request("/api/auth/me"),
  logout: () => request("/api/auth/logout", { method: "POST" }),

  // GPS
  updateGps: (lat, lon) =>
    request("/api/update-gps", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lat, lon }),
    }),

  // Video upload forensics
  uploadVideo: (file) => {
    const formData = new FormData();
    formData.append("video", file);
    return request("/api/upload-video", { method: "POST", body: formData });
  },
  getUploadStatus: (jobId) => request(`/api/upload-status/${jobId}`),
  clearUploads: () => request("/api/uploads", { method: "DELETE" }),

  // Incidents
  listIncidents: (limit = 15) => request(`/api/incidents?limit=${limit}`),
  deleteIncident: (id) => request(`/api/incidents/${id}`, { method: "DELETE" }),
  clearIncidents: () => request("/api/incidents", { method: "DELETE" }),
  incidentPdfUrl: (id) => apiUrl(`/api/incidents/${id}/report.pdf`),
  videoFeedUrl: () => apiUrl("/api/video-feed"),
};
