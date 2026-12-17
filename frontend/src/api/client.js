const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore parse error
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  health: () => request("/api/health"),
  getDashboardStats: () => request("/api/dashboard/stats"),
  listIncidents: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.q) qs.set("q", params.q);
    if (params.category) qs.set("category", params.category);
    if (params.severity) qs.set("severity", params.severity);
    if (params.status_filter) qs.set("status_filter", params.status_filter);
    const query = qs.toString();
    return request(`/api/incidents${query ? `?${query}` : ""}`);
  },
  exportReportUrl: (id) => `${API_BASE}/api/incidents/${id}/export`,
  getIncident: (id) => request(`/api/incidents/${id}`),
  submitIncident: (payload) =>
    request("/api/incidents", { method: "POST", body: JSON.stringify(payload) }),
  submitFeedback: (id, payload) =>
    request(`/api/incidents/${id}/feedback`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getMemoryStatus: () => request("/api/memory/status"),
  recallMemory: (q) => request(`/api/memory/recall?q=${encodeURIComponent(q)}`),
  getMemoryInsights: () => request("/api/memory/insights"),
};
