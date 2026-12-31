# Phase 1 — AquaTrace AI Design System (Material Design 3 + Coastal Hydrographic Atlas)

- **Date**: `2026-12-31`
- **Status**: **Updated to Material Design 3 (`m3.material.io`) — awaiting approval before Phase 2 (`docs/design/pages.md`)**
- **Decision**: `DEC-049` (adopts **Material Design 3** + **`@material/web` `2.5.0`**, `Apache-2.0`, seeded from Ocean Teal `#0B6270`; **zero M3 default purple**; Angular Material `material.angular.dev` is reference-only because this app uses React 19 + Next.js 16)
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Direction: Material Design 3 Token System × Coastal Hydrographic Atlas

Uses official **Material Design 3 (`--md-sys-*`)** colour roles, tonal surface containers, type scale, shape scale, elevation, and state layers — powered by **`@material/web` `2.5.0`** (`Apache-2.0`, verified on npm, last updated `2026-12-18`, `github.com/material-components/material-web`).
- **Strictly zero M3 default purple (`#6750A4`)**: all M3 roles are seeded from our **Ocean Teal `#0B6270`** coastal hydrographic palette.
- **Anti-slop rules preserved**: flat tonal elevation (no heavy drop shadows, no gradients, no glassmorphism, no emoji icons, no filler copy).
- **Framework honesty**: `material.angular.dev` is used strictly as a component-anatomy and accessibility reference (AquaTrace AI is React 19 + Next.js `16.5.3` static export, not Angular).

---

## 2. Official M3 Colour Roles & Verified WCAG 2.1 AA Contrast

### A. Light Theme (`:root` / `[data-theme="light"]`) — **17/17 PASS**
| M3 Token | Value | On Token / Hex | Ratio | Status |
|---|---|---|---:|---|
| `--md-sys-color-primary` | `#0B6270` | `on-primary` `#FFFFFF` | **`7.01:1`** | AAA/AA PASS |
| `--md-sys-color-primary-container` | `#CDE8ED` | `on-primary-container` `#05363E` | **`10.20:1`** | AAA PASS |
| `--md-sys-color-secondary` | `#3B5864` | `on-secondary` `#FFFFFF` | **`7.59:1`** | AAA PASS |
| `--md-sys-color-secondary-container` | `#D8E8EF` | `on-secondary-container` `#122933` | **`12.01:1`** | AAA PASS |
| `--md-sys-color-tertiary` | `#734C00` | `on-tertiary` `#FFFFFF` | **`7.60:1`** | AAA PASS |
| `--md-sys-color-tertiary-container` | `#FBE7BC` | `on-tertiary-container` `#3D2700` | **`11.59:1`** | AAA PASS |
| `--md-sys-color-error` | `#8F1D2C` | `on-error` `#FFFFFF` | **`8.82:1`** | AAA PASS |
| `--md-sys-color-error-container` | `#F9DCE0` | `on-error-container` `#560D17` | **`11.15:1`** | AAA PASS |
| `--md-sys-color-surface` | `#F6FAFB` | `on-surface` `#0C2230` | **`15.53:1`** | AAA PASS |
| `--md-sys-color-surface-container-lowest` | `#FFFFFF` | `on-surface` `#0C2230` | **`16.32:1`** | AAA PASS |
| `--md-sys-color-surface-container-low` | `#EFF4F6` | `on-surface` `#0C2230` | **`14.72:1`** | AAA PASS |
| `--md-sys-color-surface-container` | `#E7EFF2` | `on-surface` `#0C2230` | **`14.01:1`** | AAA PASS |
| `--md-sys-color-surface-container-high` | `#DFE9ED` | `on-surface` `#0C2230` | **`13.22:1`** | AAA PASS |
| `--md-sys-color-surface-container-highest` | `#D6E2E7` | `on-surface` `#0C2230` | **`12.35:1`** | AAA PASS |
| `--md-sys-color-on-surface-variant` | `#354C5C` | on `#FFFFFF` / `#E7EFF2` | **`8.98 / 7.70:1`** | AAA PASS |
| `--md-sys-color-outline` | `#556D7C` | on `#FFFFFF` | **`5.43:1`** | UI/AA PASS |
| `--md-sys-color-outline-variant` | `#C5D4DC` | decorative dividers only | — | Hairline |

