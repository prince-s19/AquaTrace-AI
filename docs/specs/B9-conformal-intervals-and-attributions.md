# B9 Specification — Conformal Prediction Intervals, Attributions, and RQ4 Scenario Check

- **Status**: **Done** (`2026-12-31`, `DEC-040`) — real Colab run `colab-2026-12-31-b9-run1` verified (`RQ3`: Ridge `90.21%` & XGBoost `90.21%` `meets_band`; `RQ4`: Ridge `100.0%` `meets_reference`, XGBoost `0.0%` `below_reference`).
- **Build item**: B9 (`AGENT.md` Section 7; Blueprint v2.0 Sections 8, 10, and 20 — Stage 10)
- **Prerequisite**: Phase 3 complete (`DEC-037`, commit `a479317`: real `H7` Colab run `v0.1.0-level0-provisional`, Stage 7 leakage audit `PASS`)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Implement Pipeline **Stage 10**: produce honest **uncertainty intervals**, **model attributions**, **`RQ4` discharge-direction diagnostics**, and the **288 real site-month prediction records** needed by B10 (`release/results.json`).

**Carried from Phase 3 (`DEC-037`)**:
- On real Level 0 data (`n = 194`), **Ridge** achieved the lowest spatial block CV RMSE (`0.034794`, beating climatology `0.035068`), while **XGBoost** (`0.035371`) was honestly flagged `FLAGGED_did_not_beat_climatology`.
- B9 therefore evaluates conformal intervals, attributions, and `RQ4` for **both** Ridge and XGBoost (never hiding the weaker model), so Prince S can confirm which model is published as the primary served version.

---

## 2. Method

1. **Conformal prediction intervals (`RQ3`, `DEC-020`: nominal `90%`, target band `85%–95%`)**:
   - Compute **cross-conformal / split-conformal absolute residuals** strictly from **out-of-block spatial CV predictions** (using `MAPIE` in Colab or exact verified finite-sample quantile $\lceil (n+1)(1-\alpha) \rceil / n$ with $\alpha = 0.10$, matching `models/validation.py` — zero peeking at test blocks!).
   - Report **empirical coverage** and **mean interval width** on held-out spatial blocks directly against the locked `DEC-020` `85%–95%` band.
   - Note: `coverage` is reported honestly as `"meets_band"` or `"outside_band"` (never widen $\alpha$ silently to hit `90%`).
2. **Per-site-month attributions**:
   - **Ridge**: exact linear standardized contribution $w_j \cdot (x_j - \mu_j)/\sigma_j$ per predictor (sum + intercept equals exact prediction).
   - **XGBoost**: `shap.TreeExplainer` contributions per predictor.
   - Mandatory disclaimer carried on every attribution record: *"Attributions describe how the model weighs inputs, not causal proof of pollution."* (`Blueprint v2.0 Section 12`).
3. **`RQ4` scenario direction check (`DEC-020`: `>= 90%` site-scenario pairs)**:
   - On every valid site-month row, perturb `glofas_discharge_mean_lag0` (within the **observed** training range, e.g., `+25%` capped at observed `p95` — never extrapolate silently!).
   - Measure the share of pairs where predicted score increases with higher discharge; report honestly against the locked `90%` reference (`DEC-020`).
4. **Colab-only execution (`DEC-013`)**:
   - Fitting/calibration/SHAP generation runs **only in Google Colab** via `models/colab_uncertainty.py` (`AQUATRACE_COLAB_ENTRYPOINT = True`) + thin wrapper `models/AquaTrace_B9_Uncertainty.ipynb`.
   - Local/CI environments only validate schema, math helpers (finite-sample conformal quantile, coverage check, wording disclaimer), and exported metadata JSONs.

---

## 3. Inputs & Outputs

- **Inputs**:
  - Real audited `b6_b7_dataset.json` (`288` rows) + `audit_report.json` (`PASS`) from Drive.
  - `glofas_cell_matches.json` (`24/24` matched wet cells + distances for `DEC-026` B→C downgrade flags).
  - Locked `config/thresholds.json` (`DEC-020`, read-only), `config/evidence_grades.json` (`DEC-026`, read-only), `models/config.json`.
