# Phase 4 — Micro-Interactions & Trust Feedback Specification (M3)

- **Date**: `2026-12-31`
- **Decision**: `DEC-049` (Material Design 3 state layers, focus rings, snackbar confirmations)

---

## 1. Interaction Inventory

| Element | Interaction & State Feedback | Accessibility / Reduced Motion |
|---|---|---|
| **Map markers** | Hover **and** keyboard focus (`Tab`) display a clear tooltip/summary card with site name, score, 90% interval, band shape+label, and grade letter+reason. Press selects site in side rail. | Exact parity between mouse hover and keyboard focus; zero colour-only cues |
| **Score count-up** | Animates **only** final real verified scores from `release/results.json` (`<= 450ms`). | Screen reader immediately receives exact final text (`aria-label`); instant final number under `prefers-reduced-motion` |
| **Focus rings** | `3px solid var(--md-sys-color-primary)` with `2px` offset visible on **every** interactive control (`:focus-visible`). | Meets WCAG 2.1 `2.4.7` & `2.4.11` |
| **Press states** | M3 tonal state-layer tint + crisp `scale(0.98)` press feedback (`150ms`) on buttons and filter chips. | Instant colour shift only under reduced motion |
| **Loading skeletons** | Flat tonal `surface-container-high` placeholders matching exact heights of map (`540px`/`380px`), side card, and stat strip. | Keeps **`CLS == 0.00`**; static tint under reduced motion |
| **Language toggle (`EN` \| `தமிழ்`)** | Swaps all visible copy via `i18n.ts` and updates `<html lang="ta">` while **preserving `window.scrollY` position** and selected site/month! | Visible text (`தமிழ்` / `EN`) included inside accessible name; announced politely via `aria-live` |
| **Theme toggle (`Light` \| `Dark`)** | Switches `[data-theme]` token set immediately (persisted locally in `localStorage`, zero PII). | Respects `prefers-color-scheme` on first visit |
| **SHA256 copy button** | Copies full 64-char hash to clipboard, changes label to `"Copied"` / `"நகலெடுக்கப்பட்டது"` for `2s`, and announces `"SHA256 checksum copied"` in `aria-live="polite"`. | Fallback selects text if Clipboard API unavailable |
| **Compare two sites** | Draggable divider + **`ArrowLeft` / `ArrowRight` keys** (`Home`/`End` extremes, `role="slider"`, `aria-valuenow`). | Identical state via pointer or keyboard |
| **Empty & error states** | Plain language explaining what is missing + **exactly one clear next action** (`"Clear filters"`, `"Try again"`, `"Open Downloads"`). | Single subtle wiggle allowed on error state only (reduced-motion off) |
