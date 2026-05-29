"use client";
import { useRouter } from "next/navigation";
import styles from "./page.module.css";

export default function LandingPage() {
  const router = useRouter();

  return (
    <div className={styles.landing}>
      {/* Animated background grid */}
      <div className={styles.bgGrid} />

      {/* Navigation */}
      <nav className={styles.nav}>
        <div className={styles.navLogo}>
          <span className={styles.logoIcon}>◆</span>
          <span>PERCISION</span>
        </div>
        <div className={styles.navLinks}>
          <button className="btn btn-secondary btn-sm" onClick={() => router.push("/login")}>
            Sign In
          </button>
          <button className="btn btn-primary btn-sm" onClick={() => router.push("/register")}>
            Get Started
          </button>
        </div>
      </nav>

      {/* Hero */}
      <section className={styles.hero}>
        <div className={styles.heroBadge}>
          <span className="pulse-dot" />
          FCRA-Powered Dispute Engine
        </div>
        <h1 className={styles.heroTitle}>
          Delete Negative Items.<br />
          <span className="text-gradient">Restore Your Credit.</span>
        </h1>
        <p className={styles.heroSub}>
          Military-grade encryption. AI-generated dispute letters. Automated bureau mail.
          We handle the entire credit repair pipeline from audit to deletion verification.
        </p>
        <div className={styles.heroCta}>
          <button className="btn btn-primary btn-lg" onClick={() => router.push("/register")}>
            Start Free Consultation →
          </button>
          <button className="btn btn-secondary btn-lg" onClick={() => router.push("/login")}>
            Agent Login
          </button>
        </div>

        {/* Stats */}
        <div className={styles.statsRow}>
          {[
            { value: "10,000+", label: "Items Deleted" },
            { value: "97%", label: "Success Rate" },
            { value: "30 Days", label: "Avg. Resolution" },
            { value: "AES-256", label: "Encryption" },
          ].map((s) => (
            <div key={s.label} className={styles.statItem}>
              <div className={styles.statVal}>{s.value}</div>
              <div className={styles.statLbl}>{s.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Pipeline Steps */}
      <section className={styles.pipeline}>
        <h2 className={styles.sectionTitle}>The 5-Step Pipeline</h2>
        <p className={styles.sectionSub}>From sign-up to permanent deletion — fully automated.</p>
        <div className={styles.steps}>
          {[
            { num: "01", title: "Onboard", desc: "Secure client intake with AES-256 encrypted PII storage.", icon: "🔐" },
            { num: "02", title: "Audit", desc: "AI scans credit reports and extracts every negative item.", icon: "🔍" },
            { num: "03", title: "Formulate", desc: "Legal strategy engine assigns the right FCRA formula.", icon: "⚖️" },
            { num: "04", title: "Dispatch", desc: "One-click certified mail via USPS or portal submission.", icon: "📬" },
            { num: "05", title: "Verify", desc: "30-day diff engine confirms deletions or escalates to CFPB.", icon: "✅" },
          ].map((step) => (
            <div key={step.num} className={`${styles.stepCard} card`}>
              <div className={styles.stepIcon}>{step.icon}</div>
              <div className={styles.stepNum}>{step.num}</div>
              <h3>{step.title}</h3>
              <p>{step.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer className={styles.footer}>
        <p>© 2026 Percision Credit Repair. All rights reserved.</p>
        <p className={styles.footerDisclaimer}>
          Percision Credit Repair operates in full compliance with CROA and FCRA regulations.
          No fees charged until results are delivered.
        </p>
      </footer>
    </div>
  );
}
