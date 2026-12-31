# B16a Specification — Interactive Scenario Sensitivity Panel

- **Status**: **Implemented & verified locally (`axe` AA = `0`); live API awaits `H5` HF Space** (`2026-12-31`, `DEC-046`)
- **Build item**: B16a (`AGENT.md` Section 2 & 7; Blueprint v2.0 Sections 12, 13, 19, and 20)
- **Prerequisite**: B11 scoring service (`b22217a`) and B12 web app (`e81e5d5`)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Add a **`/scenario/`** page to `web/` where users can test **one predictor change at a time** (river discharge or rainfall within observed training bounds) against the B11 `/scenario` endpoint — **never blocking the Coastal risk map**.

## 2. Inputs & Offline Behaviour

- Reads active release context from `release/results.json` and `config/web.json`.
- Calls `POST {NEXT_PUBLIC_SCORING_SERVICE_URL}/scenario` **only** when `NEXT_PUBLIC_SCORING_SERVICE_URL` is configured (after `H5` HF Space deployment).
- When the scoring service is **not configured or sleeping**: displays a clear plain-English notice (*"Scoring service is unavailable or sleeping on the free CPU tier. The Coastal risk map continues to work normally."*) — **never fabricates a scenario score in the browser!** (`DEC-018`, `AGENT.md` Rule 8).

## 3. Outputs (when approved)

- `web/app/scenario/page.tsx` + `web/components/ScenarioPanel.tsx` (accessible form, single predictor selector, bounded slider + numeric input, live `aria-live` status, mandatory `caution` text returned with every result).
- Navigation link added to `SiteHeader.tsx`.
- Vitest + Playwright + `axe` WCAG 2.1 AA test (`0` violations on desktop & mobile).

## 4. Acceptance Test

1. Selecting a single predictor enforces observed `[min, max]` bounds client-side and clearly displays errors.
2. Offline/unconfigured state shows honest notice with zero fabricated numbers.
3. Mocked `/scenario` response in Playwright (`FIXTURE, NOT DATA` network stub) renders `base_score`, `scenario_score`, `delta`, `interval`, and mandatory `caution` wording.
4. `axe` WCAG 2.1 AA reports **`0` violations** on `/scenario/`.

## 5. Out of Scope

- Multi-predictor combinations (`B11` permits exactly 1 changed feature).
- Training/running models in the browser (`AGENT.md` Rule 8).
