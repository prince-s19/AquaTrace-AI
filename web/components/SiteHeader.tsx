"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

interface SiteHeaderProps {
  freshnessLabel: string;
  releaseVersion: string;
  latestMonth: string;
  stale: boolean;
  ageDays: number;
}

const NAV_ITEMS = [
  { href: "/", label: "Coastal risk map" },
  { href: "/methods/", label: "Methods & limits" },
  { href: "/downloads/", label: "Downloads" },
  { href: "/status/", label: "Status" },
  { href: "/about/", label: "About" },
];

export function SiteHeader({
  freshnessLabel,
  releaseVersion,
  latestMonth,
  stale,
  ageDays,
}: SiteHeaderProps) {
  const pathname = usePathname() || "/";

  const isCurrent = (href: string): boolean => {
    if (href === "/") return pathname === "/";
    return pathname.startsWith(href.replace(/\/$/, ""));
  };

  return (
    <>
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>
      <header className="site-header">
        <div className="container header-inner">
          <Link href="/" className="brand-link">
            <span>AquaTrace AI</span>
            <span className="brand-sub">Ocean Edition</span>
          </Link>
          <nav className="main-nav" aria-label="Main navigation">
            {NAV_ITEMS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className="nav-link"
                aria-current={isCurrent(item.href) ? "page" : undefined}
              >
                {item.label}
              </Link>
            ))}
          </nav>
        </div>
        <div className="freshness-bar" role="region" aria-label="Dataset freshness">
          <div className="container freshness-inner">
            <span className="freshness-pill">{freshnessLabel}</span>
            <span className="tabular">Latest composite: {latestMonth}</span>
            <span className="tabular">Release: {releaseVersion}</span>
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
