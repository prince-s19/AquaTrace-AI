# B3 Specification — Provenance Layer and Real-Data Downloads

- **Status**: **Done** (`2026-12-31`, `DEC-030`) — 50 verified real-data provenance/missing JSON receipts committed to `release/provenance/` (`26` verified, `24` `no_gauge_access`, `0` failures) from downloader commit `489a7f93bae8c09890a8687f9fc4a8abe8239dec` (GitHub Actions Runs `#5` & `#6`). Raw binaries remain outside Git.
- **Build item**: B3 (`AGENT.md` Section 7; Blueprint v2.0 Section 20)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Build a reproducible, fail-closed acquisition and provenance layer (Pipeline Stage 1) that fetches **real data only** (`DEC-018`) from named providers, verifies SHA256 checksums, writes an immutable provenance record for every downloaded file, and records failures or missing data honestly without writing zeros, defaults, or placeholder files.

---

## 2. Preconditions (must pass before any real download)

1. **B2 closed (`Phase 0`)**: all 24 approved rows populated in `data/reference/sites.csv`, imagery-checked by Prince S, passing `python ci/run_checks.py`.
2. **`config/evidence_grades.json`**: both `DEC-021` downgrade values populated (no `PENDING` entries).
3. **`config/thresholds.json`**: locked (`DEC-020`).
4. **Credentials (`H3`, `H4`)**: stored only in platform secret store / environment variables — never inside the repository, logs, provenance records, commits, or chat.

---

## 3. Data sources (in order of preference)

1. **ERA5 meteorological reanalysis & GloFAS daily river discharge** — **Copernicus Climate Data Store (CDS)** via official `cdsapi` client.
   - Product examples: ERA5 (`reanalysis-era5-single-levels` or approved monthly product), GloFAS (`cems-glofas-historical`).
   - Env vars supplied at runtime (exact names confirmed when adding `cdsapi` in B3 implementation): e.g. `CDSAPI_URL`, `CDSAPI_KEY`.
2. **Sentinel-2 Level-2A surface reflectance + Scene Classification Layer (SCL)** — **Copernicus Data Space Ecosystem (CDSE)** via STAC search (`pystac-client`).
   - Env vars supplied at runtime for asset downloads (STAC discovery may be unauthenticated; asset download requires CDSE auth).
3. **River gauge records** — **India-WRIS** or **Global Runoff Data Centre (GRDC)**, **only where access is explicitly granted (`H4`)**.
   - Sites without granted gauge access are recorded explicitly as `no-gauge` (never substituted with hardcoded or prototype values).

*(New Python packages such as `cdsapi` and `pystac-client` will be added to `pyproject.toml` and hash-locked in `requirements.lock` on Python `3.12.10` only when B3 implementation starts.)*

---

## 4. Provenance record schema (one JSON record per downloaded file)

Stored alongside `data/raw/` metadata (committed to Git, e.g., `data/raw_provenance/` or a separate tracked manifest — exact path confirmed during approval so `.gitignore` keeps raw binaries out while tracking provenance JSONs!).

Every record must contain all **9 required fields**:

1. `source_url` — exact provider endpoint / catalogue item address
2. `retrieved_at_utc` — ISO-8601 UTC retrieval timestamp (`YYYY-MM-DDTHH:MM:SSZ`)
3. `product_name` and `product_version` — official dataset/collection name and version/processing baseline
4. `request_parameters` — exact query parameters submitted (site ID, bbox/buffer, date window, bands/variables) — **zero credentials**
5. `licence_and_attribution` — provider licence identifier and required attribution text
6. `sha256` — lowercase hex SHA256 checksum of the saved raw file
7. `file_size_bytes` — exact byte size (`> 0`)
8. `downloader_commit_hash` — exact Git commit hash of the downloader code used
9. `file_path` — relative path of the raw file under `data/raw/` (plus `status: "verified"`)

---

## 5. Failure, partial-download, and missing-data rules (`DEC-018`)