### B. Dark Theme (`[data-theme="dark"]` / `prefers-color-scheme: dark`) — **16/16 PASS**
| M3 Token | Value | On Token / Hex | Ratio | Status |
|---|---|---|---:|---|
| `--md-sys-color-primary` | `#62CBD9` | `on-primary` `#042C33` | **`7.83:1`** | AAA PASS |
| `--md-sys-color-primary-container` | `#0F4C57` | `on-primary-container` `#C8EBF0` | **`7.57:1`** | AAA PASS |
| `--md-sys-color-secondary` | `#A9C7D4` | `on-secondary` `#0E2630` | **`8.82:1`** | AAA PASS |
| `--md-sys-color-secondary-container` | `#2A4551` | `on-secondary-container` `#D8EBF3` | **`8.27:1`** | AAA PASS |
| `--md-sys-color-tertiary` | `#F0C264` | `on-tertiary` `#362200` | **`9.10:1`** | AAA PASS |
| `--md-sys-color-tertiary-container` | `#5B3D00` | `on-tertiary-container` `#FBE7BC` | **`8.17:1`** | AAA PASS |
| `--md-sys-color-error` | `#FF9AA6` | `on-error` `#4B0B14` | **`7.68:1`** | AAA PASS |
| `--md-sys-color-error-container` | `#6D1622` | `on-error-container` `#FFD9DE` | **`9.08:1`** | AAA PASS |
| `--md-sys-color-surface` | `#0B1821` | `on-surface` `#E4EFF4` | **`15.38:1`** | AAA PASS |
| `--md-sys-color-surface-container-lowest` | `#08131A` | `on-surface` `#E4EFF4` | **`16.05:1`** | AAA PASS |
| `--md-sys-color-surface-container-low` | `#10202B` | `on-surface` `#E4EFF4` | **`14.21:1`** | AAA PASS |
| `--md-sys-color-surface-container` | `#152835` | `on-surface` `#E4EFF4` | **`12.94:1`** | AAA PASS |
| `--md-sys-color-surface-container-high` | `#1B3241` | `on-surface` `#E4EFF4` | **`11.37:1`** | AAA PASS |
| `--md-sys-color-surface-container-highest` | `#223B4C` | `on-surface` `#E4EFF4` | **`9.98:1`** | AAA PASS |
| `--md-sys-color-on-surface-variant` | `#B3C7D3` | on `#152835` | **`8.67:1`** | AAA PASS |
| `--md-sys-color-outline` | `#7C96A6` | on `#10202B` | **`5.36:1`** | UI/AA PASS |

---

## 3. Marker Colour-Vision-Deficiency (CVD) Verification

Simulated using **Viénot (1999) linear-sRGB matrices** (contrast measured against `#FFFFFF`):

| Band | Shape + Symbol | Base Hex | Protanopia | Deuteranopia | Tritanopia |
|---|---|---|---|---|---|
| `CRITICAL` | Square `■` | `#8F1D2C` | `#3F3B2C` (`11.2:1`) | `#5B5328` (`7.7:1`) | `#9D0024` (`8.5:1`) |
| `VERY HIGH` | Triangle `▲` | `#B5400B` | `#635600` (`7.3:1`) | `#7F7100` (`4.9:1`) | `#C81D37` (`5.7:1`) |
| `HIGH` | Diamond `◆` | `#8A5B00` | `#6C5E00` (`6.5:1`) | `#776905` (`5.5:1`) | `#974F4D` (`5.9:1`) |
| `MODERATE` | Circle `●` | `#1B6E8C` | `#5E6C8D` (`5.2:1`) | `#4F618C` (`6.1:1`) | `#007778` (`5.4:1`) |
| `UNSCORED` | Hollow dashed `○` | `#526470` | `#5F6371` (`6.0:1`) | `#5B6070` (`6.3:1`) | `#496768` (`6.1:1`) |

**Mandatory rule**: Shape + text + grade letter inside the marker + dashed outline for `UNSCORED` remain mandatory everywhere because protanopia narrows `VERY HIGH`/`HIGH` and deuteranopia narrows `MODERATE`/`UNSCORED`.

---

## 4. M3 Typography (`--md-sys-typescale-*`, Self-Hosted `OFL-1.1`)

- `--md-ref-typeface-brand`: `"Inter"`, `"Noto Sans Tamil"` (for `:lang(ta)`), system fallback — self-hosted via `@fontsource/inter` (`6.0.2`, `OFL-1.1`).
- `--md-ref-typeface-plain`: same + `Noto Sans Tamil` (`6.0.1`, `OFL-1.1`, `line-height: 1.65` on `:lang(ta)`).
- `--font-mono`: `"JetBrains Mono"` (`6.0.2`, `OFL-1.1`) for SHA256 checksums, release tags, model versions.
- Every numeric score, interval, count, and date uses `font-variant-numeric: tabular-nums`.

| M3 Scale Role | Size / Line-Height | Weight | Use |
|---|---|---:|---|
| `display-small` | `clamp(1.75rem, 2.8vw, 2.25rem) / 1.2` | 700 | Landing / page `h1` |
| `headline-small` | `1.375rem / 1.3` | 700 | Section `h2`, primary stat numerals |
| `title-medium` | `1.125rem / 1.4` | 600 | Card / side-panel titles |
| `body-large` | `1rem / 1.5` (`1.65` TA) | 400 | Prose (`max-width: 72ch`) |
| `label-large` | `0.875rem / 1.4` | 600 | M3 buttons, tabs, filter labels, chips |
| `label-small` | `0.8125rem / 1.4` | 400/600 | Captions, footnotes, mono checksums |

