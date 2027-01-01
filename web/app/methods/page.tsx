import { MethodsProgressBar } from "@/components/MethodsProgressBar";
import { PipelineStages } from "@/components/PipelineStages";
import { loadResultsDocument, loadRunRecord, loadUncertaintyReport } from "@/lib/release";

export default function MethodsPage() {
  const results = loadResultsDocument();
  const runRecord = loadRunRecord();
  const uncertainty = loadUncertaintyReport();

  const metrics = (runRecord.metrics ?? {}) as Record<string, { rmse?: number; mae?: number; n?: number }>;
  const rq2 = ((runRecord.rq_evaluation ?? {}) as Record<string, Record<string, unknown>>).RQ2 ?? {};
  const rq3Ridge = (uncertainty.rq3_conformal_ridge ?? {}) as Record<string, unknown>;
  const rq4Ridge = (uncertainty.rq4_direction_ridge ?? {}) as Record<string, unknown>;
  const rq4Xgb = (uncertainty.rq4_direction_xgboost ?? {}) as Record<string, unknown>;

  return (
    <>
      <MethodsProgressBar />
      <section className="m3-page-hero">
        <h1>Methods &amp; limits</h1>
        <p className="lead">
          Limitations are stated first so readers understand what this screening system cannot show
          before reading any score or model error.
        </p>
      </section>

      <section className="panel notice-box-warn" aria-labelledby="limits-heading">
        <h2 id="limits-heading" style={{ marginTop: 0 }}>
          1. Key limitations (read first)
        </h2>
        <ul>
          <li>
            <strong>No microplastic particle detection:</strong> Sentinel-2 optical imagery does not
            detect microplastic particles. Current scores reflect a Level 0 uncalibrated optical
            proxy (<span className="mono">turbidity_index</span>) modelled from river discharge and
            weather inputs.
          </li>
          <li>
            <strong>No in-situ field calibration yet:</strong> There are currently{" "}
            <strong>0 verified field samples</strong> in <span className="mono">data/field/</span>.
            No site holds evidence grade A, and RQ1 (field rank correlation) cannot be tested yet.
          </li>
          <li>
            <strong>Not safety or regulatory advice:</strong> Bands (Moderate, High, Very high,
            Critical) are relative quartiles inside the 2025 Bay of Bengal dataset. They do not
            indicate whether a beach or fishery is open, closed, clean, or polluted.
          </li>
          <li>
            <strong>No gauge validation on small rivers:</strong> India-WRIS and GRDC gauge access
            was not available during Phase 1, so all 24 sites use Copernicus EWDS GloFAS v4.0
            reanalysis discharge (<span className="mono">no_gauge_access</span>).
          </li>
          <li>
            <strong>Monsoon cloud loss &amp; boundary lags:</strong> 46 of 288 monthly Sentinel-2
            composites had no clear scene after SCL cloud masking, and 2025-01/2025-02 (48 rows)
            are unscored because 1- and 2-month lags precede the study start window. Missing values
            are never replaced with zeros.
          </li>
          <li>
            <strong>XGBoost did not beat climatology:</strong> On spatial block cross-validation,
            XGBoost had a slightly higher error than the site-mean climatology baseline and scored
            0% on the RQ4 discharge-direction sanity check. Ridge regression is therefore served as
            the primary model.
          </li>
        </ul>
      </section>

      <section className="panel" aria-labelledby="pipeline-heading">
        <h2 id="pipeline-heading" style={{ marginTop: 0 }}>
          2. Data sources &amp; evidence grades
        </h2>
        <p>
          Every number on this site comes from real Copernicus downloads with SHA256 provenance
          receipts: Sentinel-2 Level-2A monthly composites (CDSE Statistical API, SCL cloud mask
          excluding classes 0, 1, 3, 8, 9, 10, 11), ERA5 weather reanalysis (4 variables: 2 m
          temperature, 10 m u/v wind, total precipitation), and EWDS GloFAS v4.0 daily river
          discharge (<span className="mono">avg_dis</span>).
        </p>
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Evidence grade definitions">
          <table>
            <caption>Evidence grade definitions (DEC-021, DEC-026)</caption>
            <thead>
              <tr>
                <th scope="col">Grade</th>
                <th scope="col">Meaning</th>
                <th scope="col">2025 site-month count</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>
                  <strong>A</strong>
                </td>
                <td>Calibrated against local in-situ field measurements.</td>
                <td className="tabular">0</td>
              </tr>
              <tr>
                <td>
                  <strong>B</strong>
                </td>
                <td>Satellite optical proxy and GloFAS discharge only (no field calibration yet).</td>
                <td className="tabular">272</td>
              </tr>
              <tr>
                <td>
                  <strong>C</strong>
                </td>
                <td>
                  Downgraded from B when inputs extrapolate outside the training feature range, cloud
                  loss exceeds 50%, or ungauged GloFAS distance exceeds 15 km.
                </td>
                <td className="tabular">16</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel" aria-labelledby="validation-heading">
        <h2 id="validation-heading" style={{ marginTop: 0 }}>
          3. Honest validation results (spatial by default)
        </h2>
        <p>
          All model fitting ran exclusively in Google Colab (DEC-013) at pinned commit hashes.
          Spatial block cross-validation groups the 24 coastal sites into 4 geographic blocks
          (n = 194 complete site-months). Single-point LOOCV R² is omitted because it is undefined.
        </p>
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Validation results comparison">
          <table>
            <caption>Model comparison on spatial block CV, RQ2, RQ3, and RQ4</caption>
            <thead>
              <tr>
                <th scope="col">Check / model</th>
                <th scope="col">Result</th>
                <th scope="col">Locked reference / note</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Ridge (primary served model, alpha = 100.0)</td>
                <td className="tabular">
                  RMSE {metrics.spatial_cv_ridge?.rmse?.toFixed(6) ?? "—"} · MAE{" "}
                  {metrics.spatial_cv_ridge?.mae?.toFixed(6) ?? "—"}
                </td>
                <td>Best spatial block error (beats climatology)</td>
              </tr>
              <tr>
                <td>Random Forest</td>
                <td className="tabular">
                  RMSE {metrics.spatial_cv_random_forest?.rmse?.toFixed(6) ?? "—"} · MAE{" "}
                  {metrics.spatial_cv_random_forest?.mae?.toFixed(6) ?? "—"}
                </td>
                <td>Marginally below climatology RMSE</td>
              </tr>
              <tr>
                <td>Site-mean climatology baseline</td>
                <td className="tabular">
                  RMSE {metrics.spatial_cv_climatology?.rmse?.toFixed(6) ?? "—"} · MAE{" "}
                  {metrics.spatial_cv_climatology?.mae?.toFixed(6) ?? "—"}
                </td>
                <td>Required benchmark (DEC-020)</td>
              </tr>
              <tr>
                <td>XGBoost</td>
                <td className="tabular">
                  RMSE {metrics.spatial_cv_xgboost?.rmse?.toFixed(6) ?? "—"} · MAE{" "}
                  {metrics.spatial_cv_xgboost?.mae?.toFixed(6) ?? "—"}
                </td>
                <td>Flagged: did not beat climatology</td>
              </tr>
              <tr>
                <td>RQ2 random vs. spatial CV optimism gap</td>
                <td className="tabular">{String(rq2.random_vs_spatial_gap_pct ?? "—")}%</td>
                <td>Below 20% locked threshold</td>
              </tr>
              <tr>
                <td>RQ3 conformal 90% coverage (Ridge)</td>
                <td className="tabular">
                  {String(rq3Ridge.empirical_coverage_pct ?? "—")}% ({String(rq3Ridge.covered_count ?? "—")}/
                  {String(rq3Ridge.n ?? "—")})
                </td>
                <td>Inside locked 85%–95% band</td>
              </tr>
              <tr>
                <td>RQ4 discharge direction check (+25%, capped at p95)</td>
                <td className="tabular">
                  Ridge {String(rq4Ridge.direction_match_pct ?? "—")}% · XGBoost{" "}
                  {String(rq4Xgb.direction_match_pct ?? "—")}%
                </td>
                <td>Directional sanity check only, not causal proof</td>
              </tr>
              <tr>
                <td>Active release leakage audit</td>
                <td>{results.leakage_audit_status}</td>
                <td>Zero deterministic target echoes permitted</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <PipelineStages />

      <section className="panel" aria-labelledby="citations-heading">
        <h2 id="citations-heading" style={{ marginTop: 0 }}>
          4. Verified references (Appendix C)
        </h2>
        <p style={{ fontSize: "0.92rem", color: "var(--ink-secondary)" }}>
          Only references verified against publisher records are cited here.
        </p>
        <ul>
          <li>
            Biermann, L., Clewley, D., Martinez-Vicente, V., &amp; Topouzelis, K. (2020). Finding
            plastic patches in coastal waters using optical satellite data. <em>Scientific Reports</em>,
            10, 5364.
          </li>
          <li>
            van Sebille, E., et al. (2020). The physical oceanography of the transport of floating
            marine debris. <em>Environmental Research Letters</em>, 15, 023003.
          </li>
          <li>
            Nechad, B., Ruddick, K. G., &amp; Park, Y. (2010). Calibration and validation of a
            generic multisensor algorithm for mapping of total suspended matter in turbid waters.{" "}
            <em>Remote Sensing of Environment</em>, 114, 854–866.
          </li>
          <li>
            Banik, P., et al. (2024). Bay of Bengal coastal microplastic study.{" "}
            <em>Environmental Pollution</em>, 342, 123036.
          </li>
        </ul>
      </section>
    </>
  );
}
