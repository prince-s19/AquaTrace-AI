# B6 Specification — Predictors Table and Feature Leakage Audit

- **Status**: **Done (code & audit gate passing; real 288-row execution pending local/Colab mount of backed-up B3 raw artifacts)** (`2026-12-31`, `DEC-033`)
- **Build item**: B6 (`AGENT.md` Section 7; Blueprint v2.0 Sections 8, 9, and 20 — Stages 6 and 7)
- **Prerequisite**: Phase 2 / B4 & B5 done (`DEC-031` commit `22e73b7`, `DEC-032` commit `7309d8c`)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Implement Pipeline **Stages 6 and 7**:
1. **Stage 6 (Predictors table)**: Join real, provenance-verified monthly features per site (`24` approved sites × `12` months in `2025-01-01` to `2025-12-31` = `288` site-month rows) from:
   - B3 **GloFAS v4.0** daily river discharge (EWDS, aggregated monthly — mean, max, p90 — with documented lag windows),
   - B3 **ERA5** monthly weather (CDS — precipitation, `total_evaporation` per live CDS rename noted in Run `#3`, 10m wind speed, 2m temperature),
   - B4 **Sentinel-2 L2A** monthly median composites and spectral indices (`ndvi`, `ndwi`, `turbidity_index`, `chlorophyll_index`),
   - B5 **calibration status** (`provisional_uncalibrated` while `data/field/` has `0` rows).
2. **Stage 7 (Feature & leakage audit gate)**: A **hard blocking gate** (`AGENT.md` Section 3 Rule 4; `DEC-020`: `leakage_audit_failures = 0`) that inspects the exact `(X, y)` pair before any training (B8) or release (B10). If any predictor leaks or deterministically reconstructs the target, the pipeline **stops** and writes a failure report.

---

## 2. Inputs

- `data/reference/sites.csv` — 24 verified sites (`DEC-028`), with `site_id`, `stratum`, `latitude`, `longitude`, `buffer_km`, `nearest_gauge_or_glofas_cell`, `distance_to_cell_km`.
- `config/study.json` — study window (`2025-01-01` to `2025-12-31`).
- `config/satellite.json` — cloud threshold (`0.4`), sensitivity thresholds (`[0.2, 0.3, 0.4]`).
- `config/evidence_grades.json` — downgrade thresholds (`DEC-026`: `>50%` cloud-loss months, `no_gauge_and_distance_to_cell_km_gt_15`).
- Verified B3 raw outputs + `release/provenance/*.provenance.json` (26 verified receipts, downloader commit `489a7f93bae8c09890a8687f9fc4a8abe8239dec`, 24 `no_gauge_access` records).
  - *Note*: Raw binary files (`.nc`, `.zip`, STAC JSONs) must be mounted/downloaded locally or from backed-up B3 artifacts into `data/raw/` (git-ignored) before running B6 on real data.
- B4 spectral index outputs and B5 calibration status report (`provisional_uncalibrated`).

---

## 3. Outputs

- `config/predictors.json` — versioned configuration (every constant has `value`, `reason`, `source`), containing:
  - GloFAS lag windows (proposed default: `0`, `1`, `2` months — **pending approval**, see Section 7),
  - feature allow-list vs. metadata-only columns (never silently pass IDs, timestamps, or flags into `X`),
  - leakage-audit numeric thresholds (proposed defaults marked **pending approval**, see Section 7).
- `pipeline/predictors.py` — Stage 6 builder:
  - matches each site to its nearest valid GloFAS ocean-boundary/river cell (updates `nearest_gauge_or_glofas_cell` and `distance_to_cell_km` report **without** silently mutating `sites.csv` — writes a separate cell-matching record for Prince S review),
  - computes monthly summaries and documented lags (`t`, `t-1`, `t-2`; boundary months `2025-01`/`2025-02` carry `null` + `missing_reason = "lag_before_study_window"`, **never** filled with `0.0`),
  - attaches `source_checksums`, `scene_count`, `valid_pixel_fraction`, `discharge_source`, `calibration_status`, and `missing_reason` flags on every row.
- `pipeline/leakage_audit.py` — Stage 7 blocking audit gate:
  - outputs structured JSON audit report (`audit_status: "PASS" | "FAIL"`, `violations: [...]`, `checked_features: [...]`, `target_name`, `target_level`, `commit_hash`, `input_checksums`).
  - Checks:
    1. **Name / explicit lineage ban**: rejects the target column itself and any known target-formula ancestor (directly blocks prototype fault `docs/prototype-audit.md` §2.1 where `water_turbidity_score`, `transport_potential`, `monsoon_intensity` were passed into `X`).
    2. **Constant / zero-variance check**: flags constant predictors (prototype fault: constant `monsoon_intensity = 1.525` and single global weather values).
    3. **Missing / silent-zero check**: fails if a predictor has unflagged silent `0.0` substitutions replacing missing extraction/download records.
    4. **Single-feature deterministic reconstruction probe**: flags any single feature that reconstructs `y` above the approved correlation / $R^2$ cutoff (see Section 7).
    5. **Exact formula / near-zero residual probe**: flags linear combinations that reconstruct `y` to near-exact precision (residual variance below approved tolerance), blocking deterministic target echoes.
    6. **Provenance completeness check**: every non-null predictor cell traces to a verified B3 SHA256 provenance record (`DEC-018`, `DEC-020`: `100%`).
