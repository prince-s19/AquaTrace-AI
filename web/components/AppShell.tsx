"use client";

import { usePathname } from "next/navigation";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";

export function AppShell({
  children,
  hasRelease,
  freshnessLabel,
  releaseVersion,
  latestMonth,
  stale,
  ageDays,
}: {
  children: React.ReactNode;
  hasRelease: boolean;
  freshnessLabel: string;
  releaseVersion: string;
  latestMonth: string;
  stale: boolean;
  ageDays: number;
}) {
  const pathname = usePathname() || "/";
  const isLanding = pathname === "/";

  if (isLanding) {
    return (
      <div className="landing-shell">
        <a href="#main-content" className="skip-link no-print">
          Skip to main content
        </a>
        <main id="main-content">{children}</main>
      </div>
    );
  }

  return (
    <div className="m3-shell">
      <SiteHeader
        hasRelease={hasRelease}
        freshnessLabel={freshnessLabel}
        releaseVersion={releaseVersion}
        latestMonth={latestMonth}
        stale={stale}
        ageDays={ageDays}
      />
      <div className="m3-main-wrap">
        <main id="main-content">{children}</main>
        <SiteFooter />
      </div>
    </div>
  );
}
