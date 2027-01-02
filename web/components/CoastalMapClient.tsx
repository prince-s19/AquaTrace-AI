"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { CompareSitesDrawer } from "@/components/CompareSitesDrawer";
import { useLanguage } from "@/components/LanguageProvider";
import { CategoryBadge, GradeBadge } from "@/components/RiskBadge";
import { useScreenContextStore } from "@/components/ScreenContextProvider";
import {
  CATEGORY_STYLES,
  formatCloudPct,
  formatInterval,
  formatScore,
} from "@/lib/format";
import type {
  EvidenceGrade,
  ResultRecord,
  ResultsDocument,
  RiskCategory,
  SitesGeoJson,
  WebConfig,
} from "@/lib/types";

const CoastalMapCanvas = dynamic(() => import("@/components/CoastalMapCanvas"), {
  ssr: false,
  loading: () => (
    <div
      className="skeleton"
      style={{
        height: "100%",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        color: "var(--md-sys-color-on-surface)",
        fontWeight: 600,
      }}
    >
      Loading Coastal risk map…
    </div>
  ),
});

interface CoastalMapClientProps {
  sitesGeoJson: SitesGeoJson;
  months: string[];
  webConfig: WebConfig;
}

export function CoastalMapClient({
  sitesGeoJson,
  months,
  webConfig,
}: CoastalMapClientProps) {
  const { t } = useLanguage();
  const { setOverlay, clearOverlay } = useScreenContextStore();
  const defaultMonth = months[months.length - 1] ?? "";
  const [selectedMonth, setSelectedMonth] = useState<string>(defaultMonth);
  const [stratumFilter, setStratumFilter] = useState<string>("all");
  const [categoryFilter, setCategoryFilter] = useState<string>("all");
  const [gradeFilter, setGradeFilter] = useState<string>("all");
  const [showSites, setShowSites] = useState<boolean>(true);
  const [showSurface, setShowSurface] = useState<boolean>(false);
  const [selectedSiteId, setSelectedSiteId] = useState<string>(
    sitesGeoJson.features[0]?.properties.site_id ?? "",
  );
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [records, setRecords] = useState<ResultRecord[] | null>(null);
  const [fetchError, setFetchError] = useState<boolean>(false);

  // Fetch static verified release JSON (keeps `/` HTML <= 120 KiB!)
  useEffect(() => {
    let active = true;
    fetch("/release/results.json")
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<ResultsDocument>;
      })
      .then((doc) => {
        if (active) setRecords(doc.records);
      })
      .catch(() => {
        if (active) setFetchError(true);
      });
    return () => {
      active = false;
    };
  }, []);

  const monthIdx = Math.max(0, months.indexOf(selectedMonth));

  const recordsBySite = useMemo(() => {
    const map = new Map<string, ResultRecord>();
    if (!records || !selectedMonth) return map;
    for (const rec of records) {
      if (rec.date === selectedMonth) {
        map.set(rec.site_id, rec);
      }
    }
    return map;
  }, [records, selectedMonth]);

  const strata = useMemo(
    () => Array.from(new Set(sitesGeoJson.features.map((f) => f.properties.stratum))).sort(),
    [sitesGeoJson.features],
  );

  const stratumLabel = (key: string): string => {
    const map: Record<string, string> = {
      large_river_mouth: t.stratumLargeRiver,
      estuary: t.stratumEstuary,
      mangrove: t.stratumMangrove,
      urban_open_coast: t.stratumUrban,
      rural_open_coast: t.stratumRural,
    };
    return map[key] ?? key;
  };

  const bandLabel = (key: RiskCategory): string => {
    const map: Record<RiskCategory, string> = {
      CRITICAL: t.bandCritical,
      "VERY HIGH": t.bandVeryHigh,
      HIGH: t.bandHigh,
      MODERATE: t.bandModerate,
      UNSCORED: t.bandUnscored,
    };
    return map[key];
  };

  const filteredFeatures = useMemo(() => {
    return sitesGeoJson.features.filter((feat) => {
      if (stratumFilter !== "all" && feat.properties.stratum !== stratumFilter) return false;
      const rec = recordsBySite.get(feat.properties.site_id);
      const cat = rec?.category ?? feat.properties.category ?? "UNSCORED";
      const grade = rec?.evidence_grade ?? feat.properties.evidence_grade;
      if (categoryFilter !== "all" && cat !== categoryFilter) return false;
      if (gradeFilter !== "all" && grade !== gradeFilter) return false;
      return true;
    });
  }, [sitesGeoJson.features, stratumFilter, categoryFilter, gradeFilter, recordsBySite]);

  const selectedFeature =
    sitesGeoJson.features.find((f) => f.properties.site_id === selectedSiteId) ??
    filteredFeatures[0] ??
    null;
  const selectedRec = selectedFeature
    ? recordsBySite.get(selectedFeature.properties.site_id)
    : undefined;

  useEffect(() => {
    setOverlay({
      siteId: selectedFeature?.properties.site_id,
      selectedMonth,
      stratumFilter,
      categoryFilter,
      gradeFilter,
      visibleSiteCount: filteredFeatures.length,
      totalSiteCount: sitesGeoJson.features.length,
      compareSiteIds: compareIds,
      interpolatedPreviewOn: showSurface,
    });
  }, [
    setOverlay,
    selectedFeature?.properties.site_id,
    selectedMonth,
    stratumFilter,
    categoryFilter,
    gradeFilter,
    filteredFeatures.length,
    sitesGeoJson.features.length,
    compareIds,
    showSurface,
  ]);

  useEffect(() => () => clearOverlay(), [clearOverlay]);

  const hasFilters = stratumFilter !== "all" || categoryFilter !== "all" || gradeFilter !== "all";
  const isBoundaryLagMonth = selectedMonth === "2025-01" || selectedMonth === "2025-02";

  function resetFilters() {
    setStratumFilter("all");
    setCategoryFilter("all");
    setGradeFilter("all");
  }

  function toggleCompare(siteId: string) {
    setCompareIds((prev) => {
      if (prev.includes(siteId)) return prev.filter((id) => id !== siteId);
      return prev.length >= 2 ? [prev[1], siteId] : [...prev, siteId];
    });
  }

  const compareA = compareIds[0]
    ? sitesGeoJson.features.find((f) => f.properties.site_id === compareIds[0])
    : undefined;
  const compareB = compareIds[1]
    ? sitesGeoJson.features.find((f) => f.properties.site_id === compareIds[1])
    : undefined;

  // Build snapshot fallback from GeoJSON properties while static results.json finishes loading
  const displayScore = selectedRec ? selectedRec.score : selectedFeature?.properties.score ?? null;
  const displayLow = selectedRec ? selectedRec.interval_low : selectedFeature?.properties.interval_low ?? null;
  const displayHigh = selectedRec ? selectedRec.interval_high : selectedFeature?.properties.interval_high ?? null;
  const displayCat: RiskCategory = selectedRec?.category ?? selectedFeature?.properties.category ?? "UNSCORED";
  const displayGrade: EvidenceGrade = selectedRec?.evidence_grade ?? selectedFeature?.properties.evidence_grade ?? "B";
  const displayReason = selectedRec?.evidence_reason ?? selectedFeature?.properties.evidence_reason ?? "";

  return (
    <div>
      {fetchError && (
        <div className="notice-box notice-box-error" role="alert">
          <strong>{t.errorTitle}:</strong> {t.errorBody}
        </div>
      )}

      <section className="control-strip" aria-label="Map filters and month selector">
        <div className="field">
          <label htmlFor="month-slider">
            {t.monthLabel}: <span className="tabular">{selectedMonth || "—"}</span>
          </label>
          <input
            id="month-slider"
            className="m3-slider"
            type="range"
            min={0}
            max={Math.max(0, months.length - 1)}
            value={monthIdx}
            onChange={(e) => setSelectedMonth(months[Number(e.target.value)] ?? defaultMonth)}
            aria-valuetext={`${selectedMonth}${isBoundaryLagMonth ? " (unscored boundary lag)" : ""}`}
          />
        </div>

        <div className="field">
          <label htmlFor="stratum-filter">{t.stratumLabel}</label>
          <select
            id="stratum-filter"
            value={stratumFilter}
            onChange={(e) => setStratumFilter(e.target.value)}
          >
            <option value="all">
              {t.allStrata} ({sitesGeoJson.features.length})
            </option>
            {strata.map((s) => (
              <option key={s} value={s}>
                {stratumLabel(s)}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="category-filter">{t.bandLabel}</label>
          <select
            id="category-filter"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
          >
            <option value="all">{t.allBands}</option>
            {(["CRITICAL", "VERY HIGH", "HIGH", "MODERATE", "UNSCORED"] as RiskCategory[]).map(
              (c) => (
                <option key={c} value={c}>
                  {CATEGORY_STYLES[c].symbol} {bandLabel(c)}
                </option>
              ),
            )}
          </select>
        </div>

        <div className="field">
          <label htmlFor="grade-filter">{t.gradeLabel}</label>
          <select
            id="grade-filter"
            value={gradeFilter}
            onChange={(e) => setGradeFilter(e.target.value)}
          >
            <option value="all">{t.allGrades}</option>
            {(["A", "B", "C"] as EvidenceGrade[]).map((g) => (
              <option key={g} value={g}>
                Grade {g}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="checkbox-field" htmlFor="toggle-sites">
            <input
              id="toggle-sites"
              type="checkbox"
              checked={showSites}
              onChange={(e) => setShowSites(e.target.checked)}
            />
            {t.showMarkers}
          </label>
          <label className="checkbox-field" htmlFor="toggle-surface">
            <input
              id="toggle-surface"
              type="checkbox"
              checked={showSurface}
              onChange={(e) => setShowSurface(e.target.checked)}
            />
            {t.interpolatedPreview}
          </label>
        </div>
      </section>

      {hasFilters && (
        <div className="chip-row" role="region" aria-label="Active filters">
          {stratumFilter !== "all" && <span className="m3-chip">{stratumLabel(stratumFilter)}</span>}
          {categoryFilter !== "all" && (
            <span className="m3-chip">{bandLabel(categoryFilter as RiskCategory)}</span>
          )}
          {gradeFilter !== "all" && <span className="m3-chip">Grade {gradeFilter}</span>}
          <button type="button" className="m3-btn-outlined" onClick={resetFilters}>
            {t.resetFilters}
          </button>
        </div>
      )}

      {isBoundaryLagMonth && (
        <div className="notice-box notice-box-warn" role="status">
          <strong>{selectedMonth}</strong> {t.unscoredLagNotice}
        </div>
      )}

      {showSurface && (
        <div className="notice-box notice-box-warn" role="status">
          <strong>{webConfig.interpolated_surface_label}</strong> {t.interpolatedWarn}
        </div>
      )}

      <div className="map-grid">
        <div className="map-panel">
          <div className="map-frame">
            <CoastalMapCanvas
              features={filteredFeatures}
              recordsBySite={recordsBySite}
              selectedSiteId={selectedFeature?.properties.site_id ?? null}
              onSelectSite={setSelectedSiteId}
              showSites={showSites}
              showSurface={showSurface}
              webConfig={webConfig}
            />
          </div>
          <div className="legend-bar" aria-label="Map marker legend">
            {(["CRITICAL", "VERY HIGH", "HIGH", "MODERATE", "UNSCORED"] as RiskCategory[]).map(
              (c) => (
                <span key={c} className="legend-item">
                  <span style={{ color: CATEGORY_STYLES[c].color, fontWeight: 700 }} aria-hidden="true">
                    {CATEGORY_STYLES[c].symbol}
                  </span>
                  <span>{bandLabel(c)}</span>
                </span>
              ),
            )}
            <span className="legend-item">{t.ringLegend}</span>
          </div>
        </div>

        <aside className="side-panel" aria-live="polite" aria-label="Selected site summary">
          {selectedFeature ? (
            <>
              <h2>{selectedFeature.properties.name}</h2>
              <p style={{ color: "var(--md-sys-color-on-surface-variant)", fontSize: "0.88rem", marginBottom: "0.75rem" }}>
                {stratumLabel(selectedFeature.properties.stratum)} ·{" "}
                <span className="tabular">{selectedMonth}</span>
              </p>

              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem", marginBottom: "0.8rem" }}>
                <CategoryBadge category={displayCat} />
                <GradeBadge grade={displayGrade} />
              </div>

              <p style={{ fontSize: "0.88rem", marginBottom: "0.7rem" }}>
                <strong>{t.evidenceReasonLabel}:</strong> {displayReason}
              </p>

              <ul className="kv-list">
                <li className="kv-row">
                  <span className="kv-label">{t.proxyScoreLabel}</span>
                  <span className="kv-val tabular">{formatScore(displayScore)}</span>
                </li>
                <li className="kv-row">
                  <span className="kv-label">{t.intervalLabel}</span>
                  <span className="kv-val tabular">{formatInterval(displayLow, displayHigh)}</span>
                </li>
                <li className="kv-row">
                  <span className="kv-label">{t.scenesUsedLabel}</span>
                  <span className="kv-val tabular">{selectedRec?.scene_count ?? "—"}</span>
                </li>
                <li className="kv-row">
                  <span className="kv-label">{t.cloudFractionLabel}</span>
                  <span className="kv-val tabular">
                    {selectedRec?.cloud_fraction === null || selectedRec?.cloud_fraction === undefined
                      ? t.noClearScene
                      : formatCloudPct(selectedRec.cloud_fraction)}
                  </span>
                </li>
                <li className="kv-row">
                  <span className="kv-label">{t.dischargeSourceLabel}</span>
                  <span className="kv-val">
                    {selectedRec?.discharge_source === "glofas_ewds_v4_0"
                      ? "GloFAS v4.0"
                      : selectedRec?.discharge_source ?? "—"}
                  </span>
                </li>
              </ul>

              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                <Link
                  href={`/sites/${selectedFeature.properties.site_id}/`}
                  className="m3-btn-filled"
                >
                  {t.openFullRecord}
                </Link>
                <button
                  type="button"
                  className="m3-btn-outlined"
                  onClick={() => toggleCompare(selectedFeature.properties.site_id)}
                >
                  {compareIds.includes(selectedFeature.properties.site_id)
                    ? t.compareRemove
                    : t.compareAdd}
                </button>
              </div>
            </>
          ) : (
            <div>
              <h2>{t.emptyFilterTitle}</h2>
              <p>{t.emptyFilterBody}</p>
              <button type="button" className="m3-btn-filled" onClick={resetFilters}>
                {t.resetFilters}
              </button>
            </div>
          )}
        </aside>
      </div>

      {compareA && compareB && (
        <CompareSitesDrawer
          siteA={compareA}
          siteB={compareB}
          recA={recordsBySite.get(compareA.properties.site_id)}
          recB={recordsBySite.get(compareB.properties.site_id)}
          onClose={() => setCompareIds([])}
        />
      )}

      <section aria-labelledby="sites-table-heading" style={{ marginTop: "1.75rem" }}>
        <h2 id="sites-table-heading">
          {t.tableHeading} ({filteredFeatures.length} of {sitesGeoJson.features.length} sites)
        </h2>
        <p style={{ fontSize: "0.9rem", color: "var(--md-sys-color-on-surface-variant)" }}>
          {t.tableSubtitle}
        </p>
        <div
          className="table-wrap"
          tabIndex={0}
          role="region"
          aria-label={t.tableHeading}
        >
          <table>
            <caption>
              {t.tableHeading} — {selectedMonth}
            </caption>
            <thead>
              <tr>
                <th scope="col">{t.tableColSite}</th>
                <th scope="col">{t.tableColStratum}</th>
                <th scope="col">{t.tableColScore}</th>
                <th scope="col">{t.tableColInterval}</th>
                <th scope="col">{t.tableColBand}</th>
                <th scope="col">{t.tableColGrade}</th>
              </tr>
            </thead>
            <tbody>
              {filteredFeatures.length === 0 ? (
                <tr>
                  <td colSpan={6}>
                    <strong>{t.emptyFilterTitle}</strong> — {t.emptyFilterBody}{" "}
                    <button type="button" className="m3-btn-outlined" onClick={resetFilters}>
                      {t.resetFilters}
                    </button>
                  </td>
                </tr>
              ) : (
                filteredFeatures.map((feat) => {
                  const id = feat.properties.site_id;
                  const rec = recordsBySite.get(id);
                  const selected = id === selectedFeature?.properties.site_id;
                  return (
                    <tr key={id} className={selected ? "row-selected" : undefined}>
                      <td>
                        <button
                          type="button"
                          onClick={() => setSelectedSiteId(id)}
                          style={{
                            background: "none",
                            border: "none",
                            padding: 0,
                            color: "var(--md-sys-color-primary)",
                            fontWeight: 600,
                            textDecoration: "underline",
                            cursor: "pointer",
                            textAlign: "left",
                            font: "inherit",
                          }}
                        >
                          {feat.properties.name}
                        </button>{" "}
                        <span style={{ fontSize: "0.84rem" }}>
                          (<Link href={`/sites/${id}/`}>{t.viewRecord}</Link>)
                        </span>
                      </td>
                      <td>{stratumLabel(feat.properties.stratum)}</td>
                      <td className="tabular">{formatScore(rec ? rec.score : feat.properties.score)}</td>
                      <td className="tabular">
                        {formatInterval(
                          rec ? rec.interval_low : feat.properties.interval_low,
                          rec ? rec.interval_high : feat.properties.interval_high,
                        )}
                      </td>
                      <td>
                        <CategoryBadge category={rec?.category ?? feat.properties.category ?? "UNSCORED"} />
                      </td>
                      <td>
                        <GradeBadge grade={rec?.evidence_grade ?? feat.properties.evidence_grade} />{" "}
                        <span style={{ fontSize: "0.85rem", color: "var(--md-sys-color-on-surface-variant)" }}>
                          {rec?.evidence_reason ?? feat.properties.evidence_reason}
                        </span>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
