# B2 Specification — Configuration and Site Table

- **Status**: **In progress, pending site table and downgrade values** (`2026-12-30`) — schema validators, `config/thresholds.json` (`DEC-020`), pending `config/evidence_grades.json` (`DEC-021`), header-only `data/reference/sites.csv`, and `FIXTURE, NOT DATA` negative tests implemented and passing; **not done** until Prince S supplies the 24 approved site rows and `DEC-021` numeric downgrade thresholds.
- **Build item**: B2 (`AGENT.md` Section 7; Blueprint v2.0 Section 20)
- **Prerequisite**: `docs/prototype-audit.md` complete (`DEC-006`) — done `2026-12-30`; pending decisions `OQ-001`, `OQ-003`, `OQ-008`, and `OQ-011` resolved by Prince S before B2 implementation starts.
- **Date drafted**: `2026-12-30`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Define the versioned configuration files (`config/`) and the 24-site reference table (`data/reference/`) with strict schema validation, so that every study window, cloud threshold, lag window, model setting, risk threshold, evidence-grade rule, and coastal site coordinate has a documented reason and source before any data download begins (B3).

B2 contains no data values. Site coordinates are approved inputs recorded with their source, not data. Thresholds are configuration, not data. Neither may be filled until `OQ-001` and `OQ-003` are approved, and both reference `DEC-018`.

---

## 2. Inputs

- Approved B1 repository skeleton (commits `23c1ac5`, `fbc1863`).
- `docs/prototype-audit.md` (faults to prevent from recurring: hardcoded sites, unexplained constants, `"/100"` vs `120` clipping mismatch, Arabian Sea `Mumbai` outside Bay of Bengal scope).
- Word blueprint v1.0 (`AquaTrace_AI_Project_Blueprint.docx`, Section 5.1 stratum table `6/6/4/4/4 = 24`, Appendix B result-record field names — location pending `OQ-011`).
- Team approvals (**not yet given**):
  - **`OQ-001`**: Exact 24 site IDs, names, coordinates, strata, buffers, and nearest gauge / GloFAS grid cell — **pending approval (`OQ-001`)**.
  - **`OQ-003`**: Research-question thresholds and integrity-gate thresholds — **pending approval (`OQ-003`)**.
  - **`OQ-008`**: Evidence-grade `A` / `B` / `C` exact criteria and downgrade rules — **pending approval (`OQ-008`)**.

---

## 3. Outputs (planned for B2 implementation — NOT created yet)

### 3.1 Versioned configuration (`config/`)

Each file uses a documented, comment-friendly format (e.g., YAML or TOML, final format confirmed at implementation start) where **every constant carries a `reason` and a `source`**:

| Planned field / section | Value in this spec | Status |
|---|---|---|
| Study window (`start_date`, `end_date`) | *placeholder* | pending approval (`OQ-001`, `OQ-003`) |
| Cloud-fraction threshold (e.g., drop > threshold + sensitivity values) | *placeholder* | pending approval (`OQ-003`) |
| Lag windows (days for discharge & weather predictors) | *placeholder* | pending approval (`OQ-003`) |
| Score scale definition (`min`, `max`, `scale_version`) — avoiding the prototype's `100` vs `120` clipping bug | *placeholder* | pending approval (`OQ-003`) |
| Risk class cut-points (`CRITICAL`, `VERY HIGH`, `HIGH`, `MODERATE`) | *placeholder* | pending approval (`OQ-003`) |
| Evidence-grade rules (`A`, `B`, `C`, downgrade rules, reason codes) | *placeholder* | pending approval (`OQ-008`) |
| RQ1–RQ4 and integrity-gate thresholds | *placeholder* | pending approval (`OQ-003`) |
| Model configuration metadata (hyperparameter search spaces, seed policy; **no training code — Colab-only per `DEC-013`**) | *placeholder* | pending approval (`OQ-003`) |
| Data freshness / staleness window (days before `"stale"` warning) | *placeholder* | pending approval (`OQ-003`) |

### 3.2 Reference site table (`data/reference/`)

