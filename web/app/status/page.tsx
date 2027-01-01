import { StatusServiceProbe } from "@/components/StatusServiceProbe";
import { loadCurrentPointer, loadResultsDocument, loadWebConfig } from "@/lib/release";

export default function StatusPage() {
  const pointer = loadCurrentPointer();
  const results = loadResultsDocument();
  const webCfg = loadWebConfig();
  const scored = results.records.filter((r) => r.score !== null).length;
  const unscored = results.records.length - scored;

  return (
    <>
      <section className="m3-page-hero">
        <h1>Status</h1>
        <p className="lead">
          Current active release metadata, known data limits, and optional scoring-service status.
        </p>
      </section>

      <div className="stat-row">
        <div className="stat-box">
          <div className="stat-label">Active release</div>
          <div className="stat-value mono" style={{ fontSize: "1rem" }}>
            {pointer.active_release_version}
          </div>
        </div>
        <div className="stat-box">
          <div className="stat-label">Leakage audit</div>
          <div className="stat-value">{results.leakage_audit_status}</div>
        </div>
        <div className="stat-box">
          <div className="stat-label">Scored / unscored rows</div>
          <div className="stat-value tabular">
            {scored} / {unscored}
          </div>
        </div>
      </div>

      <section className="panel" aria-labelledby="release-details-heading">
        <h2 id="release-details-heading" style={{ marginTop: 0 }}>
          Release details
        </h2>
        <ul className="kv-list">
          <li className="kv-row">
            <span className="kv-label">Freshness schedule</span>
            <span className="kv-val">{results.data_freshness_label}</span>
          </li>
          <li className="kv-row">
            <span className="kv-label">Promoted at (UTC)</span>
            <span className="kv-val tabular">{pointer.promoted_at_utc}</span>
          </li>
          <li className="kv-row">
            <span className="kv-label">Source commit hash</span>
            <span className="kv-val mono">{results.git_commit_hash}</span>
          </li>
          <li className="kv-row">
            <span className="kv-label">Results SHA256</span>
            <span className="kv-val mono">{pointer.results_sha256}</span>
          </li>
          <li className="kv-row">
            <span className="kv-label">Basemap tile plan</span>
            <span className="kv-val" style={{ maxWidth: "46ch" }}>
              {webCfg.tile_provider_swap_plan}
            </span>
          </li>
        </ul>
      </section>

      <section className="panel" aria-labelledby="issues-heading">
        <h2 id="issues-heading" style={{ marginTop: 0 }}>
          Known issues &amp; open gaps
        </h2>
        <ul>
          <li>All 24 sites currently have <span className="mono">no_gauge_access</span> (GloFAS v4.0 used instead).</li>
          <li>0 verified in-situ field samples yet; all sites are Level 0 proxy (Grades B and C).</li>
          <li>46 of 288 Sentinel-2 monthly composites had no cloud-free scene; 48 rows (2025-01/02) are unscored due to lag window start.</li>
          <li>XGBoost failed to beat climatology on spatial CV and is not used as the primary served model (Ridge is served).</li>
          <li>Chat assistant (B14–B15) and interactive scenario sliders (B16) are scheduled for later phases.</li>
        </ul>
      </section>

      <section className="panel" aria-labelledby="service-heading">
        <h2 id="service-heading" style={{ marginTop: 0 }}>
          Optional scoring service (B11)
        </h2>
        <StatusServiceProbe />
      </section>
    </>
  );
}
