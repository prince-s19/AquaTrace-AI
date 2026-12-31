# B7 Specification — Target Ladder (Levels 0, 1, and 2)

- **Status**: **Done (code & checks passing; Level 0 Option A approved; real `data/field/` currently 0 rows)** (`2026-12-31`, `DEC-034`)
- **Build item**: B7 (`AGENT.md` Section 7; Blueprint v2.0 Sections 8, 9, and 20 — Stage 8)
- **Prerequisite**: B6 approved and passing (`pipeline/leakage_audit.py` operational)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Implement Pipeline **Stage 8 (Target ladder)**: construct the target table for all `24` sites × `12` months (`2025-01` to `2025-12`) with **explicit target-level tags**, **provenance checksums**, **missing-data honesty**, and **zero silent clipping ceilings**.

Every single target value MUST carry its **level** (`0`, `1`, or `2`), **unit**, **scale note**, and **source**, so neither the model, nor the web map, nor the chatbot can ever confuse a Level 0 proxy screening score with a physical microplastic concentration (`AGENT.md` Section 2).

---

## 2. The Three-Level Target Ladder

| Level | Tag | Meaning | Current Real-Data Availability (`2026-12-31`) | Allowed User-Facing Claim | Eligible Evidence Grade (`DEC-021`/`DEC-026`) |
|---|---|---|---|---|---|
| **0** | `level_0_proxy` | Relative biophysical screening proxy built from documented coastal drivers (**not** a particle count or concentration) | **Available** (all 24 sites × 12 months once B6 runs on real B3 inputs) | "Relative proxy risk score (not a microplastic measurement)" | **Grade B** max (downgraded to **C** for extrapolation, `>50%` cloud loss, or `no_gauge_and_distance_to_cell_km_gt_15`) |
| **1** | `level_1_field_turbidity` | In-situ turbidity (`NTU` or `SPM mg/L`) from `data/field/` passing blank QC (`blank_qc_pass == true`) | **0 records** (`data/field/` empty) | "Locally calibrated turbidity estimate (proxy, not microplastic count)" | **Grade A** eligible *only* for turbidity calibration relation; still not microplastic concentration |
| **2** | `level_2_lab_microplastic` | Quality-controlled laboratory microplastic concentration (`particles/m³` or `items/L`) from `data/field/` with blank QC & protocol version | **0 records** (`data/field/` empty) | "Measured concentration (with blank QC, sample size, and lab uncertainty)" | **Grade A** eligible |

**Strict honesty rule (`DEC-018`)**: While `data/field/` contains `0` real records, **every row is Level 0 (`level_0_proxy`)**. B7 must never synthesize, estimate, or copy literature numbers into Level 1 or Level 2.

---

## 3. Critical Design Question — Fixing the Prototype's Two Target Faults

In the prototype (`docs/prototype-audit.md` §2.1–§2.2):
1. **Leakage fault**: The prototype built `risk_score = 40*turbidity + 35*transport + 25*monsoon` and then passed **those exact three variables** as predictors into XGBoost, producing a meaningless echo.
2. **Ceiling clipping fault**: The prototype labelled the score `"/100"` while clipping at **`120.0`**, causing **5 of 8 sites (`62.5%`)** to tie at `120.0`, destroying ranking.

**How B7 prevents both faults** (Prince S approval required on Option A vs. Option B below):
- **Option A — Out-of-feature external proxy (Recommended for scientific integrity)**
  - Build Level 0 proxy from a **strictly disjoint** set of biophysical indicators from `X`, **OR** target **a single measurable physical coastal quantity** (e.g., **next-month or concurrent uncalibrated Sentinel-2 turbidity index `B04` / `B04/B03`**, predicted from *hydro-meteorological* drivers only: lagged GloFAS discharge + ERA5 precipitation/wind/evaporation + static site stratum/geometry — **excluding** concurrent spectral bands from `X`!).
  - *Why recommended*: Zero circularity! Predicting real satellite-observed optical turbidity from real river discharge + weather is genuinely testable with spatial CV, has **no invented weights (`40/35/25`)**, has **no arbitrary `120.0` ceiling**, and produces real out-of-sample error metrics!
- **Option B — Documented weighted proxy index (`[0, 100]` continuous percentile/min-max, no `120.0` ceiling)**
  - Define a fixed transparent weighted screening index across the 24 sites (weights stored in `config/targets.json` with reasons), scaled strictly to `[0, 100]` without clipping; B6 leakage audit **forbids** passing any constituent indicator into `X` (so only disjoint lagged or external predictors enter `X`).
  - *Trade-off*: Closer to blueprint's multi-factor framing, **but** any fixed weights (`40/35/25` or similar) are judgement calls, not physical laws, and must be clearly framed as a heuristic screening index rather than a measurable quantity.

**Also check**: Regardless of Option A or B, B7 emits a **ceiling/saturation diagnostic** reporting the share of non-null rows tied at the min or max bound (flagging warning if `> 10%` of sites sit at the ceiling — draft value pending Prince S approval).

---

