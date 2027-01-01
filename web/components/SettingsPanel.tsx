"use client";

import Link from "next/link";
import { useLanguage } from "@/components/LanguageProvider";
import { useTheme } from "@/components/ThemeProvider";

export function SettingsPanel() {
  const { locale, setLocale, t } = useLanguage();
  const { theme, toggleTheme } = useTheme();

  function handleReset() {
    setLocale("en");
    if (theme !== "light") {
      toggleTheme();
    }
  }

  return (
    <>
      <section className="m3-page-hero">
        <span className="m3-pill-meta">{t.navSettings}</span>
        <h1>{t.settingsTitle}</h1>
        <p className="lead" style={{ marginBottom: 0 }}>
          {t.settingsLead}
        </p>
      </section>

      <div className="m3-card">
        <h2 style={{ marginTop: 0 }}>{t.settingsLanguageHeading}</h2>
        <p style={{ color: "var(--md-sys-color-on-surface-variant)" }}>
          {t.settingsLanguageBody}
        </p>
        <div
          role="group"
          aria-label={t.settingsLanguageHeading}
          style={{ display: "flex", flexWrap: "wrap", gap: "12px", marginTop: "14px" }}
        >
          <button
            type="button"
            className={locale === "en" ? "m3-cta-lg" : "m3-btn-outlined"}
            style={locale === "en" ? { minHeight: "48px", padding: "0 24px", fontSize: "0.95rem" } : { minHeight: "48px", padding: "0 24px" }}
            aria-pressed={locale === "en"}
            onClick={() => setLocale("en")}
          >
            English (Default)
          </button>
          <button
            type="button"
            className={locale === "ta" ? "m3-cta-lg" : "m3-btn-outlined"}
            style={locale === "ta" ? { minHeight: "48px", padding: "0 24px", fontSize: "0.95rem" } : { minHeight: "48px", padding: "0 24px" }}
            aria-pressed={locale === "ta"}
            onClick={() => setLocale("ta")}
          >
            தமிழ் (Optional)
          </button>
        </div>
        <p style={{ marginTop: "14px", marginBottom: 0, fontSize: "0.9rem", color: "var(--md-sys-color-on-surface-variant)" }}>
          {t.settingsPrivacyNote}
        </p>
      </div>

      <div className="m3-card">
        <h2 style={{ marginTop: 0 }}>{t.settingsAppearanceHeading}</h2>
        <p style={{ color: "var(--md-sys-color-on-surface-variant)" }}>
          {t.settingsAppearanceBody}
        </p>
        <div
          role="group"
          aria-label={t.settingsAppearanceHeading}
          style={{ display: "flex", flexWrap: "wrap", gap: "12px", marginTop: "14px" }}
        >
          <button
            type="button"
            className={theme === "light" ? "m3-cta-lg" : "m3-btn-outlined"}
            style={theme === "light" ? { minHeight: "48px", padding: "0 24px", fontSize: "0.95rem" } : { minHeight: "48px", padding: "0 24px" }}
            aria-pressed={theme === "light"}
            onClick={() => {
              if (theme !== "light") toggleTheme();
            }}
          >
            {t.themeToLight}
          </button>
          <button
            type="button"
            className={theme === "dark" ? "m3-cta-lg" : "m3-btn-outlined"}
            style={theme === "dark" ? { minHeight: "48px", padding: "0 24px", fontSize: "0.95rem" } : { minHeight: "48px", padding: "0 24px" }}
            aria-pressed={theme === "dark"}
            onClick={() => {
              if (theme !== "dark") toggleTheme();
            }}
          >
            {t.themeToDark}
          </button>
        </div>
      </div>

      <div style={{ display: "flex", flexWrap: "wrap", gap: "12px", alignItems: "center", marginTop: "16px" }}>
        <button type="button" className="m3-btn-outlined" onClick={handleReset}>
          {t.settingsResetLabel}
        </button>
        <Link href="/map/" className="m3-cta-tonal" style={{ minHeight: "44px", padding: "0 20px", fontSize: "0.9rem" }}>
          {t.backToMap}
        </Link>
      </div>
    </>
  );
}
