# B8 Specification — Models, Nested Tuning, Spatial Validation, Ablations (Colab-Only Training)

- **Status**: **Done** (`2026-12-31`, `DEC-037`) — `H7` Google Colab run `colab-2026-12-31-run1` (`v0.1.0-level0-provisional`) passed Stage 7 leakage audit (`PASS`, 0 violations) and `ci/check_model_run_record.py` on commit `efa09ec6019df44692a0322863d3dc205c5c79aa`. Honest baseline flag logged (`XGBoost` spatial RMSE `0.035371` did not beat climatology `0.035068`; `Ridge` was lowest at `0.034794`).
- **Build item**: B8 (`AGENT.md` Section 7; Blueprint v2.0 Sections 8, 9, 10, and 20 — Stage 9)
- **Prerequisite**: B6 (leakage audit gate) and B7 (target ladder) approved and passing on real data
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Implement Pipeline **Stage 9 (Modelling and validation)**: reproducible training, nested spatial tuning, baseline comparisons, temporal holdout, ablations, and RQ1–RQ4 evaluation **using real, leakage-audited data only** — with model fitting executed **EXCLUSIVELY in Google Colab (`DEC-013`)**.

> **Hard boundary (`DEC-013`)**: Model fitting **never** runs on the local machine, in GitHub Actions CI, or inside the FastAPI scoring service (B11). Local & CI environments only edit code, run static checks, run unit tests on logic/contracts, and load already-trained versioned artefacts.

---

## 2. Models & Validation Design

### 2.1 Models (Blueprint v2.0 Section 10)
1. **Climatology / site-mean baseline** (required by `DEC-020`: `baseline_check_must_beat_climatology`).
2. **Ridge regression** (`scikit-learn`, inside a `Pipeline` with fold-local `StandardScaler`).
3. **Random Forest** (`scikit-learn`).
4. **XGBoost** (`XGBRegressor` — primary candidate model).

*All preprocessing (`StandardScaler`, imputers if any approved) MUST be fitted strictly inside each training fold inside a `scikit-learn` `Pipeline` — fixing prototype Cell 17 full-dataset scaler leakage (`docs/prototype-audit.md` §3.2).*

### 2.2 Validation Strategy (`AGENT.md` Section 3 Rule 5; Blueprint v2.0 Section 10)
1. **Primary — Spatial block cross-validation**:
   - Sites are grouped into geographic/stratum blocks so spatially close sites (e.g., Hooghly & Rasulpur at `14.1 km`, or neighboring mangrove creeks) stay in the same fold and never leak between train and test.
   - Outer folds evaluate out-of-site error (RMSE, MAE, Spearman $\rho$) with **95% site-level bootstrap confidence intervals** (`DEC-020`).
   - Exact block scheme: **pending approval** (see Section 8).
2. **Nested tuning**:
   - Hyperparameter search runs inside an **inner spatial CV** inside each outer training fold only; outer test folds are never touched during tuning.
3. **Temporal holdout**:
   - Train on first **8 months** (`2025-01` to `2025-08`), test on last **4 months** (`2025-09` to `2025-12`) matching `config/study.json`.
4. **Random-CV comparison (`RQ2`)**:
   - Run **solely** to measure optimism gap vs. spatial CV. If random CV appears `> 20%` better than spatial CV (`DEC-020` locked threshold), output states plainly: `"Random validation is unsuitable for this dataset."`
5. **LOOCV (sensitivity only)**:
   - Report **aggregated errors only** (overall RMSE, overall MAE).
   - **Never** compute or report per-fold $R^2$ (undefined for 1 test point — fixes prototype `UndefinedMetricWarning` / fake `R² = 1.000` fault!).
6. **Ablations & robustness**:
   - Predictor-group ablations: drop discharge / drop weather / drop static geography (or spectral group if disjoint), reporting $\Delta\text{RMSE}$ with bootstrap interval.
   - Cloud-threshold robustness: compare `20%`, `30%`, `40%` (`config/satellite.json`).
   - Target-scale robustness (if Level 1/2 later added, compare across levels).

---

## 3. Research-Question Reporting (`DEC-020` Locked Thresholds — Read-Only)

B8 reads `config/thresholds.json` **read-only** and reports every metric honestly (pass, fail, or `"not testable yet — no field data"` — **never** alters thresholds after viewing scores!):
- **RQ1**: Spearman $\rho$ vs. field measurement (target `>= 0.50`, 95% site-bootstrap CI excluding `0`). *While `data/field/` has 0 records, report `status = "not_testable_no_field_data"` (never report Level 0 proxy correlation as RQ1 field validation!).*
- **RQ2**: Random-CV vs. spatial-CV gap (`> 20%` → flag random validation unsuitable).
- **RQ3**: Conformal interval coverage (`85%–95%` band around nominal `90%`) — computed in **B9**, placeholder `"pending_B9"` in B8 report.
- **RQ4**: Share of site-scenario pairs where score rises with discharge (`>= 90%`).
- **Baseline check**: XGBoost spatial error vs. site-mean (climatology) baseline — if XGBoost fails to beat climatology, flag plainly as `"FLAGGED: did not beat climatology"`.