- Site table schema covering every field required by Blueprint v2.0 Section 9 (`Site record`) and Word blueprint v1.0 Section 5.2:
  - `site_id` (unique, stable identifier)
  - `name`
  - `stratum` (restricted to the five Section 5.1 strata: large river mouths, estuaries and creeks, mangrove coast, urban open coast, rural open coast — **pending approval (`OQ-001`)**)
  - `latitude`, `longitude` (WGS84, EPSG:4326) — **pending approval (`OQ-001`)**
  - `buffer_km` — **pending approval (`OQ-001`)**
  - `nearest_gauge_or_glofas_cell`, `distance_to_cell_km` — **pending approval (`OQ-001`)**
  - `selection_reason`, `selection_date`, `source`, `verified_against_imagery` (boolean + reviewer/date)
- No site coordinates, names, or rows are populated in this spec.

### 3.3 Schema definitions & validation tests (`tests/` + `config/` schema)

- `pandera` / typed schema validator checking:
  - every config constant has non-empty `value`, `reason`, and `source` fields;
  - no duplicate `site_id`, valid lat/lon bounds within the approved Bay of Bengal / Sundarbans region, exact stratum counts matching approved table, non-negative `distance_to_cell_km`, non-empty `selection_reason` and `source`;
  - no random-number generator or hardcoded satellite/discharge data present;
  - no unexplained bare numeric constant outside documented config entries.
- Update `requirements.lock` only after approving the schema library addition (e.g., `pandera`, `pyyaml` if YAML is chosen — keeping Python `3.12` pin unchanged).

---

## 4. Acceptance Test (from Blueprint v2.0 Section 20)

> **Schema test passes; every constant has a reason.**

Concrete verification checks (all must pass with exit code `0`, zero failures, zero unlogged skips):

1. Schema validator passes on the approved `config/` files and `data/reference/` site table.
2. Negative tests (using labelled test fixtures inside `tests/` only, never in `data/`):
   - A config entry missing `reason` or `source` is rejected.
   - A site row with duplicate `site_id`, out-of-range coordinates, invalid stratum, or missing `selection_reason` is rejected.
3. Exact count and stratum distribution check passes against the approved `OQ-001` table.
4. `python ci/run_checks.py` passes on Python `3.12.10` and Node.js `v26.15.1` (all existing B1 tests + new B2 schema tests).
5. Decision log (`docs/decision-log.md`) records the approved `OQ-001`, `OQ-003`, `OQ-008`, and `OQ-011` values and any new dependency pinned in `requirements.lock`.

---

## 5. Out of Scope for B2

- Writing any config values, site coordinates, thresholds, or evidence-grade rules before Prince S approves `OQ-001`, `OQ-003`, and `OQ-008`.
- Downloading Sentinel-2, ERA5, GloFAS, or gauge files (belongs to B3).
- Writing satellite masking, compositing, or index code (B4).
- Writing calibration, feature engineering, target construction, or model code (B5–B8).
- Running any model training locally or in CI (`DEC-013`).
- Modifying B1 skeleton files (`pyproject.toml` may only gain B2 schema deps once approved, with `requirements.lock` regenerated on Python `3.12.10`).
- Modifying source documents (`AquaTrace_AI_Full_Project_Blueprint.pdf`, `AquaTrace_AI_Project_Blueprint.docx`) or editing acceptance tests to pass.

---

## 6. Cross-role review checklist (before marking B2 done)

Temporary single-member rule (`DEC-008`): Prince S completes all three role reviews below until additional team members are confirmed.

- **Senior AI/ML Engineer**: Stratum counts and coordinates checked against satellite imagery and GloFAS cells; no Arabian Sea / out-of-scope site included accidentally; score scale has no arbitrary clipping ceiling mismatch; thresholds locked *before* viewing any test scores.
- **Senior Full-Stack Developer**: Config/schema files parse deterministically, contain zero secrets, pin any newly added Python dependency with SHA256 hashes in `requirements.lock`, and pass `python ci/run_checks.py`.
- **Senior Product Designer**: Every cut-point label, evidence-grade description, and reason string uses plain English, states uncertainty plainly, avoids `"live"` for scheduled data, and avoids particle-detection or concentration claims.