## 4. Inputs

- B6 predictor/metadata table and verified source checksums (`data/processed/` once generated from real B3 files).
- `data/field/` (optional; currently empty — **0 rows** for Level 1 and Level 2).
- `config/targets.json` — approved target definition, scale bounds, tie/saturation warning cutoff, and excluded-from-`X` lineage list (every constant carries `value`, `reason`, `source`).

---

## 5. Outputs

- `config/targets.json` — versioned target definition (pending approval of Option A vs. Option B in Section 7).
- `pipeline/targets.py` — Stage 8 target builder:
  - produces one target row per `(site_id, month)` with required schema:
    - `site_id`, `month`, `target_value` (`float | null`), `target_level` (`0 | 1 | 2`), `target_tag`, `target_unit`, `target_scale_note`, `source`, `source_checksums`, `missing_reason`, `at_min_bound`, `at_max_bound`, `disjoint_excluded_features` (consumed directly by B6 `leakage_audit.py`!).
  - promotes a site-month to Level 1 or Level 2 **only** when a QC-passed (`blank_qc_pass == true`) real `data/field/` row exists matching the site and window.
  - outputs a **target summary report** showing counts by level (`Level 0`, `Level 1`, `Level 2`), null count with reasons, min/max/percentiles, and exact `at_max_bound` count & percentage.
- `tests/test_b7_targets.py` — unit tests using **`FIXTURE, NOT DATA`** only:
  - confirms empty `data/field/` keeps `100%` of non-null rows at `target_level == 0`,
  - confirms a QC-failed Level 2 row (`blank_qc_pass == false`) is **rejected** and cannot upgrade a row to Level 2,
  - confirms valid QC-passed Level 1 / Level 2 fixture rows carry their correct level tag, unit, and source checksum,
  - confirms `disjoint_excluded_features` causes B6 `leakage_audit.py` to **fail** if any target ingredient slips into `X`,
  - confirms ceiling/saturation detector flags a prototype-like dataset with `5/8` (`62.5%`) rows tied at `120.0`,
  - confirms missing inputs yield `target_value = null` with `missing_reason` (never `0.0`).

---

## 6. Acceptance tests (required before marking B7 done)

1. `config/targets.json` passes `config/schema.py` validation (every constant has `value`, `reason`, `source`).
2. On the repository's real empty `data/field/`, **100%** of valid target rows carry `target_level = 0` (`level_0_proxy`), `0` rows claim Level 1 or Level 2, and every row has `source`, `source_checksums`, `target_unit`, and `target_scale_note`.
3. Cross-check with B6: passing any feature listed in `disjoint_excluded_features` into `X` triggers **`FAIL`** in `pipeline/leakage_audit.py`.
4. Ceiling/saturation test detects and flags `5/8` (`62.5%`) tied ceiling rows (prototype fault regression test).
5. `python ci/check_no_rng.py` exits `0` (`0 violations`).
6. `python ci/run_checks.py` passes on `Python 3.12.10` and `Node.js v26.15.1` with zero failures and zero unlogged skips.

---

## 7. Open choices for Prince S approval (before B7 coding starts)

1. **Level 0 target definition** (critical scientific choice — `AGENT.md` Section 8):
   - *Option A (Recommended)*: Uncalibrated **Sentinel-2 red-band turbidity index** (`B04` reflectance / `B04/B03` monthly median) predicted purely from **hydro-meteorological drivers** (lagged GloFAS discharge + ERA5 rain/wind/evap/temp + site characteristics), excluding all concurrent optical bands from `X`. Zero invented weights, zero circularity, real physical target.
   - *Option B*: Heuristic `[0, 100]` weighted composite index with weights approved by Prince S and stored in `config/targets.json`, strictly disjoint from `X`.
2. **Ceiling / saturation warning cutoff**:
   - *Proposed*: flag a warning if **`> 10%`** of non-null site-months tie at the exact minimum or maximum scale bound (catches prototype `62.5%` ceiling tie immediately).

---

## 8. Out of scope for B7

- Model training or evaluation (`B8`, Colab-only per `DEC-013`).
- Conformal intervals and SHAP attributions (`B9`).
- Collecting or inventing field turbidity / lab microplastic records (`DEC-018`).
- Claiming any Level 0 or Level 1 score equals microplastic particle concentration (`AGENT.md` Section 2).

---

## 9. Cross-role review checklist

Temporary single-member rule (`DEC-008`): Prince S reviews all three perspectives.
- **AI/ML Engineer**: Level 0/1/2 cleanly separated; zero target-predictor overlap (`disjoint_excluded_features` feeds B6 audit); no invented weights if Option A selected; no arbitrary `120.0` ceiling.
- **Full-Stack Developer**: Fixed contract matching Blueprint v2.0 Section 9 (`site_id`, `month`, `target_value`, `target_level`, `source`); `null` instead of `0.0` on missing inputs; deterministic outputs.
- **Product Designer**: Clear plain-English distinction between "proxy screening score" vs. "calibrated turbidity" vs. "measured lab microplastic".
