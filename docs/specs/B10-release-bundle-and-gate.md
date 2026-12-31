# B10 Specification — Release Bundle and Hard Blocking Release Gate

- **Status**: **Done** (`2026-12-31`, `DEC-040`) — real `v0.2.0-level0-provisional` bundle (`288` Appendix B records, `240` scored / `48` unscored) PASSED all 7 hard-blocking release-gate checks (`0` violations).
- **Build item**: B10 (`AGENT.md` Section 7; Blueprint v2.0 Sections 8, 9, 11, 17, and 20 — Stage 11; Word blueprint v1.0 Appendix B)
- **Prerequisite**: B9 completed on real data (`predictions_with_intervals.json`, `uncertainty_report.json`)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Implement Pipeline **Stage 11**: assemble the **versioned public release bundle** (`release/results.json`, `release/sites.geojson`, `docs/data-card.md`, `docs/model-card.md`, `release/current.json`) strictly following **Word blueprint v1.0 Appendix B**, guarded by a **hard blocking release gate** (`pipeline/release_gate.py`).

**Core safety rule (`AGENT.md` Section 3 Rule 9; Blueprint v2.0 Section 11)**:
- If **any** gate check fails (broken leakage audit, missing provenance checksum, invalid schema, forbidden wording claim, `NaN`/`Infinity`, or failed `DEC-013` run record), the release is **BLOCKED** and **`release/current.json` keeps pointing at the last good version**.

---

## 2. Release Bundle Contents & Exact Appendix B Schema

### 2.1 `release/results.json` — per site-month record (Word blueprint v1.0 Appendix B)
Every record in `records[]` MUST contain:
- `site_id` (text) — verified ID from `data/reference/sites.csv`
- `date` (YYYY-MM string / ISO date) — monthly snapshot
- `score` (float | null) — relative proxy risk score on documented scale (null when cloud/lag prevents scoring; never `0.0`!)
- `score_scale` (text) — e.g. `"level_0_uncalibrated_b04_reflectance_v1"`
- `interval_low`, `interval_high` (float | null) — conformal interval bounds at nominal coverage
- `coverage` (float) — nominal coverage (`0.90`)
- `category` (text | null) — `CRITICAL`, `VERY HIGH`, `HIGH`, `MODERATE` (or `"UNSCORED"` when `score` is null; cut-points approved in Section 6!)
- `category_margin` (float | null) — distance from `score` to nearest class boundary
- `evidence_grade` (text) — `"A"`, `"B"`, or `"C"` (`DEC-021`/`DEC-026`)
- `evidence_reason` (text) — mandatory short plain-English reason shown beside the grade letter
- `target_level` (int) — `0`, `1`, or `2` (`DEC-034`)
- `scene_count` (int) & `cloud_fraction` (float | null) — freshness & cloud metadata
- `discharge_source` (text) & `discharge_age_days` (int | null)
- `model_version` (text) & `pipeline_version` (text)
- `attribution` (list of `{feature, contribution}` pairs) + `attribution_note` (non-causal disclaimer)
- `data_card_url` (text)
- `source_checksums` (dict of SHA256 hex strings — `DEC-018` provenance rule!)

Top-level release metadata: `release_version`, `generated_at_utc`, `git_commit_hash`, `data_freshness_label` (`"Updated weekly"` or `"Updated monthly"` matching real schedule — **never `"live"`!**), `claim_boundary_note`, `leakage_audit_status`.

### 2.2 Additional Bundle Artefacts
- `release/sites.geojson` — GeoJSON `FeatureCollection` of all 24 verified sites (`Point` geometry + latest valid snapshot properties + evidence grade + interval + `DEC-026` flags).
- `docs/data-card.md` — real data sources (CDS ERA5 4 vars, EWDS GloFAS v4.0, CDSE Sentinel-2 L2A), licences & attributions, `46/288` cloud-masked months, `no_gauge_access` for all 24 sites, `DEC-018` provenance receipts (`50` B3 receipts).
- `docs/model-card.md` — honest `DEC-037` results (Ridge vs. Random Forest vs. Climatology vs. XGBoost `FLAGGED_did_not_beat_climatology`), temporal 8/4 error, `RQ1`–`RQ4` statuses, limitations **before** any headline claim, Python runtime record (`3.13.18` Colab / `3.12.10` CI).
- `release/current.json` — atomic pointer naming `{active_release_version, bundle_path, bundle_sha256, promoted_at_utc, previous_release_version}`.

---

## 3. Hard Blocking Release Gate (`pipeline/release_gate.py`)

Returns exit code `0` (`PASS`) **only** when **all 7 checks** pass; otherwise returns exit code `1` (`BLOCKED`), writes `release_gate_report.json`, and leaves `release/current.json` untouched:

1. **Leakage audit gate**: `audit_report["audit_status"] == "PASS"` and `violation_count == 0` (`DEC-020`).
2. **Provenance completeness gate (`DEC-018`, `DEC-020`: `100%`)**: every record with a non-null `score` carries non-empty valid 64-char SHA256 `source_checksums`.
3. **Appendix B schema & strict JSON gate (`100%`)**: every required field present, valid types, zero `NaN`/`Infinity`, valid `evidence_grade` ∈ `{A, B, C}` with non-empty `evidence_reason`, `target_level` ∈ `{0, 1, 2}`, and `interval_low <= interval_high` when non-null.
4. **Public wording & claim-boundary gate (`AGENT.md` Section 2 & 10)**: blocks forbidden claims in user-facing text fields (`"live map"`, `"safe"`, `"unsafe"`, `"detects microplastic particles"`, `"particles per cubic metre"` when `target_level == 0`).
5. **`DEC-013` run-record check**: `ci/check_model_run_record.py` passes on the active model version.
6. **RNG & local-fit guards**: `ci/check_no_rng.py` and `ci/check_no_local_fit.py` exit `0`.
7. **Bundle integrity check**: SHA256 checksum computed for `results.json` and `sites.geojson` and recorded in `current.json` (plus `previous_release_version` preserved for rollback!).

---

## 4. Outputs

- `config/release.json` — score scale name, category cut-points (approved in Section 6), freshness wording label, `pipeline_version` (every constant has `value`, `reason`, `source`).
- `pipeline/release_bundle.py` — deterministic builder producing `results.json`, `sites.geojson`, and updating `current.json` **only if** `release_gate.py` returns `PASS`.
- `pipeline/release_gate.py` — standalone hard-blocking gate CLI + library.
- `docs/data-card.md` and `docs/model-card.md`.
- `tests/test_b10_release_gate.py` — `FIXTURE, NOT DATA` tests proving:
  - valid candidate passes & promotes `current.json`,
  - **deliberately broken leakage audit (`FAIL`) blocks release and keeps last good `current.json` untouched** (required blueprint Section 20 acceptance test!),
  - missing provenance checksum blocks release,
  - forbidden wording (`"safe beach"`, `"live map"`) blocks release,
  - `NaN` / invalid `evidence_grade` / missing `evidence_reason` blocks release.

---

## 5. Acceptance tests (required before marking B10 done)

1. `pipeline/release_gate.py` **blocks** a deliberately broken audit fixture (`FIXTURE, NOT DATA`) and leaves `current.json` pointing to the previous good version.
2. `pipeline/release_gate.py` **blocks** missing provenance SHA256, `NaN` score, missing `evidence_reason`, and forbidden wording (`"safe"`, `"live map"`).
3. On real B9 outputs, `pipeline/release_bundle.py` produces a schema-valid `release/results.json` (288 records, Appendix B complete) and `release/sites.geojson` (24 verified coastal features), **passing** all 7 release-gate checks!
4. `docs/data-card.md` and `docs/model-card.md` exist with limitations listed **before** any results claim, and cite only Appendix C verified references (`AGENT.md` Rule 10).
5. `python ci/run_checks.py` passes on `Python 3.12.10` and `Node.js v26.15.1` with zero failures and zero unlogged skips.

---

## 6. Open choices for Prince S approval (before B10 coding starts)

1. **Category cut-points (`CRITICAL` / `VERY HIGH` / `HIGH` / `MODERATE`)** on real Level 0 reflectance scale (`[0.0183, 0.2120]`):
   - *Option A (Recommended)*: **Empirical quartiles (`p25`, `p50`, `p75`)** computed across the 2025 baseline non-null real observations (`MODERATE < p25`, `HIGH p25–p50`, `VERY HIGH p50–p75`, `CRITICAL >= p75`) — locked in `config/release.json` with a clear plain-English note: *"Relative screening bands within the 2025 Bay of Bengal dataset (not legal or health thresholds)."* Zero arbitrary hardcoded numbers, zero ceiling clipping!
   - *Option B*: Fixed arbitrary numeric cut-points (e.g. `0.05 / 0.10 / 0.15`).
2. **Freshness badge wording**:
   - *Proposed*: `"Updated monthly (scheduled)"` for the current 2025 monthly composite snapshot — strictly accurate, never `"live"` (`AGENT.md` Section 2).

---

## 7. Out of scope for B10

- FastAPI scoring container on Hugging Face Space (`B11`).
- Next.js / Leaflet public web app (`B12`).
- Automated GitHub Actions scheduled refresh (`B13`).
- Gemini chatbot (`B14`–`B15`).
- Publishing a public release or Zenodo DOI without Prince S approval (`AGENT.md` Section 11; `B17`).

---

## 8. Cross-role review checklist

Temporary single-member rule (`DEC-008`): Prince S reviews all three perspectives.
- **AI/ML Engineer**: All 7 blocking gates enforce `DEC-018`/`DEC-020`/`DEC-013`; limitations first in cards; honest model comparison.
- **Full-Stack Developer**: Atomic `current.json` pointer preserves last good release on failure; strict JSON (no `NaN`/`Infinity`); SHA256 integrity checks.
- **Product Designer**: Appendix B fields carry plain-English `evidence_reason` and non-causal attribution note; zero `"live"` / `"safe"` / `"unsafe"` wording.
