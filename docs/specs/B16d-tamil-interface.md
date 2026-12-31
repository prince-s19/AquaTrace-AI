# B16d Specification — Tamil Interface (`EN` | `தமிழ்`)

- **Status**: **Implemented & verified locally (100% key parity & `axe` AA = `0` in English & Tamil)** (`2026-12-31`, `DEC-046`)
- **Build item**: B16d (`AGENT.md` Section 10; Blueprint v2.0 Sections 13, 19, and 20)
- **Prerequisite**: B12 web application (`e81e5d5`)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Add a clean, accessible **English / Tamil (`EN` | `தமிழ்`) language toggle** across the persistent header, footer disclaimer, freshness badge, home `Coastal risk map` controls/legend/labels, category names, and key headings so Tamil-speaking coastal users can read the screening system clearly — keeping scientific accuracy and zero overstated claims in **both** languages!

## 2. Translation Safety Rules

- Tamil text must preserve every claim boundary:
  - *"கடலோர இடர் வரைபடம்"* (`Coastal risk map` — never *"நேரடி வரைபடம்"* / "live map"!).
  - *"மாதாந்திர புதுப்பிப்பு (திட்டமிடப்பட்டது)"* (`Updated monthly (scheduled)`).
  - Never imply Sentinel-2 detects microplastic particles or gives beach safety advice (*"பாதுகாப்பான கடற்கரை"* / "safe beach" banned!).
- Native `<html lang="ta">` attribute updates when Tamil is selected.
- Choice persisted solely in `localStorage` (optional client preference, zero personal data, zero server storage).

## 3. Outputs (when approved)

- `web/lib/i18n.ts` — typed `en` and `ta` UI dictionary covering navigation, freshness badge, disclaimers, map controls, legend, screening band labels, evidence grades, and key page headings.
- `web/components/LanguageProvider.tsx` — React context + accessible `EN` / `தமிழ்` toggle button in `SiteHeader.tsx`.
- Vitest parity test ensuring **every** key in `en` exists in `ta` (zero missing strings!) and zero forbidden phrases appear in either language.
- Playwright + `axe` WCAG 2.1 AA test switching to `தமிழ்`, verifying translated heading + `<html lang="ta">`, and confirming **`0` AA violations**!

## 4. Acceptance Test

1. Vitest confirms 100% key parity between `en` and `ta` dictionaries.
2. Playwright clicks `தமிழ்` toggle → verifies heading changes to Tamil, `<html lang="ta">` is set, switching back to `EN` restores English.
3. `axe` WCAG 2.1 AA reports **`0` violations** in **both** English and Tamil views (desktop & mobile).

## 5. Out of Scope

- Machine-translating raw SHA256 hashes, site IDs, or scientific model version identifiers.
- Full Tamil translation of the English-only academic Data Card / Model Card prose (summaries remain clear in Tamil).
