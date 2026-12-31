# AquaTrace AI: Ocean Edition — Model Card

- **Version**: `v0.2.0` candidate (baseline `v0.1.0-level0-provisional`, `DEC-037`)
- **Training location**: **Google Colab ONLY** (`DEC-013`, enforced by `ci/check_no_local_fit.py` & `ci/check_model_run_record.py`)
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Limitations & Honest Model Performance (Read First)

- **Screening proxy only**: Predicts uncalibrated Level 0 Sentinel-2 red-band reflectance (`turbidity_index`) from hydro-meteorological drivers — **not** microplastic particle counts, **not** source attribution, and **not** health/safety advice.
- **No field validation yet (`RQ1`)**: `data/field/` has `0` in-situ records (`status = "not_testable_no_field_data"`).
- **Small sample size (`24` sites, `n = 194` complete lagged site-months)**: Simple regularised **Ridge** slightly outperforms both climatology and **XGBoost**. On this dataset, XGBoost is honestly flagged **`FLAGGED_did_not_beat_climatology`**.
- **Seasonal shift is hard**: Temporal holdout (Sep–Dec 2025 NE monsoon, `n = 71`) shows higher error (`RMSE 0.047652`) than spatial CV (`RMSE 0.035371`).
- **Attributions are NOT causal**: Feature contributions describe model weights only.

---

## 2. Recorded Google Colab Run (`DEC-037`, `models/run_record.json`)

- **Colab session**: `colab-2026-12-31-run1`
- **Exact Git commit**: `efa09ec6019df44692a0322863d3dc205c5c79aa`
- **Data window**: `2025-01-01` to `2025-12-31` · Seed: `42` · Leakage audit: **`PASS` (0 violations)**
- **Actual Colab runtime**: Python `3.13.18`, `numpy 2.4.6`, `pandas 2.2.3`, `scikit-learn 1.6.1`, `xgboost 3.4.1` (CI runtime: Python `3.12.10`, Node.js `v26.15.1`)

| Model / Check | Spatial CV RMSE | Spatial CV MAE | Notes |
|---|---:|---:|---|
| **Ridge regression** *(selected primary, `DEC-038`)* | **0.034794** | **0.026776** | Lowest error; beats climatology; exact linear attributions |
| Random Forest | 0.035043 | 0.027082 | Barely beats climatology |
| Climatology (site-mean) | 0.035068 | 0.027013 | Baseline benchmark |
| XGBoost (`v0.1.0`) | 0.035371 | 0.027160 | `FLAGGED_did_not_beat_climatology` |
| Random CV (RQ2 only) | 0.032558 | 0.025307 | `7.95%` optimism gap (`< 20%` locked threshold) |
| Temporal 8/4 holdout (`n = 71`) | 0.047652 | 0.042143 | Out-of-season NE monsoon test |
| LOOCV sensitivity | 0.032807 | 0.025873 | Aggregated only (`per_fold_r2_reported: false`) |

---

## 3. Research Questions Status (`DEC-020` Locked Thresholds — Read-Only)

- **RQ1**: `not_testable_no_field_data` (requires real `data/field/` sampling).
- **RQ2**: `gap_within_threshold` (`7.95%` < `20.0%`).
- **RQ3** (`90%` conformal intervals, target `85%–95%`, `DEC-040`):
  - **Ridge**: **`90.21%`** (`175/194`, mean width `0.106613`, half-width `±0.05349`) → **`meets_band`**.
  - **XGBoost**: **`90.21%`** (`175/194`, mean width `0.104834`) → **`meets_band`**.
- **RQ4** (`+25%` `glofas_discharge_mean_lag0` capped at `p95`, target `>= 90%`, `DEC-040`):
  - **Ridge**: **`100.0%`** (`179/179`) → **`meets_reference`**.
  - **XGBoost**: **`0.0%`** (`0/179`, `mean |SHAP|` on `glofas_discharge_mean_lag0` = `0.00012` vs `era5_wind_speed_10m_lag0` = `0.006066`) → **`below_reference`**.

## 4. Phase 4 Release Bundle (`v0.2.0-level0-provisional`, `DEC-040`)

- **Scored / unscored**: `240` scored (`2025-03` to `2025-12`), `48` unscored (`2025-01` & `2025-02` boundary lags honestly `null`).
- **Evidence grades (`DEC-021`/`DEC-026`)**: Grade `A = 0`, Grade `B = 272`, Grade `C = 16`.
- **Empirical quartiles**: `p25 = 0.066302`, `p50 = 0.072055`, `p75 = 0.078936`.
- **Release gate**: **`PASS`** (`0` violations across `288` records; `results_sha256`: `aaafdb9591d979949ee168e43ed3846d8632900c8c5b88f1ca96647e381f96fd`, `geojson_sha256`: `c9ae3890da8548546a639fdd1f8b0e89343292abcb35ac2364c89753e4071a04`).
