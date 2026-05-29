"use client";
import { useState, useEffect, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import { api, ApiError } from "../../../../../lib/api";
import styles from "./credit.module.css";

/**
 * Credit Monitoring Page — Phase 1: PDF Upload + Audit
 *
 * Flow:
 *   → Client downloads their credit report from Experian/CreditKarma/etc
 *   → Client (or agent) uploads the PDF here
 *   → Audit engine parses it and extracts derogatory items
 *   → Results displayed with score summary and item breakdown
 */

function getScoreGrade(score) {
  if (score >= 800) return { label: "Exceptional", color: "#10B981" };
  if (score >= 740) return { label: "Very Good", color: "#34D399" };
  if (score >= 670) return { label: "Good", color: "#FBBF24" };
  if (score >= 580) return { label: "Fair", color: "#F97316" };
  return { label: "Poor", color: "#EF4444" };
}

const bureauColors = {
  Equifax: "#FF6B6B",
  Experian: "#4ECDC4",
  TransUnion: "#45B7D1",
};

export default function CreditMonitoringPage() {
  const params = useParams();
  const router = useRouter();
  const clientId = params?.id;

  const [client, setClient] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [pulling, setPulling] = useState(false);
  const [formulating, setFormulating] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [auditResult, setAuditResult] = useState(null);
  const [items, setItems] = useState([]);
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState("upload");

  useEffect(() => {
    if (!clientId) return;
    loadData();
  }, [clientId]);

  async function loadData() {
    try {
      setLoading(true);
      const [c, i, s] = await Promise.all([
        api.getClient(clientId),
        api.listItems(clientId).catch(() => []),
        api.clientSummary(clientId).catch(() => null),
      ]);
      setClient(c);
      setItems(i);
      setSummary(s);
      if (i.length > 0) setActiveTab("results");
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
      setActiveTab("results");
      await loadData();
    } catch (err) {
      setError(err.message || "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  async function handleExperianPull() {
    setError("");
    setPulling(true);
    try {
      const result = await api.experianPull(clientId);
      setAuditResult(result);
      setActiveTab("results");
      await loadData();
    } catch (err) {
      setError(err.message || "Direct pull failed.");
    } finally {
      setPulling(false);
    }
  }

  async function handleFormulate() {
    if (!confirm("Are you sure you want to apply legal formulas and generate dispute PDFs for all items?")) return;
    setError("");
    setFormulating(true);
    try {
      const result = await api.formulateDispute(clientId);
      alert(result.message);
      await loadData();
    } catch (err) {
      setError(err.message || "Formulation failed.");
    } finally {
      setFormulating(false);
    }
  }

  const statusColors = {
    AWAITING_FORMULA: "warning",
    QUEUED_FOR_AGENT: "info",
    DISPATCHED: "info",
    DELETED: "success",
    STUBBORN: "danger",
    ESCALATED: "danger",
  };

  if (loading) {
    return (
      <div className={styles.loadingContainer}>
        <div className={styles.loadingSpinner} />
        <p>Loading credit data...</p>
      </div>
    );
  }

  return (
    <div className={styles.container}>
      {/* Header */}
      <div className={styles.pageHeader}>
        <div>
          <button className={styles.backBtn} onClick={() => router.push(`/dashboard/clients/${clientId}`)}>
            ← Back to Client
          </button>
          <h1>Credit Monitoring</h1>
          {client && (
            <p className={styles.subtitle}>
              {client.first_name} {client.last_name} •{" "}
              {summary ? `${summary.total_items} items found across ${summary.total_reports} report(s)` : "No reports uploaded yet"}
            </p>
          )}
        </div>
        <div className={styles.headerActions}>
          {summary?.total_reports > 0 && (
            <span className={styles.enrolledBadge}>
              📋 {summary.total_reports} Report{summary.total_reports > 1 ? "s" : ""} Uploaded
            </span>
          )}
        </div>
      </div>

      {error && <div className={styles.errorBanner}>{error}</div>}

      {/* Tab Bar */}
      <div className={styles.tabBar}>
        <button
          className={`${styles.tab} ${activeTab === "upload" ? styles.tabActive : ""}`}
          onClick={() => setActiveTab("upload")}
        >
          📤 Upload Report
        </button>
        <button
          className={`${styles.tab} ${activeTab === "results" ? styles.tabActive : ""}`}
          onClick={() => setActiveTab("results")}
        >
          🔍 Audit Results {items.length > 0 ? `(${items.length})` : ""}
        </button>
        <button
          className={`${styles.tab} ${activeTab === "instructions" ? styles.tabActive : ""}`}
          onClick={() => setActiveTab("instructions")}
        >
          📝 How It Works
        </button>
      </div>

      <div className={styles.tabContent}>
        {/* ── UPLOAD TAB ── */}
        {activeTab === "upload" && (
          <div className={styles.uploadSection}>
            {/* Direct API Pull Card */}
            <div className={styles.directPullCard}>
              <div className={styles.directPullHeader}>
                <div className={styles.directPullTitle}>
                  <span className={styles.premiumBadge}>Enterprise</span>
                  <h3>Experian Direct API Pull</h3>
                  <p>Securely pull a fresh 3-bureau credit report directly from Experian. No PDF upload required.</p>
                </div>
                <button 
                  className={styles.pullBtn} 
                  onClick={handleExperianPull}
                  disabled={pulling}
                >
                  {pulling ? "Pulling Data..." : "🚀 Pull 3-Bureau Report"}
                </button>
              </div>
              {pulling && (
                <div className={styles.pullingProgress}>
                  <div className={styles.progressBar}>
                    <div className={styles.progressFill} />
                  </div>
                  <div className={styles.progressLabels}>
                    <span>Authenticating...</span>
                    <span>Verifying Identity...</span>
                    <span>Fetching Bureau Data...</span>
                  </div>
                </div>
              )}
            </div>

            <div className={styles.divider}>
              <span>OR</span>
            </div>

            {/* Audit Result Flash */}
            {auditResult && (
              <div className={styles.auditResultCard}>
                <div className={styles.auditHeader}>
                  <span className={styles.auditIcon}>✅</span>
                  <div>
                    <h3>Audit Complete — Round #{auditResult.round_number}</h3>
                    <p>{auditResult.total_negative_items} derogatory items extracted</p>
                  </div>
                </div>
                {auditResult.items_by_bureau && (
                  <div className={styles.auditBreakdown}>
                    {Object.entries(auditResult.items_by_bureau).map(([bureau, count]) => (
                      <div key={bureau} className={styles.auditBureau}>
                        <span className={styles.bureauDot} style={{ background: bureauColors[bureau] || "#888" }} />
                        <span>{bureau}</span>
                        <span className={styles.bureauCount}>{count}</span>
                      </div>
                    ))}
                  </div>
                )}
                {auditResult.items_by_type && (
                  <div className={styles.auditTypes}>
                    {Object.entries(auditResult.items_by_type).map(([type, count]) => (
                      <span key={type} className={styles.typeBadge}>
                        {type}: {count}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Upload Zone */}
            <div className={styles.uploadCard}>
              <div className={styles.uploadCardHeader}>
                <h3>📄 Upload Credit Report PDF</h3>
                <p>
                  Upload a credit report from Experian, Credit Karma, or any bureau.
                  Our AI audit engine will automatically extract all derogatory items.
                </p>
              </div>

              <div
                className={`${styles.dropZone} ${dragActive ? styles.dropZoneActive : ""} ${uploading ? styles.dropZoneUploading : ""}`}
                onDragEnter={handleDrag}
                onDragLeave={handleDrag}
                onDragOver={handleDrag}
                onDrop={handleDrop}
                onClick={() => !uploading && document.getElementById("creditFileInput").click()}
              >
                {uploading ? (
                  <div className={styles.uploadingState}>
                    <div className={styles.loadingSpinner} />
                    <p className={styles.uploadingTitle}>Running Audit Engine...</p>
                    <div className={styles.progressSteps}>
                      <span className={styles.stepDone}>✓ PDF Received</span>
                      <span className={styles.stepActive}>⟳ Parsing Document</span>
                      <span className={styles.stepPending}>○ Detecting Bureaus</span>
                      <span className={styles.stepPending}>○ Extracting Negatives</span>
                    </div>
                  </div>
                ) : (
                  <>
                    <div className={styles.dropIcon}>📋</div>
                    <p className={styles.dropText}>
                      Drag & drop a credit report PDF
                    </p>
                    <p className={styles.dropSub}>or click to browse • PDF up to 50MB</p>
                    <div className={styles.supportedFormats}>
                      <span>Supported: Experian</span>
                      <span>•</span>
                      <span>Equifax</span>
                      <span>•</span>
                      <span>TransUnion</span>
                      <span>•</span>
                      <span>Credit Karma</span>
                      <span>•</span>
                      <span>Annual Credit Report</span>
                    </div>
                  </>
                )}
                <input
                  id="creditFileInput"
                  type="file"
                  accept=".pdf"
                  style={{ display: "none" }}
                  onChange={handleFileInput}
                />
              </div>
            </div>
          </div>
        )}

        {/* ── RESULTS TAB ── */}
        {activeTab === "results" && (
          <div className={styles.resultsSection}>
            {items.length === 0 ? (
              <div className={styles.emptyState}>
                <div className={styles.emptyIcon}>📊</div>
                <h3>No Audit Results Yet</h3>
                <p>Upload a credit report PDF to run the automated audit engine and extract derogatory items.</p>
                <button className={styles.refreshBtn} onClick={() => setActiveTab("upload")}>
                  📤 Upload a Report
                </button>
              </div>
            ) : (
              <>
                {/* Summary Stats */}
                {summary && (
                  <div className={styles.statsGrid}>
                    <div className={styles.statCard}>
                      <div className={styles.statValue}>{summary.total_items}</div>
                      <div className={styles.statLabel}>Total Derogatory Items</div>
                    </div>
                    <div className={styles.statCard}>
                      <div className={styles.statValue}>{summary.total_reports}</div>
                      <div className={styles.statLabel}>Reports Analyzed</div>
                    </div>
                    <div className={styles.statCard}>
                      <div className={styles.statValue}>#{summary.latest_round || 1}</div>
                      <div className={styles.statLabel}>Current Round</div>
                    </div>
                    <div className={styles.statCard}>
                      <div className={styles.statValue} style={{ fontSize: "1.1rem", color: "var(--color-primary)" }}>
                        {summary.status}
                      </div>
                      <div className={styles.statLabel}>Pipeline Status</div>
                    </div>
                  </div>
                )}

                {/* Bureau Breakdown */}
                <div className={styles.bureauGrid}>
                  {Object.entries(bureauColors).map(([bureau, color]) => {
                    const count = items.filter(i => i.bureau === bureau).length;
                    return (
                      <div key={bureau} className={styles.bureauCard}>
                        <div className={styles.bureauCardHeader} style={{ borderLeftColor: color }}>
                          <h4>{bureau}</h4>
                          <span className={styles.bureauItemCount}>{count} items</span>
                        </div>
                        <div className={styles.bureauItems}>
                          {items.filter(i => i.bureau === bureau).map(item => (
                            <div key={item.item_id} className={styles.bureauItem}>
                              <span className={styles.itemCreditor}>{item.creditor_name}</span>
                              <span className={styles.itemBalance}>
                                {item.balance ? `$${item.balance.toLocaleString()}` : "—"}
                              </span>
                            </div>
                          ))}
                          {count === 0 && (
                            <div className={styles.bureauEmpty}>No items from this bureau</div>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Full Items Table */}
                <div className={styles.tableCard}>
                  <div className={styles.tableHeader}>
                    <div>
                      <h3>🔍 All Derogatory Items</h3>
                      <span className={styles.itemCountBadge}>{items.length} found</span>
                    </div>
                    {items.some(i => i.status === "AWAITING_FORMULA") && (
                      <button 
                        className={styles.formulateBtn}
                        onClick={handleFormulate}
                        disabled={formulating}
                      >
                        {formulating ? "Formulating..." : "⚖️ Formulate & Draft Letters"}
                      </button>
                    )}
                  </div>
                  <div className={styles.tableContainer}>
                    <table className={styles.itemsTable}>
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
                          <tr key={item.item_id}>
                            <td>
                              <span
                                className={styles.bureauTag}
                                style={{ borderColor: bureauColors[item.bureau] || "#888", color: bureauColors[item.bureau] || "#888" }}
                              >
                                {item.bureau}
                              </span>
                            </td>
                            <td className={styles.creditorCell}>{item.creditor_name}</td>
                            <td className={styles.errorTypeCell}>{item.error_type}</td>
                            <td className={styles.balanceCell}>
                              {item.balance ? `$${item.balance.toLocaleString()}` : "—"}
                            </td>
                            <td>
                              <span className={`${styles.statusBadge} ${styles[statusColors[item.status]] || ""}`}>
                                {item.status.replace(/_/g, " ")}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* ── INSTRUCTIONS TAB ── */}
        {activeTab === "instructions" && (
          <div className={styles.instructionsSection}>
            <div className={styles.instructionCard}>
              <div className={styles.instructionIcon}>1️⃣</div>
              <div>
                <h3>Client Downloads Their Credit Report</h3>
                <p>
                  Have the client log into their <strong>Experian</strong>, <strong>Credit Karma</strong>,
                  or <strong>AnnualCreditReport.com</strong> account and download their full credit report as a PDF.
                </p>
                <div className={styles.instructionLinks}>
                  <a href="https://www.experian.com/consumer-products/free-credit-report.html" target="_blank" rel="noopener">
                    Experian →
                  </a>
                  <a href="https://www.creditkarma.com" target="_blank" rel="noopener">
                    Credit Karma →
                  </a>
                  <a href="https://www.annualcreditreport.com" target="_blank" rel="noopener">
                    AnnualCreditReport.com →
                  </a>
                </div>
              </div>
            </div>

            <div className={styles.instructionCard}>
              <div className={styles.instructionIcon}>2️⃣</div>
              <div>
                <h3>Upload the PDF Here</h3>
                <p>
                  Drag and drop the PDF into the upload zone, or click to browse.
                  Our audit engine accepts reports from all three bureaus — Equifax, Experian, and TransUnion.
                </p>
              </div>
            </div>

            <div className={styles.instructionCard}>
              <div className={styles.instructionIcon}>3️⃣</div>
              <div>
                <h3>AI Audit Engine Extracts Negative Items</h3>
                <p>
                  The engine automatically parses the PDF, detects which bureaus are included,
                  and extracts all derogatory items including collections, charge-offs, late payments,
                  judgments, and more.
                </p>
              </div>
            </div>

            <div className={styles.instructionCard}>
              <div className={styles.instructionIcon}>4️⃣</div>
              <div>
                <h3>Review & Begin Dispute Process</h3>
                <p>
                  Review the extracted items in the Audit Results tab. Each item is categorized
                  by bureau, error type, and balance — ready for the dispute formulation engine.
                </p>
              </div>
            </div>

            <div className={styles.comingSoon}>
              <h3>🔮 Coming Soon: Experian Connect</h3>
              <p>
                In Phase 2, clients will be able to connect their Experian account directly —
                one-click OAuth login, automatic data pull, no PDF needed.
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