---

## 5. M3 Shape, Elevation, Motion, Spacing & Breakpoints

- **Shape (`--md-sys-shape-corner-*`)**: `extra-small: 4px` (inputs, badges, table cells) · `small: 8px` (buttons, banners, chips) · `medium: 12px` (M3 cards, side panel, map container, mobile drawer) · `full: 9999px` (pills, sliders, circular icon buttons, uncertainty rings).
- **Elevation**: Tonal surface hierarchy (`surface-container-lowest` through `highest`) replaces drop shadows. Level 1 shadow only on floating mobile menu drawer / map tooltip.
- **Spacing**: `4px` base grid (`--space-1: 4px`, `--space-2: 8px`, `--space-3: 12px`, `--space-4: 16px`, `--space-6: 24px`, `--space-8: 32px`, `--space-12: 48px`).
- **Motion (M3 easing mapped onto GSAP `CustomEase`)**:
  - `--md-sys-motion-easing-emphasized-decelerate`: `cubic-bezier(0.05, 0.7, 0.1, 1)` (entrances/drawers)
  - `--md-sys-motion-easing-standard`: `cubic-bezier(0.2, 0, 0, 1)` (state changes, Flip filters)
  - Durations: `short: 150ms` · `medium: 280ms` · `long: 450ms` (**hard cap `<= 600ms`**; `0ms` under `prefers-reduced-motion`).
- **Z-index**: `--z-base: 0` · `--z-map-overlay: 400` · `--z-appbar: 600` · `--z-drawer: 800` · `--z-dialog: 900` · `--z-skip: 1000`.
- **Breakpoints (M3 Window Size Classes)**: **Compact** `< 600px` · **Medium** `600–839px` · **Expanded** `>= 840px` (max container `1320px`).

---

## 6. Component Mapping to Official `@material/web` (`2.5.0`)

Per-component `"use client"` wrappers under `web/components/m3/` dynamically register Lit custom elements in the browser so Next.js `output: "export"` static prerendering remains **100% SSR-safe**:

| UI Component | M3 Component (`@material/web/*`) | Notes |
|---|---|---|
| Top app bar & nav | M3 Small Top App Bar + `<md-icon-button>` + `<md-text-button>` | Collapses into `<md-dialog>` / side sheet on Compact `< 600px` (fixes 4-row mobile Tamil header!) |
| Language & theme toggle | `<md-outlined-button>` / `<md-icon-button>` | Accessible name contains visible text (`"தமிழ்"` / `"EN"`) fixing Lighthouse warning |
| Freshness bar | M3 tonal `surface-container-low` strip + `<md-assist-chip>` (archive age) | Shows exact schedule + release or honest empty state |
| Filter strip & chips | `<md-slider>`, `<md-outlined-select>`, `<md-filter-chip>`, `<md-checkbox>` | Ocean Teal primary track; Flip animations on filter chip reorder |
| Map container | Tonal `surface-container-lowest` M3 Outlined Card (`12px` radius) + Leaflet | `fitBounds` framing all 24 sites; OSM attribution always visible |
| Marker legend | M3 Outlined Card strip (`surface-container-low`) | Shape + symbol + label + ring explanation (EN & TA) |
| Site card (side panel) | M3 Outlined Card + `<md-filled-button>` (open record) + `<md-outlined-button>` (compare) | Live region `aria-live="polite"` |
| Stat strip | M3 Tonal Cards (`surface-container-low`) | `tabular-nums` values |
| Interval display | Accessible inline SVG interval bar + tabular readout | Animated via GSAP `DrawSVGPlugin` on site page (`reduced-motion` instant) |
| Grade badge with reason | M3 Assist/Status Badge (`A`/`B`/`C`) + adjacent plain-language reason | Never standalone letter |
| Data table + SR alt | M3 Data Table (`surface-container-lowest`, sticky header, `tabIndex={0} role="region"`) | Honest empty state row when `0` matches |
| Chart + text alt | Recharts SVG (lazy chunk on `/sites/[site_id]/` only!) + 12-month HTML table | Never bundled on `/` |
| Empty state | M3 Outlined Card + clear headline + **one** `<md-filled-button>` next action | Used for missing release or `0` filtered sites |
| Error state (`error.tsx`) | M3 `error-container` banner + `<md-filled-button>` `"Try again"` | Single gentle wiggle allowed (reduced-motion off) |
| Loading skeleton | Tonal `surface-container-high` bars matching final layout height | Keeps **`CLS == 0.00`** |
| Status message | `aria-live="polite"` snackbar-style M3 `inverse-surface` bar | Announces filter counts, copies, language switch |
| Checksum copy control | Mono text + `<md-outlined-button>` `"Copy checksum"` | SR-announced confirmation |
| Print stylesheet | `@media print` overriding M3 surfaces to `#FFFFFF` / `#000000` | Hides app bar, drawer, buttons, map tiles |
