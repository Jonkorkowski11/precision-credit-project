"use client";
import { useState, useEffect, useCallback } from "react";
import { useRouter, useParams } from "next/navigation";
import { api } from "../../../../lib/api";
import styles from "./client.module.css";

export default function ClientDetailPage() {
  const router = useRouter();
  const params = useParams();
  const clientId = params.id;

  const [client, setClient] = useState(null);
  const [items, setItems] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [auditResult, setAuditResult] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const stored = typeof window !== "undefined" ? localStorage.getItem("user") : null;
    if (!stored) { router.push("/login"); return; }
    loadData();
  }, [clientId]);

  async function loadData() {
    try {
      const [c, i, s] = await Promise.all([
        api.getClient(clientId),
        api.listItems(clientId).catch(() => []),
        api.clientSummary(clientId).catch(() => null),
      ]);
      setClient(c);
      setItems(i);
      setSummary(s);
    } catch (err) {
      setError("Failed to load client data.");
    } finally {
      setLoading(false);
    }
  }

  const handleDrag = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") setDragActive(true);
    else if (e.type === "dragleave") setDragActive(false);
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  }, [clientId]);

  const handleFileInput = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleFile(e.target.files[0]);
    }
  };

  async function handleFile(file) {
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Please upload a PDF file.");
      return;
    }
    if (file.size > 50 * 1024 * 1024) {
      setError("File too large. Maximum 50MB.");
      return;
    }

    setError("");
    setUploading(true);
    setAuditResult(null);

    try {
      const result = await api.uploadReport(clientId, file);
      setAuditResult(result);
      await loadData(); // Refresh items
    } catch (err) {
      setError(err.message || "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  const statusColor = {
    AWAITING_FORMULA: "warning",
    QUEUED_FOR_AGENT: "info",
    DISPATCHED: "info",
    DELETED: "success",
    STUBBORN: "danger",
    ESCALATED: "danger",
  };

  const bureauColor = {
    Equifax: "#FF6B6B",
    Experian: "#4ECDC4",
    TransUnion: "#45B7D1",
  };

  if (loading) {
    return (
      <div className="app-layout">
        <main className="main-content" style={{ display: "flex", alignItems: "center", justifyContent: "center", marginLeft: 0 }}>
          <div className="spinner" />
        </main>
      </div>
    );
  }

  if (!client) {
    return (
      <div className="app-layout">
        <main className="main-content" style={{ marginLeft: 0, textAlign: "center", paddingTop: "4rem" }}>
          <h2>Client not found</h2>
          <button className="btn btn-primary" onClick={() => router.push("/dashboard")} style={{ marginTop: "1rem" }}>
            ← Back to Dashboard
          </button>
        </main>
      </div>
    );
  }

  return (
    <div style={{ minHeight: "100vh", background: "var(--color-bg-primary)" }}>
      {/* Top Bar */}
      <header className={styles.topBar}>
        <button className="btn btn-secondary btn-sm" onClick={() => router.push("/dashboard")}>
          ← Dashboard
        </button>
        <div className={styles.clientTitle}>
          <h1>{client.first_name} {client.last_name}</h1>
          <span className={`badge badge-${statusColor[client.status] || "neutral"}`}>{client.status}</span>
        </div>
        <div className={styles.clientMeta}>
          <span>{client.email || "No email"}</span>
          <span className="text-mono" style={{ color: "var(--color-text-muted)", fontSize: "0.75rem" }}>
            ID: {client.client_id.slice(0, 8)}…
          </span>
        </div>
      </header>

      <main className={styles.mainArea}>
        {/* KPI Row */}
        {summary && (
          <div className="grid grid-4 animate-fade" style={{ marginBottom: "1.5rem" }}>
            <div className="stat-card">
              <div className="stat-label">Total Items</div>
              <div className="stat-value">{summary.total_items}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Reports Uploaded</div>
              <div className="stat-value">{summary.total_reports}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Current Round</div>
              <div className="stat-value">#{summary.latest_round || 0}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Pipeline</div>
              <div className="stat-value" style={{ fontSize: "1.1rem", color: "var(--color-primary)" }}>
                {summary.status}
              </div>
            </div>
          </div>
        )}

        <div className={styles.twoCol}>
          {/* Left: Upload Zone */}
          <div className={styles.leftCol}>
            <div className="card" style={{ padding: 0 }}>
              <div style={{ padding: "1.25rem 1.5rem", borderBottom: "1px solid var(--color-border)" }}>
                <h3>📄 Step 2: Upload Credit Report</h3>
                <p style={{ color: "var(--color-text-secondary)", fontSize: "0.85rem", marginTop: "0.25rem" }}>
                  Upload a PDF credit report to run the automated audit engine.
                </p>
              </div>

              <div
                className={`${styles.dropZone} ${dragActive ? styles.dropZoneActive : ""} ${uploading ? styles.dropZoneUploading : ""}`}
                onDragEnter={handleDrag}
                onDragLeave={handleDrag}
                onDragOver={handleDrag}
                onDrop={handleDrop}
                onClick={() => !uploading && document.getElementById("fileInput").click()}
              >
                {uploading ? (
                  <div className={styles.uploadingState}>
                    <div className="spinner" style={{ width: 32, height: 32 }} />
                    <p>Running audit engine...</p>
                    <p style={{ fontSize: "0.8rem", color: "var(--color-text-muted)" }}>
                      Parsing PDF → Detecting bureaus → Extracting negatives
                    </p>
                  </div>
                ) : (
                  <>
                    <div className={styles.dropIcon}>📋</div>
                    <p className={styles.dropText}>
                      Drag & drop a credit report PDF here
                    </p>
                    <p className={styles.dropSub}>or click to browse • PDF up to 50MB</p>
                  </>
                )}
                <input
                  id="fileInput"
                  type="file"
                  accept=".pdf"
                  style={{ display: "none" }}
                  onChange={handleFileInput}
                />
              </div>

              {error && (
                <div style={{ padding: "0.75rem 1.5rem", background: "rgba(255,69,58,0.1)", color: "var(--color-danger)", fontSize: "0.85rem" }}>
                  ❌ {error}
                </div>
              )}

              {/* Audit Result Flash */}
              {auditResult && (
                <div className={`${styles.auditResult} animate-fade`}>
                  <div className={styles.auditHeader}>
                    <span className={styles.auditIcon}>✅</span>
                    <div>
                      <h4>Audit Complete — Round #{auditResult.round_number}</h4>
                      <p>{auditResult.total_negative_items} negative items found</p>
                    </div>
                  </div>
                  {auditResult.items_by_bureau && (
                    <div className={styles.auditBreakdown}>
                      {Object.entries(auditResult.items_by_bureau).map(([bureau, count]) => (
                        <div key={bureau} className={styles.auditBureau}>
                          <span className={styles.bureauDot} style={{ background: bureauColor[bureau] || "#888" }} />
                          <span>{bureau}</span>
                          <span className={styles.bureauCount}>{count}</span>
                        </div>
                      ))}
                    </div>
                  )}
                  {auditResult.items_by_type && (
                    <div className={styles.auditTypes}>
                      {Object.entries(auditResult.items_by_type).map(([type, count]) => (
                        <span key={type} className="badge badge-warning" style={{ margin: "0.2rem" }}>
                          {type}: {count}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Right: Items Table */}
          <div className={styles.rightCol}>
            <div className="card" style={{ padding: 0 }}>
              <div style={{ padding: "1.25rem 1.5rem", borderBottom: "1px solid var(--color-border)", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <h3>🔍 Derogatory Items</h3>
                <span className="badge badge-neutral">{items.length} found</span>
              </div>

              {items.length === 0 ? (
                <div style={{ padding: "3rem 2rem", textAlign: "center", color: "var(--color-text-secondary)" }}>
                  <div style={{ fontSize: "2.5rem", opacity: 0.3, marginBottom: "0.75rem" }}>📊</div>
                  <p>No items yet. Upload a credit report to run the audit.</p>
                </div>
              ) : (
                <div className="table-container" style={{ border: "none", borderRadius: 0 }}>
                  <table>
                    <thead>
                      <tr>
                        <th>Bureau</th>
                        <th>Creditor</th>
                        <th>Error Type</th>
                        <th>Balance</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {items.map((item) => (
                        <tr key={item.item_id} className="animate-slide">
                          <td>
                            <span className={styles.bureauTag} style={{ borderColor: bureauColor[item.bureau] || "#888", color: bureauColor[item.bureau] || "#888" }}>
                              {item.bureau}
                            </span>
                          </td>
                          <td style={{ fontWeight: 600 }}>{item.creditor_name}</td>
                          <td style={{ fontSize: "0.8rem", color: "var(--color-text-secondary)" }}>{item.error_type}</td>
                          <td className="text-mono">
                            {item.balance ? `$${item.balance.toLocaleString()}` : "—"}
                          </td>
                          <td>
                            <span className={`badge badge-${statusColor[item.status] || "neutral"}`}>
                              {item.status.replace(/_/g, " ")}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
