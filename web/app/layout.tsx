import type { Metadata } from "next";
import "@fontsource/inter/400.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "@fontsource/noto-sans-tamil/400.css";
import "@fontsource/noto-sans-tamil/600.css";
import "@fontsource/noto-sans-tamil/700.css";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/jetbrains-mono/600.css";
import "leaflet/dist/leaflet.css";
import "./globals.css";
import { LanguageProvider } from "@/components/LanguageProvider";
import { M3Registry } from "@/components/m3/M3Registry";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { ThemeProvider } from "@/components/ThemeProvider";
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
    "Material Design 3 interface presenting relative coastal proxy screening scores across 24 Bay of Bengal sites with uncertainty intervals and evidence grades.",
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
  const hasRelease = Boolean(pointer.active_release_version && latestMonth);
  const { stale, ageDays } = latestMonth
    ? isDatasetStale(latestMonth, webCfg.stale_after_days, pointer.promoted_at_utc)
    : { stale: false, ageDays: 0 };

  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <ThemeProvider>
          <LanguageProvider>
            <M3Registry />
            <div className="m3-shell">
              <SiteHeader
                hasRelease={hasRelease}
                freshnessLabel={results.data_freshness_label}
                releaseVersion={pointer.active_release_version}
                latestMonth={latestMonth ?? ""}
                stale={stale}
                ageDays={ageDays}
              />
              <div className="m3-main-wrap">
                <main id="main-content">{children}</main>
                <SiteFooter />
              </div>
            </div>
          </LanguageProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
