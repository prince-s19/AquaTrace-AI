"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useLanguage } from "@/components/LanguageProvider";
import { useTheme } from "@/components/ThemeProvider";

interface NavIconProps {
  kind: "map" | "scenario" | "methods" | "downloads" | "status" | "about";
}

function NavIcon({ kind }: NavIconProps) {
  const common = {
    width: 22,
    height: 22,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.9,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true,
  };
  if (kind === "map") {
    return (
      <svg {...common}>
        <polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21" />
        <line x1="9" y1="3" x2="9" y2="18" />
        <line x1="15" y1="6" x2="15" y2="21" />
      </svg>
    );
  }
  if (kind === "scenario") {
    return (
      <svg {...common}>
        <line x1="4" y1="21" x2="4" y2="14" />
        <line x1="4" y1="10" x2="4" y2="3" />
        <line x1="12" y1="21" x2="12" y2="12" />
        <line x1="12" y1="8" x2="12" y2="3" />
        <line x1="20" y1="21" x2="20" y2="16" />
        <line x1="20" y1="12" x2="20" y2="3" />
        <line x1="2" y1="14" x2="6" y2="14" />
        <line x1="10" y1="8" x2="14" y2="8" />
        <line x1="18" y1="16" x2="22" y2="16" />
      </svg>
    );
  }
  if (kind === "methods") {
    return (
      <svg {...common}>
        <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
        <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
      </svg>
    );
  }
  if (kind === "downloads") {
    return (
      <svg {...common}>
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
        <polyline points="7 10 12 15 17 10" />
        <line x1="12" y1="15" x2="12" y2="3" />
      </svg>
    );
  }
  if (kind === "status") {
    return (
      <svg {...common}>
        <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
      </svg>
    );
  }
  return (
    <svg {...common}>
      <circle cx="12" cy="12" r="9" />
      <line x1="12" y1="16" x2="12" y2="12" />
      <line x1="12" y1="8" x2="12.01" y2="8" />
    </svg>
  );
}

