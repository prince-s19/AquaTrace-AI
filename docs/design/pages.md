# Phase 2 — Pages, Landing & Complete EN/TA Information Architecture (M3)

- **Date**: `2026-12-31`
- **Status**: **Proposed — awaiting Phase 2 approval before writing Phase 3 (`docs/design/motion.md`)**
- **System**: Material Design 3 (`@material/web` `2.5.0`, Ocean Teal `#0B6270` seed, `DEC-049`)
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Global M3 Shell (Every Route, EN & TA)

- **Top App Bar (Compact `< 600px` = 1 row + `<md-dialog>` nav sheet; Expanded `>= 840px` = 1 row, `56px` high)**:
  - Left: Wordmark `AquaTrace AI` (`Ocean Edition`).
  - Centre/Right: `Coastal risk map` (`/`), `Scenario` (`/scenario/`), `Methods & limits` (`/methods/`), `Downloads` (`/downloads/`), `Status` (`/status/`), `About` (`/about/`).
  - Controls: Theme toggle (`Light`/`Dark`), Language toggle (`தமிழ்` / `EN` — **accessible name includes visible text** so Lighthouse `label-content-name-mismatch` is resolved!).
  - **Scroll hide/show (`Observer`, Phase 3)**: hides smoothly on scroll down, returns immediately on scroll up or keyboard focus inside the header.
- **Persistent Freshness Bar (`surface-container-low`)**:
  - Schedule: `Updated monthly (scheduled)` / `மாதாந்திர புதுப்பிப்பு (திட்டமிடப்பட்டது)`.
  - Real release tag & latest composite month from `release/current.json` (or honest `"No verified release loaded"` empty state if absent — zero hardcoded `"2025-12"` fallback!).
  - Translated stale/archive `<md-assist-chip>` when age > `45` days.
- **Persistent Footer (`surface-container-low`)**: Translated claim-boundary disclaimer + OpenStreetMap & Copernicus attribution.
- **Error / Empty / Loading Files**: `web/app/error.tsx`, `web/app/not-found.tsx`, `web/app/loading.tsx` styled in M3 `error-container` / tonal skeleton bars sized to final layout (`CLS == 0.00`).

---

## 2. Home / Landing (`/`)

**Strict above-the-fold clarity (`EN` & `TA`):**
- **Headline (`display-small`)**: `Coastal risk map` / `கடலோர இடர் வரைபடம்`
- **One sentence — what it shows**: *"Relative proxy risk scores for 24 Bay of Bengal coastal zones, each paired with its month, 90% uncertainty interval, and evidence grade."*
- **One sentence — what it cannot show**: *"Sentinel-2 does not detect microplastic particles, and these bands are not beach, seafood, or regulatory safety advice."*
- **Schedule chip**: `Updated monthly (scheduled)` + real latest composite month.

**Hero Visual (strict real-data gate):**
- **When verified release exists** (`release/current.json` verified): renders the interactive **real Coastal risk map** using **`fitBounds` framing all 24 sites** (Thoothukudi port → Sundarbans) with `padding: [28, 28]`, non-overlapping responsive marker scaling, uncertainty rings, OSM attribution, and `Interpolated preview` **OFF by default**.
- **When no release exists**: renders the **11-stage pipeline method diagram** inside an M3 Outlined Card explicitly labelled **"Method diagram — not measured data"** / **"செயல்முறை வரைபடம் — அளவிடப்பட்ட தரவு அல்ல"**.

**Performance improvement (`audit.md` Phase 0 budget)**:
- Home page fetches `/release/results.json` statically from the same origin (zero external calls!) instead of serializing all 288 records into RSC HTML — cutting `/` HTML from **`596.0 KiB` down to `<= 120 KiB`**.

**Below the map on `/`:**
1. **M3 Filter Strip** (100% EN & TA): `<md-slider>` month scrubber, `<md-outlined-select>` stratum/band/grade, `<md-checkbox>` markers / interpolated preview, Flip-animated active-filter `<md-filter-chip>` strip with `"Reset filters"`.
2. **Site Summary Rail + Compare-Two-Sites Entry**: Selected site M3 Outlined Card (`aria-live="polite"`) with `<md-filled-button>` (`Open full site record`) + `<md-outlined-button>` (`Compare site`). When two sites are selected, opens the **Compare Drawer** (draggable split slider + Arrow keys!).
3. **Accessible 24-Site Data Table**: Keyboard-focusable scroll container (`tabIndex={0} role="region"`), sticky header, `<caption>`, honest M3 Empty State row if filters match `0` sites (`"Clear filters"` action).
4. **11-Stage Pipeline Method Section** (scroll-revealed via `ScrollTrigger` in Phase 3; **all 11 visible at once under `prefers-reduced-motion`**):
   1. Site & stratum table (`24` sites, `6/6/4/4/4`)
   2. Copernicus real downloads + SHA256 provenance
   3. Sentinel-2 SCL cloud masking
   4. Monthly median compositing & spectral indices
   5. Turbidity calibration check (`0` field rows → provisional)
   6. Hydro-met predictors (`GloFAS v4.0` + `ERA5`, lags `0/1/2`)
   7. Stage 7 leakage audit gate
   8. Target ladder (Level 0 proxy only)
   9. Spatial block CV (`Colab only`, `DEC-013`)
   10. Conformal 90% intervals & non-causal attributions
   11. Hard-blocking release gate & versioned pointer