- **Outputs**:
  - `pipeline/uncertainty.py` — stdlib-only conformal quantile calculator, empirical coverage checker, `RQ4` reporter, and attribution schema validator (**zero `.fit()` calls**).
  - `models/colab_uncertainty.py` (`AQUATRACE_COLAB_ENTRYPOINT = True`) + thin `models/AquaTrace_B9_Uncertainty.ipynb`.
  - Colab outputs (saved to Drive + metadata committed cleanly without weights):
    - `predictions_with_intervals.json` (all `288` real site-month rows: `site_id`, `month`, `model_name`, `score`, `interval_low`, `interval_high`, `coverage = 0.90`, `evidence_grade`, `evidence_reason`, `attribution`, `source_checksums`, `missing_reason`).
    - `uncertainty_report.json` (`RQ3` spatial coverage + width, `RQ4` discharge direction `%`, model comparison Ridge vs. XGBoost, full `DEC-013` commit hash & checksums).
  - `tests/test_b9_uncertainty.py` (`FIXTURE, NOT DATA` math & contract tests).

---

## 4. Acceptance tests (required before marking B9 done)

1. Conformal quantile helper matches exact finite-sample formula on a `FIXTURE, NOT DATA` residual array and reports empirical coverage accurately (flags coverage `< 85%` or `> 95%` honestly).
2. Attribution check verifies Ridge contributions sum to prediction within tolerance (`1e-6`) and every attribution carries the non-causal disclaimer string.
3. `RQ4` reporter flags `< 90%` honestly as `"below_reference"`.
4. `ci/check_no_rng.py`, `ci/check_no_local_fit.py`, `ci/check_model_run_record.py`, and `ci/run_checks.py` all exit `0` on `Python 3.12.10` / `Node.js v26.15.1`.
5. **Human Colab gate**: Prince S runs `models/AquaTrace_B9_Uncertainty.ipynb` on real `b6_b7_dataset.json` and returns `uncertainty_report.json` + `predictions_with_intervals.json` (real `RQ3` and `RQ4` figures logged in `docs/decision-log.md`).

---

## 5. Open choices for Prince S approval (before B9 coding starts)

1. **Primary served model for v0.2.0 / B10 public map**:
   - *Option A (Recommended)*: **Ridge** (`spatial RMSE 0.034794`, beats climatology `0.035068`, exact transparent linear attributions, no overfitting on `n = 194`). Keep XGBoost metrics documented side-by-side in Model Card & comparison table for full transparency!
   - *Option B*: Keep XGBoost primary despite `FLAGGED_did_not_beat_climatology`.
2. **Conformal engine in Colab**:
   - *Option A (Recommended)*: Exact finite-sample split/cross-conformal quantile computed directly over our 4 outer spatial blocks (zero extra heavy dependency, deterministic, 100% transparent, auditable in `pipeline/uncertainty.py`), **or** install `MAPIE` + `shap` inside `models/requirements-colab.in` (blueprint Section 6 explicitly names `MAPIE` and `shap`). *Recommended: install `mapie` and `shap` in Colab per blueprint Section 6, cross-checked against our exact stdlib quantile function!*
3. **`RQ4` perturbation size**:
   - *Proposed*: `+25%` increase in `glofas_discharge_mean_lag0` capped at observed dataset `p95` (stays strictly inside observed training range, no fake extrapolation).

---

## 6. Out of scope for B9

- Generating the public release bundle or GeoJSON (`B10`).
- FastAPI scoring service (`B11`) or web map UI (`B12`).
- Tuning thresholds to force `RQ3` or `RQ4` to pass (`AGENT.md` Section 11).

---

## 7. Cross-role review checklist

Temporary single-member rule (`DEC-008`): Prince S reviews all three perspectives.
- **AI/ML Engineer**: Intervals computed strictly on out-of-block spatial residuals; Ridge vs. XGBoost compared honestly; non-causal attribution note mandatory.
- **Full-Stack Developer**: Zero `.fit()` outside `models/colab_uncertainty.py`; exact `DEC-013` metadata recorded; zero weights committed to Git.
- **Product Designer**: Plain-English uncertainty explanation and evidence-grade reason carried into every site-month record.