- `tests/test_b6_predictors_and_audit.py` — unit tests using **`FIXTURE, NOT DATA`** inputs only:
  - lag boundary months yield `null` + explicit reason (never `0.0` or wrap-around),
  - prototype-style leaked feature set (`water_turbidity_score`, `transport_potential`, `monsoon_intensity` predicting `risk_score`) is **rejected (`FAIL`)** by `leakage_audit.py`,
  - missing provenance checksum is **rejected (`FAIL`)**,
  - constant weather/discharge column is flagged,
  - valid non-leaking fixture passes (`PASS`).

---

## 4. Handling Missing Data & Provenance (`DEC-018`)

- **No silent filling**: missing Sentinel-2 months (cloud > `40%`), missing lag months (`t-1` for `2025-01`), or missing gauge records remain `null` with an explicit `missing_reason`.
- **No `0.0` defaults**: unlike prototype `Cell 12`, failed or absent extractions never write `0`.
- **No random generators / hardcoded arrays**: `ci/check_no_rng.py` must report `0 violations` in `pipeline/`.
- **Evidence-grade metadata computed here (read-only flags)**: cloud-loss percentage over 12 months (`> 50%` → downgrade flag per `DEC-026`) and `no_gauge_and_distance_to_cell_km_gt_15` (`DEC-026`).

---

## 5. Acceptance tests (required before marking B6 done)

1. `config/predictors.json` passes `config/schema.py` validation (every constant has `value`, `reason`, `source`).
2. `leakage_audit.py` **blocks (`FAIL`)** a deliberately leaked `FIXTURE, NOT DATA` dataset modeled on the prototype (`water_turbidity_score`, `transport_potential`, `monsoon_intensity` predicting `risk_score`).
3. `leakage_audit.py` **blocks (`FAIL`)** a record missing provenance checksum linkage or carrying a constant placeholder column.
4. Boundary lag test confirms `2025-01` lagged features are `null` with `missing_reason = "lag_before_study_window"` (not `0.0`, not wrapped from `2025-12`).
5. Static guard `python ci/check_no_rng.py` exits `0` (`0 violations`).
6. Full suite `python ci/run_checks.py` passes on `Python 3.12.10` and `Node.js v26.15.1` with zero failures and zero unlogged skips.
7. *(Before closing B6 on real data)*: Running Stage 6 + 7 on real B3 downloaded files produces the 288-row predictor table with `100%` provenance checksum linkage and a logged cell-matching report (zero invented GloFAS cells).

---

## 6. Out of scope for B6

- Defining target formulas or target levels (`B7`).
- Model training, tuning, or fitting scalers (`B8`, Colab-only per `DEC-013`).
- Overwriting `data/reference/sites.csv` automatically without Prince S review.
- Downloading new external datasets (`B3` is complete; only backed-up/downloaded real B3 files are consumed).
- Adding unapproved Python dependencies without locking them in `requirements.lock`.

---

## 7. Open choices for Prince S approval (before B6 coding starts)

1. **GloFAS & weather lag windows**:
   - *Proposed*: `0, 1, 2` months (`t`, `t-1`, `t-2`) for discharge and precipitation (Captures monsoon-to-coastal transport lag; leaves 10 full lagged months inside the 12-month 2025 window).
   - *Alternative*: `0, 1` month only (preserves 11 full months, less lag history).
2. **Statistical leakage-audit thresholds** (for `config/predictors.json`):
   - *Proposed*: flag **FAIL** if any single feature achieves linear/rank $|r| \ge 0.98$ (or $R^2 \ge 0.95$) with `y`, **or** if an OLS probe on `X` hits $R^2 \ge 0.99$ (exact deterministic echo). These are audit safety gates, separate from locked `DEC-020` RQ thresholds.
3. **GloFAS cell-matching rule**:
   - *Proposed*: nearest wet/active river-discharge cell within `0.25°` (`~28 km`) of each site coordinate, recording exact `distance_to_cell_km` (flagging `> 15 km` for `DEC-026` B→C downgrade). Never silently snap to a dry land cell with `0` discharge.
4. **Heavy array deps** (`xarray`, `netCDF4`/`h5netcdf`, `numpy`, `pandas`):
   - Required to read real GloFAS `.nc` and ERA5 `.zip` files on Python `3.12.10` (must be added to `pyproject.toml` and hash-locked in `requirements.lock` before real-data Stage 6 runs). Approve adding these in B6 or keeping pure-stdlib parser where feasible? *(Recommended: lock `numpy`, `pandas`, `xarray`, `netCDF4` in B6 because real `.nc` NetCDF4 files need standard scientific readers.)*

---

## 8. Cross-role review checklist

Temporary single-member rule (`DEC-008`): Prince S reviews all three perspectives.
- **AI/ML Engineer**: Zero target leakage; prototype faults explicitly covered by negative tests; no silent zero fills; lag boundaries honest; GloFAS cell distances logged.
- **Full-Stack Developer**: Deterministic file outputs; schema-validated `config/predictors.json`; zero secrets; clean separation of `X` features vs. metadata columns.
- **Product Designer**: Plain-English `missing_reason` strings ready for the site data-quality panel and Coastal risk map.