---

## 3. All Supporting Routes (100% EN & TA)

| Route | Key M3 Layout & Content | Honest States & Controls |
|---|---|---|
| **`/sites/[site_id]/`** (24 static pages) | Breadcrumb + `Print or save PDF report` (`@media print`) · M3 Stat Strip (score, **DrawSVG interval ring + bar**, grade badge + reason) · Lazy Recharts SVG history chart + 12-month HTML table · Non-causal attribution bars · SHA256 checksum rows with **Copy button + SR confirmation** | Boundary lags (`2025-01`/`02`) show `"Unscored (boundary lag)"`; cloud-lost months show `"No clear scene"` — never `0` |
| **`/scenario/`** | Single-predictor M3 form (`<md-outlined-select>` + numeric input + `<md-filled-button>`) · Results card with base/scenario/delta/interval + mandatory `caution` | Honest offline banner when `NEXT_PUBLIC_SCORING_SERVICE_URL` is unset (zero fake browser scores!) |
| **`/methods/`** | **1. Limitations FIRST** (`tertiary-container` warning card) · Section progress bar (`ScrollTrigger`) · 11-stage pipeline · Evidence grades `A/B/C` · Honest spatial CV + `RQ1–RQ4` table (XGBoost flagged!) · Verified Appendix C references only | No unverified references (`Kumar 2022`, `Xu 2021`, `Ravi 2018` blocked) |
| **`/downloads/`** | 4 M3 Outlined Cards (`results.json`, `sites.geojson`, `aquatrace-results.csv`, Docs & Provenance) with **Copy SHA256** buttons · Licences & attribution card | Nulls remain blank in CSV, `null` in JSON |
| **`/status/`** | Active release stat strip · Release details + OSM provider-swap note (`DEC-007`) · Known issues list · Optional non-blocking `/health` probe (`<md-outlined-button>`) | Free-tier cold-start note always shown |
| **`/about/`** | Team table (`Prince S`, temporary sole owner `DEC-008`; `Ms. Anu Priya A`, guide) · Project hard rules · GitHub repo link | Plain, hype-free copy |

---

## 4. Complete Tamil Coverage Commitment (`100%` of UI Strings)

Every page — not just the header — resolves strings from typed `web/lib/i18n.ts` (`en` and `ta`), verified by a Vitest **100% key-parity test**:
- Navigation, mobile drawer label, theme toggle, freshness bar, **stale/archive age pill**
- Home headline, both claim sentences, `"How to read this map"`, filter labels, dropdown options, checkboxes, legend, empty state, compare drawer, 11 pipeline stages
- Category bands, stratum names, predictor feature names, evidence-grade plain-language templates
- Site detail, Scenario, Methods (limitations + table headers), Downloads, Status, About, Print button, Copy confirmation, Error & Not-Found pages
- Raw identifiers left untranslated intentionally: `site_id`, SHA256 hex, `YYYY-MM`, release tags, scientific journal citations.

---

## 5. Wireframe (Desktop `1280×800` & Mobile `390×844`)

```text
DESKTOP (>= 840px)
+-----------------------------------------------------------------------+
| AquaTrace AI  Ocean Edition | Map Scenario Methods Downloads ... [TA] |
| Updated monthly (scheduled) | 2025-12 | v0.2.0-level0-provisional     |
+-----------------------------------------------------------------------+
| Coastal risk map  (what it shows / what it cannot show)               |
+-----------------------------------------------------------------------+
| [Month Slider] [Stratum] [Band] [Grade] [x Markers] [ ] Interp.       |
| [Active Filter Chips (Flip)]                         [Reset filters]  |
+-------------------------------------------+---------------------------+
|                                           | Selected Site M3 Card     |
|        Real Leaflet OSM Map               | Band + Grade + Reason     |
|     (fitBounds: all 24 sites)             | Score / 90% Interval      |
|                                           | [Open record] [Compare]   |
+-------------------------------------------+---------------------------+
| Legend: ■ ▲ ◆ ● ○  |  Ring = 90% conformal interval                  |
+-----------------------------------------------------------------------+
| Accessible 24-Site Data Table (tabIndex=0 region)                     |
+-----------------------------------------------------------------------+
| 11-Stage Pipeline Method Section (ScrollTrigger / instant reduced)    |
+-----------------------------------------------------------------------+

MOBILE (< 600px) — 1-row app bar fixes 4-row Tamil header bloat!
+--------------------------------------+
| AquaTrace AI          [TA] [Theme][=]|
| Monthly · 2025-12 · v0.2.0...        |
+--------------------------------------+
| Coastal risk map                     |
| 1-line shows / 1-line cannot show    |
+--------------------------------------+
| [Compact Filter Strip]               |
+--------------------------------------+
| [Leaflet Map — 380px]                |
+--------------------------------------+
| [Selected Site M3 Card]              |
+--------------------------------------+
| [Scrollable Table (tabIndex=0)]      |
+--------------------------------------+
```
