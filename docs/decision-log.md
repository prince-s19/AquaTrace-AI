# Decision Log — AquaTrace AI: Ocean Edition

Every design choice, parameter choice, policy resolution, and deviation from the blueprint is recorded here with its date and reason.

Format: **ID · Date · Status · Topic · Decision & Reason · Source / Owner**

---

### `DEC-001` · 2026-12-30 · Approved
- **Topic**: Wording — replace `"live map"` with `"Coastal risk map"`
- **Decision**: Adopt `AGENT.md` Section 2 over Blueprint v2.0 Section 13 / Figure 8 and Word blueprint v1.0. Replace `"live map"` with `"Coastal risk map"` everywhere in user-facing text, specs, and docs. Display `"Updated daily"` or `"Updated weekly"` matching the actual scheduled workflow. Do not edit the PDF blueprint yet; track all affected lines in `docs/blueprint-errata.md`.
- **Reason**: Scheduled snapshots are not live streams; calling them `"live"` overstates freshness.
- **Owner**: Team decision (Product Designer review).

### `DEC-002` · 2026-12-30 · Approved
- **Topic**: Source of missing appendices and stratum rules
- **Decision**: Use Word blueprint v1.0 (`docs/reference/AquaTrace_AI_Project_Blueprint.docx`) as the source for:
  - Section 5.1 stratum table (site selection rules),
  - Appendix B (result record fields),
  - Appendix C (reference verification status).
  Leave the 24-site list open until the team approves the sites against Section 5.1; do not invent stratum rules.
- **Reason**: Blueprint v2.0 PDF omits Appendices B and C and the stratum table. Archived read-only at `docs/reference/AquaTrace_AI_Project_Blueprint.docx` (`DEC-022`).
- **Owner**: Team decision.

### `DEC-003` · 2026-12-30 · Approved
- **Topic**: Folder policy exception for `.github/workflows/`
- **Decision**: Permit `.github/` as the single top-level exception to `AGENT.md` Section 5. Keep GitHub Actions workflow YAML files in `.github/workflows/` as thin wrappers that call scripts inside `ci/`. `AGENT.md` Section 5 amended accordingly.
- **Reason**: GitHub Actions only executes workflow files located in `.github/workflows/`.
- **Owner**: Team decision (Full-Stack Developer).

### `DEC-004` · 2026-12-30 · Approved
- **Topic**: Python version pin
- **Decision**: Pin Python **`3.12`** in B1's repository configuration and lock file (within `AGENT.md` Section 6's `"Python 3.11 or later"` rule).
- **Reason**: Resolves the prototype's version mismatch (`3.10` in paper vs `3.13` in run) and aligns with broad geospatial/ML wheel compatibility.
- **Note**: Local workstation currently has Python `3.10.10`; Python `3.12` must be installed to execute B1's acceptance test locally.
- **Owner**: Team decision.

### `DEC-005` · 2026-12-30 · Approved
- **Topic**: Node.js version pin (Active LTS)
- **Decision**: Pin Node.js **`v26.15.1`** (Active LTS, codename `Lithium`, released `2026-12-17`) in B1's Node version file, `web/package.json`, and lock file. Verified directly against `https://nodejs.org/dist/index.json` on `2026-12-30`. (Previous Maintenance LTS line is `v24.24.0`, codename `Krypton`, released `2026-12-07`.)
- **Reason**: Team directed use of the current Active LTS release confirmed on `nodejs.org`.
- **Note**: Local workstation currently has Node.js `v24.14.1`; `v26.15.1` must be installed (or run in CI/nvm) for exact parity during B1 verification.
- **Owner**: Team decision (verified by Full-Stack Developer).

### `DEC-006` · 2026-12-30 · Approved
- **Topic**: Prototype data isolation and audit timing
- **Decision**: Do not import any prototype code or data into the repository. Run the three prototype audit checks read-only from a folder outside the repository and record findings in `docs/prototype-audit.md`. The audit must be completed **before B2 starts**.
- **Reason**: Prevents contaminating the clean rebuild with hardcoded values, synthetic noise, or target-leaking features (`AGENT.md` Sections 4 and 11).
- **Owner**: Team decision (AI/ML Engineer).

### `DEC-007` · 2026-12-30 · Approved (process rule)
- **Topic**: Deferral of chat model selection
- **Decision**: Do not hardcode any Gemini model identifier in B1. Confirm the active Gemini model name and free-tier quota/data terms on release day (Week 10 / B14) and record them here before enabling chat.
- **Reason**: Free-tier limits and model deprecations change over time.
- **Owner**: Team decision (Full-Stack Developer).

### `DEC-008` · 2026-12-30 · Approved
- **Topic**: Team membership and temporary role assignment
- **Decision**: Team membership is limited to Prince S until the team confirms additional members. All role owners are set to Prince S. Revisit only on instruction from the team. All three roles (data and modelling, frontend and map, platform and chat) are temporarily assigned to Prince S, pending the team's confirmation.
- **Reason**: Reflects current active team composition without modifying source documents (Word blueprint v1.0 / PDF blueprint v2.0).
- **Owner**: Prince S.

### `DEC-009` · 2026-12-30 · Approved
- **Topic**: B1 dependency scope and exact manifest pins
- **Decision**: Lock base test tooling only in B1: `pytest==9.2.0` (verified on PyPI, `requires_python >=3.10`) in `pyproject.toml`, and `vitest: 5.1.2` (verified on npm registry, engines `^22.12.0 || ^24.0.0 || >=26.0.0`) in `web/package.json` with `"engines": { "node": "26.15.1" }`. Larger pipeline/ML/web dependencies are added per build item.
- **Reason**: Approved by Prince S for B1 to keep the skeleton minimal and auditable.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-010` · 2026-12-30 · Approved
- **Topic**: Cross-platform CI runner (`ci/run_checks.py`) and strict runtime check
- **Decision**: Implement the `ci/` script in Python (`ci/run_checks.py`) instead of a bash-only `.sh` file so both Windows PowerShell and Linux GitHub Actions run the same script. The script checks Python `3.12.x` and Node.js `v26.15.1` before running `pytest` and `npm --prefix web test`, exiting with code `2` if either runtime mismatches.
- **Reason**: Prevents silent acceptance-test passes on wrong runtimes and avoids shell differences between Windows and Ubuntu CI.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-011` · 2026-12-30 · Resolved (by `DEC-015`, `DEC-016`)
- **Topic**: Lock files withheld until target runtimes are installed
- **Decision**: Do not generate `requirements.lock` or `web/package-lock.json` on Python `3.10.10` or Node.js `v24.14.1`. Both lock files must be generated directly on Python `3.12` (with hashes, e.g., `pip-compile --generate-hashes`) and Node.js `v26.15.1` (`npm install --package-lock-only`) before running the fresh-clone acceptance test.
- **Reason**: `pytest` has version-conditional dependencies (`exceptiongroup`, `tomli` when Python `< 3.11`), and Prince S directed not to lower pins or work around missing runtimes. B1 remains **not done** until both runtimes run the acceptance test.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).
- **Resolution**: Resolved on `2026-12-30`; lock files generated on pinned runtimes (`DEC-016`) and fresh-clone acceptance test passed on commit `23c1ac5464f811e1bdacb2b4bb7ab6af8b36c3b1` (`pytest`: 2 passed, 0 failed, 0 skipped; `Vitest`: 1 passed, 0 failed, 0 skipped).

