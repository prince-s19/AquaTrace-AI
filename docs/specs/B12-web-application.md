# B12 Specification — Web Application (Coastal Risk Map & Supporting Pages)

- **Status**: **Implemented & verified locally (awaiting `H5` Vercel live deploy)** (`2026-12-31`, `DEC-042`) — `31/31` static pages built, `npm audit: 0 vulnerabilities`, `Vitest: 7 passed`, `Playwright E2E + axe WCAG 2.1 AA: 20 passed (0 violations)`
- **Build item**: B12 (`AGENT.md` Sections 2, 3, 6, 7, and 10; Blueprint v2.0 Sections 13, 15, 16, 17, 20, and 21; `DEC-001`, `DEC-007`, `DEC-020`)
- **Prerequisite**: B10 passed on real data (`release/results.json`, `release/sites.geojson`, `release/current.json`, commit `e5fe60c`)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Build the public **Next.js + React + TypeScript** web application in `web/` (targeted for **Vercel Hobby free tier**) featuring the **Coastal risk map** on **OpenStreetMap** tiles (`react-leaflet` / Leaflet) and all required supporting pages, reading **only the real versioned release bundle** (`release/results.json`, `release/sites.geojson`, `release/current.json`).

**First-10-seconds clarity rule (Product Designer)**:
Within 10 seconds on the home page, a non-technical coastal user must understand:
1. These are **relative proxy screening scores** (not microplastic particle counts and not beach/fishery safety advice).
2. Each site shows its **date, 90% uncertainty interval, and evidence grade (`A`/`B`/`C`) with a plain-English reason**.
3. The data is **`"Updated monthly (scheduled)"`** — **never `"live"`**.

**Independence rule (`Blueprint Section 12`, `AGENT.md` Rule 8)**:
- The map **never waits for the Hugging Face scoring service** and **never receives raw data, model weights, or secrets**. All core pages render directly from the static versioned release files.

---

## 2. Inputs

- `release/current.json` — active release version (`v0.2.0-level0-provisional`), SHA256 hashes, promoted timestamp.
- `release/results.json` — `288` real Appendix B records (`240` scored for `2025-03`–`2025-12`, `48` unscored for `2025-01`–`2025-02`), cut-points (`p25`, `p50`, `p75`), freshness label, claim boundary note.
- `release/sites.geojson` — `24` verified coastal site points (`6/6/4/4/4` strata) with latest valid snapshots.
- `docs/data-card.md` and `docs/model-card.md` — surfaced on `/methods` and `/downloads` (including limitations **first** and Appendix C verified citations only).
- `config/release.json` — canonical freshness label and forbidden-phrase rules.

*(No fabricated/mock records anywhere in `web/`. Copy/sync verified `release/*.json` and `release/*.geojson` into `web/public/release/` via a deterministic build script so static builds and Vercel serve the exact SHA256-matched files!)*

---

## 3. Site Map & Page Requirements

1. **Persistent Global Shell**:
   - Header navigation (keyboard accessible, skip-to-content link, active state indicator): **Coastal risk map** (`/`), **Methods & limits** (`/methods`), **Downloads** (`/downloads`), **Status** (`/status`), **About** (`/about`).
   - **Freshness badge visible on every page**: `"Updated monthly (scheduled)"` + active release version (`v0.2.0-level0-provisional`) + latest dataset month (`2025-12`) + plain-English stale-data warning if age exceeds the configured threshold (`config/web.json`).
   - Persistent concise footer disclaimer: *"Relative proxy screening scores only. Sentinel-2 does not detect microplastic particles. Not health, safety, or regulatory advice."*

