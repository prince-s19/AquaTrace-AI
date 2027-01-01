import Link from "next/link";

export interface LandingDataProps {
  hasRelease: boolean;
  releaseVersion: string;
  latestMonth: string;
  freshnessLabel: string;
  siteCount: number;
  recordCount: number;
  coveragePct: number | null;
  fieldCount: number;
  stratumCounts: { label: string; count: number; accent?: boolean }[];
}

export function LandingPage({ data }: { data: LandingDataProps }) {
  return (
    <div className="landing-page">
      <div className="landing-grain" aria-hidden="true" />

      <header className="landing-nav">
        <Link href="/" className="landing-brand" aria-label="AquaTrace AI landing page">
          <span className="landing-brand-mark" aria-hidden="true">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M2 12c2.5-3.5 5-3.5 7.5 0s5 3.5 7.5 0c1.3-1.8 2.6-2.5 5-2" />
              <path d="M2 17c2.5-3.5 5-3.5 7.5 0s5 3.5 7.5 0c1.3-1.8 2.6-2.5 5-2" />
            </svg>
          </span>
          <span>AquaTrace AI</span>
        </Link>

        <nav className="landing-nav-links" aria-label="Landing navigation">
          <Link href="/methods/" className="landing-nav-link">
            Methods
          </Link>
          <Link href="/map/" className="landing-nav-link">
            Open Map
          </Link>
        </nav>
      </header>

      {/* 1. Full-bleed textured Hero */}
      <section className="landing-hero" aria-labelledby="landing-title">
        <img
          src="/images/landing-hero-ocean.jpg"
          alt="Abstract hydrographic halftone artwork of Bay of Bengal coastal currents and river delta sediment plumes"
          className="landing-hero-art"
        />
        <div className="landing-hero-scrim" aria-hidden="true" />
        <div className="landing-halftone-layer" aria-hidden="true" />
        <div className="landing-motion-blur" aria-hidden="true" />

        <div className="landing-hero-inner">
          <span className="landing-release-chip">
            {data.hasRelease
              ? `${data.freshnessLabel} · ${data.latestMonth}`
              : "Ocean Edition · Bay of Bengal"}
          </span>

          <h1 id="landing-title" className="landing-hero-title">
            AquaTrace AI
          </h1>

          <p className="landing-hero-lead">
            A reproducible coastal screening platform tracking river-plume and turbidity signals
            across 24 Bay of Bengal and Gulf of Mannar zones — paired with honest uncertainty
            intervals and verifiable Copernicus provenance.
          </p>

          <p className="landing-hero-note">
            Sentinel-2 does not detect individual microplastic particles. Scores are relative proxy
            screening bands only, never beach, seafood, or regulatory safety advice.
          </p>

          <div className="landing-hero-actions">
            <Link href="/map/" className="landing-pill-cta">
              Get Started
            </Link>
            <Link href="/methods/" className="landing-secondary-link">
              Read methodology
            </Link>
          </div>
        </div>
      </section>

      {/* Bayer 4x4 ordered dither transition */}
      <div className="landing-dither-edge" aria-hidden="true" />

      {/* 2. Project Details & Core Objectives */}
      <section className="landing-section" aria-labelledby="objectives-heading">
        <div className="landing-overview-grid">
          <div>
            <h2 id="objectives-heading" className="landing-h2">
              Built for evidence before headlines
            </h2>
            <p className="landing-body-lg">
              Most coastal dashboards hide gaps behind smooth colours. AquaTrace AI combines real
              Copernicus Sentinel-2 L2A imagery, GloFAS v4.0 river discharge, and ERA5 weather
              reanalysis to rank where coastal accumulation conditions merit attention first — while
              exposing every missing scene, lag window, and model limit right next to the number.
            </p>
            <p className="landing-body-lg">
              Every raw file keeps a SHA256 provenance receipt, every model run happens inside
              Google Colab rather than a laptop or CI job, and a blocking release gate stops any
              unverified output before publication.
            </p>
          </div>

          <ol className="landing-objectives" aria-label="Project objectives">
            <li className="landing-objective">
              <span className="landing-obj-num" aria-hidden="true">01</span>
              <div>
                <h3>Real satellite and river inputs</h3>
                <p>
                  No simulated arrays, synthetic baselines, or silent zero-fills. Missing cloudy
                  months remain explicitly recorded with their reason.
                </p>
              </div>
            </li>
            <li className="landing-objective">
              <span className="landing-obj-num" aria-hidden="true">02</span>
              <div>
                <h3>Spatial validation honesty</h3>
                <p>
                  Models are evaluated across held-out coastal regions so performance is never
                  inflated by leaking neighbouring shoreline points.
                </p>
              </div>
            </li>
            <li className="landing-objective">
              <span className="landing-obj-num" aria-hidden="true">03</span>
              <div>
                <h3>Visible uncertainty and grades</h3>
                <p>
                  Each site reports a 90% conformal interval alongside plain-English evidence
                  grades (A, B, or C) and the reason behind any downgrade.
                </p>
              </div>
            </li>
            <li className="landing-objective">
              <span className="landing-obj-num" aria-hidden="true">04</span>
              <div>
                <h3>Accessible coastal screening</h3>
                <p>
                  Markers pair shape, colour, text, and grade letter with full keyboard navigation,
                  WCAG 2.1 AA contrast, and downloadable CSV and GeoJSON records.
                </p>
              </div>
            </li>
          </ol>
        </div>
      </section>

      {/* 3. Deep Teal Halftone Release Numbers Band */}
      <section className="landing-stats-band" aria-labelledby="release-snapshot-heading">
        <h2 id="release-snapshot-heading" className="landing-h2" style={{ color: "#ffffff" }}>
          Current verified release
        </h2>
        <div className="landing-stats-grid">
          <div>
            <div className="landing-stat-num">{data.hasRelease ? data.siteCount : "—"}</div>
            <div className="landing-stat-label">Verified Bay of Bengal &amp; Gulf of Mannar sites</div>
          </div>
          <div>
            <div className="landing-stat-num">{data.hasRelease ? data.recordCount : "—"}</div>
            <div className="landing-stat-label">Monthly site records across the 2025 study window</div>
          </div>
          <div>
            <div className="landing-stat-num">
              {data.hasRelease && data.coveragePct !== null ? `${data.coveragePct}%` : "—"}
            </div>
            <div className="landing-stat-label">Nominal conformal prediction interval coverage</div>
          </div>
          <div>
            <div className="landing-stat-num">{data.hasRelease ? data.fieldCount : "—"}</div>
            <div className="landing-stat-label">Field-calibrated rows (Level 0 proxy stage today)</div>
          </div>
        </div>
        {data.hasRelease && (
          <div className="landing-stats-meta">
            Release {data.releaseVersion} · Latest composite {data.latestMonth} · Real Copernicus data
          </div>
        )}
      </section>

      {/* 4. Risograph Delta Art & 5 Coastal Strata */}
      <section className="landing-section" aria-labelledby="strata-heading">
        <div className="landing-delta-grid">
          <div className="landing-delta-frame">
            <img
              src="/images/landing-delta-dither.jpg"
              alt="Risograph halftone aerial artwork of winding mangrove river delta channels and terracotta sediment eddies"
            />
          </div>
          <div>
            <h2 id="strata-heading" className="landing-h2">
              Five distinct coastal settings
            </h2>
            <p className="landing-body-lg">
              Rather than sampling only easy beaches, the monitoring network spans river plumes,
              tidal lagoons, mangrove channels, urban harbours, and rural open shorelines so
              regional differences remain visible.
            </p>
            <ul className="landing-strata-list" aria-label="Coastal strata breakdown">
              {data.stratumCounts.map((s) => (
                <li
                  key={s.label}
                  className={s.accent ? "landing-strata-chip landing-strata-chip-accent" : "landing-strata-chip"}
                >
                  {s.label} ({s.count})
                </li>
              ))}
            </ul>
            <p className="landing-body-lg" style={{ fontSize: "0.98rem" }}>
              Sites with persistent cloud cover or outside-range river discharge stay inside the
              atlas with an explicit grade downgrade instead of being silently dropped.
            </p>
          </div>
        </div>
      </section>

      {/* 5. Motion Blur Horizon Closing Band + Creator Credit (Prince S only) */}
      <section className="landing-closing" aria-labelledby="closing-heading">
        <img
          src="/images/landing-current-blur.jpg"
          alt="Minimalist long-exposure ocean surface currents swept with horizontal motion blur under a warm dusk horizon"
          className="landing-closing-art"
        />
        <div className="landing-closing-scrim" aria-hidden="true" />
        <div className="landing-closing-halftone" aria-hidden="true" />

        <div className="landing-closing-inner">
          <h2 id="closing-heading">Inspect every site, month, and interval</h2>
          <p>
            Open the interactive Coastal risk map to compare shorelines, filter by stratum or
            evidence grade, check dataset status, and download SHA256-verified results.
          </p>
          <div className="landing-hero-actions">
            <Link href="/map/" className="landing-pill-cta">
              Get Started
            </Link>
            <Link href="/downloads/" className="landing-secondary-link">
              Downloads
            </Link>
          </div>
        </div>
      </section>

      <footer className="landing-footer-line">
        <span>
          <strong>AquaTrace AI: Ocean Edition</strong> · Designed &amp; built by{" "}
          <strong>Prince S</strong>
        </span>
        <nav className="landing-footer-links" aria-label="Landing footer links">
          <Link href="/map/">Map</Link>
          <Link href="/methods/">Methods &amp; limits</Link>
          <Link href="/downloads/">Downloads</Link>
          <Link href="/status/">Status</Link>
          <a href="https://github.com/prince-s19/AquaTrace-AI" target="_blank" rel="noopener noreferrer">
            GitHub
          </a>
        </nav>
      </footer>
    </div>
  );
}
