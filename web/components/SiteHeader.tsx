"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useLanguage } from "@/components/LanguageProvider";

interface SiteHeaderProps {
  freshnessLabel: string;
  releaseVersion: string;
  latestMonth: string;
  stale: boolean;
  ageDays: number;
}

export function SiteHeader({
  freshnessLabel,
  releaseVersion,
  latestMonth,
  stale,
  ageDays,
}: SiteHeaderProps) {
  const pathname = usePathname() || "/";
  const { locale, t, toggleLocale } = useLanguage();

  const navItems = [
    { href: "/", label: t.navMap },
    { href: "/scenario/", label: t.navScenario },
    { href: "/methods/", label: t.navMethods },
    { href: "/downloads/", label: t.navDownloads },
    { href: "/status/", label: t.navStatus },
    { href: "/about/", label: t.navAbout },
  ];

  const isCurrent = (href: string): boolean => {
    if (href === "/") return pathname === "/";
    return pathname.startsWith(href.replace(/\/$/, ""));
  };

  return (
    <>
      <a href="#main-content" className="skip-link no-print">
        {t.skipLink}
      </a>
      <header className="site-header no-print">
        <div className="container header-inner">
          <Link href="/" className="brand-link">
            <span>AquaTrace AI</span>
            <span className="brand-sub">Ocean Edition</span>
          </Link>
          <nav className="main-nav" aria-label="Main navigation">
            {navItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className="nav-link"
                aria-current={isCurrent(item.href) ? "page" : undefined}
              >
                {item.label}
              </Link>
            ))}
            <button
              type="button"
              onClick={toggleLocale}
              className="btn-secondary"
              aria-label={t.switchAria}
              style={{ padding: "0.25rem 0.6rem", fontSize: "0.86rem" }}
            >
              {t.switchLabel}
            </button>
          </nav>
        </div>
        <div className="freshness-bar" role="region" aria-label="Dataset freshness">
          <div className="container freshness-inner">
            <span className="freshness-pill">{locale === "ta" ? t.freshnessLabel : freshnessLabel}</span>
            <span className="tabular">
              {t.latestComposite}: {latestMonth}
            </span>
            <span className="tabular">
              {t.releaseLabel}: {releaseVersion}
            </span>
            {stale && (
              <span className="stale-notice tabular">
                Archive snapshot ({ageDays} days since end of {latestMonth})
              </span>
            )}
          </div>
        </div>
      </header>
    </>
  );
}
