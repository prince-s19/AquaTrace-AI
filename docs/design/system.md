# Phase 1 — AquaTrace AI Design System (`Coastal Hydrographic Atlas`)

- **Date**: `2026-12-31`
- **Status**: **Proposed — awaiting Phase 1 approval before writing Phase 2 (`docs/design/pages.md`)**
- **Decision**: `DEC-048` (plain CSS custom properties, self-hosted `OFL-1.1` fonts, GSAP `3.15.1` motion tokens)
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Visual Identity & Anti-Slop Principles

The **Coastal Hydrographic Atlas** treats AquaTrace AI like a public scientific chart room — calm, flat, high-contrast, and legible on an older coastal phone.
- Zero decorative gradients, zero glassmorphism, zero purple accents, zero stock imagery, zero emoji icons, zero marketing filler.
- Structure encodes information: crisp `1px` rules replace drop shadows; colour is **never** the only cue.

---

## 2. Colour Tokens & Verified WCAG 2.1 AA Contrast

### A. Light Theme (Default)
| Token | Hex | Role |
|---|---|---|
| `--color-canvas` | `#EEF3F5` | Cool sea-mist page ground |
| `--color-surface` | `#FFFFFF` | Panels, header, tables, map frame |
| `--color-subtle` | `#F5F8FA` | Freshness bar, table headers, legend bar |
| `--color-ink-primary` | `#0C2230` | Headings, body, primary values |
| `--color-ink-secondary` | `#354C5C` | Metadata, nav links, labels |
| `--color-ink-inverse` | `#FFFFFF` | Text on dark buttons/badges |
| `--color-accent` | `#0B6270` | Ocean teal: links, active nav, focus ring, primary buttons |
| `--color-accent-hover` | `#084A55` | Hover/press accent |
| `--color-accent-soft` | `#E2F0F2` | Selected table row highlight |
| `--color-border` | `#C5D4DC` | Hairline structure rules |
| `--color-border-strong` | `#7A94A3` | Form control borders |
| `--color-warn-bg` / `--color-warn-border` / `--color-warn-ink` | `#FFF6E6` / `#9A6700` / `#614000` | Limitations, stale-data, unscored notices |

**Verified Light Contrast Ratios (all `>= 4.5:1` AA):**
- `#0C2230` on `#EEF3F5` = **`14.59:1`** · on `#FFFFFF` = **`16.32:1`**
- `#354C5C` on `#FFFFFF` = **`8.98:1`** · on `#F5F8FA` = **`8.42:1`** · on `#EEF3F5` = **`8.02:1`**
- `#0B6270` on `#FFFFFF` = **`7.01:1`** · `#084A55` on `#FFFFFF` = **`9.90:1`**
- `#FFFFFF` on `#0B6270` = **`7.01:1`** · `#FFFFFF` on `#0C2230` = **`16.32:1`**
- `#614000` on `#FFF6E6` = **`8.73:1`**
- Band badges: `CRITICAL` `#8F1D2C` on `#F9ECEE` = **`7.67:1`** · `VERY HIGH` `#9E3608` on `#FDF0EA` = **`6.31:1`** · `HIGH` `#734C00` on `#FBF5E6` = **`6.99:1`** · `MODERATE` `#145870` on `#EAF4F8` = **`7.07:1`** · `UNSCORED` `#435561` on `#EFF3F5` = **`6.94:1`**
- Grade badges: Grade `A` `#FFFFFF` on `#0B6270` = **`7.01:1`** · Grade `B` `#FFFFFF` on `#0C2230` = **`16.32:1`** · Grade `C` `#FFFFFF` on `#6F3B00` = **`9.12:1`**

### B. Dark Theme (`[data-theme="dark"]` / `prefers-color-scheme: dark`)
| Token | Hex | Verified Contrast |
|---|---|---|
| `--color-canvas` | `#0B1821` | `#E6EFF4` ink = **`15.44:1`** |
| `--color-surface` | `#112330` | `#E6EFF4` ink = **`13.79:1`** · `#AFC3CF` secondary = **`8.82:1`** |
| `--color-subtle` | `#162B3A` | `#AFC3CF` secondary = **`8.00:1`** |
| `--color-accent` | `#5AC1D1` | on `#112330` = **`7.64:1`** · `#0B1821` on `#5AC1D1` = **`8.56:1`** |
| `--color-accent-hover` | `#7FD4E0` | on `#112330` = **`9.48:1`** |
| `--color-warn-bg` / `--color-warn-ink` | `#2B210C` / `#FFD782` | **`11.54:1`** |
| Band badges (dark) | `CRITICAL` `#FF9AA6`/`#33161B` (**`8.20:1`**), `VERY HIGH` `#FFAD85`/`#321C11` (**`8.83:1`**), `HIGH` `#F2C96B`/`#2D240E` (**`9.74:1`**), `MODERATE` `#7ACBE8`/`#112936` (**`8.27:1`**), `UNSCORED` `#BACAD4`/`#1D2B35` (**`8.62:1`**) | ALL `>= 8.2:1` AAA |
| Grade `C` dark badge | `#0B1821` on `#E5A952` | **`8.68:1`** |

