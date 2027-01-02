import Link from "next/link";
import { notFound } from "next/navigation";
import { CopyChecksumButton } from "@/components/CopyChecksumButton";
import { IntervalRing } from "@/components/IntervalRing";
import { PrintReportButton } from "@/components/PrintReportButton";
import { CategoryBadge, GradeBadge } from "@/components/RiskBadge";
import { SiteScreenPublisher } from "@/components/SiteScreenPublisher";
import { SiteHistoryChart } from "@/components/SiteHistoryChart";
import {
  FEATURE_LABELS,
  STRATUM_LABELS,
  formatCloudPct,
  formatInterval,
  formatScore,
} from "@/lib/format";
import { loadResultsDocument, loadSitesGeoJson } from "@/lib/release";

export function generateStaticParams() {
  const geo = loadSitesGeoJson();
  return geo.features.map((f) => ({ site_id: f.properties.site_id }));
}

export default async function SiteDetailPage({
  params,
}: {
  params: Promise<{ site_id: string }>;
}) {
  const { site_id } = await params;
  const geo = loadSitesGeoJson();
  const results = loadResultsDocument();
  const feature = geo.features.find((f) => f.properties.site_id === site_id);

  if (!feature) {
    notFound();
  }

  const siteRecords = results.records
    .filter((r) => r.site_id === site_id)
    .sort((a, b) => a.date.localeCompare(b.date));

  const latestScored =
    [...siteRecords].reverse().find((r) => r.score !== null) ?? siteRecords[siteRecords.length - 1];

  const [lon, lat] = feature.geometry.coordinates;
  const maxAbsAttr = Math.max(
    0.0001,
    ...(latestScored?.attribution ?? []).map((a) => Math.abs(a.contribution)),
  );
  const cloudyMonths = siteRecords.filter((r) => r.scene_count === 0).map((r) => r.date);
  const unscoredMonths = siteRecords.filter((r) => r.score === null).map((r) => r.date);
  const gradeNow = latestScored?.evidence_grade ?? feature.properties.evidence_grade;
  const reasonNow = latestScored?.evidence_reason ?? feature.properties.evidence_reason;
  const targetLevelNow = latestScored?.target_level ?? 0;
  const dischargeSourceNow = latestScored?.discharge_source ?? "GloFAS v4.0";

  return (
    <>
      <SiteScreenPublisher siteId={site_id} />
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.75rem", marginBottom: "0.5rem" }}>
        <Link href="/map/" className="no-print">← Back to Coastal risk map</Link>
        <PrintReportButton />
      </div>

      <section className="m3-page-hero">
        <h1>{feature.properties.name}</h1>
        <p className="lead" style={{ marginBottom: 0 }}>
          {STRATUM_LABELS[feature.properties.stratum] ?? feature.properties.stratum} · Coordinates:{" "}
          <span className="tabular">
            {lat.toFixed(4)}° N, {lon.toFixed(4)}° E
          </span>
        </p>
      </section>

      <div className="stat-row">
        <div className="stat-box">
          <div className="stat-label">Latest scored month ({latestScored?.date ?? "—"})</div>
          <div className="stat-value tabular">{formatScore(latestScored?.score)}</div>
          <div style={{ marginTop: "0.4rem" }}>
            <CategoryBadge category={latestScored?.category ?? "UNSCORED"} />
          </div>
        </div>
        <div className="stat-box">
          <div className="stat-label">90% conformal interval</div>
          <div className="stat-value tabular" style={{ fontSize: "1.1rem" }}>
            {formatInterval(latestScored?.interval_low ?? null, latestScored?.interval_high ?? null)}
          </div>
          <IntervalRing
            score={latestScored?.score ?? null}
            low={latestScored?.interval_low ?? null}
            high={latestScored?.interval_high ?? null}
            label={`Score ${formatScore(latestScored?.score)} within 90% interval ${formatInterval(
              latestScored?.interval_low ?? null,
              latestScored?.interval_high ?? null,
            )}`}
          />
          <div style={{ fontSize: "0.84rem", color: "var(--md-sys-color-on-surface-variant)", marginTop: "0.3rem" }}>
            Boundary margin: <span className="tabular">{formatScore(latestScored?.category_margin)}</span>
          </div>
        </div>
        <div className="stat-box">
          <div className="stat-label">Evidence grade</div>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginTop: "0.2rem" }}>
            <GradeBadge grade={latestScored?.evidence_grade ?? feature.properties.evidence_grade} />
            <span style={{ fontSize: "0.88rem" }}>Level {latestScored?.target_level ?? 0} proxy</span>
          </div>
          <div style={{ fontSize: "0.84rem", color: "var(--md-sys-color-on-surface-variant)", marginTop: "0.35rem" }}>
            {latestScored?.evidence_reason ?? feature.properties.evidence_reason}
          </div>
        </div>
      </div>

      <section
        className="notice-box notice-box-warn"
        aria-labelledby="site-limits-heading"
        style={{ marginBottom: "1rem", borderRadius: "var(--radius-card)", padding: "20px 24px" }}
      >
        <h2 id="site-limits-heading" style={{ marginTop: 0, fontSize: "1.2rem" }}>
          What this site record cannot show
        </h2>
        <ul style={{ marginBottom: 0, paddingLeft: "1.2rem" }}>
          <li>
            <strong>No particle detection or safety label:</strong> Sentinel-2 optical imagery does
            not detect microplastic particles, and this screening band is never beach, seafood, or
            regulatory safety advice.
          </li>
          <li>
            <strong>Calibration level:</strong> Currently <strong>Level {targetLevelNow} proxy</strong>{" "}
            {targetLevelNow === 0
              ? "(0 verified in-situ field samples available for this site yet)."
              : "(calibrated against recorded field data)."}
          </li>
          {gradeNow !== "A" && (
            <li>
              <strong>Evidence grade {gradeNow} limit:</strong> {reasonNow}
            </li>
          )}
          <li>
            <strong>River discharge source:</strong> Uses {dischargeSourceNow} reanalysis rather
            than a local in-situ river gauge (<span className="mono">no_gauge_access</span>).
          </li>
          {cloudyMonths.length > 0 && (
            <li>
              <strong>Cloud-masked months:</strong> {cloudyMonths.length} of {siteRecords.length}{" "}
              months had zero clear Sentinel-2 scenes ({cloudyMonths.join(", ")}).
            </li>
          )}
          {unscoredMonths.length > 0 && (
            <li>
              <strong>Unscored boundary months:</strong> {unscoredMonths.join(", ")} are left blank
              because 1- and 2-month lag inputs precede the study window.
            </li>
          )}
        </ul>
      </section>

      <section className="panel" aria-labelledby="history-heading">
        <h2 id="history-heading" style={{ marginTop: 0 }}>
          2025 monthly history
        </h2>
        <p style={{ fontSize: "0.92rem", color: "var(--md-sys-color-on-surface-variant)" }}>
          Relative proxy scale (<span className="mono">{latestScored?.score_scale}</span>). Gaps are
          left empty rather than filled with zeros.
        </p>
        <SiteHistoryChart siteName={feature.properties.name} records={siteRecords} />

        <div className="table-wrap" tabIndex={0} role="region" aria-label={`Monthly table for ${feature.properties.name}`}>
          <table>
            <caption>Complete 12-month table alternative for {feature.properties.name}</caption>
            <thead>
              <tr>
                <th scope="col">Month</th>
                <th scope="col">Score</th>
                <th scope="col">90% interval</th>
                <th scope="col">Band</th>
                <th scope="col">Grade</th>
                <th scope="col">Scenes / cloud</th>
              </tr>
            </thead>
            <tbody>
              {siteRecords.map((rec) => (
                <tr key={rec.date}>
                  <td className="tabular">{rec.date}</td>
                  <td className="tabular">
                    {rec.score === null
                      ? rec.date === "2025-01" || rec.date === "2025-02"
                        ? "Unscored (boundary lag)"
                        : "Unscored"
                      : formatScore(rec.score)}
                  </td>
                  <td className="tabular">{formatInterval(rec.interval_low, rec.interval_high)}</td>
                  <td>
                    <CategoryBadge category={rec.category} />
                  </td>
                  <td>
                    <GradeBadge grade={rec.evidence_grade} />
                  </td>
                  <td className="tabular">
                    {rec.scene_count} / {formatCloudPct(rec.cloud_fraction)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel" aria-labelledby="attribution-heading">
        <h2 id="attribution-heading" style={{ marginTop: 0 }}>
          Model predictor contributions ({latestScored?.date ?? "—"})
        </h2>
        <div className="notice-box" role="note">
          {latestScored?.attribution_note ??
            "Attributions describe how the model weighs inputs, not causal proof of pollution."}
        </div>

        {latestScored?.attribution && latestScored.attribution.length > 0 ? (
          <div className="table-wrap" tabIndex={0} role="region" aria-label={`Model input contributions for ${feature.properties.name}`}>
            <table>
              <caption>Ridge model input contributions for {feature.properties.name}</caption>
              <thead>
                <tr>
                  <th scope="col">Predictor</th>
                  <th scope="col">Contribution</th>
                  <th scope="col">Relative magnitude</th>
                </tr>
              </thead>
              <tbody>
                {[...latestScored.attribution]
                  .sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution))
                  .map((item) => {
                    const pct = Math.min(100, (Math.abs(item.contribution) / maxAbsAttr) * 100);
                    return (
                      <tr key={item.feature}>
                        <td>{FEATURE_LABELS[item.feature] ?? item.feature}</td>
                        <td className="tabular">
                          {item.contribution >= 0 ? "+" : ""}
                          {item.contribution.toFixed(5)}
                        </td>
                        <td>
                          <div className="attr-bar-track" aria-hidden="true">
                            <div
                              className={`attr-bar-fill${item.contribution < 0 ? " attr-bar-neg" : ""}`}
                              style={{ width: `${pct}%` }}
                            />
                          </div>
                        </td>
                      </tr>
                    );
                  })}
              </tbody>
            </table>
          </div>
        ) : (
          <p>No predictor contributions are available for this month.</p>
        )}
      </section>

      <section className="panel" aria-labelledby="provenance-heading">
        <h2 id="provenance-heading" style={{ marginTop: 0 }}>
          Data quality &amp; provenance
        </h2>
        <ul className="kv-list">
          <li className="kv-row">
            <span className="kv-label">Model version</span>
            <span className="kv-val mono">{latestScored?.model_version ?? "—"}</span>
          </li>
          <li className="kv-row">
            <span className="kv-label">Discharge source</span>
            <span className="kv-val">
              {latestScored?.discharge_source === "glofas_ewds_v4_0"
                ? "Copernicus EWDS GloFAS v4.0 (no local gauge access)"
                : latestScored?.discharge_source ?? "—"}
            </span>
          </li>
          <li className="kv-row">
            <span className="kv-label">Data card</span>
            <span className="kv-val">
              <a
                href={latestScored?.data_card_url ?? "/downloads/"}
                target="_blank"
                rel="noopener noreferrer"
              >
                Open Data Card
              </a>
            </span>
          </li>
        </ul>

        <h3>Source SHA256 checksums ({latestScored?.date ?? "—"})</h3>
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Source SHA256 checksums">
          <table>
            <caption>Verified raw input file checksums for this snapshot</caption>
            <thead>
              <tr>
                <th scope="col">Input source</th>
                <th scope="col">SHA256</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(latestScored?.source_checksums ?? {}).map(([k, v]) => (
                <tr key={k}>
                  <td>{k}</td>
                  <td className="mono">
                    {v} <CopyChecksumButton value={v} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
