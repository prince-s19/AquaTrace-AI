# B4 Specification — Satellite Preprocessing, Compositing, and Spectral Indices

- **Status**: **Done** (`2026-12-31`, `DEC-031`) — `config/satellite.json`, `pipeline/satellite_indices.py`, and analytical `FIXTURE, NOT DATA` unit tests passing (`ci/check_no_rng.py` + `ci/run_checks.py`).
- **Build item**: B4 (`AGENT.md` Section 7; Blueprint v2.0 Sections 8 and 20 — Stages 2, 3, and 4)
- **Prerequisite**: Phase 1 / B3 done (`DEC-030`, commit `7db63fb`: 26 verified provenance records, 24 `no_gauge_access`, 0 failures)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Implement Pipeline Stages 2–4 cleanly and deterministically so that Sentinel-2 Level-2A surface reflectance scenes discovered in B3 are:
1. masked for clouds, shadows, snow/ice, and cirrus using the **Scene Classification Layer (SCL)**,
2. aggregated into **monthly median composites** per site (preserving scene count, valid-pixel fraction, and missing-month flags — never silently filling empty months), and
3. converted into **four documented spectral indices** (`NDVI`, `NDWI`, turbidity index, chlorophyll index) checked against valid physical ranges.

All calculations run deterministically on real data (`DEC-018`). No random generators, no hardcoded site values, no silent zero-fill on failed/empty scenes.

---

## 2. Inputs

- `data/reference/sites.csv` (24 approved Bay of Bengal & Sundarbans sites, `buffer_km = 5`).
- B3 Sentinel-2 L2A STAC JSONs (`sentinel2/*.stac.json`, referencing bands `B02`, `B03`, `B04`, `B05`, `B08`, `B8A`, `B11`, and `SCL`) and verified provenance receipts in `release/provenance/`.
- Cloud threshold configuration (recorded in `config/` before running on real pixels, with `reason` and `source`):
  - Primary max scene cloud fraction: `0.40` (`40%`, Blueprint v2.0 Stage 2)
  - Sensitivity run values: `0.20`, `0.30`, `0.40` (Word blueprint v1.0 Section 9.4)
- *Note on real pixel reads*: B4 reads clipped `5 km` buffer windows directly (via CDSE credentials in env vars / GitHub Actions), **not** full 800 MB `.SAFE` archives.

---

## 3. Processing stages & formulas

### 3.1 Stage 2 — Cloud and quality masking (SCL)
- Keep only valid water / land surface classes per ESA Sentinel-2 L2A SCL specification: exclude `no_data` (`0`), `saturated_or_defective` (`1`), `cloud_shadows` (`3`), `cloud_medium_probability` (`8`), `cloud_high_probability` (`9`), `thin_cirrus` (`10`), and `snow_ice` (`11`).
- Record `valid_pixel_fraction` and `cloud_fraction` for every scene.
- Drop scenes where `cloud_fraction > max_cloud_fraction` (default `0.40` in `config/`), logging the exact count and reason.
- Never replace masked/missing pixels with `0` — keep `NaN` / masked.

### 3.2 Stage 3 — Monthly median composites
- Group valid masked scenes by `(site_id, YYYY-MM)` across the `2025-01-01` to `2025-12-31` study window (`DEC-029`).
- Compute per-band **median** reflectance across valid pixels in each site's `5 km` buffer.
- Record for every `(site_id, month)`:
  - `scene_count` (integer `>= 0`)
  - `valid_pixel_fraction` (`[0.0, 1.0]`, or `NaN` if `scene_count == 0`)
  - `missing_reason` (`""` when valid; `"no_valid_scene_after_cloud_mask"` when `scene_count == 0`)
  - `cloud_threshold_used` (e.g., `0.40`)
  - `source_stac_sha256` (traceable to B3 provenance receipt)
- **Never interpolate or fill empty months (`DEC-018`)**. Months without valid composites feed honestly into `DEC-026`'s `high_cloud_loss_downgrade_threshold_pct = 50` check.

### 3.3 Stage 4 — Spectral indices
Standard safe division (denominator `== 0` → `NaN`, never `0`!):

