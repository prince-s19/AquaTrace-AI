import type { Metadata } from "next";
import "leaflet/dist/leaflet.css";
import "./globals.css";
import { LanguageProvider } from "@/components/LanguageProvider";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { isDatasetStale } from "@/lib/format";
import {
  getLatestDatasetMonth,
  loadCurrentPointer,
  loadResultsDocument,
  loadWebConfig,
} from "@/lib/release";

export const metadata: Metadata = {
  title: "AquaTrace AI — Coastal risk map",
  description:
    "Relative coastal proxy screening scores across 24 Bay of Bengal sites with uncertainty intervals and evidence grades.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const results = loadResultsDocument();
  const pointer = loadCurrentPointer();
  const webCfg = loadWebConfig();
  const latestMonth = getLatestDatasetMonth(results);
  const { stale, ageDays } = isDatasetStale(
    latestMonth,
    webCfg.stale_after_days,
    pointer.promoted_at_utc,
  );

  return (
    <html lang="en">
      <body>
        <LanguageProvider>
          <SiteHeader
            freshnessLabel={results.data_freshness_label}
            releaseVersion={pointer.active_release_version}
            latestMonth={latestMonth}
            stale={stale}
            ageDays={ageDays}
          />
          <main id="main-content" className="container">
            {children}
          </main>
          <SiteFooter />
        </LanguageProvider>
      </body>
    </html>
  );
}
