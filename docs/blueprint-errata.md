# Blueprint Errata — AquaTrace AI: Ocean Edition

This document lists corrections and clarifications needed in the blueprint PDF (`docs/AquaTrace_AI_Full_Project_Blueprint.pdf`, v2.0). The PDF itself is not edited yet; this file is the authoritative patch list until a v2.1 PDF is issued.

Recorded: `2026-12-30` (linked decision-log entries: `DEC-001`, `DEC-002`, `DEC-003`).

---

## 1. Corrections required in Blueprint v2.0 PDF

| # | Page | Section / Figure | Current text in v2.0 PDF | Required correction | Reason |
|---|---|---|---|---|---|
| 1 | 15 | Section 13, opening line | `"The web app has one home page, which is the live map, and a set of supporting pages."` | Replace `"live map"` with `"Coastal risk map"`, paired with the actual schedule label (`"Updated daily"` or `"Updated weekly"`). | `AGENT.md` Section 2 forbids `"live"` for scheduled data. Decision `DEC-001`. |
| 2 | 15 | Section 13, Figure 8 (Site map diagram) | Top-left box: `"Home: live map"` | Change to `"Home: Coastal risk map"` (and note schedule badge beside it). | Same as #1 (`DEC-001`). |
| 3 | 11 | Section 9, `Result record` row | `"The full field list in Appendix B of the Word blueprint: score, interval, category, grade, freshness, versions"` | Point explicitly to the archived Word blueprint v1.0 (`docs/reference/AquaTrace_AI_Project_Blueprint.docx`, Appendix B, p. 25) until migrated into `release/` schema specs. | Blueprint v2.0 PDF only contains Appendix A (Glossary); no Appendix B exists in the PDF. Decision `DEC-002`. |
| 4 | 26 | Section 24, `Site list for the twenty-four sites` row | `"Confirm from the stratum rules in the Word blueprint"` | Point explicitly to Word blueprint v1.0 (`docs/reference/AquaTrace_AI_Project_Blueprint.docx`, Section 5.1, p. 7). | Stratum table is not reproduced inside the v2.0 PDF. Decision `DEC-002`. |
| 5 | 7 | Section 6, `ci` row | `"Workflow definitions for tests, scheduled refresh and release"` | Clarify: GitHub Actions requires YAML workflows in `.github/workflows/`; keep thin wrappers there calling scripts in `ci/`. | Matches amended `AGENT.md` Section 5. Decision `DEC-003`. |
| 6 | 3 | Section 1, Executive summary | `"AquaTrace AI is a research system with three parts."` | Align wording with `AGENT.md` Section 1: four parts (pipeline, scoring service, web map, grounded chat service). | Minor wording mismatch (v2.0 groups web map and chat together). |
| 7 | 9 | Section 8, Figure 4 | `"No: stop, keep last good release live, alert"` | Replace `"live"` with `"published"` (or `"active"`). | Prevents any confusion between hosting availability and `"live"` data claims. |
| 8 | 13 | Section 11, Figure 6 & Figure 7 | `"stays live"` / `"keep the last good release live"` | Replace `"live"` with `"published"` (or `"active"`). | Same as #7. |
| 9 | 16 | Section 13, Map behaviour | `"it does not fetch data live."` | Optionally clarify: `"it does not fetch new satellite scenes on demand."` | Already a negation (compliant), but clearer for non-technical readers. |
| 10 | 23 | Section 19, Phase 3 acceptance test | `"a failed run keeps the last good release live"` | Replace `"live"` with `"published"` (or `"active"`). | Same as #7. |
| 11 | 23 | Section 19, Phase 7 acceptance test | `"Demo runs live and from the recording"` | No claim violation (refers to live presentation vs. video backup). Keep or reword as `"in real time during the presentation"`. | Clarity only. |

---

## 2. Cross-reference correction in `AGENT.md` (for tracking)

| File | Section | Text | Note |
|---|---|---|---|
| `AGENT.md` | Section 3, Rule 10 | `"Use the status list in Appendix C of the blueprint."` | Appendix C is **not** in Blueprint v2.0 PDF (which ends at Appendix A). It lives in Word blueprint v1.0 (`Appendix C. Reference verification status`, p. 26). Migrate or update link once v1.0 is copied to `docs/reference/`. |

---

## 3. Notes on Word blueprint v1.0 (`AquaTrace_AI_Project_Blueprint.docx`)

The Word blueprint v1.0 is currently at `docs/AquaTrace_AI_Project_Blueprint.docx` (the team plans to copy/keep it in `docs/reference/`). It supplies:
- **Section 5.1 (p. 7)**: Stratum table (Large river mouths: 6, Estuaries and creeks: 6, Mangrove coast: 4, Urban open coast: 4, Rural open coast: 4; total: 24 sites).
- **Section 15.1 (p. 17)**: Suggested team allocation table (kept intact in the source document; currently superseded temporarily by `DEC-008`, which assigns all three roles to Prince S).
- **Appendix B (p. 25)**: Result record fields (`site_id`, `date`, `score`, `score_scale`, `interval_low`, `interval_high`, `coverage`, `category`, `category_margin`, `evidence_grade`, `target_level`, `scene_count`, `cloud_fraction`, `discharge_source`, `discharge_age_days`, `model_version`, `pipeline_version`, `attribution`, `data_card_url`).
- **Appendix C (p. 26)**: Reference verification status table.

When using Word blueprint v1.0 alongside v2.0, note these v1.0 items are superseded by v2.0 / `AGENT.md`:
- **`"live map"` occurrences in v1.0**: Table of Contents (Sec. 12), Section 11 Layer 5 (`L5`), Section 12 heading, Section 14 Must table, and Section 20.1 presentation outline — treat all as `"Coastal risk map"`.
- **Folder name in v1.0 Appendix A (p. 24)**: Lists `results` instead of `release`. Use **`release/`** per v2.0 Section 6 and `AGENT.md` Section 5.
- **Evidence grade wording (v1.0 Section 3, C1, p. 5)**: Defines A = calibrated against in-situ measurements, B = satellite and discharge only, C = model extrapolation outside the training range. Flagged in `docs/open-questions.md` (`OQ-008`) for team confirmation before B2/B10.
