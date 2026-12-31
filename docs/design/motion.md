# Phase 3 — Motion Specification (GSAP `3.15.1` + Material Design 3 Easing)

- **Date**: `2026-12-31`
- **Decision**: `DEC-048`, `DEC-049`
- **Primary engine**: **GSAP `3.15.1` + `@gsap/react` `2.1.2`** (single engine; **no `motion` / `motion-ai`**)
- **Plugin registration rule**: Every plugin is imported and registered **only inside the client module that uses it**, never globally.

---

## 1. M3 Easing & Timing Tokens (`CustomEase`)

| Token | Value | Duration Cap | Use |
|---|---|---:|---|
| `atlasEmphasized` | `cubic-bezier(0.05, 0.7, 0.1, 1)` | `450ms` (`<= 600ms`) | Drawers, section reveals, route state entrances |
| `atlasStandard` | `cubic-bezier(0.2, 0, 0, 1)` | `280ms` (`<= 600ms`) | Filter `Flip` reorders, header hide/show, icon morph |
| `atlasFast` | `cubic-bezier(0.2, 0, 0, 1)` | `150ms` | Button press feedback, chip state toggle |
| `reducedMotion` | instant / opacity-only | `0ms` | Active whenever `prefers-reduced-motion: reduce` matches |

---

## 2. Allowed Plugin Map (Per-Module Registration Only)

| Plugin | Module | Purpose | Reduced-Motion Fallback |
|---|---|---|---|
| `ScrollTrigger` | `PipelineStages.tsx`, `MethodsProgressBar.tsx` | Reveal the 11 pipeline stages on scroll; update reading progress bar on `/methods/` | All 11 stages immediately visible (`opacity: 1`); static bar |
| `SplitText` | `HeroHeadline.tsx` | Subtle word entrance on landing headline only; keeps `<span class="sr-only">` full intact text and `aria-hidden="true"` on split fragments | Plain static `<h1>` |
| `Flip` | `CoastalMapClient.tsx` | Smoothly animate active-filter chips and site list reordering | Instant DOM swap |
| `DrawSVGPlugin` | `IntervalRing.tsx`, `PipelineStages.tsx` | Draw the 90% conformal interval arc on `/sites/[site_id]/` and connectors between pipeline stages | Full stroke drawn immediately |
| `CustomEase` | `lib/motion.ts` | Defines `atlasEmphasized` and `atlasStandard` curves aligned with M3 motion spec | Linear / instant |
| `Observer` | `SiteHeader.tsx` | Detects scroll direction to gently slide the sticky app bar out on scroll down and back on scroll up (stays visible when focused!) | Always visible (no hiding) |
| `ScrollToPlugin` | `SiteHeader.tsx` / anchor links | Smooth skip-to-content and in-page section jumps | Instant jump |
| `Draggable` | `CompareSitesDrawer.tsx` | Interactive split divider sliding between two selected coastal sites (`ArrowLeft`/`ArrowRight` mirror exact same step!) | Instant keyboard/button step |
| `MorphSVGPlugin` | `LayerToggleIcon.tsx` | Subtle morph between layer-on and layer-off SVG icon | Instant icon swap |
| `ScrambleTextPlugin` | **Not used on data or body** | Omitted in production bundle for clarity, trust, and bundle budget | — |
| `CustomWiggle` | **Error state only** | At most 1 subtle wiggle on `error.tsx` retry prompt | None |

## 3. Explicitly Banned Plugins (Never Imported or Bundled)

- `ScrollSmoother` (breaks native scroll & Leaflet panning)
- `Physics2DPlugin`, `PhysicsPropsPlugin` (physics on scientific data misleads)
- `PixiPlugin`, `EaselPlugin` (unnecessary second rendering engine)
- `TextPlugin` (no need)
- `MotionPathPlugin`, `MotionPathHelper` (no animation along geography)
- `InertiaPlugin` (not required beyond direct `Draggable` + Arrow keys; avoids extra bundle weight)
- `GSDevTools` (excluded from production builds)

## 4. Universal Safety Rules
1. `gsap.matchMedia()` checks `(prefers-reduced-motion: reduce)` in every animated module — never hides information.
2. Every UI transition is **`<= 600ms`**; zero animation runs longer than `5s`; nothing flashes `> 3×/s`; zero autonomous looping animations without a pause control.
3. Zero animation runs on the Leaflet map before `whenReady()` fires.