- **Fail closed**: Any download error (HTTP error, auth failure, timeout, empty response, checksum mismatch) stops the run immediately, deletes any partial file, logs the deletion, and writes a structured **failure record** (`status: "failed"`, `reason`, `retrieved_at_utc`, `request_parameters`, `downloader_commit_hash` — zero credentials).
- **Never write zeros, defaults, or placeholder files** in place of a failed or unavailable download.
- **Missing data**: When a provider legitimately returns no data for a site/date/variable (e.g., no cloud-free scenes or no gauge access), record a **missing-data entry** with explicit reason (e.g., `no_scene_in_window`, `no_gauge_access`). Never fill it in B3.
- **Raw immutability**: Never overwrite an existing verified file in `data/raw/`. Re-runs skip verified matching checksums or write under a new versioned path.
- **Credentials**: Read only from environment variables. Redact any token/key pattern before writing logs or failure records.
- **No RNG / no hardcoding (`DEC-018`)**: Static check verifies zero imports of random-number libraries (`random`, `numpy.random`, `secrets` for sampling, etc.) and zero hardcoded satellite/discharge/weather numeric arrays inside `pipeline/` download code.

---

## 6. Storage rules

- Raw downloaded binaries live under `data/raw/` (**git-ignored**).
- Only provenance JSON records, failure records, missing-data manifests, and checksums are committed to Git (exact tracked manifest directory confirmed on spec approval so `AGENT.md` Section 5 layout stays compliant without adding an unlogged top-level folder — e.g., `release/provenance/` or `docs/provenance/` or an unignored `data/raw/provenance/` subpath).

---

## 7. CLI modes

- `--dry-run`: reads `data/reference/sites.csv` and `config/`, validates inputs, prints every request that would be issued (without credentials), and exits `0` with **zero network calls** and **zero files written to `data/raw/`**.
- `--download`: executes real downloads **only** when explicitly approved by Prince S (`"run the download"`).

---

## 8. Out of scope for B3

- Cloud masking, compositing, spectral indices (`NDVI`, `NDWI`, turbidity, chlorophyll) → **B4**.
- Local turbidity calibration → **B5**.
- Feature engineering, leakage audit, target construction, model training → **B6–B8** (training Colab-only per `DEC-013`).
- Conformal intervals, SHAP, release bundle, scoring service, web UI, chat → **B9–B15**.
- Writing or modifying `data/reference/sites.csv` or `config/evidence_grades.json`.

---

## 9. Acceptance tests (required before marking B3 done)

All tests must pass with zero failures and zero unlogged skips:

1. **Dry-run test**: `--dry-run` lists all planned CDS/CDSE/gauge requests with **zero network calls** and exits `0`.
2. **Injected failure test (`FIXTURE_NOT_DATA` mock client raising an error)**: run stops non-zero, writes a failure record with the reason, deletes any partial file, and leaves **zero output files** in the raw target directory.
3. **Provenance integrity check**: every file in `data/raw/` (excluding `README.md`) has a matching provenance record with an identical SHA256 checksum and byte size. A file without a record — or with a mismatched checksum — fails the check.
4. **RNG / hardcode guard**: automated static check fails if any file in `pipeline/` download code imports a random-number generator or embeds a hardcoded satellite/discharge numeric array (`DEC-018`).
5. **Re-run checksum check (Blueprint v2.0 Section 20)**: re-running against verified downloads produces identical SHA256 checksums without overwriting raw files.
6. **Full suite**: `python ci/run_checks.py` passes on `Python 3.12.10` and `Node.js v26.15.1` (all existing B1/B2 tests + B3 tests).

---

## 10. Cross-role review checklist (before marking B3 done)

Temporary single-member rule (`DEC-008`): Prince S completes all three reviews until additional members join.

- **Senior AI/ML Engineer**: All 9 provenance fields present; real sources only (`DEC-018`); missing vs. failed states kept distinct; zero silent zero-fallbacks; exact `downloader_commit_hash` recorded.
- **Senior Full-Stack Developer**: Credentials read only from env vars and never leaked to files/logs; partial downloads deleted cleanly; new deps (`cdsapi`, `pystac-client`) hash-locked in `requirements.lock` on Python `3.12.10`; dry-run & failure-injection tests pass.
- **Senior Product Designer**: Provider licence and attribution strings captured cleanly for the Methods/Data Card; plain-English missing-data reasons ready to surface on the Coastal risk map and site pages.