2. **Home — Coastal risk map (`/`)**:
   - **Basemap**: OpenStreetMap tiles with **attribution to OpenStreetMap contributors visible at all times**. Includes a documented **tile provider-swap note** in `config/web.json` (`DEC-007` — swap before high public traffic).
   - **Site markers (never colour alone!)**:
     - Distinct geometric **shape** per category (`CRITICAL`, `VERY HIGH`, `HIGH`, `MODERATE`, `UNSCORED`) + high-contrast colour + text label + **evidence grade letter (`A`/`B`/`C`)**.
     - **Uncertainty ring** scaled proportionally to conformal interval width (`interval_high - interval_low`).
     - Keyboard-focusable markers (`Tab` / `Enter` / `Space`) opening the accessible side panel (with `aria-live="polite"` announcement).
   - **Accessible text/table alternative** below or toggleable beside the map so screen-reader and keyboard-only users can inspect all 24 sites without relying on canvas/map clicks.
   - **Controls & filters**:
     - **Monthly time slider** (`2025-01` to `2025-12`) replaying snapshots from `results.json` (never live-fetched; `2025-01`/`2025-02` show honest `UNSCORED` state).
     - Filters: **Stratum**, **Category**, **Evidence grade**.
     - Layer toggles: **Sites** (on by default), **Interpolated surface** (**OFF by default**; when toggled on, clearly labelled *"Interpolated preview from 24 points — not measured between sites"*).
   - **Side summary panel** on site selection: site name, stratum, selected month, score + 90% interval + category + margin, evidence grade + plain-English reason, cloud fraction / scene count, discharge source, link to `/sites/[site_id]`.

3. **Site Detail Page (`/sites/[site_id]`)**:
   - Statically generated (`generateStaticParams`) for all 24 verified coastal sites.
   - Headline card: latest score, `90%` conformal interval, category + margin, evidence grade + `evidence_reason`, freshness metadata (`scene_count`, `cloud_fraction`, `discharge_source`, `discharge_age_days`).
   - **Monthly history chart** (Recharts/SVG with accessible title/desc + interval band) **paired with an HTML data table alternative** covering all 12 months (`2025-01`–`2025-12`, showing `"Unscored (boundary lag)"` / `"No clear satellite image"` honestly where null).
   - **Model attribution list** (horizontal bars + table) with the mandatory **non-causal disclaimer**.
   - Data-quality & provenance panel (SHA256 checksums, `data_card_url`, `target_level = 0`, `model_version`).

4. **Methods & Limits (`/methods`)**:
   - **Limitations appear FIRST** before any methodology summary or numbers (`AGENT.md` Section 10).
   - Plain-English explanation of: target ladder (currently Level 0 proxy only — `0` field records), honest `DEC-037`/`DEC-040` validation summary (Ridge vs. RF vs. Climatology vs. XGBoost flagged; `RQ1` not testable, `RQ2` `7.95%`, `RQ3` `90.21%`, `RQ4` Ridge `100%` / XGBoost `0%`), cloud masking & `46/288` missing months, evidence grades `A`/`B`/`C` with downgrade rules.
   - **Verified citations ONLY** (Appendix C: Biermann 2020, van Sebille 2020, Nechad 2010, Banik 2024 `Environ. Pollut. 342:123036`). Never cite unverified references.

5. **Downloads (`/downloads`)**:
   - Direct downloads of `results.json` (with SHA256 shown), `sites.geojson` (with SHA256 shown), **CSV export** generated cleanly from `results.json` (same exact numbers, `null` blank not `0`), plus links to Data Card, Model Card, and GitHub provenance receipts (`release/provenance/`).
   - Licence & attribution block for Copernicus Sentinel-2 L2A, ERA5, GloFAS v4.0, and OpenStreetMap.

6. **Status (`/status`)**:
   - Active release version, promoted UTC timestamp, `leakage_audit_status`, record counts (`288` total / `240` scored / `48` unscored), known issues (`no_gauge_access` on 24 sites; `0` field samples; XGBoost flagged below climatology), and optional non-blocking scoring-service `/health` probe (if `NEXT_PUBLIC_SCORING_SERVICE_URL` is set, clearly showing *"Free-tier service may sleep after inactivity"*).

7. **About (`/about`)**:
   - Project overview, **Prince S** (temporary sole owner, all roles per `DEC-008`), guide **Ms. Anu Priya A**, contact/repo link, open-science & real-data-only principles.

---

## 4. Visual Design & Accessibility Bar (`WCAG 2.1 AA`, `DEC-020`)

- Intentional coastal research aesthetic: crisp light editorial canvas (`#F4F7F9` / `#FFFFFF`), deep slate ink (`#0F2230`, contrast ≥ `10:1`), sea-glass teal primary accent (`#0B6E7D`), colourblind-safe categorical palette (distinct shapes + text labels always paired).
- Typography: clean sans-serif body + monospace numerals (`tabular-nums`) for scores, intervals, SHA256s, and dates.
- **Automated accessibility gate (`DEC-020`)**: **`0` automated `axe` WCAG 2.1 AA violations** across every route (`/`, `/sites/hooghly_mouth`, `/methods`, `/downloads`, `/status`, `/about`).
- Keyboard-only navigation works across nav, filters, time slider, map markers, side panel, and table views.
- Responsive layouts tested at desktop (`1280×800`) and mobile (`390×844`).