| Index | Band formula (Sentinel-2 L2A reflectance `0–1`) | Physical range | Citation status (Appendix C) |
|---|---|---|---|
| **NDVI** | `(B08 - B04) / (B08 + B04)` | `[-1.0, 1.0]` | Standard index; verify Rouse et al. (1974) before paper citation |
| **NDWI** | `(B03 - B08) / (B03 + B08)` | `[-1.0, 1.0]` | McFeeters (1996) — *marked "To verify" in Appendix C* |
| **Turbidity index (raw, uncalibrated)** | `B04 / B03` (red/green ratio) and single-band red reflectance `B04` saved for B5 Nechad-form calibration | `>= 0` (ratio), `[0, 1]` (`B04`) | Nechad, Ruddick & Park (2010), *RSE* 114(4):854–866 — **Verified** in Appendix C |
| **Chlorophyll index (NDCI proxy)** | `(B05 - B04) / (B05 + B04)` | `[-1.0, 1.0]` | Standard red-edge index; verify exact paper DOI before citing |

- Note on **Sentinel-2 reflectance scaling**: record and apply the exact L2A processing baseline offset (`BOA_ADD_OFFSET = -1000` for baseline `>= 04.00`, scale factor `10000`) read from STAC/product metadata — never assume a constant offset blindly.
- Out-of-range index outputs are flagged (never silently clipped to disguise bad reflectance).

---

## 4. Outputs

- `pipeline/satellite_indices.py` — pure, deterministic Python functions for SCL masking, monthly median compositing, safe spectral indices, and physical-range validation (`ci/check_no_rng.py` clean).
- `config/satellite.json` — documented constants (`max_cloud_fraction`, sensitivity list, excluded SCL codes, index range bounds), every entry carrying `value`, `reason`, `source`.
- `data/processed/` composite & index table outputs (regenerated by code, each carrying generation record + `source_stac_sha256`, git-ignored if large; compact summary records committed).
- `tests/test_b4_indices.py` — unit tests using small `FIXTURE, NOT DATA` arrays checking exact analytical reference outputs and edge cases.

---

## 5. Acceptance tests (required before marking B4 done)

1. **Analytical reference-value unit tests** (`FIXTURE, NOT DATA`, zero network calls):
   - SCL masking removes every excluded class and preserves valid classes; computes exact `valid_pixel_fraction` and drops scenes above threshold (`> 0.40`).
   - Monthly median compositing returns exact median on known multi-scene inputs and flags empty months honestly with `scene_count = 0` and `missing_reason` (never `0` or interpolated).
   - `NDVI`, `NDWI`, turbidity index (`B04`, `B04/B03`), and `NDCI` match hand-calculated reference values within `1e-6`, return `NaN` on zero denominator, and flag out-of-range reflectances.
2. **RNG / hardcode guard**: `python ci/check_no_rng.py` exits `0` (`0` violations in `pipeline/`).
3. **Config schema validation**: `config/satellite.json` passes `config/schema.py` with `allow_pending=False`.
4. **Full suite**: `python ci/run_checks.py` passes on `Python 3.12.10` and `Node.js v26.15.1` with zero failures and zero unlogged skips.

---

## 6. Out of scope for B4

- Local turbidity calibration (`B5`).
- GloFAS/ERA5 predictor merges and lag windows (`B6`).
- Leakage audit, target ladder, model training (`B6–B8`; training Colab-only per `DEC-013`).
- Web map UI, scoring service, or chat (`B11–B15`).
- Downloading full 800 MB `.SAFE` archives into Git or local disk.
- Claiming that any spectral index detects microplastic particles or measures particle concentration (`AGENT.md` Section 2).

---

## 7. Cross-role review checklist

Temporary single-member rule (`DEC-008`): Prince S reviews all three perspectives.
- **AI/ML Engineer**: Baseline offset verified from metadata; zero silent zero-fill; empty months propagate to `DEC-026` cloud-loss grading; `0` RNGs.
- **Full-Stack Developer**: Pure deterministic functions, zero secrets in logs/code, minimal dependencies (hash-locked in `requirements.lock` if `numpy` is added).
- **Product Designer**: Plain-English `missing_reason` strings ready for the Coastal risk map and site pages; no microplastic-detection claims.