---

## 3. Marker Colour-Vision-Deficiency (CVD) Verification

Simulated using **Viénot (1999) linear-sRGB matrices** (contrast measured against `#FFFFFF` marker border/text):

| Band | Shape + Symbol | Base Hex | Protanopia | Deuteranopia | Tritanopia |
|---|---|---|---|---|---|
| `CRITICAL` | Square `■` | `#8F1D2C` | `#3F3B2C` (`11.2:1`) | `#5B5328` (`7.7:1`) | `#9D0024` (`8.5:1`) |
| `VERY HIGH` | Triangle `▲` | `#B5400B` | `#635600` (`7.3:1`) | `#7F7100` (`4.9:1`) | `#C81D37` (`5.7:1`) |
| `HIGH` | Diamond `◆` | `#8A5B00` | `#6C5E00` (`6.5:1`) | `#776905` (`5.5:1`) | `#974F4D` (`5.9:1`) |
| `MODERATE` | Circle `●` | `#1B6E8C` | `#5E6C8D` (`5.2:1`) | `#4F618C` (`6.1:1`) | `#007778` (`5.4:1`) |
| `UNSCORED` | Hollow dashed `○` | `#526470` | `#5F6371` (`6.0:1`) | `#5B6070` (`6.3:1`) | `#496768` (`6.1:1`) |

**Key finding**: Protanopia merges `VERY HIGH` (`#635600`) and `HIGH` (`#6C5E00`) into similar olive tones, and deuteranopia narrows `MODERATE`/`UNSCORED` hue distance. Therefore **shape + text + grade letter inside the marker + dashed outline for `UNSCORED`** are strictly **mandatory** on every map marker, legend item, and table badge — colour is never the sole cue.

---

## 4. Typography (Self-Hosted, Zero External CDN Calls)

All three families are verified **SIL Open Font License (`OFL-1.1`)** and will be self-hosted via `@fontsource/*` (zero runtime requests to `fonts.googleapis.com`!):
- **UI & tabular data**: `Inter` (`@fontsource/inter` `6.0.2`, weights `400, 600, 700`), `font-variant-numeric: tabular-nums` on every score, interval, date, count, and table cell.
- **Tamil interface**: `Noto Sans Tamil` (`@fontsource/noto-sans-tamil` `6.0.1`, weights `400, 600, 700`), applied via `:lang(ta)` with slightly taller line-height (`1.65`) for Tamil vowel marks.
- **Checksums & version IDs**: `JetBrains Mono` (`@fontsource/jetbrains-mono` `6.0.2`, weights `400, 600`).

### Type Scale
| Token | Size | Line-height | Weight | Use |
|---|---:|---:|---:|---|
| `--text-xs` | `0.8125rem` (13px) | `1.4` | 400/600 | Footnotes, legend meta, checksums |
| `--text-sm` | `0.875rem` (14px) | `1.45` | 400/600 | Freshness bar, table headers, labels |
| `--text-base` | `1rem` (16px) | `1.5` (`1.65` TA) | 400 | Body copy (`max-width: 72ch`) |
| `--text-lg` | `1.125rem` (18px) | `1.4` | 600 | Sub-sections, side-panel title |
| `--text-xl` | `1.375rem` (22px) | `1.3` | 700 | Page `h2`, primary stat numerals |
| `--text-2xl` | `clamp(1.65rem, 2.8vw, 2.25rem)` | `1.18` | 700 | Page `h1` (`Coastal risk map`) |

---

## 5. Layout, Spacing, Radii, Elevation, Motion & Z-Index Tokens

