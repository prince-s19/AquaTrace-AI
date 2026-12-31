# Phase 0 — Design, Dependency, Accessibility & Performance Audit

- **Date**: `2026-12-31`
- **Audited preview**: `http://127.0.0.1:4173` (commit `30ef90c`, `web/` static export of `v0.2.0-level0-provisional`)
- **Owner**: Prince S (temporary — all roles, `DEC-008`)
- **Status**: **Complete — awaiting Phase 0 approval before starting Phase 1 (`docs/design/system.md`)**

---

## 1. npm Package & Licence Verification (Live `npm view` results)

All eight requested packages **exist on npm** and were verified directly from the registry:

| Package | Latest Stable | Licence | Official Repository | Decision |
|---|---:|---|---|---|
| `@astryxdesign/core` | `0.7.36` | MIT | `github.com/meta/astryx` | **Do not install** — pre-1.0, requires `@stylexjs/stylex ^0.19.0` compiler integration with Next.js `16.5.3` Turbopack static export |
| `@stylexjs/stylex` | `0.19.2` | MIT | `github.com/facebook/stylex` | **Do not install** — paired with Astryx only |
| `@astryxdesign/theme-neutral` | `0.7.36` | MIT | `github.com/meta/astryx` | **Do not install** — paired with Astryx only |
| `@astryxdesign/cli` | `0.7.36` | MIT | `github.com/meta/astryx` | **Do not install** — CLI generator not needed without Astryx |
| `motion` | `15.1.0` | MIT | `github.com/motiondivision/motion` | **Do not install** — GSAP chosen as single motion engine (`DEC-048`); no React layout animation identified that GSAP `Flip` cannot handle |
| `motion-ai` | `14.5.0` | MIT | `github.com/motiondivision/ai-kit` | **Do not install** — agent-skills/MCP installer, not a runtime UI dependency |
| `gsap` | `3.15.1` | **Standard 'no charge' license** (`https://gsap.com/standard-license`) | `github.com/greensock/GSAP` | **Recommended single motion engine** *(flag for Prince S approval: free for public/research apps, not OSI MIT)* |
| `@gsap/react` | `2.1.2` | **GSAP standard license** | `github.com/greensock/react` | **Recommended React hook (`useGSAP()`)** paired with `gsap` |

**Verified self-hosted font packages (all SIL Open Font License `OFL-1.1`, ready for Phase 1):**

| Package | Version | Licence | Role |
|---|---:|---|---|
| `@fontsource/inter` | `6.0.2` | `OFL-1.1` | UI & tabular figures |
| `@fontsource/noto-sans-tamil` | `6.0.1` | `OFL-1.1` | Tamil interface |
| `@fontsource/jetbrains-mono` | `6.0.2` | `OFL-1.1` | SHA256 checksums, release tags & version strings |

**Astryx vs. plain CSS custom properties (`DEC-048`):**
We recommend **plain CSS custom properties** built from our own Coastal Hydrographic Atlas tokens instead of `@astryxdesign/core` + `@stylexjs/stylex`. Reasons: (1) avoids pre-1.0 StyleX/Turbopack build risk on Next.js `16.5.3` static export, (2) zero extra runtime JS against our mobile performance baseline (`71`), (3) native light/dark mode + print CSS + full WCAG control. *If Prince S prefers Astryx anyway, say so before Phase 1 and we will test `npx @astryxdesign/cli init` cleanly.*

---

## 2. Primary Motion Engine Decision (`DEC-048`)

