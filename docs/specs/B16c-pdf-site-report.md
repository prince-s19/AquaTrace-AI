# B16c Specification — Printable / PDF Site Report

- **Status**: **Implemented & verified locally (Playwright print-media check & `axe` AA = `0`)** (`2026-12-31`, `DEC-046`)
- **Build item**: B16c (`AGENT.md` Sections 2 & 10; Blueprint v2.0 Sections 19 and 20)
- **Prerequisite**: B12 site detail pages (`/sites/[site_id]/`)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Let any user save a clean, **print-ready PDF site report** directly from any `/sites/[site_id]/` page using native browser print (`window.print()`) paired with dedicated `@media print` CSS — **zero heavy server PDF binaries, zero third-party data transfer, zero stale duplicate numbers**.

## 2. Outputs (when approved)

- `web/components/PrintReportButton.tsx` — accessible button (`"Print or save PDF report"`) hidden in print output.
- Print stylesheet rules in `web/app/globals.css` (`@media print`) that:
  - hide interactive nav chrome and buttons,
  - keep crisp white background, black/slate high-contrast ink, page-break guards on tables,
  - include site coordinates, latest score, 90% conformal interval, band, evidence grade + reason, 12-month table, non-causal attribution note, source SHA256 checksums, and claim-boundary footer!
- Playwright verification checking button presence, visibility, and `@media print` layout + `axe` `0` violations.

## 3. Acceptance Test

1. Clicking `"Print or save PDF report"` invokes native print cleanly (verified via Playwright stub).
2. In emulated `print` media, header nav & print button are hidden while score, interval, grade, reason, limitations disclaimer, and SHA256 checksums remain visible.
3. `axe` WCAG 2.1 AA remains **`0` violations** on `/sites/hooghly_mouth/`.

## 4. Out of Scope

- Server-side headless-Chrome PDF generation service.