- **Spacing scale**: `--space-1: 0.25rem` · `--space-2: 0.5rem` · `--space-3: 0.75rem` · `--space-4: 1rem` · `--space-5: 1.5rem` · `--space-6: 2rem` · `--space-8: 3rem`.
- **Radii**: `--radius-sm: 3px` (badges, inputs, buttons) · `--radius-md: 4px` (panels, tables) · `--radius-full: 9999px` (uncertainty rings, status dots).
- **Elevation**: Flat by default (`--shadow-none: none`, `1px solid var(--color-border)`). Single subtle elevation `--shadow-panel: 0 2px 6px rgba(12, 34, 48, 0.08)` reserved solely for floating mobile nav drawer / map tooltips.
- **Z-index**: `--z-base: 0` · `--z-map-overlay: 400` · `--z-header: 600` · `--z-drawer: 800` · `--z-skip: 1000`.
- **Breakpoints**: `--bp-mobile: 640px` · `--bp-tablet: 960px` · `--bp-desktop: 1320px`.
- **Motion tokens (GSAP `CustomEase`, Phase 3)**:
  - `--dur-instant: 0ms` (reduced motion) · `--dur-fast: 150ms` (press, hover, focus) · `--dur-base: 280ms` (drawers, swaps, filter `Flip`) · `--dur-enter: 450ms` (section reveals, `<= 600ms` cap!).
  - `--ease-atlas: cubic-bezier(0.22, 1, 0.36, 1)` (calm, damped hydrographic ease — zero bounce on data!).

---

## 6. Component Specifications (18 Components)

1. **Header**: Single compact row (`56px` desktop) containing wordmark, nav links, theme toggle (`Light`/`Dark`), and **accessible language toggle** (`"தமிழ்"` / `"EN"` with matching visible text in `aria-label` fixing Lighthouse `label-content-name-mismatch`!). Collapses into a keyboard-accessible **Menu drawer** on mobile (`<= 960px`) so header + freshness bar never eat 50% of the screen!
2. **Navigation**: `<nav aria-label="Main navigation">` with `2px` bottom active underline (`aria-current="page"`), `44px` minimum touch targets on mobile.
3. **Freshness bar**: Full-width subtle strip below header showing exact schedule (`Updated monthly (scheduled)`), latest composite month from real release (or honest `"No verified release loaded"` empty state), release tag, and translated stale/archive pill when age > `45` days.
4. **Filter strip**: Responsive CSS grid with **teal custom-styled range slider** (touch thumb `22px`), stratum/band/grade selects, layer checkboxes, and Flip-animated active-filter chips with a `"Reset filters"` button.
5. **Map container**: `fitBounds` framing all 24 coastal zones from Thoothukudi to Sundarbans (`padding: [28, 28]`), zoom `5–11`, OSM attribution always visible, keyboard marker focus (`Tab`/`Enter`/`Space`), zero animation before map ready.
6. **Marker legend**: Shape + symbol + label + `"Ring width = 90% conformal interval"` + Tamil translations.
7. **Site card (side summary rail)**: Site name, stratum, selected month, band badge, grade badge + reason, tabular score/interval/scenes/cloud/discharge, link to `/sites/[site_id]/`, plus button to add site to the **Compare two sites** panel.
8. **Stat strip**: 3–4 flat bordered boxes (`tabular-nums` value, muted label, optional badge).
9. **Interval display**: Visual horizontal bar (`[interval_low, interval_high]` with score tick mark) paired with exact tabular text (`0.008 to 0.115`) — accessible SVG `role="img"` + text readout!
10. **Grade badge with reason**: Always renders letter (`A`/`B`/`C`) **adjacent** to its short plain-English / Tamil reason — never a standalone letter!
11. **Data table with SR alternative**: Keyboard-focusable scroll container (`tabIndex={0} role="region" aria-label="..."`), sticky `<th>` header, `<caption>`, tabular numeric alignment, honest empty state row when filters match `0` sites.
12. **Chart with text alternative**: Recharts SVG (`<title>` + `aria-label`, loaded **only** on `/sites/[site_id]/` via dynamic import!) paired directly with complete 12-month HTML table.
13. **Empty state**: Plain-language headline + short reason + **one clear next action** (e.g. `"Clear filters"` or `"View Downloads"`). Used whenever no release exists or filters return `0` sites.
14. **Error state (`error.tsx`)**: Plain-language failure summary (never apologetic or vague, zero stack traces) + `"Try again"` button + single gentle wiggle allowed only under reduced-motion-off.
15. **Loading skeleton**: Flat neutral shimmer bars (`prefers-reduced-motion` renders static tint) matching exact final height/width to keep **`CLS == 0.00`**.
16. **Status message (`aria-live="polite"`)**: Live region announcing filter count updates, month changes, checksum copy confirmation, and language switches.
17. **Checksum copy control**: Mono SHA256 value + `"Copy checksum"` button writing to clipboard and announcing `"Checksum copied"` to screen readers (resets label after 2s).
18. **Print stylesheet (`@media print`)**: Hides header/drawer/buttons/map canvas, keeps crisp `#000` on `#FFF` score, interval, grade, reason, 12-month table, non-causal note, SHA256s, and Appendix C citations.
