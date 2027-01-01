import { CoastalMapClient } from "@/components/CoastalMapClient";
import { HomeHeroLeft } from "@/components/HomeHeroLeft";
import { PipelineStages } from "@/components/PipelineStages";
import { isDatasetStale } from "@/lib/format";
import {
  getLatestDatasetMonth,
  getSortedMonths,
  loadCurrentPointer,
  loadResultsDocument,
  loadSitesGeoJson,
  loadWebConfig,
} from "@/lib/release";

export default function HomePage() {
  const results = loadResultsDocument();
  const pointer = loadCurrentPointer();
  const sitesGeoJson = loadSitesGeoJson();
  const months = getSortedMonths(results);
  const latestMonth = getLatestDatasetMonth(results);
  const webConfig = loadWebConfig();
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
  const { stale, ageDays } = latestMonth
    ? isDatasetStale(latestMonth, webConfig.stale_after_days, pointer.promoted_at_utc)
    : { stale: false, ageDays: 0 };

  return (
    <>
      <HomeHeroLeft
        hasRelease={hasRelease}
        freshnessLabel={results.data_freshness_label}
        releaseVersion={pointer.active_release_version}
        latestMonth={latestMonth ?? ""}
        stale={stale}
        ageDays={ageDays}
        siteCount={sitesGeoJson.features.length}
        recordCount={results.records.length}
        coveragePct={coveragePct}
        fieldCount={fieldCount}
        cutpoints={hasRelease ? results.category_cutpoints : undefined}
      />

      {hasRelease ? (
        <div id="coastal-map-workspace" style={{ scrollMarginTop: "20px" }}>
          <CoastalMapClient
            sitesGeoJson={sitesGeoJson}
            months={months}
            webConfig={webConfig}
          />
        </div>
      ) : (
        <div className="m3-card">
          <p className="lead" style={{ marginBottom: 0 }}>
            No verified release is currently loaded. Below is the eleven-stage method diagram (not
            measured data).
          </p>
        </div>
      )}

      <PipelineStages fallbackLabel={!hasRelease} />
    </>
  );
}