---

## 4. Mandatory `DEC-013` Enforcement (Colab-Only Training)

Carried verbatim from `DEC-013` and the earlier B8 stub:

1. **Repository layout (no new top-level folders — `AGENT.md` Section 5)**:
   - Shared library code (no top-level fit calls executed on import): `models/training.py` (functions callable only from the marked Colab entry point), `models/validation.py` (spatial block splits, bootstrap CI, aggregated LOOCV, RQ reporter), `models/config.json` (model hyperparameter grids, fixed seed, block scheme — every constant with `value`, `reason`, `source`).
   - Marked **Colab entry point**: `models/colab_train.py` containing the explicit header constant:
     `AQUATRACE_COLAB_ENTRYPOINT = True`
     and checking runtime guard (`os.environ.get("COLAB_RELEASE_TAG")` or `--confirm-colab-runtime` flag **plus** blocking if `GITHUB_ACTIONS == "true"` or `CI == "true"`).
   - Thin Colab notebook wrapper: `models/AquaTrace_B8_Train.ipynb` — **zero training logic in cells**; cells only clone the repo at a named **Git commit hash**, install locked deps, call `models/colab_train.py`, and upload outputs + run record to Hugging Face Hub / `release/`.
2. **CI Check 1 — `ci/check_no_local_fit.py`** (added to `ci/run_checks.py`):
   - AST scan across `pipeline/`, `models/`, and `service/` (excluding files explicitly declaring `AQUATRACE_COLAB_ENTRYPOINT = True`).
   - Fails if any disallowed file invokes training/fitting calls: `.fit(`, `.fit_transform(`, `.fit_predict(`, `xgb.train(`, `GridSearchCV(`, `RandomizedSearchCV(`, `cross_validate(`, `cross_val_score(` (inside `models/training.py`, fitting calls must only live inside explicitly tagged helper functions decorated/marked `@colab_only` and guarded by a runtime check refusing `CI=true` / `GITHUB_ACTIONS=true` / non-Colab execution — see Section 8 for exact strictness choice!).
   - *Any CI job that tries to fit a model must fail.*
3. **CI Check 2 — `ci/check_model_run_record.py`** (added to `ci/run_checks.py`):
   - Every model artefact metadata record (`*.model.json` / `run_record.json` under `models/` or `release/`) MUST contain:
     - `colab_session` (non-empty string identifying the Colab run),
     - `git_commit_hash` (full 40-char hex SHA matching a commit pulled before training),
     - `data_window` (`start_date`, `end_date`),
     - `random_seed` (recorded integer seed),
     - `input_file_checksums` (dict of every real input file path → SHA256, per `DEC-018`),
     - `library_versions` (actual `python`, `scikit-learn`, `xgboost`, `pandas`, `numpy` versions printed from runtime — fixes prototype Python `3.10` vs `3.13` mismatch!),
     - `leakage_audit_status == "PASS"` (referencing the B6 audit report checksum),
     - `model_version` (immutable version tag).
4. **Retraining / refresh boundary (cross-reference to B13)**:
   - Scheduled refresh (`B13`) runs **scoring and release stages only** — never training. Retraining is a manual Colab run approved by Prince S and recorded as a new model version.

---

## 5. Inputs & Outputs

- **Inputs**:
  - B6 audited predictor table + `audit_report.json` (`audit_status == "PASS"` — training refuses to start otherwise).
  - B7 target table (`target_level`, `source_checksums`).
  - `config/thresholds.json` (read-only), `config/study.json` (read-only), `models/config.json`.