- **Chosen engine**: **GSAP `3.15.1` + `@gsap/react` `2.1.2`** (single motion engine; plugins registered per module only, never globally).
- **Rejected alternative**: `motion` (`15.1.0`) — running two animation engines adds bundle size and conflicting `prefers-reduced-motion` handling.
- **Note**: Zero packages installed during Phase 0; installation waits for Phase 0 approval (and confirmation of GSAP's non-MIT *Standard 'no charge' license* per `AGENT.md` Section 11).

---

## 3. Code, Data Provenance, Accessibility & UX Audit (with File & Line)

### A. Data provenance & fallback strings
- **Confirmed real release**: `v0.2.0-level0-provisional` and `Latest composite: 2025-12` rendered in the UI **do** come from the real SHA256-verified `release/current.json` and `release/results.json` (`288` real Copernicus records, `B10` gate `PASS`, commit `e5fe60c`).
- **Hardcoded fallback date strings to remove (replace with honest empty state)**:
  - `web/lib/release.ts:55` — `return months[months.length - 1] ?? "2025-12";`
  - `web/components/CoastalMapClient.tsx:55` — `const defaultMonth = months[months.length - 1] ?? "2025-12";`
  - `web/components/CoastalMapClient.tsx:218-221` — falls back to `feat.properties.evidence_grade` / `"GloFAS v4.0"` when `selectedRec` is missing instead of showing an explicit empty state.

### B. External network calls (runtime audit via Playwright)
- **External font / script / analytics CDNs**: **`0`** calls detected.
- **External map tiles on `/`**: **`15` requests** to `https://tile.openstreetmap.org/5/...png` (expected for OpenStreetMap basemap per `DEC-007`). Must be distinguished cleanly from forbidden external font/script/CDN calls in Phase 5's network test.

### C. Missing Tamil translations (incomplete i18n coverage)
Visible in `baseline_desktop_ta.png` and `baseline_mobile_ta.png`:
- `web/app/page.tsx:16-20` — `"How to read this map"` notice box is English-only.
- `web/components/SiteHeader.tsx:82-84` — `"Archive snapshot (365 days since end of 2025-12)"` is English-only.
- `web/components/CoastalMapClient.tsx:99-360` — all filter labels, dropdown options, checkboxes, legend, side panel labels, evidence reasons, and table headers are English-only.
- `web/app/sites/[site_id]/page.tsx`, `web/app/scenario/page.tsx`, `web/app/methods/page.tsx`, `web/app/downloads/page.tsx`, `web/app/status/page.tsx`, `web/app/about/page.tsx` — body content is English-only.
- `web/lib/format.ts:11-65` — category labels, stratum labels, and feature labels have no Tamil map yet.

### D. Visual, Layout & Interaction Issues (from screenshots + Lighthouse)
- **Mobile Tamil header bloat (`web/app/globals.css:99-125`, `baseline_mobile_ta.png`)**: wraps into **4 stacked rows**, consuming nearly half the `390×844` viewport above the fold. Needs a collapsible mobile navigation drawer/disclosure.
- **Top spacing gap (`web/app/globals.css:167`, `baseline_mobile_en.png`)**: `<h1>` sits very close to the freshness bar bottom border on mobile.
- **Dense marker overlap (`web/components/CoastalMapCanvas.tsx:125-175`, `baseline_desktop_en.png`)**: 12 coastal markers along Odisha–Andhra (`Subarnarekha` to `Godavari`) overlap at initial zoom `5`, partially hiding shapes and `B`/`C` letters; southern Tamil Nadu / Thoothukudi sites sit below the initial desktop map fold. Needs better `fitBounds` framing + tighter marker offset/cluster disclosure.
- **Default browser blue slider/checkbox (`web/components/CoastalMapClient.tsx:108`)**: unstyled native range slider clashes with Ocean Teal (`#0B6270`).
- **Lighthouse `label-content-name-mismatch` (`web/components/SiteHeader.tsx:64-67`)**: language button visible label is `"தமிழ்"` while `aria-label` is `"Switch interface language to Tamil"` (visible label not contained in accessible name).
- **Console errors (`Lighthouse best-practices = 92`)**: investigate console warning/error on `/` (likely offline/failed tile or hydration note) during Phase 5.
- **Missing product-grade states**:
  - No dark-mode CSS token theme (`prefers-color-scheme` or toggle).
  - No Next.js `error.tsx` / `not-found.tsx` / `loading.tsx` skeletons.
  - No copy-to-clipboard button + screen-reader confirmation for SHA256 checksums (`downloads/page.tsx`, `sites/[site_id]/page.tsx`).
  - No dedicated **no-release empty state** if `release/results.json` is empty/missing.
  - No compare-two-sites panel (`Phase 3 Draggable + Arrow keys`).

---

## 4. Baseline Bundle Sizes & Lighthouse Mobile Scores (`2026-12-31`)

### A. Static Bundle Sizes (uncompressed `web/out/`)
- **Total static JS**: **`1,180.6 KiB`** across `13` chunks
  - Largest chunks: `2z7aa383k1ef3.js` (`420.8 KiB` — Recharts), `1w998bag4a2ul.js` (`224.2 KiB`), `422pi3kf4bgil.js` (`163.7 KiB`), `37dev42fola_s.js` (`152.2 KiB`), `0cz1d0mv5g_q7.js` (`110.0 KiB`)

| Route | HTML (uncompressed) | JS refs | JS sum (uncompressed) |
|---|---:|---:|---:|
| `/` | **`596.0 KiB`** *(all 288 records embedded in RSC HTML!)* | 7 | `564.6 KiB` |
| `/scenario/` | `10.2 KiB` | 7 | `551.9 KiB` |
| `/sites/hooghly_mouth/` | `66.1 KiB` | 7 | **`968.3 KiB`** *(Recharts loaded)* |
| `/methods/` | `24.2 KiB` | 6 | `547.5 KiB` |
| `/downloads/` | `14.8 KiB` | 6 | `547.5 KiB` |
| `/status/` | `15.2 KiB` | 7 | `548.7 KiB` |
| `/about/` | `12.1 KiB` | 6 | `547.5 KiB` |

### B. Baseline Lighthouse Mobile (`http://127.0.0.1:4173/`, `form-factor=mobile`)
- **Performance**: **`71 / 100`** (`FCP: 3.9 s`, `LCP: 3.9 s`, `TBT: 340 ms`, `CLS: 0`, `Speed Index: 3.9 s`, `TTI: 8.8 s`, total transfer: `1,955 KiB`)
- **Accessibility**: **`100 / 100`** *(1 warning: `label-content-name-mismatch` on language button)*
- **Best Practices**: **`92 / 100`** *(warnings: `errors-in-console`, `image-size-responsive`, `valid-source-maps`)*
- **SEO**: **`100 / 100`**

### C. Proposed Phase 5 Performance Budgets (locked BEFORE redesign!)
- Lighthouse mobile **Performance >= `85`**, **Accessibility = `100`**, **Best Practices >= `96`**, **SEO = `100`**
- **`/` HTML <= `120 KiB`** (move full 288-row archive to fetched static `/release/results.json` instead of inlining into RSC HTML!)
- **`CLS == 0.00`**, **`LCP <= 3.0 s`**, **`TBT <= 200 ms`**
- **Non-map/non-chart route JS <= `560 KiB`** uncompressed; **GSAP plugins strictly code-split** per module!

---

## 5. Baseline Screenshots Captured
Stored in conversation artifact directory:
- `baseline_desktop_en.png` (`1280×800`, English)
- `baseline_desktop_ta.png` (`1280×800`, Tamil)
- `baseline_mobile_en.png` (`390×844`, English)
- `baseline_mobile_ta.png` (`390×844`, Tamil)
