import React, { useEffect, useState } from "react";
import { api } from "./api/client";
import { SAMPLE_INCIDENTS } from "./data/sampleIncidents";

export default function App() {
  const [tab, setTab] = useState("dashboard");
  const [health, setHealth] = useState(null);
  const [stats, setStats] = useState(null);
  const [incidents, setIncidents] = useState([]);
  const [selectedIncident, setSelectedIncident] = useState(null);
  const [memoryInsights, setMemoryInsights] = useState(null);
  const [recallQuery, setRecallQuery] = useState("");
  const [recallResults, setRecallResults] = useState([]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [form, setForm] = useState({
    title: "",
    category: "API",
    severity: "High",
    description: "",
    error_message: "",
  });

  const [resolutionNotes, setResolutionNotes] = useState("");
  const [filters, setFilters] = useState({ q: "", category: "", severity: "", status_filter: "" });

  async function applyFilters(nextFilters) {
    setFilters(nextFilters);
    try {
      const list = await api.listIncidents(nextFilters);
      setIncidents(list);
    } catch (err) {
      setError(err.message);
    }
  }

  async function loadAll() {
    try {
      const [h, s, list] = await Promise.all([
        api.health(),
        api.getDashboardStats(),
        api.listIncidents(),
      ]);
      setHealth(h);
      setStats(s);
      setIncidents(list);
      if (!selectedIncident && list.length > 0) {
        setSelectedIncident(list[0]);
      }
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function handleSubmitIncident(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    setNotice("");
    try {
      const created = await api.submitIncident(form);
      setSelectedIncident(created);
      setTab("analysis");
      setNotice("Incident analyzed and stored in Hindsight memory.");
      await loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleFeedback(feedbackValue, statusValue) {
    if (!selectedIncident) return;
    setLoading(true);
    setError("");
    try {
      const updated = await api.submitFeedback(selectedIncident.id, {
        feedback: feedbackValue,
        status: statusValue,
        resolution_notes: resolutionNotes || undefined,
      });
      setSelectedIncident(updated);
      setResolutionNotes("");
      setNotice("Feedback saved and retained in Hindsight memory.");
      await loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadInsights() {
    setLoading(true);
    setError("");
    try {
      const data = await api.getMemoryInsights();
      setMemoryInsights(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleRecallSearch(e) {
    e.preventDefault();
    if (!recallQuery.trim()) return;
    setLoading(true);
    setError("");
    try {
      const data = await api.recallMemory(recallQuery);
      setRecallResults(data.memories || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          IncidentIQ
          <span>AI Incident Response + Hindsight</span>
        </div>
        {[
          ["dashboard", "Dashboard"],
          ["submit", "Submit Incident"],
          ["analysis", "AI Analysis"],
          ["history", "Incident History"],
          ["memory", "Memory Insights"],
        ].map(([key, label]) => (
          <button
            key={key}
            className={`nav-btn ${tab === key ? "active" : ""}`}
            onClick={() => {
              setTab(key);
              if (key === "memory") loadInsights();
            }}
          >
            {label}
          </button>
        ))}

        <div className="status-box">
          <div>
            <span className={`dot ${health?.groq_configured ? "ok" : "bad"}`} />
            Groq AI: {health?.groq_configured ? "Ready" : "Missing Key"}
          </div>
          <div style={{ marginTop: 6 }}>
            <span className={`dot ${health?.hindsight_connected ? "ok" : "bad"}`} />
            Hindsight: {health?.hindsight_connected ? "Connected" : "Offline"}
          </div>
        </div>
      </aside>

      <main className="main">
        {error && <div className="alert error">{error}</div>}
        {notice && <div className="alert info">{notice}</div>}

        {tab === "dashboard" && (
          <div>
            <h1>Incident Dashboard</h1>
            <p className="subtitle">
              Real-time overview of incidents, severity distribution, and Hindsight-assisted responses.
            </p>
            <div className="grid-4">
              <div className="card">
                <div className="stat-label">Total Incidents</div>
                <div className="stat-value">{stats?.total_incidents ?? 0}</div>
              </div>
              <div className="card">
                <div className="stat-label">Open Incidents</div>
                <div className="stat-value">{stats?.open_incidents ?? 0}</div>
              </div>
              <div className="card">
                <div className="stat-label">Resolved ({stats?.resolution_rate ?? 0}%)</div>
                <div className="stat-value">{stats?.resolved_incidents ?? 0}</div>
              </div>
              <div className="card">
                <div className="stat-label">Hindsight-Assisted</div>
                <div className="stat-value">{stats?.memory_assisted_count ?? 0}</div>
              </div>
            </div>

            <div className="card">
              <h3>Severity Distribution</h3>
              {["Critical", "High", "Medium", "Low"].map((sev) => {
                const count = stats?.severity_distribution?.[sev] ?? 0;
                const total = stats?.total_incidents || 1;
                const pct = Math.round((count / total) * 100);
                return (
                  <div key={sev} style={{ marginBottom: 10 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem" }}>
                      <span>{sev}</span>
                      <span>{count} ({pct}%)</span>
                    </div>
                    <div style={{ background: "#0f172a", height: 8, borderRadius: 4, overflow: "hidden", marginTop: 4 }}>
                      <div style={{ width: `${pct}%`, height: "100%", background: "var(--accent)" }} />
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="card">
              <h3>Recent Incidents</h3>
              {!stats?.recent_incidents?.length ? (
                <p className="subtitle">No incidents yet. Submit one to test Hindsight memory.</p>
              ) : (
                <table>
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Title</th>
                      <th>Category</th>
                      <th>Severity</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.recent_incidents.map((inc) => (
                      <tr
                        key={inc.id}
                        style={{ cursor: "pointer" }}
                        onClick={() => {
                          setSelectedIncident(inc);
                          setTab("analysis");
                        }}
                      >
                        <td>#{inc.id}</td>
                        <td>{inc.title}</td>
                        <td>{inc.category}</td>
                        <td><span className={`badge ${inc.severity}`}>{inc.severity}</span></td>
                        <td><span className={`badge ${inc.status}`}>{inc.status}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        )}

        {tab === "submit" && (
          <div>
            <h1>Submit Incident</h1>
            <p className="subtitle">
              Submit an error or log. IncidentIQ recalls similar past incidents from Hindsight before analyzing.
            </p>
            <div className="btn-row">
              {SAMPLE_INCIDENTS.map((sample, idx) => (
                <button
                  key={idx}
                  type="button"
                  className="btn btn-secondary"
                  onClick={() =>
                    setForm({
                      title: sample.title,
                      category: sample.category,
                      severity: sample.severity,
                      description: sample.description,
                      error_message: sample.error_message,
                    })
                  }
                >
                  {sample.label}
                </button>
              ))}
            </div>

            <form className="card" onSubmit={handleSubmitIncident}>
              <div className="form-group">
                <label>Incident Title</label>
                <input
                  required
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  placeholder="e.g., Payment API 504 Gateway Timeout"
                />
              </div>
              <div className="grid-4" style={{ marginBottom: 0 }}>
                <div className="form-group">
                  <label>Category</label>
                  <select
                    value={form.category}
                    onChange={(e) => setForm({ ...form, category: e.target.value })}
                  >
                    <option value="API">API</option>
                    <option value="Database">Database</option>
                    <option value="Auth">Auth</option>
                    <option value="Server">Server</option>
                    <option value="Frontend">Frontend</option>
                  </select>
                </div>
                <div className="form-group">
                  <label>Severity</label>
                  <select
                    value={form.severity}
                    onChange={(e) => setForm({ ...form, severity: e.target.value })}
                  >
                    <option value="Low">Low</option>
                    <option value="Medium">Medium</option>
                    <option value="High">High</option>
                    <option value="Critical">Critical</option>
                  </select>
                </div>
              </div>
              <div className="form-group">
                <label>Description</label>
                <textarea
                  required
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  placeholder="Describe what is failing and when it started..."
                />
              </div>
              <div className="form-group">
                <label>Error Message / Logs</label>
                <textarea
                  required
                  value={form.error_message}
                  onChange={(e) => setForm({ ...form, error_message: e.target.value })}
                  placeholder="Paste stack trace or error logs..."
                />
              </div>
              <button className="btn" type="submit" disabled={loading}>
                {loading ? "Recalling Memory & Analyzing..." : "Analyze Incident"}
              </button>
            </form>
          </div>
        )}

        {tab === "analysis" && (
          <div>
            <h1>AI Incident Analysis</h1>
            {!selectedIncident ? (
              <div className="card">
                <p className="subtitle">Select an incident from History or submit a new one.</p>
              </div>
            ) : (
              <div>
                <div className="card">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
                    <h2 style={{ margin: 0 }}>#{selectedIncident.id}: {selectedIncident.title}</h2>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <span className={`badge ${selectedIncident.severity}`}>
                        {selectedIncident.severity}
                      </span>
                      <span className={`badge ${selectedIncident.status}`}>
                        {selectedIncident.status}
                      </span>
                      <a
                        className="btn btn-secondary"
                        style={{ textDecoration: "none", padding: "6px 10px", fontSize: "0.8rem" }}
                        href={api.exportReportUrl(selectedIncident.id)}
                        download={`incident-${selectedIncident.id}-report.md`}
                      >
                        Export .md
                      </a>
                    </div>
                  </div>
                  <p className="subtitle" style={{ marginTop: 8 }}>{selectedIncident.description}</p>
                </div>

                <div className="memory-box">
                  <strong>Hindsight Recalled Memories ({selectedIncident.recalled_memories?.length || 0})</strong>
                  {!selectedIncident.recalled_memories?.length ? (
                    <p style={{ margin: "6px 0 0", color: "var(--muted)" }}>
                      No prior matching memories found yet. This incident has now been retained in Hindsight.
                    </p>
                  ) : (
                    <ul style={{ margin: "8px 0 0", paddingLeft: 18 }}>
                      {selectedIncident.recalled_memories.map((m, i) => (
                        <li key={i} style={{ marginBottom: 6 }}>{m.text}</li>
                      ))}
                    </ul>
                  )}
                </div>

                {selectedIncident.ai_analysis && (
                  <div className="card">
                    <h3>Classification: {selectedIncident.ai_analysis.classification}</h3>
                    <p><strong>Reasoning:</strong> {selectedIncident.ai_analysis.reasoning}</p>
                    {selectedIncident.ai_analysis.memory_used && (
                      <p className="alert info">
                        <strong>How Hindsight Helped:</strong> {selectedIncident.ai_analysis.memory_summary}
                      </p>
                    )}
                    <h4>Likely Causes (Unconfirmed)</h4>
                    <ul>
                      {selectedIncident.ai_analysis.likely_causes.map((c, i) => (
                        <li key={i}>{c}</li>
                      ))}
                    </ul>
                    <h4>Confirmed Causes</h4>
                    {selectedIncident.ai_analysis.confirmed_causes.length ? (
                      <ul>
                        {selectedIncident.ai_analysis.confirmed_causes.map((c, i) => (
                          <li key={i}>{c}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="subtitle">None confirmed yet — requires engineer verification.</p>
                    )}
                    <h4>Recommended Troubleshooting Steps</h4>
                    <ol>
                      {selectedIncident.ai_analysis.troubleshooting_steps.map((s, i) => (
                        <li key={i}>{s}</li>
                      ))}
                    </ol>
                  </div>
                )}

                <div className="card">
                  <h3>Feedback & Resolution Learning</h3>
                  <p className="subtitle">
                    Your feedback updates the incident record and teaches Hindsight for future incidents.
                  </p>
                  <div className="form-group">
                    <label>Resolution Notes (Optional)</label>
                    <input
                      value={resolutionNotes}
                      onChange={(e) => setResolutionNotes(e.target.value)}
                      placeholder="e.g., Increased upstream_read_timeout to 60s and scaled payment-service"
                    />
                  </div>
                  <div className="btn-row">
                    <button className="btn" disabled={loading} onClick={() => handleFeedback("Helpful", "Resolved")}>
                      Helpful & Issue Resolved
                    </button>
                    <button className="btn btn-secondary" disabled={loading} onClick={() => handleFeedback("Helpful", "Open")}>
                      Helpful (Still Open)
                    </button>
                    <button className="btn btn-secondary" disabled={loading} onClick={() => handleFeedback("Not Helpful", "Unresolved")}>
                      Not Helpful / Unresolved
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {tab === "history" && (
          <div>
            <h1>Incident History</h1>
            <p className="subtitle">Search, filter, and inspect past incidents, recalled memories, and feedback.</p>
            <div className="card">
              <div className="grid-4" style={{ marginBottom: 0 }}>
                <input
                  placeholder="Search title or logs..."
                  value={filters.q}
                  onChange={(e) => applyFilters({ ...filters, q: e.target.value })}
                />
                <select
                  value={filters.category}
                  onChange={(e) => applyFilters({ ...filters, category: e.target.value })}
                >
                  <option value="">All Categories</option>
                  <option value="API">API</option>
                  <option value="Database">Database</option>
                  <option value="Auth">Auth</option>
                  <option value="Server">Server</option>
                  <option value="Frontend">Frontend</option>
                </select>
                <select
                  value={filters.severity}
                  onChange={(e) => applyFilters({ ...filters, severity: e.target.value })}
                >
                  <option value="">All Severities</option>
                  <option value="Critical">Critical</option>
                  <option value="High">High</option>
                  <option value="Medium">Medium</option>
                  <option value="Low">Low</option>
                </select>
                <select
                  value={filters.status_filter}
                  onChange={(e) => applyFilters({ ...filters, status_filter: e.target.value })}
                >
                  <option value="">All Statuses</option>
                  <option value="Open">Open</option>
                  <option value="Resolved">Resolved</option>
                  <option value="Unresolved">Unresolved</option>
                </select>
              </div>
            </div>
            <div className="card">
              {!incidents.length ? (
                <p className="subtitle">No incidents recorded yet.</p>
              ) : (
                <table>
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Title</th>
                      <th>Category</th>
                      <th>Severity</th>
                      <th>Status</th>
                      <th>Feedback</th>
                    </tr>
                  </thead>
                  <tbody>
                    {incidents.map((inc) => (
                      <tr
                        key={inc.id}
                        style={{ cursor: "pointer" }}
                        onClick={() => {
                          setSelectedIncident(inc);
                          setTab("analysis");
                        }}
                      >
                        <td>#{inc.id}</td>
                        <td>{inc.title}</td>
                        <td>{inc.category}</td>
                        <td><span className={`badge ${inc.severity}`}>{inc.severity}</span></td>
                        <td><span className={`badge ${inc.status}`}>{inc.status}</span></td>
                        <td>{inc.feedback || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        )}

        {tab === "memory" && (
          <div>
            <h1>Hindsight Memory Insights</h1>
            <p className="subtitle">
              Query Hindsight directly or view synthesized patterns across all stored incidents.
            </p>
            <div className="card">
              <h3>Synthesized Patterns (Hindsight Reflect)</h3>
              <p>{memoryInsights?.insights || memoryInsights?.message || "Loading..."}</p>
            </div>

            <form className="card" onSubmit={handleRecallSearch}>
              <h3>Test Hindsight Recall</h3>
              <div className="btn-row">
                <input
                  value={recallQuery}
                  onChange={(e) => setRecallQuery(e.target.value)}
                  placeholder="Search past incidents (e.g., 504 timeout payment-service)..."
                />
                <button className="btn" type="submit" disabled={loading}>
                  Recall
                </button>
              </div>
              {recallResults.length > 0 && (
                <ul>
                  {recallResults.map((m, i) => (
                    <li key={i} style={{ marginBottom: 8 }}>{m.text}</li>
                  ))}
                </ul>
              )}
            </form>
          </div>
        )}
      </main>
    </div>
  );
}