- **Outputs (written by Prince S's Colab run to Hugging Face Hub / `release/` metadata — trained binary weights NOT committed to Git!)**:
  - Versioned model artefact on Hugging Face Hub (referenced by URI + SHA256 in repo metadata).
  - `run_record.json` (all required `DEC-013` + `DEC-018` fields above).
  - Evaluation summary JSON (spatial block CV, temporal 8/4 holdout, random-CV gap for RQ2, aggregated LOOCV sensitivity, ablations, climatology baseline check, RQ1/RQ2/RQ4 statuses).
  - Repo-side validation/guard code + tests (`models/validation.py`, `models/colab_train.py`, `models/AquaTrace_B8_Train.ipynb`, `ci/check_no_local_fit.py`, `ci/check_model_run_record.py`, `tests/test_b8_guards_and_validation.py`).

---

## 6. Acceptance tests (required before marking B8 done)

**Part A — Automated code & guard tests (run locally & in CI, ZERO model fitting!)**:
1. `ci/check_no_local_fit.py` exits `0` on clean repo and **exits non-zero** on a planted `FIXTURE, NOT DATA` snippet calling `.fit()` outside a Colab entry point.
2. `ci/check_model_run_record.py` **exits non-zero** if a `FIXTURE, NOT DATA` run record omits `colab_session`, `git_commit_hash`, `data_window`, or `input_file_checksums`, or has `leakage_audit_status != "PASS"`.
3. Runtime guard test confirms `models/colab_train.py` **refuses to run** when `CI=true` or `GITHUB_ACTIONS=true` or outside Colab.
4. Aggregated LOOCV helper test confirms it returns RMSE/MAE only and **never** returns or computes per-fold `R²`.
5. `RQ2` reporting test confirms a `> 20%` optimism gap flags random validation unsuitable; baseline test flags XGBoost when worse than climatology.
6. `python ci/check_no_rng.py` passes (note: deterministic fixed-seed ML seed lives in `models/config.json` and is logged, never used to generate data — verify `ci/check_no_rng.py` scope strictly keeps `pipeline/` RNG-free!).
7. `python ci/run_checks.py` passes on `Python 3.12.10` and `Node.js v26.15.1` with zero failures and zero unlogged skips.

**Part B — Human Colab execution gate (`H7`, required before closing B8)**:
8. Prince S runs `models/AquaTrace_B8_Train.ipynb` in Google Colab pulling the named commit hash on **real** audited B6/B7 outputs.
9. Run record passes `ci/check_model_run_record.py` with full commit hash, Colab session ID, `2025-01-01` to `2025-12-31` window, real input SHA256 checksums, actual Python/library versions, and `leakage_audit_status == "PASS"`.
10. Full metrics table (spatial CV, temporal 8/4, random-CV gap, aggregated LOOCV, ablations, climatology check, RQ1–RQ4) is reported honestly — failures reported as failures.

---

## 7. Out of scope for B8

- Conformal prediction intervals (MAPIE) and SHAP attributions (`B9`).
- Release bundle & public release gate (`B10`).
- FastAPI scoring service (`B11`) and web app (`B12`).
- Running any training job locally, in GitHub Actions, or in any automated schedule (`DEC-013`).
- Editing `config/thresholds.json` (`DEC-020`) after inspecting validation scores.

---

## 8. Open choices for Prince S approval (before B8 coding starts)

1. **Spatial block CV grouping (24 sites)**:
   - *Option A (Recommended)*: **4 latitude-region coastal blocks** (~6 sites per block: North Bengal/Sundarbans, Odisha, Andhra Pradesh, Tamil Nadu/Puducherry), ensuring Hooghly/Rasulpur (`14.1 km` apart) and nearby creeks stay inside the same block.
   - *Option B*: 5 stratum blocks (river mouth / estuary / mangrove / urban / rural — tests cross-ecosystem transfer, harder than geographic holdout).
2. **Strictness of `ci/check_no_local_fit.py`**:
   - *Recommended*: Put **all** `.fit()` / `xgb.train()` calls strictly inside `models/colab_train.py` (`AQUATRACE_COLAB_ENTRYPOINT = True`), so `pipeline/`, `service/`, and even other files in `models/` have **zero** fitting calls in the AST — simplest, zero loopholes, 100% auditable!
3. **Training dependencies & lock strategy**:
   - Confirm adding `scikit-learn`, `xgboost`, `mlflow` (or lightweight JSON experiment logger if avoiding heavy server deps) to a dedicated **`requirements-colab.lock`** (keeps local/CI Python 3.12 env lightweight!) vs. the main `requirements.lock`. *(Recommended: separate `requirements-colab.lock` for heavy training libs installed in Colab, pinned with versions; local/CI keeps `requirements.lock` fast and minimal.)*
4. **Fixed random seed** for reproducible model training in Colab (recorded in `models/config.json` & `run_record.json` — e.g., `42`). Confirm this is acceptable.

---

## 9. Cross-role review checklist

Temporary single-member rule (`DEC-008`): Prince S reviews all three perspectives.
- **AI/ML Engineer**: Spatial blocks prevent proximity leakage; fold-local scaling only; LOOCV never reports per-fold `R²`; RQ1 honestly marked `not_testable_no_field_data` while `data/field/` is empty; `DEC-020` thresholds read-only.
- **Full-Stack Developer**: `DEC-013` AST & run-record CI checks enforce Colab-only training; no weights committed to Git; zero secrets; separate Colab deps prevent CI bloat.
- **Product Designer**: Honest plain-English reporting of failures (e.g., if XGBoost fails to beat climatology or random CV misleads); no misleading `1.000` scores.
