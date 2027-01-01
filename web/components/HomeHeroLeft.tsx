"use client";

import Link from "next/link";
import { useLanguage } from "@/components/LanguageProvider";

export function HomeHeroLeft({
  hasRelease,
  freshnessLabel,
  releaseVersion,
  latestMonth,
  stale,
  ageDays,
  siteCount,
  recordCount,
  coveragePct,
  fieldCount,
  cutpoints,
}: {
  hasRelease: boolean;
  freshnessLabel: string;
  releaseVersion: string;
  latestMonth: string;
  stale: boolean;
  ageDays: number;
  siteCount: number;
  recordCount: number;
  coveragePct: number | null;
  fieldCount: number;
  cutpoints?: { p25: number; p50: number; p75: number };
}) {
  const { locale, t } = useLanguage();

  return (
    <section className="m3-hero-grid" aria-label="AquaTrace AI overview">
      <div className="m3-hero-left">
        <h1 className="m3-hero-title">{t.homeTitle}</h1>
        <p className="m3-hero-copy">{t.homeShows}</p>
        <p className="m3-hero-limit">{t.homeCannotShow}</p>
        <div className="m3-hero-actions">
          <a href="#coastal-map-workspace" className="m3-cta-lg">
            {locale === "ta" ? "வரைபடத்தைத் திற" : "Explore map"}
          </a>
          <Link href="/methods/" className="m3-cta-tonal">
            {t.navMethods}
          </Link>
        </div>
      </div>

      <div className="m3-hero-right" style={{ padding: "clamp(24px, 3vw, 38px)", display: "flex", flexDirection: "column", justifyContent: "space-between", color: "var(--md-sys-color-on-primary-container)" }}>
        <div>
          <span className="m3-pill-meta" style={{ background: "var(--md-sys-color-surface-container-lowest)", marginBottom: "18px" }}>
            {locale === "ta" ? t.freshnessLabel : freshnessLabel}
          </span>
          <div style={{ fontSize: "clamp(2rem, 3.6vw, 3.1rem)", fontWeight: 500, lineHeight: 1.08, letterSpacing: "-0.025em" }}>
            {hasRelease ? siteCount : "—"} {locale === "ta" ? "கடலோரப் பகுதிகள்" : "coastal zones"}
          </div>
          <p style={{ marginTop: "10px", fontSize: "1rem", color: "var(--md-sys-color-on-primary-container)", opacity: 0.9 }}>
            {hasRelease
              ? locale === "ta"
                ? `சமீபத்திய மாதம் ${latestMonth} · வெளியீடு ${releaseVersion}`
                : `Latest composite ${latestMonth} · Release ${releaseVersion}`
              : t.noRelease}
          </p>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))", gap: "10px", marginTop: "24px" }}>
          <div style={{ background: "var(--md-sys-color-surface-container-lowest)", color: "var(--md-sys-color-on-surface)", borderRadius: "20px", padding: "16px" }}>
            <div style={{ fontSize: "0.78rem", color: "var(--md-sys-color-on-surface-variant)" }}>
              {locale === "ta" ? "பதிவுகள்" : "Records"}
            </div>
            <div className="tabular" style={{ fontSize: "1.6rem", fontWeight: 600 }}>
              {hasRelease ? recordCount : "—"}
            </div>
          </div>
          <div style={{ background: "var(--md-sys-color-surface-container-lowest)", color: "var(--md-sys-color-on-surface)", borderRadius: "20px", padding: "16px" }}>
            <div style={{ fontSize: "0.78rem", color: "var(--md-sys-color-on-surface-variant)" }}>
              {locale === "ta" ? "இடைவெளி" : "Interval"}
            </div>
            <div className="tabular" style={{ fontSize: "1.6rem", fontWeight: 600 }}>
              {hasRelease && coveragePct !== null ? `${coveragePct}%` : "—"}
            </div>
          </div>
          <div style={{ background: "var(--md-sys-color-surface-container-lowest)", color: "var(--md-sys-color-on-surface)", borderRadius: "20px", padding: "16px" }}>
            <div style={{ fontSize: "0.78rem", color: "var(--md-sys-color-on-surface-variant)" }}>
              {locale === "ta" ? "களத் தரவு" : "Field data"}
            </div>
            <div className="tabular" style={{ fontSize: "1.6rem", fontWeight: 600 }}>
              {hasRelease ? fieldCount : "—"}
            </div>
          </div>
        </div>

        {cutpoints && (
          <div style={{ display: "flex", flexWrap: "wrap", gap: "8px", marginTop: "16px", alignItems: "center" }}>
            <span className="m3-pill-meta tabular" style={{ background: "var(--md-sys-color-surface-container-lowest)" }}>
              p25: {cutpoints.p25.toFixed(3)} · p50: {cutpoints.p50.toFixed(3)} · p75: {cutpoints.p75.toFixed(3)}
            </span>
            {stale && (
              <span className="stale-chip tabular">
                {locale === "ta"
                  ? `${t.archiveSnapshot} (${latestMonth} — ${ageDays} ${t.daysSince})`
                  : `${t.archiveSnapshot} (${ageDays} ${t.daysSince} ${latestMonth})`}
              </span>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
