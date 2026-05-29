"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { api } from "../../lib/api";
import styles from "./dashboard.module.css";

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState(null);
  const [clients, setClients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeNav, setActiveNav] = useState("dashboard");

  useEffect(() => {
    const stored = typeof window !== "undefined" ? localStorage.getItem("user") : null;
    if (!stored) { router.push("/login"); return; }
    setUser(JSON.parse(stored));
    loadClients();
  }, []);

  async function loadClients() {
    try {
      const data = await api.listClients();
      setClients(data);
    } catch { /* API not connected yet — show empty state */ }
    finally { setLoading(false); }
  }

  const statusColor = { ONBOARDED: "info", AUDIT_COMPLETE: "warning", IN_DISPUTE: "warning", RESOLVED: "success", CANCELLED: "danger" };

  if (!user) return null;

  const renderContent = () => {
    switch (activeNav) {
      case "onboard":
        return <OnboardView onComplete={() => { setActiveNav("dashboard"); loadClients(); }} />;
      case "clients":
        return <ClientsView clients={clients} onSelect={(id) => router.push(`/dashboard/clients/${id}`)} />;
      case "dashboard":
      default:
        return (
          <>
            <div className="page-header">
              <div>
                <h1>Dashboard</h1>
                <p>Welcome back, {user.first_name}. Here's your pipeline overview.</p>
              </div>
              <button className="btn btn-primary" onClick={() => setActiveNav("onboard")}>
                + New Client
              </button>
            </div>

            {/* KPI Cards */}
            <div className="grid grid-4" style={{ marginBottom: "2rem" }}>
              <div className="stat-card">
                <div className="stat-label">Total Clients</div>
                <div className="stat-value">{clients.length}</div>
                <div className="stat-change positive">Active pipeline</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Pending Audits</div>
                <div className="stat-value">{clients.filter(c => c.status === "ONBOARDED").length}</div>
                <div className="stat-change">Awaiting credit reports</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">In Dispute</div>
                <div className="stat-value">{clients.filter(c => c.status === "IN_DISPUTE").length}</div>
                <div className="stat-change">30-day timers active</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Resolved</div>
                <div className="stat-value" style={{ color: "var(--color-secondary)" }}>
                  {clients.filter(c => c.status === "RESOLVED").length}
                </div>
                <div className="stat-change positive">Items deleted</div>
              </div>
            </div>

            {/* Client Table */}
            <div className="card" style={{ padding: 0, overflow: "hidden" }}>
              <div style={{ padding: "1.25rem 1.5rem", borderBottom: "1px solid var(--color-border)", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <h3>Recent Clients</h3>
                <span className="badge badge-neutral">{clients.length} total</span>
              </div>
              {loading ? (
                <div style={{ padding: "3rem", textAlign: "center" }}>
                  <div className="spinner" style={{ margin: "0 auto" }} />
                </div>
              ) : clients.length === 0 ? (
                <div className={styles.emptyState}>
                  <div className={styles.emptyIcon}>👤</div>
                  <h3>No clients yet</h3>
                  <p>Onboard your first client to start the pipeline.</p>
                  <button className="btn btn-primary" onClick={() => setActiveNav("onboard")}>
                    + Onboard Client
                  </button>
                </div>
              ) : (
                <div className="table-container" style={{ border: "none", borderRadius: 0 }}>
                  <table>
                    <thead>
                      <tr>
                        <th>Client</th>
                        <th>Email</th>
                        <th>Status</th>
                        <th>Date Added</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {clients.map((c) => (
                        <tr key={c.client_id}>
                          <td style={{ fontWeight: 600 }}>{c.first_name} {c.last_name}</td>
                          <td style={{ color: "var(--color-text-secondary)" }}>{c.email || "—"}</td>
                          <td><span className={`badge badge-${statusColor[c.status] || "neutral"}`}>{c.status}</span></td>
                          <td style={{ color: "var(--color-text-secondary)", fontSize: "0.85rem" }}>
                            {new Date(c.created_at).toLocaleDateString()}
                          </td>
                          <td>
                            <button className="btn btn-secondary btn-sm" onClick={() => router.push(`/dashboard/clients/${c.client_id}`)}>View →</button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </>
        );
      case "audit":
      case "disputes":
      case "dispatch":
      case "verify":
      case "settings":
        return (
          <div style={{ padding: "4rem", textAlign: "center", color: "var(--color-text-muted)" }}>
            <div style={{ fontSize: "3rem", marginBottom: "1rem" }}>🚧</div>
            <h3>{activeNav.charAt(0).toUpperCase() + activeNav.slice(1)} Pipeline Step</h3>
            <p>This module is currently being finalized in Phase 2 of the Percision OS rollout.</p>
            <button className="btn btn-secondary" onClick={() => setActiveNav("dashboard")} style={{ marginTop: "1rem" }}>
              ← Return to Dashboard
            </button>
          </div>
        );
    }
  };

  return (
    <div className="app-layout">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <h2><span style={{ color: "var(--color-primary)" }}>◆</span> PERCISION</h2>
          <span>Credit Repair OS</span>
        </div>
        <nav className="sidebar-nav">
          <div className="nav-section">Pipeline</div>
          {[
            { key: "dashboard", label: "⬜ Dashboard" },
            { key: "clients", label: "👤 Clients" },
            { key: "audit", label: "🔍 Audit" },
            { key: "disputes", label: "⚖️ Disputes" },
            { key: "dispatch", label: "📬 Dispatch" },
            { key: "verify", label: "✅ Verify" },
          ].map((item) => (
            <button key={item.key}
              className={`nav-item ${activeNav === item.key ? "active" : ""}`}
              onClick={() => setActiveNav(item.key)}>
              {item.label}
            </button>
          ))}
          <div className="nav-section">System</div>
          <button className="nav-item" onClick={() => setActiveNav("settings")}>⚙️ Settings</button>
          <button className="nav-item" onClick={() => api.logout()}>🚪 Sign Out</button>
        </nav>
        <div className={styles.sidebarUser}>
          <div className={styles.userAvatar}>{user.first_name?.[0]}{user.last_name?.[0]}</div>
          <div>
            <div className={styles.userName}>{user.first_name} {user.last_name}</div>
            <div className={styles.userRole}>{user.role}</div>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-content">
        {renderContent()}
      </main>
    </div>
  );
}

// --- Sub-Views ---

function OnboardView({ onComplete }) {
  const [formData, setFormData] = useState({
    first_name: "", last_name: "", email: "", phone: "",
    address: "", city: "", state: "", zip_code: "",
    ssn: "", dob: "", notes: ""
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      await api.createClient(formData);
      onComplete();
    } catch (err) {
      setError(err.message || "Failed to onboard client.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="animate-fade">
      <div className="page-header">
        <h1>Onboard New Client</h1>
        <p>Enter client details to start the credit repair pipeline.</p>
      </div>

      <div className="card" style={{ maxWidth: "800px" }}>
        <form onSubmit={handleSubmit} className={styles.onboardForm}>
          {error && <div className="alert alert-danger">{error}</div>}
          
          <div className="grid grid-2">
            <div className="form-group">
              <label>First Name</label>
              <input type="text" required value={formData.first_name} onChange={e => setFormData({...formData, first_name: e.target.value})} />
            </div>
            <div className="form-group">
              <label>Last Name</label>
              <input type="text" required value={formData.last_name} onChange={e => setFormData({...formData, last_name: e.target.value})} />
            </div>
          </div>

          <div className="grid grid-2">
            <div className="form-group">
              <label>Email Address</label>
              <input type="email" value={formData.email} onChange={e => setFormData({...formData, email: e.target.value})} />
            </div>
            <div className="form-group">
              <label>Phone Number</label>
              <input type="text" value={formData.phone} onChange={e => setFormData({...formData, phone: e.target.value})} />
            </div>
          </div>

          <div className="form-group">
            <label>Street Address</label>
            <input type="text" required value={formData.address} onChange={e => setFormData({...formData, address: e.target.value})} />
          </div>

          <div className="grid grid-3">
            <div className="form-group">
              <label>City</label>
              <input type="text" value={formData.city} onChange={e => setFormData({...formData, city: e.target.value})} />
            </div>
            <div className="form-group">
              <label>State</label>
              <input type="text" value={formData.state} onChange={e => setFormData({...formData, state: e.target.value})} />
            </div>
            <div className="form-group">
              <label>Zip Code</label>
              <input type="text" value={formData.zip_code} onChange={e => setFormData({...formData, zip_code: e.target.value})} />
            </div>
          </div>

          <div className="grid grid-2" style={{ background: "rgba(255,255,255,0.03)", padding: "1.5rem", borderRadius: "8px", border: "1px dashed var(--color-border)" }}>
            <div className="form-group">
              <label>Social Security Number (Encrypted)</label>
              <input type="password" required placeholder="XXX-XX-XXXX" value={formData.ssn} onChange={e => setFormData({...formData, ssn: e.target.value})} />
            </div>
            <div className="form-group">
              <label>Date of Birth (Encrypted)</label>
              <input type="text" required placeholder="MM/DD/YYYY" value={formData.dob} onChange={e => setFormData({...formData, dob: e.target.value})} />
            </div>
          </div>

          <div className="form-group" style={{ marginTop: "1rem" }}>
            <label>Notes / Case Details</label>
            <textarea rows="3" value={formData.notes} onChange={e => setFormData({...formData, notes: e.target.value})} />
          </div>

          <div style={{ marginTop: "2rem", display: "flex", gap: "1rem" }}>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? "Onboarding..." : "Complete Onboarding →"}
            </button>
            <button type="button" className="btn btn-secondary" onClick={() => onComplete()}>Cancel</button>
          </div>
        </form>
      </div>
    </div>
  );
}

function ClientsView({ clients, onSelect }) {
  return (
    <div className="animate-fade">
      <div className="page-header">
        <h1>All Clients</h1>
        <p>Manage your active credit repair pipeline.</p>
      </div>
      <div className="card" style={{ padding: 0 }}>
        <div className="table-container" style={{ border: "none" }}>
          <table>
            <thead>
              <tr>
                <th>Client Name</th>
                <th>Status</th>
                <th>Location</th>
                <th>Added</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {clients.map(c => (
                <tr key={c.client_id}>
                  <td style={{ fontWeight: 600 }}>{c.first_name} {c.last_name}</td>
                  <td><span className={`badge`}>{c.status}</span></td>
                  <td style={{ color: "var(--color-text-secondary)" }}>{c.city}, {c.state}</td>
                  <td style={{ fontSize: "0.85rem" }}>{new Date(c.created_at).toLocaleDateString()}</td>
                  <td>
                    <button className="btn btn-secondary btn-sm" onClick={() => onSelect(c.client_id)}>Manage</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