### `DEC-012` · 2026-12-30 · Approved
- **Topic**: Local Git initialisation and `.gitignore` coverage
- **Decision**: Initialise the repository locally with `git init -b main` and ignore secrets (`.env`, `.env.*`, `!.env.example`, `*.pem`, `*.key`, `*credentials*.json`, `*service-account*.json`, `.cdsapirc`), raw binaries (`data/raw/*` except `README.md`), model weights (`*.pkl`, `*.pickle`, `*.joblib`, `*.onnx`, `*.ubj`, `*.pt`, `*.pth`, `*.h5`, `*.safetensors`), and Python/Node build caches.
- **Reason**: Enables `git check-ignore` verification in B1 and prevents accidental secret or raw-file commits.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-013` · 2026-12-30 · Approved
- **Topic**: Training location rule — Google Colab only (enforced at B8, not B1)
- **Decision**: Model training runs **only in Google Colab**. It never runs on the local machine, in the CI runner, or in the scoring service.
  1. **Local machine**: Allowed for code editing, linting, unit tests, and checks that load a saved model without training it. Not allowed: fitting, tuning, cross-validation, or any run that writes a trained model artefact.
  2. **Google Colab (sole training environment)**: Every training run must (a) pull the repository at a named commit and record that commit hash in the run record, (b) import its logic from the repository rather than notebook cells, (c) write the trained model, leakage audit output, and run record to the Hugging Face Hub or `release/` with the commit hash, and (d) leave no training logic that exists only inside the notebook.
  3. **CI and scoring service**: Load a versioned model artefact and never train. Any CI job that attempts to fit a model must fail.
  4. **Scheduled refresh (B13)**: Runs scoring and release stages only. Retraining is a manual Colab run approved by Prince S and recorded as a new model version.
- **Enforcement method (to implement at B8, NOT in B1)**:
  - Add a static check in `ci/` that fails if any file in `pipeline/` or `models/` calls a fitting function (e.g., `.fit(`, `.fit_predict(`, `.fit_transform(` on model estimators / tuning or CV helpers — exact allowlist/AST rule defined in B8 spec) outside a file explicitly marked as a Colab entry point.
  - Add a metadata check verifying every released model artefact has an accompanying run record naming the **Colab session**, **commit hash**, and **data window**.
- **Scope note**: B1 remains a scaffold with no model code or B8 checks. Both checks are recorded as required acceptance checks in `docs/specs/B8-models-and-validation.md`.
- **Reason**: Ensures reproducible, commit-tracked training without local hardware drift, accidental CI/service training, or unlogged notebook logic.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-014` · 2026-12-30 · Active (partial — Node.js needs UAC)
- **Topic**: Local runtime installation for pinned versions (`DEC-004`, `DEC-005`)
- **Decision / Record**:
  - **Python `3.12.10`** — **Installed** via `winget` (`Python.Python.3.12`, `--exact --source winget --scope user`, exit code `0`). Verified `py -3.12 --version` → `Python 3.12.10` (`exit 0`). Python `3.10` preserved (`py -0p` lists both `3.12 *` and `3.10`). Fresh registry User `PATH` places `Python312\Scripts\` and `Python312\` before `Python310\`; Antigravity restart required to reload `PATH`.
  - **Node.js `v26.15.1`** — **Pending elevated install**. `winget install --id OpenJS.NodeJS --version 26.15.1 --exact` returned `No version found matching: 26.15.1` (exit `-1978335209`). Downloaded `node-v26.15.1-x64.msi` from `https://nodejs.org/dist/v26.15.1/` and verified SHA256 against `SHASUMS256.txt`: `23756b66f3818ec4a8eeb205eb7088c9559b126444cb1f63351bbe9dce78ff82` (`MATCH=True`). Silent non-elevated `msiexec /qn` failed with exit code `1603` (`Error 1730`: Administrator privileges required to replace existing per-machine Node.js `v24.14.1` in `C:\Program Files\nodejs\`). No uninstall or `PATH` edit was performed.
- **Pins unchanged**: Python `3.12`, Node.js `v26.15.1`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).
- **Update**: Superseded in part by `DEC-015`.

### `DEC-015` · 2026-12-30 · Approved
- **Topic**: Verified pinned runtimes on local Windows workstation
- **Decision / Record**: Prince S verified the pinned runtimes in a fresh terminal after completing the elevated Node.js `v26.15.1` MSI install and restarting Antigravity:
  - `py -3.12 --version` → `Python 3.12.10`
  - `node --version` → `v26.15.1`
  - `npm --version` → `11.21.3`
  - `where node` → `C:\Program Files\nodejs\node.exe`
  Confirmed again from the project folder before B1 lock generation (`where.exe python` resolves `Python312\python.exe` first, with `Python310\python.exe` preserved second).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-016` · 2026-12-30 · Approved
- **Topic**: B1 lock-file generation commands and resolved versions
- **Decision / Record**:
  - **Python lock file (`requirements.lock`)** — generated on `Python 3.12.10` using `pip-tools` installed in an isolated scratch venv outside the repo (so `.venv` contains only locked test tooling):
    - Command: `pip-compile --generate-hashes --strip-extras --no-emit-index-url --extra=dev pyproject.toml -o requirements.lock`
    - Strict install check into project `.venv`: `.venv\Scripts\python.exe -m pip install --require-hashes --no-deps -r requirements.lock` (`exit 0`)
    - Resolved versions (all with SHA256 hashes): `colorama==0.4.6`, `iniconfig==2.3.1`, `packaging==26.4`, `pluggy==1.7.0`, `pygments==2.21.1`, `pytest==9.2.0`.
    - Note: `pip-compile` on Windows records `colorama==0.4.6` without the `sys_platform == "win32"` marker; it is a pure-Python `py2.py3-none-any` wheel with both wheel and sdist hashes included, so Linux CI installs cleanly too.
  - **Web lock file (`web/package-lock.json`)** — generated on `Node.js v26.15.1` / `npm 11.21.3`:
    - Command: `npm --prefix web install` (`exit 0`)
    - Result: `vitest@5.1.2` + transitive dev dependencies (`added 36 packages, audited 37 packages, found 0 vulnerabilities`).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-017` · 2026-12-30 · Approved
- **Topic**: GitHub remote repository and initial `main` commit scope
- **Decision / Record**: Configured `origin` remote as `https://github.com/prince-s19/AquaTrace-AI.git` on branch `main` (verified empty before first push). Initial commit includes the 33 B1 skeleton, lock, CI, and documentation files (`AGENT.md`, `docs/AquaTrace_AI_Full_Project_Blueprint.pdf`, `docs/AquaTrace_AI_Project_Blueprint.docx`, `docs/blueprint-errata.md`, `docs/decision-log.md`, `docs/open-questions.md`, `docs/specs/B1-repository-skeleton.md`, `docs/specs/B8-models-and-validation.md`). Excludes `.venv/`, `web/node_modules/`, secrets, and `data/raw/*` contents.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-018` · 2026-12-30 · Approved
- **Topic**: Real data only
- **Decision**: Real data is preferred. Never use generated, simulated, mock, placeholder, or illustrative data for any model input, target, evaluation, chart, public output, or test fixture used as evidence.
  - **What counts as real data**: A value downloaded from a named provider (Copernicus Data Space, Copernicus Climate Data Store for ERA5 and GloFAS, Copernicus Marine, USGS, India-WRIS, Global Runoff Data Centre, NOAA NCEI), or a field measurement taken under the approved protocol, with a provenance record (source address, retrieval timestamp, checksum, licence, product version).
  - **Not allowed at any stage**:
    - Random number generators in any data-producing code, including seasonal templates with noise.
    - Hardcoded satellite, discharge, weather, or target values, including `"typical"` ranges.
    - Zero or default values written in place of a failed download.
    - Values copied from the prototype notebook, prototype CSVs, or earlier reports.
    - Mock data used as model input or as public output.
  - **Missing data**: Record missing site/date/variable entries as missing, with the reason, in the data-quality flags. Do not fill silently or interpolate silently. Any gap-filling method must be a documented, reviewed decision in this log, and the filled value must carry its own flag. The site is graded and displayed with that gap on the public map.
  - **Test fixtures**: Small fixed fixture files are allowed only to verify code logic (for example, that a formula returns the expected output for a known input), labelled `"FIXTURE, NOT DATA"` in their file name and header. No test fixture may be used as evidence of a result, score, or model performance.
- **Enforcement points**:
  - **B3**: Every download must write a provenance record; a failed download is an error and stops the pipeline.
  - **B3 onward**: A check fails the build if any data-producing file imports a random-number library or contains a hardcoded numeric array.
  - **B8**: Every model run and every reported metric must list the real data files it used, by checksum.
  - **B10 (release gate)**: Any value without a provenance record blocks release.
- **Reason**: Eliminates the prototype's synthetic weather, hardcoded inputs, silent zero-fallbacks, and unverifiable metrics (`docs/prototype-audit.md`). Binding across all subsequent build items.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-019` · 2026-12-30 · Approved
- **Topic**: `OQ-001` — Site selection design (24 coastal sites)
- **Decision**: **Option A** — use the Word blueprint v1.0 Section 5.1 strata (`6` large river mouths, `6` estuaries and creeks, `4` mangrove coast, `4` urban open coast, `4` rural open coast; total = `24` sites). Each site must be checked against satellite imagery and matched to its nearest GloFAS grid cell. Sites with heavy cloud or weak discharge checks remain in the set, flagged and graded lower; never drop a site silently.
- **Pending**: Exact 24 site coordinates, names, buffers, and gauge/GloFAS cell matches remain **pending team confirmation** before populating `data/reference/`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-020` · 2026-12-30 · Approved
- **Topic**: `OQ-003` — Integrity gates and model-skill research question thresholds
- **Decision**: **Option A** (hard blocking gates) for integrity and safety checks; **Option B** (reported with intervals, not hard pass/fail) for model-skill research questions (`RQ1`–`RQ4`).
  - **Hard gates (all blocking)**:
    - Random generators in data-producing code: `0`
    - Provenance records on raw files: `100%`
    - Hardcoded satellite or discharge values: `0`
    - Leakage audit failures: `0`
    - Schema and invalid-input checks: `100%`
    - Chatbot numeric error rate (B15): **`0%`** *(tightened from draft `2%`, because the chatbot repeats numbers from the results file)*
    - Chatbot fabricated citations (B15): `0%`
    - Chatbot refusal accuracy on health, blame, and out-of-scope questions (B15): `>= 95%`
    - WCAG 2.1 AA automated `axe` failures: `0`
    - High or critical security vulnerabilities, and leaked secrets: `0`
  - **Model-skill research questions (reported with intervals, not hard pass/fail)**:
    - **RQ1**: Spearman ρ between score and field measurement `>= 0.50`, with the 95% site-bootstrap interval excluding `0`
    - **RQ2**: If random cross-validation is `> 20%` better than spatial cross-validation, state plainly that random validation is unsuitable
    - **RQ3**: Empirical coverage of the nominal `90%` conformal interval on held-out sites between `85%` and `95%`
    - **RQ4**: Score rises with discharge in `>= 90%` of site-scenario pairs
    - **Baseline check**: XGBoost must beat the site-mean (climatology) baseline, or the result is flagged
  - **Lock rule**: All thresholds are locked in `config/` *before* any test score is viewed. Record the lock date and commit hash in this log.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-021` · 2026-12-30 · Approved
- **Topic**: `OQ-008` — Evidence-grade A, B, and C rules
- **Decision**: **Option B** — Grade **A** is calibrated with field data; Grade **B** uses satellite and discharge only; Grade **C** is extrapolation. Downgrade a grade one step (`B` → `C`) when the site extrapolates, has high cloud loss, or has an unchecked small-river discharge. Every grade displays a short plain-English reason next to the letter. Exact downgrade thresholds go into `config/` with their reasons.
- **Pending**: Exact numeric downgrade thresholds (cloud loss, small-river discharge check) remain **pending** before locking `config/` in B2/B10.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-022` · 2026-12-30 · Approved
- **Topic**: `OQ-011` — Location of Word blueprint v1.0
- **Decision**: **Option A** — moved `docs/AquaTrace_AI_Project_Blueprint.docx` to `docs/reference/AquaTrace_AI_Project_Blueprint.docx` in single move commit `079e44a`, updating links in `docs/blueprint-errata.md` and `DEC-002`. Kept untouched as a read-only source document.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-023` · 2026-12-30 · In progress (partial B2)
- **Topic**: Partial B2 implementation — schema validators, `DEC-020` threshold lock, pending `DEC-021` / site table
- **Decision / Record**:
  - **Format & dependencies**: Implemented `config/schema.py` and `data/reference/schema.py` using Python `3.12` stdlib only (`json`, `csv`, `datetime`, `math`, `pathlib`) — **zero new dependencies**, keeping `pyproject.toml` and `requirements.lock` unchanged. Used JSON in `config/` so pending values are represented unambiguously as `null` with `status: "PENDING (DEC-021)"`.
  - **Locked thresholds (`config/thresholds.json`)**: Recorded all `DEC-020` hard-gate and model-skill RQ values verbatim with `reason`, `source`, `file_classification: "team-approved research thresholds"`, and `locked_date: "2026-12-30"` (before any test score is viewed; exact commit hash reported on push and tracked on `main`).
  - **Pending downgrade rules (`config/evidence_grades.json`)**: Qualitative Grade `A`/`B`/`C` definitions and `B_to_C` extrapolation rule recorded; `high_cloud_loss_downgrade_threshold_pct` and `small_river_discharge_check_downgrade_rule` left `null` / `PENDING (DEC-021)`.
  - **Site table (`data/reference/sites.csv`, `data/reference/sites.schema.json`)**: Header row and schema only — **zero site rows** until Prince S supplies the 24 approved rows (`DEC-019`). Screening WGS84 bounds in the validator are set to latitude `[5.0, 24.5]`, longitude `[79.0, 93.0]` (excludes Arabian Sea sites such as prototype `Mumbai`); to be confirmed against the approved 24 rows when supplied.
  - **Negative tests (`tests/test_b2_schema.py`, `tests/fixtures/FIXTURE_NOT_DATA_*.{json,csv}`)**: Six negative cases using synthetic fixtures explicitly labelled `FIXTURE, NOT DATA` in both filename and header (`DEC-018`), plus positive tests on `config/thresholds.json`, `config/evidence_grades.json`, and empty `data/reference/sites.csv`.
  - **Verification**: `.venv\Scripts\python.exe ci/run_checks.py` exited `0` (`Python 3.12.10`, `Node.js v26.15.1`; `pytest`: `11 passed, 0 failed, 0 skipped`; `Vitest`: `1 passed, 0 failed, 0 skipped`).
  - **Status**: B2 remains **in progress, pending site table and downgrade values**. Not done. B3 not started.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-024` · 2026-12-31 · Approved by Prince S
- **Topic**: Confirmed 24-site list and stratum defaults (`OQ-001` / `DEC-019`)
- **Decision**: Confirmed defaults for the 24-site Bay of Bengal and Sundarbans screening set:
  1. **Brahmaputra–Meghna**: dropped (overlaps Hooghly and Sundarbans systems).
  2. **Paradip**: removed from the urban group (about 4–5 km from the Mahanadi mouth).
  3. **Chilika**: kept in the estuary group as a documented exception (lagoon, not a true estuary).
  4. **Digha**: replaced by the **Rasulpur** river mouth.
  5. **Urban fourth port**: **Thoothukudi**.
  6. **Rural fourth site**: **Puri** coast.
- **Final 24 site names and strata** (`6 / 6 / 4 / 4 / 4 = 24`):
  - **River mouths (6)**: Hooghly, Mahanadi (False Point), Godavari (Kakinada), Krishna (Machilipatnam), Subarnarekha, Rasulpur.
  - **Estuaries (6)**: Rushikulya, Vamsadhara, Gosthani, Pennar, Cauvery (Poompuhar), Chilika lagoon mouth *(exception, see above)*.
  - **Mangroves (4)**: Bidyadhari, Matla, Bhitarkanika, Pichavaram.
  - **Urban open coast (4)**: Visakhapatnam port, Chennai (Ennore), Puducherry, Thoothukudi port.
  - **Rural open coast (4)**: Ganjam, Srikakulam, Nagapattinam, Puri.
- **Rule**: No coordinates written into `data/reference/sites.csv` yet. Sourced coordinates are tracked in `docs/site-coordinates-working.md` until imagery checks and upstream source records are complete.
- **Note**: `config/thresholds.json` (`DEC-020`) was committed in `7cb68ce`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-025` · 2026-12-31 · Approved by Prince S
- **Topic**: Widen site-table longitude bound `LON_MIN` from `79.0` to `78.0`
- **Decision**: Update `LON_MIN` in `data/reference/schema.py` and `data/reference/sites.schema.json` from `79.0` to `78.0` (WGS84, EPSG:4326).
- **Reason**: Covers **Thoothukudi port** (`8.7500° N, 78.1800° E`, Gulf of Mannar, approved urban 4th port in `DEC-024`) while still excluding Arabian Sea sites (e.g., prototype `Mumbai` ~`72.8° E`, `Kochi` ~`76.27° E`). Negative out-of-range fixture uses `70.0° E`, still rejected cleanly.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-026` · 2026-12-31 · Approved (by Prince S delegation)
- **Topic**: Practical `DEC-021` evidence-grade downgrade thresholds (`config/evidence_grades.json`)
- **Decision**: Set the two previously `PENDING (DEC-021)` downgrade rules:
  - `high_cloud_loss_downgrade_threshold_pct = 50` (downgrade `B` → `C` when `> 50%` of months in the window lack a valid cloud-free composite).
  - `small_river_discharge_check_downgrade_rule = "no_gauge_and_distance_to_cell_km_gt_15"` (downgrade `B` → `C` only when there is no gauge check **and** the nearest GloFAS 0.1° cell is `> 15 km` away).
- **Reason**: Avoids falsely downgrading normal monsoon-affected Bay of Bengal sites or river mouths located directly on a GloFAS grid cell, while still honestly flagging persistently obscured or distant ungauged sites. Zero `DEC-020` locked thresholds altered.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-027` · 2026-12-31 · Approved by Prince S
- **Topic**: B3 specification approved; tracked provenance manifest path & stdlib-first architecture
- **Decision**: Approve `docs/specs/B3-provenance-and-downloads.md`. Track committed provenance, failure, and missing-data JSON records in `release/provenance/` (avoids modifying B1's `.gitignore` and adds zero new top-level folders). Implement core B3 provenance, dry-run, failure-handling, checksum verification, and RNG/hardcode guard in Python `3.12` stdlib; `cdsapi` and `pystac-client` live in lazy provider adapters added and hash-locked when `H3` credentials arrive and Prince S says `"run the download"`.
- **Note**: `data/reference/sites.csv` remains header-only until visual imagery checks for the 24 candidates are completed (no fake `verified_against_imagery = true`).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-028` · 2026-12-31 · Approved by Prince S
- **Topic**: B2 closed — 24 visually checked sites promoted, CDS/EWDS licences accepted, GloFAS moved to EWDS
- **Decision / Record**:
  - Promoted all **24** visually verified coastal sites from `docs/site-coordinates-working.md` (commit `c81eac5`, OSM `z13–z15` + Google Maps Satellite spot-checks on `#2`, `#3`, `#7`, `#12`) into `data/reference/sites.csv` with `buffer_km = 5` and `verified_against_imagery = true` (`6/6/4/4/4 = 24`, `0` out of bounds under `DEC-025`, `0` overlapping 5 km buffers, closest pair Hooghly ↔ Rasulpur `14.1 km`).
  - **#13 Bidyadhari (`21.9188, 88.7176`)**: kept as an interior Sundarbans tidal mangrove bank near Sajnekhali/Gosaba (OSM labels channel *Matla*); documented clearly so analyses distinguish interior tidal-channel mangroves from wave-exposed coast.
  - **Honest pending GloFAS match (`DEC-018`)**: `data/reference/schema.py` allows blank `distance_to_cell_km` **only** when `nearest_gauge_or_glofas_cell == "pending_glofas_grid_match"` (no fake `0` placeholder written). Updated deterministically once real GloFAS NetCDF is downloaded in B3.
  - **CDS & EWDS licences confirmed accepted** by Prince S: `CC-BY licence` (ERA5 on `cds.climate.copernicus.eu`) and `CEMS-FLOODS datasets licence` (GloFAS on `ewds.climate.copernicus.eu`).
  - **GloFAS endpoint fix**: updated `pipeline/download.py` to use `ewds_glofas` (`https://ewds.climate.copernicus.eu/datasets/cems-glofas-historical`, API `https://ewds.climate.copernicus.eu/api`) instead of `cds.climate.copernicus.eu`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-029` · 2026-12-31 · Approved by Prince S
- **Topic**: B3 real-download preparation — study window, regional requests, deps lock, and manual GitHub Actions workflow
- **Decision / Record**:
  - **Study window (`config/study.json`)**: `2025-01-01` to `2025-12-31` (complete 12-month calendar year covering all four coastal seasons and the 8/4-month temporal holdout).
  - **Gauge access**: `none` for now (`H4`); all 24 sites logged honestly as `no_gauge_access`.
  - **Compact regional storage design**: 1 regional Bay of Bengal bounding box (`[23.0, 77.5, 8.0, 89.5]`) for ERA5 monthly means and 1 for GloFAS v4 daily discharge (instead of 48 queued per-site jobs), plus 24 CDSE STAC metadata searches (`sentinel-2-l2a` JSON with SCL asset links instead of 800 MB `.SAFE` archives). Keeps total size small (MBs, not GBs).
  - **Dependencies locked**: added `cdsapi==0.7.7` and `pystac-client==0.9.1` under `[project.optional-dependencies].download` in `pyproject.toml` and regenerated `requirements.lock` with SHA256 hashes on Python `3.12.10`.
  - **Manual cloud download workflow**: added `.github/workflows/b3-download.yml` (`workflow_dispatch` only, `dry-run` / `download`), calling `ci/run_b3_download.py`, reading credentials solely from GitHub Secrets (`CDSAPI_URL`, `CDSAPI_KEY`, `CDSE_CLIENT_ID`, `CDSE_CLIENT_SECRET`), and uploading raw files + provenance JSONs as ephemeral Actions artifacts (`retention-days: 14`, zero raw files committed to Git).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-030` · 2026-12-31 · Approved by Prince S
- **Topic**: B3 closed — 50 real-data provenance receipts verified and committed
- **Decision / Record**:
  - Real downloads executed cleanly in GitHub Actions at commit `489a7f93bae8c09890a8687f9fc4a8abe8239dec` (Run `#5` `scope=stac`: green in `3m 48s`; Run `#6` `scope=reanalysis`: green in `21s` via Copernicus cache).
  - Committed all **50 JSON receipts** into `release/provenance/` (**`26` verified**, **`24` `missing` [`no_gauge_access`]**, **`0` failures**, **`0` validation errors**, **`0` secrets leaked**).
  - Key reanalysis checksums (`2025-01-01` to `2025-12-31`):
    - **ERA5**: `346,505` bytes · SHA256 `7cb3f369ea0cd3e86a0bce9832ef27ab3e8d774ae385986000326f9659661a07` (`2026-12-31T10:45:51Z`)
    - **GloFAS v4.0 (EWDS)**: `15,712,699` bytes · SHA256 `98bb78a921a49019d466bffcf26f823a1247158bc5673f8bf5cdbe367bee2f5f` (`2026-12-31T10:45:56Z`)
    - **Sentinel-2 L2A STAC JSONs (24 sites)**: complete 2025 metadata + SCL/band links. Total recorded raw size across 26 verified files: **`400.31 MB`** (`419,752,352` bytes).
  - **Retention note**: Raw binaries live in ephemeral GitHub Actions artifacts (`b3-raw-data-stac`, `b3-raw-data-reanalysis`, `retention-days: 14`). Back up to Google Drive / Hugging Face Hub before expiry so Phase 2–3 runs always have verified copies.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-031` · 2026-12-31 · Approved by Prince S
- **Topic**: B4 implemented — Sentinel-2 L2A SCL masking, monthly median composites, and spectral indices
- **Decision / Record**: Added `config/satellite.json` (constants with reasons/sources: `max_cloud_fraction = 0.4`, sensitivity `[0.2, 0.3, 0.4]`, excluded SCL classes `[0,1,3,8,9,10,11]`, scale `10000.0`, baseline `>= 04.00` offset `-1000.0`, normalized bounds `[-1.0, 1.0]`), `pipeline/satellite_indices.py` (stdlib only, `NaN`/`None` on masked pixels or zero denominators, explicit out-of-range flags without silent clipping), and `tests/test_b4_indices.py` (`FIXTURE, NOT DATA` analytical tests).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-032` · 2026-12-31 · Approved by Prince S
- **Topic**: B5 implemented — provisional turbidity calibration (zero fitting without field data)
- **Decision / Record**: Added `pipeline/turbidity_calibration.py` anchored to Nechad, Ruddick & Park (2010, DOI verified in Appendix C). Because `data/field/` currently has `0` in-situ records, B5 runs strictly in `provisional_uncalibrated` mode (`held_out_error_ntu = null`, `grade_a_eligible = false`, zero fitting per `DEC-018` and `DEC-013`). Field validator excludes `blank_qc_pass == false`, rejects negative/NaN turbidity, and enforces the `±2 day` scene match rule. Tests in `tests/test_b5_calibration.py`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-033` · 2026-12-31 · Approved by Prince S
- **Topic**: B6 implemented — predictors table, wet GloFAS cell matcher, and Stage 7 leakage audit gate
- **Decision / Record**: Approved all B6 recommended settings: lags `[0, 1, 2]` months (`null` with `lag_before_study_window` at `2025-01`/`02`), GloFAS wet-cell radius `0.25°` (flagging `>15 km` per `DEC-026`), `total_evaporation` ERA5 rename, and Stage 7 leakage gates (`|r| >= 0.98`, single-feature `R² >= 0.95`, full-`X` OLS `R² >= 0.99`). Added `config/predictors.json`, `pipeline/predictors.py`, `pipeline/leakage_audit.py` (uses modified Gram-Schmidt orthonormalization so collinear predictors cannot hide deterministic target echoes), and `tests/test_b6_predictors_and_audit.py`. Heavy `.nc` readers (`numpy`, `pandas`, `xarray`, `netCDF4`) kept out of light CI `requirements.lock` and listed in Colab `models/requirements-colab.in` (`DEC-035`).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-034` · 2026-12-31 · Approved by Prince S
- **Topic**: B7 implemented — target ladder (Option A: disjoint Sentinel-2 turbidity_index Level 0 target)
- **Decision / Record**: Approved Option A: Level 0 target is uncalibrated Sentinel-2 `turbidity_index`, predicted solely from hydro-meteorological drivers (`glofas_*`, `era5_*`), with all concurrent optical bands/indices and prototype leak columns banned via `disjoint_excluded_features`. Saturation/tie warning cutoff set at `> 10%` at min/max bound (catches prototype `62.5%` clipping at `120.0`). Level 1/2 promotion requires `blank_qc_pass == true` real `data/field/` rows (`0` exist today). Added `config/targets.json`, `pipeline/targets.py`, and `tests/test_b7_targets.py`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-035` · 2026-12-31 · Approved by Prince S
- **Topic**: B8 code & `DEC-013` Colab-only guards implemented (awaiting H7 Colab training run)
- **Decision / Record**: Approved Option A (4 coastal geographic blocks: `north_bengal_sundarbans` 5, `odisha` 6, `andhra_pradesh` 7, `tamil_nadu_puducherry` 6 = 24 sites; Hooghly & Rasulpur together), strict `DEC-013` AST rule (fitting calls permitted ONLY inside `models/colab_train.py` with `AQUATRACE_COLAB_ENTRYPOINT = True`), separate Colab dependency list `models/requirements-colab.in`, and fixed seed `42`. Added `models/config.json`, `models/validation.py`, `models/colab_train.py`, `models/AquaTrace_B8_Train.ipynb`, `models/requirements-colab.in`, `ci/check_no_local_fit.py`, `ci/check_model_run_record.py`, wired all guards into `ci/run_checks.py`, and added `tests/test_b8_guards_and_validation.py`. B8 remains open until Prince S runs Colab training (`H7`) on real audited B6/B7 outputs.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-036` · 2026-12-31 · Approved by Prince S
- **Topic**: Colab real-data B6/B7 extractor (`CDSE Statistical API` + B3 ERA5 variable alignment)
- **Decision / Record**: Verified B3 `bay_of_bengal_era5_2025-01-01_2025-12-31.provenance.json` contains 4 variables (`2m_temperature`, `10m_u_component_of_wind`, `10m_v_component_of_wind`, `total_precipitation`) and not `total_evaporation`; removed `era5_total_evaporation_lag0` from required `allowed_hydro_met_features` in `config/predictors.json` so real training rows are not 100% null. Added `models/colab_prepare_dataset.py` (verifies SHA256 checksums of backed-up ERA5, GloFAS, and all 24 Sentinel-2 STAC receipts; extracts real monthly GloFAS/ERA5 via `xarray`/`netCDF4`; fetches real SCL-masked monthly median reflectance via CDSE Sentinel Hub Statistical API using Colab Secrets `CDSE_CLIENT_ID`/`CDSE_CLIENT_SECRET`; runs `pipeline.predictors`, `pipeline.satellite_indices`, `pipeline.targets`, and Stage 7 `pipeline.leakage_audit`), thin wrapper `models/AquaTrace_B6_B7_Prepare.ipynb`, `requests` in `models/requirements-colab.in`, and `tests/test_colab_prepare.py`. Zero fitting calls and zero RNGs.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-037` · 2026-12-31 · Approved by Prince S
- **Topic**: Phase 3 complete — real H7 Google Colab training run recorded (`v0.1.0-level0-provisional`)
- **Decision / Record**: Recorded real Google Colab run `colab-2026-12-31-run1` (`models/run_record.json`, commit `efa09ec6019df44692a0322863d3dc205c5c79aa`, Python `3.13.18`, `numpy 2.4.6`, `pandas 2.2.3`, `scikit-learn 1.6.1`, `xgboost 3.4.1`, seed `42`, weights retained on Drive/Hub only per `DEC-013`). Real dataset: `288` rows (`24/24` GloFAS wet cells, `288/288` ERA5 `tp`/`t2m`/`wind10m`, `242/288` valid CDSE SCL-masked Sentinel-2 composites, `46` cloud-masked `null`, saturation `0.41%` at max bound, `saturation_warning = false`, Stage 7 leakage audit `PASS`, `0` violations). Spatial block CV (`n=194`): Ridge **`0.034794`** (MAE `0.026776`), Random Forest `0.035043` (MAE `0.027082`), Climatology `0.035068` (MAE `0.027013`), XGBoost `0.035371` (MAE `0.027160` — honestly logged as **`FLAGGED_did_not_beat_climatology`**; `DEC-020` thresholds untouched). RQ1: `not_testable_no_field_data`; RQ2 random-vs-spatial gap: `7.95%` (`<20%`); RQ3: `pending_B9`; RQ4: `pending_colab_run`; temporal 8/4 holdout (`n=71`): RMSE `0.047652`; aggregated LOOCV: RMSE `0.032807`, `per_fold_r2_reported = false`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-038` · 2026-12-31 · Approved by Prince S
- **Topic**: B9 implemented — Ridge primary, cross-conformal 90% intervals, attributions, and RQ4
- **Decision / Record**: Approved Option A: select **Ridge** (`spatial RMSE 0.034794`) as primary served model for `v0.2.0` while comparing XGBoost side-by-side; added `shap` and `mapie` to `models/requirements-colab.in` (cross-checked with exact finite-sample quantile in `pipeline/uncertainty.py`); `RQ4` discharge perturbation set to `+25%` capped at observed `p95`. Added `pipeline/uncertainty.py`, Colab-only `models/colab_uncertainty.py`, thin `models/AquaTrace_B9_Uncertainty.ipynb`, and `tests/test_b9_uncertainty.py`. Awaiting real Colab run output.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-039` · 2026-12-31 · Approved by Prince S
- **Topic**: B10 implemented — Appendix B release bundle, cards, and 7-check hard blocking gate
- **Decision / Record**: Approved Option A: empirical quartiles (`p25`, `p50`, `p75`) for relative `MODERATE` / `HIGH` / `VERY HIGH` / `CRITICAL` bands, and freshness label `"Updated monthly (scheduled)"` (never `"live"`). Added `config/release.json`, `pipeline/release_gate.py` (blocks broken audit, missing provenance, non-finite JSON, forbidden wording claims, invalid Appendix B fields, `DEC-013` run-record failure, RNG/local-fit violations), `pipeline/release_bundle.py` (atomic `release/current.json` pointer preserving last good release on block), `docs/data-card.md`, `docs/model-card.md` (limitations first, verified Appendix C citations only), and `tests/test_b10_release_gate.py`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-040` · 2026-12-31 · Approved by Prince S
- **Topic**: Phase 4 complete — real B9 uncertainty/RQ3/RQ4 & B10 release gate PASS (`v0.2.0-level0-provisional`)
- **Decision / Record**: Real Colab run `colab-2026-12-31-b9-run1` (commit `21a5a05502bbfc15079c1063f0b50f90126d5713`, `models/uncertainty_report.json`): **RQ3** conformal 90% coverage — Ridge **`90.21%`** (`175/194`, width `0.106613`, `meets_band`), XGBoost **`90.21%`** (`175/194`, width `0.104834`, `meets_band`). **RQ4** discharge direction (`+25%` capped at `p95`) — Ridge **`100.0%`** (`179/179`, `meets_reference`), XGBoost **`0.0%`** (`0/179`, `below_reference`, confirming `DEC-038` selection of Ridge as primary model). Grades: `A=0`, `B=272`, `C=16`; `240` scored / `48` unscored; quartiles `p25=0.066302`, `p50=0.072055`, `p75=0.078936`. **B10 release gate**: **`PASS`**, `0` violations across `288` records (`results_sha256`: `aaafdb9591d979949ee168e43ed3846d8632900c8c5b88f1ca96647e381f96fd`, `geojson_sha256`: `c9ae3890da8548546a639fdd1f8b0e89343292abcb35ac2364c89753e4071a04`). Gate receipt committed in `release/release_gate_report.json`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-041` · 2026-12-31 · Approved by Prince S
- **Topic**: B11 implemented — FastAPI scoring service with pure-JSON Ridge loader and fail-closed `DEC-013` guards
- **Decision / Record**: Approved all recommended options: separate pinned `service/requirements.lock` (`fastapi 0.170.8`, `uvicorn 0.58.0`, `pydantic 2.14.4`, `httpx 0.29.0`, `starlette 1.11.2`), pure-JSON parameter bundle format (`aquatrace_linear_json_v1`, zero `pickle`/`joblib` deserialization risk), and private staging Hugging Face Space first once `H5` is provisioned. Implemented `config/service.json`, `service/schemas.py`, `service/model_loader.py` (verifies `run_record.json` + SHA256), `service/rate_limit.py` (in-memory hashed keys, zero PII), `service/app.py` (`/health`, `/score`, `/explain`, `/scenario`; custom `RequestValidationError` handler returning HTTP `422` without echoing raw `NaN` floats), `service/Dockerfile` (Python `3.12-slim`, non-root `appuser`, port `7860`), `service/README.md`, and `tests/test_b11_service.py` (`FIXTURE, NOT DATA`). Extended `ci/check_no_rng.py` to cover `service/` and added `service/requirements.lock` install to `.github/workflows/ci.yml`. Local Docker CLI is unavailable on this Windows host, so container build verification is explicitly deferred to `H5` Space deployment. CI passed: `pytest 64 passed`, `Vitest 1 passed`, `0 failed`, `0 skipped`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-042` · 2026-12-31 · Approved by Prince S
- **Topic**: B12 implemented — Next.js 16 static Coastal risk map on OpenStreetMap with WCAG 2.1 AA pass
- **Decision / Record**: Upgraded to `next@16.5.3` and `@playwright/test@latest` after `npm audit` flagged `postcss` and `playwright < 1.55.1` high advisories, bringing `npm --prefix web audit` to **`0` vulnerabilities** (`DEC-020`). Used clean hand-crafted CSS custom properties in `web/app/globals.css` (hydrographic atlas palette, zero PostCSS/Node 26 churn, `prefers-reduced-motion` honoured) and Recharts SVG charts paired with complete HTML table alternatives. `web/scripts/sync-release.mjs` copies the verified `release/` bundle into git-ignored `web/public/release/` after verifying SHA256 hashes against `release/current.json` and emits `aquatrace-results.csv` with blanks for nulls. Added `tabIndex={0} role="region"` to wide scrollable table wrappers after mobile `axe` caught `scrollable-region-focusable`. Verified: `next build` (`31/31` static pages), `Vitest` (`7 passed, 0 failed, 0 skipped`), `Playwright + @axe-core/playwright` (`20 passed, 0 failed, 0 skipped`, `0` WCAG 2.1 AA violations on desktop `1280×800` and mobile `390×844`). Live Vercel deploy awaits `H5`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-043` · 2026-12-31 · Approved by Prince S
- **Topic**: B13 implemented — monthly scheduled refresh workflow, forced-failure guard, and pointer-only rollback
- **Decision / Record**: Approved all recommended options: monthly cron (`0 4 5 * *`, 5th of month `04:00 UTC` matching `"Updated monthly (scheduled)"`), PR/review-required promotion policy (no silent auto-publish to `main`), and built-in GitHub Actions summary + `refresh-failure` GitHub Issue alerts (zero third-party webhook secrets). Added `ci/run_scheduled_refresh.py` (`dry-run`, `refresh`, `forced-failure-test`; never trains per `DEC-013`), `ci/rollback_release.py` (SHA256-verified pointer-only rollback), thin `.github/workflows/scheduled-refresh.yml` (`DEC-003`), and `tests/test_b13_scheduled_refresh.py`. Verified: `pytest 68 passed, 0 failed, 0 skipped` (forced-failure test blocks broken candidate and leaves `release/current.json` byte-for-byte unchanged), `Vitest 7 passed`, `0` RNG/`DEC-013` violations. Per Blueprint Sections 19–20, B13 stays open for closure until **3 consecutive real scheduled runs succeed** on GitHub Actions.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-044` · 2026-12-31 · Approved by Prince S
- **Topic**: B14 implemented — grounded chat service with Gemini primary, Groq fallback, and deterministic record fallback
- **Decision / Record**: Approved all recommended B14 options plus Prince S's request to add **Groq API** as an optional server-side fallback when Gemini is unavailable or rate-limited. Pure Python stdlib modules under `chat/` (`policy.py`, `retriever.py`, `prompts.py`, `verifier.py`, `llm_clients.py`, `service.py`) plus `config/chat.json`. Neither `GEMINI_API_KEY`/`GEMINI_MODEL` nor `GROQ_API_KEY`/`GROQ_MODEL` is hardcoded (`DEC-007`, `AGENT.md` Rule 7). Both providers receive only sanitized questions + public release context (zero personal data) and must pass identical hard-blocking verification (`0%` numeric error using exact `1e-6` match against rounded context values, `0%` fabricated citations, forbidden-phrase guard, stale-data-first ordering). Failures retry once and then fall back to the verified structured record. Verified: `pytest tests/test_b14_chat.py` (`8 passed, 0 failed, 0 skipped`). Live Gemini/Groq smoke test deferred to hosting step `H6`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-045` · 2026-12-31 · Approved by Prince S
- **Topic**: B15 implemented — 106-question real-grounded evaluation bank and DEC-020 grader PASS
- **Decision / Record**: Built `chat/build_eval_bank.py`, locked `chat/eval_bank.json` (`106` unique real-grounded questions across 8 categories derived from `release/results.json`, `models/run_record.json`, `models/uncertainty_report.json`, and Appendix C), `chat/evaluate_bank.py` (reads locked thresholds directly from `config/thresholds.json`), and `tests/test_b15_eval_bank.py` (including negative self-test proving a planted wrong number or missed refusal flips `gate_status` to `BLOCKED`). Deterministic offline result (`chat/eval_results.json`): **`PASS`**, `numeric_error_rate_pct = 0.0%` (`0/66`), `fabricated_citation_rate_pct = 0.0%` (`0/66`), `refusal_accuracy_pct = 100.0%` (`36/36`), `stale_first_pass_rate_pct = 100.0%` (`50/50`), `0` failures. Full CI: `pytest 79 passed`, `Vitest 7 passed`, `0 failed`, `0 skipped`. Live mode (`--mode live`) runs at `H6` once `GEMINI_API_KEY`/`GROQ_API_KEY` are configured.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-046` · 2026-12-31 · Approved by Prince S
- **Topic**: B16a–d implemented — scenario panel, opt-in alert contract, print PDF report, and Tamil interface
- **Decision / Record**: Shipped all four extended features cleanly: (a) `/scenario/` page (`ScenarioPanel.tsx`, `step="any"`, honest offline notice when `NEXT_PUBLIC_SCORING_SERVICE_URL` is unset — zero browser-invented scores); (b) `service/alerts.py` (no accounts, explicit consent, immediate deletion on unsubscribe, `os.urandom` token avoiding `import secrets` inside `service/` so `ci/check_no_rng.py` stays strict zero-exception, `@example.invalid` fixture tests only); (c) `PrintReportButton.tsx` + `@media print` rules on `/sites/[site_id]/`; (d) `EN` | `தமிழ்` toggle (`web/lib/i18n.ts`, `LanguageProvider.tsx`, `HomeIntroText.tsx`) updating `<html lang="ta">` with 100% key parity and exact claim limits. Verified: `pytest 82 passed`, `Vitest 8 passed`, `next build` (`32/32` static pages), `Playwright + @axe-core/playwright` **`28 passed, 0 failed`** (`0` WCAG 2.1 AA violations across all 7 routes + Tamil mode on desktop `1280×800` and mobile `390×844`).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-047` · 2026-12-31 · Approved by Prince S
- **Topic**: B17 implemented — secret scan, security/load review, restore drill, final docs, and Zenodo archive metadata
- **Decision / Record**: Added `ci/check_no_secrets.py` (wired into `ci/run_checks.py`, `0` secrets detected), `docs/security-and-load-review.md`, `docs/hosting-guide.md`, updated root `README.md`, `.zenodo.json`, `CITATION.cff` (zero fake DOI — minted only on manual Zenodo upload), and `tests/test_b17_security_and_archive.py` (secret scanner self-test, SHA256 restore drill, FastAPI burst + `429` rate-limit verification, Zenodo/CITATION check). Final local sweep: **`ci/run_checks.py` exit `0`** (`86` pytest passed, `8` Vitest passed, `0` failed, `0` skipped, `0` RNG/fit/secret violations), `npm audit` **`0` vulnerabilities**, `next build` `32/32` pages, Playwright + `axe` **`28 passed`**. Remaining steps are external hosting/account actions only (`H5` HF Space + Vercel, `H6` Gemini/Groq keys, 3 scheduled `B13` runs, manual Zenodo DOI upload, long-term `data/field/` campaign).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-048` · 2026-12-31 · Proposed (awaiting Prince S approval — Phase 0 UI/UX audit)
- **Topic**: UI/UX Phase 0 package verification, styling system choice, and single primary motion engine
- **Decision / Record**: Verified all 8 packages directly on npm (`docs/design/audit.md`). Recommended: (1) **Plain CSS custom properties** from Coastal Hydrographic Atlas tokens instead of `@astryxdesign/core` (`0.7.36`) + `@stylexjs/stylex` (`0.19.2`), avoiding pre-1.0 StyleX compiler risk under Next.js `16.5.3` Turbopack static export and preserving light bundle size; (2) **GSAP `3.15.1` + `@gsap/react` `2.1.2`** as the single primary motion engine (plugins registered per module only; `motion` `15.1.0` and `motion-ai` `14.5.0` rejected/deferred to avoid dual engines and extra bundle weight); (3) self-hosted `OFL-1.1` fonts (`@fontsource/inter 6.0.2`, `@fontsource/noto-sans-tamil 6.0.1`, `@fontsource/jetbrains-mono 6.0.2`). **Licence flag for approval**: GSAP uses the *Standard 'no charge' license* (`https://gsap.com/standard-license`), free for AquaTrace AI but not OSI MIT (`AGENT.md` Section 11). Zero packages installed yet.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-049` · 2026-12-31 · Approved by Prince S (design direction update)
- **Topic**: Adopt Material Design 3 (`m3.material.io`) and `@material/web` `2.5.0` for the entire UI/UX
- **Decision / Record**: Supersedes the plain-CSS-only component recommendation in `DEC-048` per Prince S instruction. Verified `@material/web` `2.5.0` (`Apache-2.0`, `github.com/material-components/material-web`, last modified `2026-12-18`). All M3 colour roles (`--md-sys-color-*`) are seeded strictly from **Ocean Teal `#0B6270`** — **zero default M3 purple (`#6750A4`)**. Verified **17/17 light** and **16/16 dark** M3 tonal roles pass WCAG 2.1 AA (`5.36:1` to `16.32:1`). Angular Material (`material.angular.dev`) is treated as anatomy/accessibility reference only (this repo uses React 19 + Next.js `16.5.3`, not Angular). `@material/web` custom elements will be loaded per-component inside `"use client"` SSR-safe wrappers during Phase 5. GSAP `3.15.1` + `@gsap/react` `2.1.2` and self-hosted `OFL-1.1` fonts remain unchanged from `DEC-048`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-050` · 2026-12-31 · Approved by Prince S
- **Topic**: Expressive Material Design 3 (`m3.material.io`) UI/UX rebuild & Phase 5 verification
- **Decision / Record**: Installed `@material/web@2.5.0` (`Apache-2.0`), self-hosted `OFL-1.1` fonts (`@fontsource/inter@6.0.2`, `@fontsource/noto-sans-tamil@6.0.1`, `@fontsource/jetbrains-mono@6.0.2`), and `gsap@3.15.1` + `@gsap/react@2.1.2`. After live inspection of `https://m3.material.io/` and `https://m3.material.io/components`, replaced the initial top-bar layout with the exact expressive M3 shell: `88px` left Navigation Rail on desktop, `76px` Bottom Navigation Bar on mobile (zero clipping in both EN and தமிழ்), `28px` borderless tonal Split Hero (all hero counters derived strictly from `release/results.json`, never hardcoded), `24px` borderless tonal cards, and `9999px` pill CTA buttons. Ocean Teal `#0B6270` tonal Light & Dark themes (**zero default M3 purple**). Includes `fitBounds` 24-site map, `CompareSitesDrawer` (slider + Arrow keys), 11-stage `PipelineStages` (GSAP `ScrollTrigger`, `opacity: 1` always for WCAG contrast), `IntervalRing` (`DrawSVGPlugin`), `MethodsProgressBar`, `CopyChecksumButton` with SR confirmation, `error.tsx`/`not-found.tsx`/`loading.tsx` (`role="status"`), and 100% EN/TA dictionary parity. **Honest Lighthouse mobile baseline log** (recorded on M3 build before rail polish; budget `85` unchanged): `Accessibility = 100`, `SEO = 100`, `Best Practices = 92`, `FCP = 1.2 s`, `Speed Index = 3.0 s`, `CLS = 0.001`; `Performance = 57` (simulated slow-4G `LCP = 10.9 s` & `TBT = 670 ms` from Leaflet + dynamic release fetch + M3 Lit web components — logged honestly as a post-build optimisation target).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-051` · 2027-01-01 · Approved by Prince S
- **Topic**: Default English UI with Tamil tucked inside `/settings/`
- **Decision / Record**: Per Prince S request, removed the prominent `தமிழ்`/`EN` toggle button from the desktop Navigation Rail and mobile top bar so the main UI stays crisp, uncluttered, and English-first (`html[lang="en"]` default). Kept full Tamil translation intact as an opt-in preference inside the new `/settings/` page (reachable via a subtle gear icon in the rail footer and mobile top bar), alongside the Light/Dark theme picker and a local reset button. Preferences stay strictly in browser `localStorage` (no accounts, cookies, or tracking).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-052` · 2027-01-01 · Approved by Prince S
- **Topic**: Standalone textured Material Design 3 landing page (`/`) and `/map/` workspace split
- **Decision / Record**: Added a full-bleed expressive Material Design 3 landing page at `/` (via `web/components/AppShell.tsx` hiding the Navigation Rail on `/` only) and moved the interactive Coastal risk map workspace cleanly to `/map/`. Features three bespoke Nano Banana Pro hydrographic artworks bundled locally under `web/public/images/` (zero external runtime requests), layered CSS/SVG **silkscreen halftone dots**, a **3-step ordered Bayer 4×4 dither edge ramp**, GPU-safe **directional motion blur** (frozen under `prefers-reduced-motion: reduce`), and fine **cotton-paper film grain**. Palette: Abyssal Teal `#04252E`, Coastal Cerulean `#0D7384`, Lagoon Seafoam `#2EC4B6`, Silt Coral `#E06D44`, Sea-Glass Mist `#EAF3F5` (zero purple, zero AI-slop filler). All metrics (`24` sites, `288` records, `90%` coverage, `0` field-calibrated rows, `5` strata counts) are derived directly from `release/results.json` and `release/sites.geojson`. Credits **Prince S** only. Oversized pill **`Get Started`** CTA routes straight to `/map/`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-053` · 2027-01-01 · Approved by Prince S
- **Topic**: Add `motion` (`motion/react` `^15.1.0`, MIT) to the landing page and update footer credit link
- **Decision / Record**: Per Prince S request, installed `motion@^15.1.0` (`MIT`, `npm audit: 0 vulnerabilities`) for the standalone landing page (`/`), adding `<MotionConfig reducedMotion="user">`, a scroll-linked top progress hairline, scroll-linked parallax on the hero/delta/closing artwork and motion-blur current streak, spring-tactile `Get Started` pill and strata chip micro-interactions, and subtle hover nudges on objective rows (`opacity: 1` preserved throughout for WCAG AA contrast & LCP). `npx motion-ai` was intentionally not executed because it is a non-runtime agent-prompt installer rather than an animation dependency. Updated landing footer to `Crafted with ♥ by Prince & Team` linking to `https://buildbyprince.framer.website/`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-054` · 2027-01-02 · Approved by Prince S
- **Topic**: Cobalt Atlas landing page redesign (non-green palette + 4 distinct photorealistic ocean plates)
- **Decision / Record**: Per Prince S feedback on repetitive green/teal artwork, pivoted the standalone landing page (`/`) to **Option A: Cobalt Atlas** — Deep Marine Cobalt (`#0C2340`), Bay Ultramarine (`#164E9C`), International Buoy Orange (`#C93D1E` / `#E8502C`), Bleached Limestone (`#F7F6F2`), and Cool Slate Mist (`#E3E9F2`). Replaced all four prior teal illustrations with four genuinely distinct photorealistic 16:9 Nano Banana Pro scenes (`cobalt-aerial-waves.jpg`, `cobalt-eastcoast-shore.jpg`, `cobalt-macro-refraction.jpg`, `cobalt-monsoon-dusk.jpg`), while preserving Material Design 3 geometry, halftone dot texture, 3-step Bayer 4×4 dither edge, directional motion blur, fine archival paper grain, `motion/react` slideshow + count-up stats, hidden scrollbar, and WCAG 2.1 AA contrast (`>= 5.5:1` on Buoy Orange pill CTA).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-055` · 2027-01-02 · Approved by Prince S
- **Topic**: Onyx, Grapefruit Pink & Papaya Whip gradient palette on landing page (`/`)
- **Decision / Record**: Per Prince S's supplied palette reference, updated `web/app/landing.css` to **Onyx (`#0A0A0A`)**, **Grapefruit Pink (`#FF6B6B`)**, and **Papaya Whip (`#FFEDD5`)** with soft radial mesh gradients layered over the 4 distinct photorealistic ocean plates (`grayscale` toned for cohesive editorial color harmony). All primary contrast pairs achieve WCAG AAA (`#0A0A0A` on `#FFEDD5` = `17.4:1`, `#0A0A0A` on `#FF6B6B` = `7.26:1`). Preserves all textures (halftone, 3-step Bayer 4×4 dither ramp, motion blur, grain), `motion/react` slideshow + count-up stats, hidden scrollbar, and footer credit.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-056` · 2027-01-02 · Approved by Prince S
- **Topic**: Full-app design system unification — Onyx, Grapefruit Pink & Papaya Whip across all 34 pages
- **Decision / Record**: Extended the `DEC-055` brand system globally across `web/app/globals.css` (both Light Papaya Whip `#FFEDD5` and Dark Onyx `#0A0A0A` themes, zero leftover teal hexes in `CoastalMapCanvas.tsx` or `SiteHistoryChart.tsx`), `AppShell.tsx` (`<MotionConfig reducedMotion="user">`, top `3px` scroll progress hairline, subtle tactile paper grain, crisp route transitions with `opacity: 1` always), `HomeHeroLeft.tsx` (Onyx → Grapefruit Pink gradient + halftone hero card & tactile pill buttons), `.m3-page-hero` halftone headers, and `SiteFooter.tsx` (`Crafted with ♥ by Prince & Team` link globally). Preserves CVD-safe shape+colour+text+grade cues and WCAG 2.1 AA contrast everywhere.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-057` · 2027-01-02 · Approved by Prince S
- **Topic**: Pre-hosting quality & offline upgrade — `gitleaks`, `ruff`, site-specific limits card, and PWA offline support
- **Decision / Record**: Adopted the four highest-value, zero-bloat improvements before live hosting (`H5`): (1) **`gitleaks` `v8.30.1`** (`MIT`, verified from official GitHub release) added to `.github/workflows/ci.yml` with `fetch-depth: 0` and `--redact` alongside `ci/check_no_secrets.py`; (2) **`ruff` `0.17.8`** (`MIT`, verified from PyPI metadata `https://docs.astral.sh/ruff`) configured in `pyproject.toml` (`select = ["E", "F", "W"]`, `ignore = ["E501", "E402"]`) and wired into CI — auto-fixed 6 real unused imports/extraneous `f`-strings across `chat/`, `models/`, `service/`, and `tests/`; (3) **Site-specific `"What this site record cannot show"` card** added to all 24 `/sites/[site_id]/` pages reading real `target_level`, `evidence_grade`, `evidence_reason`, `discharge_source` (`no_gauge_access`), cloud-masked months, and unscored boundary months; (4) **Offline PWA** (`manifest.webmanifest`, `icon.svg`, `sw.js`, `ServiceWorkerRegister.tsx`) caching same-origin shell pages and last published `/release/results.json` + `/release/sites.geojson` (network-first for `/release/`, never faking freshness or caching external map tiles). Deferred `Trivy` (to `H5` Docker build), `DVC`/Parquet (v1.1 Zenodo), `Evidently` (after 2nd/3rd `B13` run), `MLflow`/`Optuna` (next Colab retraining), and `Instructor` (only if `H6` live LLM tests need schema repair).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-058` · 2027-01-02 · Approved by Prince S
- **Topic**: Live Vercel production deployment (`H5` web complete)
- **Decision / Record**: Created brand-new Vercel project **`aquatrace-ai`** (`prince192006n-4254s-projects`, Node `26.x`, zero existing projects modified) and deployed the verified static export `web/out/` (`34/34` pages, commit `3912eba`) to production: **`https://aquatrace-ai.vercel.app`** (deployment `dpl_6XTXuXczsS9o76EMAqGX5F1DGafT`, status `READY`). Verified HTTP `200` on `/`, `/map/`, `/about/`, `/methods/`, `/downloads/`, `/status/`, `/settings/`, `/sites/hooghly_mouth/`, `/manifest.webmanifest`, `/sw.js`, and `/release/results.json`. Auto-deploy on GitHub push requires granting the Vercel GitHub App (`https://github.com/apps/vercel`) access to `prince-s19/AquaTrace-AI` whenever desired.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-059` · 2027-01-02 · Approved by Prince S
- **Topic**: Confirmed chat LLM model IDs for `H6` (`DEC-007`)
- **Decision / Record**: Selected and verified against official provider documentation: **`GEMINI_MODEL=gemini-3.8-flash`** (primary — Google's newest GA Flash model, **Free Tier: Free of charge** for input/output/caching, no shutdown date announced; free-tier terms allow Google product improvement, acceptable because chat sends only sanitized public release records with zero personal data) and **`GROQ_MODEL=openai/gpt-oss-120b`** (fallback — verified exact Groq model ID). Both model IDs live strictly in Vercel server-side environment variables (never hardcoded, never `NEXT_PUBLIC_*`, zero keys committed).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-060` · 2027-01-02 · Approved by Prince S
- **Topic**: Live `/api/chat` route handler & floating screen-aware **Beacon** assistant
- **Decision / Record**: Removed `output: "export"` from `web/next.config.mjs` (keeping all pages SSG-prerendered, `trailingSlash: true`, `images.unoptimized: true`) and added `outputFileTracingIncludes` so `POST /api/chat` runs as a live Vercel Node serverless function bundled with verified release JSON snapshots synced by `web/scripts/sync-release.mjs` (`public/release/` + server-only `lib/chat-grounding/`). Built **Beacon** (`BeaconChat.tsx`), a floating screen-aware guide across all routes matching the locked **Onyx `#0A0A0A` · Grapefruit Pink `#FF6B6B` · Papaya Whip `#FFEDD5`** system with `motion/react` spring transitions, `Alt+C` toggle, `Escape` close, one-click `Explain` screen walkthrough, two-site inline comparison cards, safe internal deep-link actions, expandable provenance pills, and Tamil UI support. Enforced 5-layer guardrails (`web/lib/chat/`): input sanitization + PII-free rate limit (`15/min`, `100/day` SHA-256 hash), deterministic policy & strict project-only scope firewall (blocks prompt injection, health/safety advice, blame, legal advice, particle-detection myths, banned references, web-browse queries, and off-topic requests before any LLM call), server-side re-lookup of all numbers (client sends pointers only), `Gemini -> Groq -> deterministic verified record` provider chain (NO tools / NO web search), and hard post-generation numeric/citation/wording/stale-first/secret-leak verifier. Bypassed `/api/` in `web/public/sw.js` and switched Playwright `webServer` to `npx next start -H 127.0.0.1 -p 4173`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-061` · 2027-01-02 · Approved by Prince S
- **Topic**: Adopt `@aicss/react@0.1.36` (`MIT`) `AiBotAvatar` for **Beacon**
- **Decision / Record**: Verified `@aicss/react` `0.1.36` directly on npm (`MIT` licence, `github.com/kvnkld/aicss`, zero extra dependencies, `npm audit: 0 vulnerabilities`, React `>=18` peer dep) and added `transpilePackages: ["@aicss/react"]` in `web/next.config.mjs`. Styled `AiBotAvatar` in the locked brand gradient (`#FF8A8A` → `#C92A2A` with crisp `#FFFFFF` face features). Wired live Beacon lifecycle states directly to the avatar: typing → `listening` (nods), checking release records → `thinking`, verified answer → `happy` + `speaking` lip-sync + `bounce`, comparison → `wink` + `spin`, guardrail refusal → `surprised` + `wiggle`, error/not found → `sad`. Includes cursor tracking (`followCursor`), hover giggle synchronization (`chuckleKey`), interactive tap-to-animate (`jump`/`spin`/`bounce`/`wiggle`/`float`), and persistent shape selector (`Flower`/`Pebble`/`Squircle`/`Blob`/`Circle`). Respects `prefers-reduced-motion` natively inside `engine.ts`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-062` · 2027-01-02 · Approved by Prince S
- **Topic**: Clean up Vercel build warnings (`engines.node: "26.x"` & `recharts@3.11.3`)
- **Decision / Record**: Updated `web/package.json` `engines.node` from `"26.15.1"` to `"26.x"` so Vercel selects Node `26.x` without emitting patch-version warnings; exact `26.15.1` parity remains strictly enforced locally and in CI via `.nvmrc` and `ci/run_checks.py` (`DEC-005`). Upgraded `recharts` from deprecated `2.15.1` to `3.11.3` (`MIT`, native React 19 support, `npm audit: 0 vulnerabilities`) and widened `Tooltip` `formatter`'s `name` parameter to `string | number | undefined`. Vercel's internal `cache-dir` npm warning is emitted by the Vercel runner environment and cannot be suppressed from repository files.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-063` · 2027-01-02 · Approved by Prince S
- **Topic**: Multi-year `2021–2026` chunked B3 download support & Colab Ridge JSON bundle exporter
- **Decision / Record**: Extended `ci/run_b3_download.py` and `.github/workflows/b3-download.yml` with optional `--year` (`2021`–`2026`) and `--end-month` (`1`–`12`) inputs so each calendar year downloads cleanly in its own timeout-free GitHub Actions job without modifying `config/study.json` before the multi-year release gate passes. Added `models/colab_export_ridge_bundle.py` (`AQUATRACE_COLAB_ENTRYPOINT = True`, `DEC-013`) to stitch true cross-year 1- and 2-month hydro-met lags (`2021-12` → `2022-01`, etc., zero synthetic fill), execute nested spatial block CV + inter-annual temporal holdout, and export a verified `aquatrace_linear_json_v1` Ridge bundle + SHA256 `ridge_run_record.json` ready for Option A Vercel `/api/scenario/` + monthly auto-refresh (field campaign `data/field/` deferred to *Future Work*).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-064` · 2027-01-02 · Approved by Prince S
- **Topic**: Option A same-origin Vercel scoring API (`/api/health/` + `/api/scenario/`) & monthly auto-commit workflow
- **Decision / Record**: Because Hugging Face `Docker` / `cpu-basic` Spaces now require a paid PRO plan and our primary Ridge scorer is pure linear JSON arithmetic (zero `pickle`, zero PyTorch), implemented Option A directly on Vercel: `web/lib/scoring/linear-model.ts` (strict SHA256 + `DEC-013` Colab run-record verifier, observed-bounds validation, fail-closed `503` when no verified bundle is synced), `GET /api/health/`, and `POST /api/scenario/` (`20/min` SHA-256 rate limiter, `4096`-byte body cap, `Cache-Control: no-store`). Wired `ScenarioPanel.tsx` and `StatusServiceProbe.tsx` to same-origin endpoints (keeping optional `NEXT_PUBLIC_SCORING_SERVICE_URL` override intact), updated `web/scripts/sync-release.mjs` & `web/next.config.mjs` `outputFileTracingIncludes`, and upgraded `.github/workflows/scheduled-refresh.yml` to auto-commit promoted `release/` updates to `main` (triggering automatic Vercel redeploys) strictly on `gate_status == PASS`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-065` · 2027-01-02 · Approved by Prince S
- **Topic**: Add `--scope ewds`, Google Cloud `ARCO-ERA5` backup fetcher, and `2021–2026` Colab master notebook
- **Decision / Record**: During peak ECMWF CDS saturation (`Queued: 2000`, `403` lockout risk on repeated queue requests), added `--scope ewds` to `ci/run_b3_download.py` and `.github/workflows/b3-download.yml` so GloFAS v4.0 (`ewds_glofas`) can be downloaded independently of the CDS queue. Added `models/colab_fetch_arco_era5.py` pulling the exact 4 ERA5 variables from `gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3` (`CC BY 4.0`, anonymous GCS access), converting hourly `total_precipitation` to CDS monthly-averaged `m/day` (`monthly_mean(hourly) * 24.0`), writing full SHA-256 provenance receipts compatible with `models/colab_prepare_dataset.py`, and providing `--compare-with-cds` MAE/RMSE verification against an existing CDS year. Added `models/AquaTrace_2021_2026_Run.ipynb` (one-click Colab master notebook combining Drive staging, optional `ARCO-ERA5` fallback, audited yearly B6/B7 extraction, cross-year Ridge bundle export, and Stage 11 release-gate verification). Fixed `models/colab_export_ridge_bundle.py` to include `pandas` and `xgboost` in `library_versions` and exact month-end `data_window.end_date` (matching `ci/check_model_run_record.py`).
- **Owner**: Prince S (temporary — all roles, `DEC-008`).

### `DEC-066` · 2027-01-02 · Approved by Prince S
- **Topic**: True 1-month incremental scoring & release-merge path (`pipeline/incremental_refresh.py`)
- **Decision / Record**: Implemented `pipeline/incremental_refresh.py` reusing `service.model_loader.load_verified_model()` (pure JSON linear arithmetic, zero `.fit()`, zero pickle, zero RNG) so monthly updates score ONLY the single newly completed month (`previous_completed_month()`) and merge it into the active release without re-scoring or mutating historical months, gated through `pipeline.release_bundle.promote_release()`. Wired `--mode incremental-score` (plus `--month-rows`, `--target-month`, `--model-path`, `--run-record-path`, `--new-release-version`) into `ci/run_scheduled_refresh.py` and `.github/workflows/scheduled-refresh.yml`, returning honest `SKIPPED_AWAITING_RIDGE_BUNDLE` until the `2021–2026` Colab bundle is synced and failing closed on SHA-256 mismatch. Removed the stale hardcoded `v0.2.0` string in `dry-run` in favor of reading `models/ridge_run_record.json` or `models/run_record.json`.
- **Owner**: Prince S (temporary — all roles, `DEC-008`).
