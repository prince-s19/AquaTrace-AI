import { CopyChecksumButton } from "@/components/CopyChecksumButton";
import { loadCurrentPointer, loadResultsDocument } from "@/lib/release";

export default function DownloadsPage() {
  const pointer = loadCurrentPointer();
  const results = loadResultsDocument();
  const scoredCount = results.records.filter((r) => r.score !== null).length;

  return (
    <>
      <section className="m3-page-hero">
        <h1>Downloads</h1>
        <p className="lead">
          All files below match the active verified release (
          <span className="mono">{pointer.active_release_version}</span>). Null values stay blank in
          CSV and <span className="mono">null</span> in JSON — never replaced with zeros.
        </p>
      </section>

      <div className="download-grid">
        <article className="panel">
          <h2 style={{ marginTop: 0 }}>Results bundle (JSON)</h2>
          <p>
            {results.records.length} site-month Appendix B records ({scoredCount} scored,{" "}
            {results.records.length - scoredCount} unscored).
          </p>
          <p className="mono" style={{ fontSize: "0.8rem", color: "var(--md-sys-color-on-surface-variant)" }}>
            SHA256: {pointer.results_sha256}{" "}
            <CopyChecksumButton value={pointer.results_sha256} />
          </p>
          <a href="/release/results.json" download className="btn-primary">
            Download results.json
          </a>
        </article>

        <article className="panel">
          <h2 style={{ marginTop: 0 }}>Site layer (GeoJSON)</h2>
          <p>24 verified Bay of Bengal coastal sites with latest valid snapshot properties.</p>
          <p className="mono" style={{ fontSize: "0.8rem", color: "var(--md-sys-color-on-surface-variant)" }}>
            SHA256: {pointer.geojson_sha256}{" "}
            <CopyChecksumButton value={pointer.geojson_sha256} />
          </p>
          <a href="/release/sites.geojson" download className="btn-primary">
            Download sites.geojson
          </a>
        </article>

        <article className="panel">
          <h2 style={{ marginTop: 0 }}>Spreadsheet export (CSV)</h2>
          <p>Flat table generated deterministically from the verified results.json bundle.</p>
          <a href="/release/aquatrace-results.csv" download className="btn-primary">
            Download aquatrace-results.csv
          </a>
        </article>

        <article className="panel">
          <h2 style={{ marginTop: 0 }}>Documentation &amp; provenance</h2>
          <p>Read data sources, licences, model limits, and raw Copernicus download receipts.</p>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
            <a href="/release/data-card.md" download className="btn-secondary">
              Data card
            </a>
            <a href="/release/model-card.md" download className="btn-secondary">
              Model card
            </a>
            <a
              href="https://github.com/prince-s19/AquaTrace-AI/tree/main/release/provenance"
              target="_blank"
              rel="noopener noreferrer"
              className="btn-secondary"
            >
              Provenance receipts (GitHub)
            </a>
          </div>
        </article>
      </div>

      <section className="panel" aria-labelledby="licences-heading" style={{ marginTop: "1.25rem" }}>
        <h2 id="licences-heading" style={{ marginTop: 0 }}>
          Licences &amp; attribution
        </h2>
        <ul>
          <li>
            <strong>Map basemap:</strong> © OpenStreetMap contributors (ODbL).
          </li>
          <li>
            <strong>Sentinel-2 Level-2A:</strong> Copernicus Data Space Ecosystem (free and open
            Copernicus Sentinel data).
          </li>
          <li>
            <strong>ERA5 reanalysis &amp; GloFAS v4.0:</strong> Copernicus Climate Data Store &amp;
            Early Warning Data Store (ECMWF / Copernicus licences accepted before download).
          </li>
          <li>
            <strong>Archive DOI:</strong> Planned for Phase 7 (B17) Zenodo release freeze.
          </li>
        </ul>
      </section>
    </>
  );
}
