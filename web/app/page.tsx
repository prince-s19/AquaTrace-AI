import "./landing.css";
import { LandingPage } from "@/components/LandingPage";
import {
  getLatestDatasetMonth,
  loadCurrentPointer,
  loadResultsDocument,
  loadSitesGeoJson,
} from "@/lib/release";

const STRATUM_ORDER: { key: string; label: string; accent?: boolean }[] = [
  { key: "large_river_mouth", label: "Large river mouths" },
  { key: "estuary_or_creek", label: "Estuaries & lagoon" },
  { key: "mangrove_coast", label: "Mangrove coast" },
  { key: "urban_open_coast", label: "Urban open coast", accent: true },
  { key: "rural_open_coast", label: "Rural open coast" },
];

export default function RootLandingPage() {
  const results = loadResultsDocument();
  const pointer = loadCurrentPointer();
  const sitesGeoJson = loadSitesGeoJson();
  const latestMonth = getLatestDatasetMonth(results);
  const hasRelease = results.records.length > 0 && sitesGeoJson.features.length > 0;
  const rawCoverage = hasRelease ? results.records[0]?.coverage : null;
  const coveragePct =
    rawCoverage === null || rawCoverage === undefined
      ? null
      : rawCoverage <= 1
        ? Math.round(rawCoverage * 100)
        : Math.round(rawCoverage);
  const fieldCount = hasRelease
    ? results.records.filter((r) => r.target_level >= 1).length
    : 0;

  const counts = new Map<string, number>();
  for (const f of sitesGeoJson.features) {
    const key = f.properties.stratum;
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  const stratumCounts = STRATUM_ORDER.map((s) => ({
    label: s.label,
    count: counts.get(s.key) ?? 0,
    accent: s.accent,
  })).filter((s) => s.count > 0);

  return (
    <LandingPage
      data={{
        hasRelease,
        releaseVersion: pointer.active_release_version,
        latestMonth: latestMonth ?? "",
        freshnessLabel: results.data_freshness_label,
        siteCount: sitesGeoJson.features.length,
        recordCount: results.records.length,
        coveragePct,
        fieldCount,
        stratumCounts,
      }}
    />
  );
}
