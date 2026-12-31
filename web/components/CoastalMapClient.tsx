"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useMemo, useState } from "react";
import { CategoryBadge, GradeBadge } from "@/components/RiskBadge";
import {
  CATEGORY_STYLES,
  STRATUM_LABELS,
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
      style={{
        height: "100%",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        background: "#d8e6ec",
        color: "#0c2230",
        fontWeight: 600,
      }}
    >
      Loading Coastal risk map…
    </div>
  ),
});

interface CoastalMapClientProps {
  results: ResultsDocument;
  sitesGeoJson: SitesGeoJson;
  months: string[];
  webConfig: WebConfig;
}

export function CoastalMapClient({
  results,
  sitesGeoJson,
  months,
  webConfig,
}: CoastalMapClientProps) {
  const defaultMonth = months[months.length - 1] ?? "2025-12";
  const [selectedMonth, setSelectedMonth] = useState<string>(defaultMonth);
  const [stratumFilter, setStratumFilter] = useState<string>("all");
  const [categoryFilter, setCategoryFilter] = useState<string>("all");
  const [gradeFilter, setGradeFilter] = useState<string>("all");
  const [showSites, setShowSites] = useState<boolean>(true);
  const [showSurface, setShowSurface] = useState<boolean>(false);
  const [selectedSiteId, setSelectedSiteId] = useState<string>(
    sitesGeoJson.features[0]?.properties.site_id ?? "",
  );

  const monthIdx = Math.max(0, months.indexOf(selectedMonth));

  const recordsBySite = useMemo(() => {
    const map = new Map<string, ResultRecord>();
    for (const rec of results.records) {
      if (rec.date === selectedMonth) {
        map.set(rec.site_id, rec);
      }
    }
    return map;
  }, [results.records, selectedMonth]);

  const strata = useMemo(() => {
    return Array.from(new Set(sitesGeoJson.features.map((f) => f.properties.stratum))).sort();
  }, [sitesGeoJson.features]);

  const filteredFeatures = useMemo(() => {
    return sitesGeoJson.features.filter((feat) => {
      if (stratumFilter !== "all" && feat.properties.stratum !== stratumFilter) return false;
      const rec = recordsBySite.get(feat.properties.site_id);
      const cat = rec?.category ?? "UNSCORED";
      const grade = rec?.evidence_grade ?? feat.properties.evidence_grade;
      if (categoryFilter !== "all" && cat !== categoryFilter) return false;
      if (gradeFilter !== "all" && grade !== gradeFilter) return false;
      return true;
    });
  }, [sitesGeoJson.features, stratumFilter, categoryFilter, gradeFilter, recordsBySite]);

  const selectedFeature =
    sitesGeoJson.features.find((f) => f.properties.site_id === selectedSiteId) ??
    filteredFeatures[0] ??
    sitesGeoJson.features[0];
  const selectedRec = selectedFeature
    ? recordsBySite.get(selectedFeature.properties.site_id)
    : undefined;

  const isBoundaryLagMonth = selectedMonth === "2025-01" || selectedMonth === "2025-02";

  return (
    <div>
      <section className="control-strip" aria-label="Map filters and month selector">
        <div className="field">
          <label htmlFor="month-slider">
            Composite month: <span className="tabular">{selectedMonth}</span>
          </label>
          <input
            id="month-slider"
            type="range"
            min={0}
            max={Math.max(0, months.length - 1)}
            value={monthIdx}
            onChange={(e) => setSelectedMonth(months[Number(e.target.value)] ?? defaultMonth)}
            aria-valuetext={`${selectedMonth}${isBoundaryLagMonth ? " (unscored boundary lag)" : ""}`}
          />
        </div>

        <div className="field">
          <label htmlFor="stratum-filter">Coastal stratum</label>
          <select
            id="stratum-filter"
            value={stratumFilter}
            onChange={(e) => setStratumFilter(e.target.value)}
          >
            <option value="all">All strata (24 sites)</option>
            {strata.map((s) => (
              <option key={s} value={s}>
                {STRATUM_LABELS[s] ?? s}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="category-filter">Screening band</label>
          <select
            id="category-filter"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
          >
            <option value="all">All bands</option>
            {(["CRITICAL", "VERY HIGH", "HIGH", "MODERATE", "UNSCORED"] as RiskCategory[]).map(
              (c) => (
                <option key={c} value={c}>
                  {CATEGORY_STYLES[c].symbol} {CATEGORY_STYLES[c].label}
                </option>
              ),
            )}
          </select>
        </div>

        <div className="field">
          <label htmlFor="grade-filter">Evidence grade</label>
          <select
            id="grade-filter"
            value={gradeFilter}
            onChange={(e) => setGradeFilter(e.target.value)}
          >
            <option value="all">All grades</option>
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
            Show site markers
          </label>
          <label className="checkbox-field" htmlFor="toggle-surface">
            <input
              id="toggle-surface"
              type="checkbox"
              checked={showSurface}
              onChange={(e) => setShowSurface(e.target.checked)}
            />
            Interpolated preview
          </label>
        </div>
      </section>

      {isBoundaryLagMonth && (
        <div className="notice-box notice-box-warn" role="status">
          <strong>{selectedMonth} is unscored:</strong> 1-month and 2-month lag inputs precede the
          2025-01 study start window, so no prediction is generated for this month. Missing inputs
          are never filled with zeros.
        </div>
      )}

      {showSurface && (
        <div className="notice-box notice-box-warn" role="status">
          <strong>{webConfig.interpolated_surface_label}</strong> Sparse inverse-distance tinting
          is only a visual aid and should not be used to judge unmonitored beaches.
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
                  <span>{CATEGORY_STYLES[c].label}</span>
                </span>
              ),
            )}
            <span className="legend-item">Ring width = 90% conformal interval</span>
          </div>
        </div>

        <aside className="side-panel" aria-live="polite" aria-label="Selected site summary">
          {selectedFeature ? (
            <>
              <h2>{selectedFeature.properties.name}</h2>
              <p style={{ color: "var(--ink-secondary)", fontSize: "0.9rem", marginBottom: "0.75rem" }}>
                {STRATUM_LABELS[selectedFeature.properties.stratum] ??
                  selectedFeature.properties.stratum}{" "}
                · Snapshot <span className="tabular">{selectedMonth}</span>
              </p>

              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginBottom: "0.85rem" }}>
                <CategoryBadge category={selectedRec?.category ?? "UNSCORED"} />
                <GradeBadge grade={selectedRec?.evidence_grade ?? selectedFeature.properties.evidence_grade} />
              </div>

              <p style={{ fontSize: "0.9rem", marginBottom: "0.75rem" }}>
                <strong>Evidence reason:</strong>{" "}
                {selectedRec?.evidence_reason ?? selectedFeature.properties.evidence_reason}
              </p>

              <ul className="kv-list">
                <li className="kv-row">
                  <span className="kv-label">Relative proxy score</span>
                  <span className="kv-val tabular">{formatScore(selectedRec?.score)}</span>
                </li>
                <li className="kv-row">
                  <span className="kv-label">90% interval</span>
                  <span className="kv-val tabular">
                    {formatInterval(
                      selectedRec?.interval_low ?? null,
                      selectedRec?.interval_high ?? null,
                    )}
                  </span>
                </li>
                <li className="kv-row">
                  <span className="kv-label">Satellite scenes used</span>
                  <span className="kv-val tabular">{selectedRec?.scene_count ?? 0}</span>
                </li>
                <li className="kv-row">
                  <span className="kv-label">Cloud fraction</span>
                  <span className="kv-val tabular">
                    {formatCloudPct(selectedRec?.cloud_fraction ?? null)}
                  </span>
                </li>
                <li className="kv-row">
                  <span className="kv-label">Discharge source</span>
                  <span className="kv-val">
                    {selectedRec?.discharge_source === "glofas_ewds_v4_0"
                      ? "GloFAS v4.0 (ungauged)"
                      : selectedRec?.discharge_source ?? "GloFAS v4.0"}
                  </span>
                </li>
              </ul>

              <Link
                href={`/sites/${selectedFeature.properties.site_id}/`}
                className="btn-primary"
              >
                Open full site record
              </Link>
            </>
          ) : (
            <p>No sites match the selected filters. Clear a filter to view the 24 coastal zones.</p>
          )}
        </aside>
      </div>

      <section aria-labelledby="sites-table-heading" style={{ marginTop: "1.75rem" }}>
        <h2 id="sites-table-heading">
          Accessible site table ({filteredFeatures.length} of {sitesGeoJson.features.length} sites)
        </h2>
        <p style={{ fontSize: "0.92rem", color: "var(--ink-secondary)" }}>
          Showing month <span className="tabular">{selectedMonth}</span>. Keyboard and screen-reader
          users can inspect every site below without interacting with the map canvas.
        </p>
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Coastal risk screening sites table">
          <table>
            <caption>
              Coastal risk screening scores for {selectedMonth} (relative proxy scale, not particle counts)
            </caption>
            <thead>
              <tr>
                <th scope="col">Site</th>
                <th scope="col">Stratum</th>
                <th scope="col">Score</th>
                <th scope="col">90% interval</th>
                <th scope="col">Band</th>
                <th scope="col">Grade &amp; reason</th>
              </tr>
            </thead>
            <tbody>
              {filteredFeatures.map((feat) => {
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
                          color: "var(--accent)",
                          fontWeight: 600,
                          textDecoration: "underline",
                          cursor: "pointer",
                          textAlign: "left",
                          font: "inherit",
                        }}
                      >
                        {feat.properties.name}
                      </button>{" "}
                      <span style={{ fontSize: "0.85rem" }}>
                        (<Link href={`/sites/${id}/`}>record</Link>)
                      </span>
                    </td>
                    <td>{STRATUM_LABELS[feat.properties.stratum] ?? feat.properties.stratum}</td>
                    <td className="tabular">{formatScore(rec?.score)}</td>
                    <td className="tabular">
                      {formatInterval(rec?.interval_low ?? null, rec?.interval_high ?? null)}
                    </td>
                    <td>
                      <CategoryBadge category={rec?.category ?? "UNSCORED"} />
                    </td>
                    <td>
                      <GradeBadge grade={rec?.evidence_grade ?? feat.properties.evidence_grade} />{" "}
                      <span style={{ fontSize: "0.86rem", color: "var(--ink-secondary)" }}>
                        {rec?.evidence_reason ?? feat.properties.evidence_reason}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
