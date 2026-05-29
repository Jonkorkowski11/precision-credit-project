"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "../../lib/api";
import styles from "../login/login.module.css";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({ first_name: "", last_name: "", email: "", password: "", confirmPassword: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function update(field, value) { setForm((f) => ({ ...f, [field]: value })); }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    if (form.password !== form.confirmPassword) { setError("Passwords do not match."); return; }
    if (form.password.length < 8) { setError("Password must be at least 8 characters."); return; }
    setLoading(true);
    try {
      await api.register({
        first_name: form.first_name, last_name: form.last_name,
        email: form.email, password: form.password,
      });
      router.push("/portal");
    } catch (err) {
      setError(err.message || "Registration failed");
    } finally { setLoading(false); }
  }

  return (
    <div className={styles.authPage}>
      <div className={styles.authCard}>
        <div className={styles.authLogo}>
          <span className={styles.logoIcon}>◆</span>
          <span>PERCISION</span>
        </div>
        <h1>Create your account</h1>
        <p className={styles.authSub}>Start your credit repair journey</p>
        {error && <div className={styles.error}>{error}</div>}
        <form onSubmit={handleSubmit} className={styles.form}>
          <div className={styles.row}>
            <div className="input-group">
              <label htmlFor="first_name">First Name</label>
              <input id="first_name" className="input" placeholder="John"
                value={form.first_name} onChange={(e) => update("first_name", e.target.value)} required />
            </div>
            <div className="input-group">
              <label htmlFor="last_name">Last Name</label>
              <input id="last_name" className="input" placeholder="Doe"
                value={form.last_name} onChange={(e) => update("last_name", e.target.value)} required />
            </div>
          </div>
          <div className="input-group">
            <label htmlFor="reg-email">Email Address</label>
            <input id="reg-email" type="email" className="input" placeholder="john@example.com"
              value={form.email} onChange={(e) => update("email", e.target.value)} required />
          </div>
          <div className="input-group">
            <label htmlFor="reg-password">Password</label>
            <input id="reg-password" type="password" className="input" placeholder="Min 8 characters"
              value={form.password} onChange={(e) => update("password", e.target.value)} required />
          </div>
          <div className="input-group">
            <label htmlFor="confirm-password">Confirm Password</label>
            <input id="confirm-password" type="password" className="input" placeholder="••••••••"
              value={form.confirmPassword} onChange={(e) => update("confirmPassword", e.target.value)} required />
          </div>
          <button type="submit" className="btn btn-primary btn-full btn-lg" disabled={loading}>
            {loading ? <span className="spinner" /> : "Create Account"}
          </button>
        </form>
        <p className={styles.authFooter}>Already have an account? <a href="/login">Sign in</a></p>
      </div>
    </div>
  );
}