export function SiteHeader({
  hasRelease,
  freshnessLabel,
  releaseVersion,
  latestMonth,
  stale,
  ageDays,
}: {
  hasRelease: boolean;
  freshnessLabel: string;
  releaseVersion: string;
  latestMonth: string;
  stale: boolean;
  ageDays: number;
}) {
  const pathname = usePathname() || "/";
  const { locale, t } = useLanguage();
  const { theme, toggleTheme } = useTheme();

  const navItems: { href: string; label: string; shortLabel: string; icon: NavIconProps["kind"] }[] = [
    { href: "/map/", label: t.navMap, shortLabel: locale === "ta" ? "வரைபடம்" : "Map", icon: "map" },
    { href: "/scenario/", label: t.navScenario, shortLabel: locale === "ta" ? "ஆய்வு" : "Scenario", icon: "scenario" },
    { href: "/methods/", label: t.navMethods, shortLabel: locale === "ta" ? "முறைகள்" : "Methods", icon: "methods" },
    { href: "/downloads/", label: t.navDownloads, shortLabel: locale === "ta" ? "தரவு" : "Data", icon: "downloads" },
    { href: "/status/", label: t.navStatus, shortLabel: locale === "ta" ? "நிலை" : "Status", icon: "status" },
    { href: "/about/", label: t.navAbout, shortLabel: locale === "ta" ? "பற்றி" : "About", icon: "about" },
  ];

  const isCurrent = (href: string): boolean => {
    if (href === "/map/") return pathname.startsWith("/map") || pathname.startsWith("/sites");
    if (href === "/") return pathname === "/";
    return pathname.startsWith(href.replace(/\/$/, ""));
  };

  return (
    <>
      <a href="#main-content" className="skip-link no-print">
        {t.skipLink}
      </a>

      {/* Desktop Left Navigation Rail (Exact m3.material.io anatomy!) */}
      <aside className="m3-rail no-print" aria-label="Primary navigation rail">
        <div className="m3-rail-top">
          <Link href="/" className="m3-rail-fab" aria-label="AquaTrace AI home">
            <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M2 12c2.5-3.5 5-3.5 7.5 0s5 3.5 7.5 0c1.3-1.8 2.6-2.5 5-2" />
              <path d="M2 17c2.5-3.5 5-3.5 7.5 0s5 3.5 7.5 0c1.3-1.8 2.6-2.5 5-2" />
            </svg>
          </Link>

          <nav className="m3-rail-nav" aria-label="Main navigation">
            {navItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className="m3-rail-item"
                aria-current={isCurrent(item.href) ? "page" : undefined}
              >
                <span className="m3-rail-pill">
                  <NavIcon kind={item.icon} />
                </span>
                <span>{item.shortLabel}</span>
              </Link>
            ))}
          </nav>
        </div>

        <div className="m3-rail-bottom">
          <button
            type="button"
            className="m3-circle-btn"
            onClick={toggleTheme}
            title={theme === "light" ? t.themeToDark : t.themeToLight}
            aria-label={theme === "light" ? t.themeToDark : t.themeToLight}
          >
            {theme === "light" ? (
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
              </svg>
            ) : (
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <circle cx="12" cy="12" r="5" />
                <line x1="12" y1="1" x2="12" y2="3" />
                <line x1="12" y1="21" x2="12" y2="23" />
                <line x1="4.22" y1="4.22" x2="5.64" y2="5.64" />
                <line x1="18.36" y1="18.36" x2="19.78" y2="19.78" />
                <line x1="1" y1="12" x2="3" y2="12" />
                <line x1="21" y1="12" x2="23" y2="12" />
              </svg>
            )}
          </button>
          <Link
            href="/settings/"
            className="m3-circle-btn"
            aria-label={t.navSettings}
            title={t.navSettings}
            aria-current={isCurrent("/settings/") ? "page" : undefined}
            style={{ textDecoration: "none" }}
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <circle cx="12" cy="12" r="3" />
              <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.01a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.01a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
            </svg>
          </Link>
        </div>
      </aside>

      {/* Mobile Compact Header + Bottom Navigation Bar */}
      <div className="m3-mobile-topbar no-print">
        <Link href="/" style={{ fontWeight: 700, fontSize: "1.05rem", color: "var(--md-sys-color-on-surface)", textDecoration: "none" }}>
          AquaTrace AI
        </Link>
        <div style={{ display: "inline-flex", gap: "8px", alignItems: "center" }}>
          <button type="button" className="m3-btn-outlined" onClick={toggleTheme} style={{ minHeight: "34px", padding: "0 12px", fontSize: "0.8rem" }}>
            {theme === "light" ? t.themeToDark : t.themeToLight}
          </button>
          <Link
            href="/settings/"
            className="m3-circle-btn"
            aria-label={t.navSettings}
            title={t.navSettings}
            style={{ width: "34px", height: "34px", textDecoration: "none" }}
          >
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <circle cx="12" cy="12" r="3" />
              <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.01a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.01a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
            </svg>
          </Link>
        </div>
      </div>

      <nav className="m3-mobile-bar no-print" aria-label="Mobile navigation">
        {navItems.slice(0, 5).map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="m3-mobile-tab"
            aria-current={isCurrent(item.href) ? "page" : undefined}
          >
            <span className="m3-rail-pill" style={{ width: "44px", height: "28px" }}>
              <NavIcon kind={item.icon} />
            </span>
            <span>{item.shortLabel}</span>
          </Link>
        ))}
      </nav>

      {/* Hidden semantic freshness metadata hook kept accessible via strip component */}
      <div className="sr-only" role="region" aria-label="Dataset freshness">
        {locale === "ta" ? t.freshnessLabel : freshnessLabel}
        {hasRelease ? ` · ${t.latestComposite}: ${latestMonth} · ${t.releaseLabel}: ${releaseVersion}` : ` · ${t.noRelease}`}
        {stale ? ` · ${t.archiveSnapshot} (${ageDays} ${t.daysSince} ${latestMonth})` : ""}
      </div>
    </>
  );
}