---

## 5. Acceptance Tests (required before marking B12 done)

1. `web` static/production build (`npm --prefix web run build`) exits `0` on **Node.js `v26.15.1`** with zero TypeScript errors.
2. **Release-sync integrity test**: `web/public/release/results.json` and `sites.geojson` match `release/current.json` SHA256 byte-for-byte.
3. **Vitest unit tests** (`npm --prefix web test`): verify category shape/label mapping, stale-data calculation, CSV export (nulls preserved as empty strings, never `0`), and forbidden-wording guard (`0` `"live map"`, `"safe beach"`, `"detects microplastic particles"`).
4. **Playwright E2E tests** (desktop `1280×800` + mobile `390×844`):
   - Home map renders 24 coastal sites with visible OpenStreetMap attribution and `"Updated monthly (scheduled)"` badge.
   - Changing the monthly slider updates displayed scores (`2025-01`/`02` show `UNSCORED`; `2025-12` matches exact `release/results.json` numbers!).
   - Filters (stratum, category, grade) filter displayed site count accurately.
   - Interpolated surface is **unchecked/hidden by default**.
   - Site detail page (`/sites/hooghly_mouth`) renders history chart + table alternative + non-causal disclaimer.
   - `/methods` renders limitations heading **before** results/metrics headings.
   - `/downloads` serves valid `results.json`, `sites.geojson`, and CSV.
5. **Accessibility audit (`@axe-core/playwright`)**: **`0` WCAG 2.1 AA violations** across all tested routes (`DEC-020`).
6. Zero secrets, model weights, or external tracking scripts in built client bundle.
7. `python ci/run_checks.py` passes on `Python 3.12.10` and `Node.js v26.15.1` with zero failures and zero unlogged skips.
8. *(Live deployment gate — requires `H5`)*: Vercel preview/production URL live and matches local E2E checks.

---

## 6. Open Choices for Prince S Approval (before B12 coding starts)

1. **Next.js version & routing**:
   - *Option A (Recommended)*: **Next.js App Router** (latest 15.x/16.x LTS compatible with Node `v26.15.1`, static export / Vercel standard) + **Tailwind CSS v4** + `leaflet` / `react-leaflet` + `recharts` + `@axe-core/playwright` + `playwright`.
   - *Option B*: Vite + React SPA (simpler static hosting, weaker per-site static SEO/routing).
2. **Chart library**:
   - *Option A (Recommended)*: **Recharts** (React-native SVG, responsive, crisp accessible table pairing).
   - *Option B*: Chart.js (`<canvas>` — harder to expose crisp SVG text/accessibility metadata).
3. **Interpolated surface layer**:
   - *Option A (Recommended)*: Simple client-side IDW (inverse-distance weighting) SVG/Canvas overlay **hidden by default** with bold disclaimer *"Interpolated preview from 24 points — not measured between sites"*.
   - *Option B*: Toggle placeholder explaining why 24 points do not support interpolation (even more conservative, fewer moving parts).

---

## 7. Out of Scope for B12

- FastAPI scoring service container (`B11`).
- Automated scheduled refresh (`B13`).
- Live Gemini chatbot panel (`B14`–`B15` — placeholder note only or added in Phase 6 so no broken UI ships).
- Interactive scenario sliders calling HF Space, email alerts, PDF report export, and Tamil interface (`B16`).

---

## 8. Cross-Role Review Checklist

Temporary single-member rule (`DEC-008`): Prince S reviews all three perspectives.
- **Product Designer**: 10-second clarity, plain English, `"Coastal risk map"` + `"Updated monthly (scheduled)"`, limitations first, colour never sole cue, OSM attribution visible, `axe` AA = `0`.
- **Full-Stack Developer**: Zero secrets/weights in bundle, static read from SHA256-verified release files, map independent of HF Space sleep, mobile/desktop Playwright pass.
- **AI/ML Engineer**: Exact number parity with `release/results.json`, nulls never shown as `0`, uncertainty rings proportional to interval width, non-causal attribution note, verified Appendix C citations only.
