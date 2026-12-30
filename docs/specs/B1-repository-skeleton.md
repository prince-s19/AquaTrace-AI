# B1 Specification — Repository Skeleton and Lock Files

- **Status**: **Done** (`2026-12-30`) — acceptance test passed on fresh clone of commit `23c1ac5464f811e1bdacb2b4bb7ab6af8b36c3b1` (`Python 3.12.10`, `Node.js v26.15.1`). Cross-role review performed temporarily by Prince S (`DEC-008`).
- **Build item**: B1 (`AGENT.md` Section 7; Blueprint v2.0 Section 20)
- **Date drafted**: `2026-12-30`
- **Owner**: Prince S (temporary — owns all three roles: data and modelling, frontend and map, platform and chat, pending the team's confirmation; `DEC-008`)

---

## 1. Goal

Create the empty monorepo skeleton matching `AGENT.md` Section 5 (including the `.github/` exception) with pinned runtime versions and lock files, so that any team member can perform a clean checkout, install the base Python and Node.js tooling from lock files, and execute the empty test suite with zero failures and zero unlogged skips.

---

## 2. Inputs

- `AGENT.md` (Section 5 folder layout, Section 6 tech stack, Section 3 hard rules)
- `docs/AquaTrace_AI_Full_Project_Blueprint.pdf` (v2.0, Sections 6, 15, 17, 20)
- Approved decisions:
  - Python version: **`3.12`** (`DEC-004`)
  - Node.js version: **`v26.15.1`** (Active LTS, codename `Lithium`, confirmed from `https://nodejs.org/dist/index.json` on `2026-12-30`, released `2026-12-17`) (`DEC-005`)
  - `.github/workflows/` thin wrappers calling scripts in `ci/` (`DEC-003`)

---

## 3. Outputs (files and folders created in B1)

### 3.1 Top-level directory layout

Each empty folder contains a short `README.md` (1–3 lines stating its sole purpose and pointing to `AGENT.md` Section 5) so Git tracks the layout without dummy data:

- `data/raw/` — immutable downloaded files + provenance records (never edited)
- `data/processed/` — code-regenerated outputs + generation records
- `data/reference/` — site table, gauge metadata, reference values (and Word blueprint v1.0 once copied by the team)
- `data/field/` — field samples and lab records with protocol version
- `config/` — study window, thresholds, lags, model settings (empty in B1)
- `pipeline/` — stage definitions, checks, runner (empty package shell in B1)
- `models/` — model configs and leakage audit outputs (no weights)
- `release/` — versioned results file, GeoJSON, schemas, release notes
- `service/` — FastAPI scoring service definition, Dockerfile, tests (empty shell in B1)
- `web/` — Next.js/TypeScript app shell with `package.json`, `package-lock.json`, and Vitest config only (no app pages)
- `chat/` — retrieval, prompt templates, behaviour rules, evaluation bank (empty shell in B1)
- `docs/` — blueprint, errata, decision log, open questions, specs, cards (existing files kept untouched)
- `tests/` — cross-component tests and empty `pytest` starter test
- `ci/` — CI shell/Python scripts invoked by `.github/workflows/`
- `.github/workflows/` — thin CI wrapper workflow (`ci.yml`) invoking `ci/` scripts (the single permitted top-level exception in `AGENT.md` Section 5)

### 3.2 Environment, lock, and hygiene files

- `.python-version` — pinned to `3.12`
- `pyproject.toml` — project metadata, `requires-python = ">=3.12,<3.13"`, minimal dev/test tooling only (`pytest`, pinned) — no ML/raster/data-access packages pulled into B1 unless needed? *(Note: confirm whether B1 locks only base test dependencies or full Phase 1 Python dependencies; recommendation: lock base test/lint dependencies in B1 and expand per build item with lockfile updates.)*
- Python lock file (e.g., `uv.lock` or `requirements.lock` generated with pinned hashes/versions against Python 3.12)
- `.nvmrc` (or `.node-version`) — pinned to `26.15.1`
- `web/package.json` — `"engines": { "node": "26.15.1" }`, minimal `vitest` test dependency only (no Next.js UI or Gemini SDK code yet)
- `web/package-lock.json` — locked dependencies for clean `npm ci`
- `.gitignore` — blocks `.env`, `.env.*`, `*.pem`, `*.key`, credentials files, `data/raw/*` (except `README.md`), model weight binaries (`*.pkl`, `*.joblib`, `*.onnx`, `*.ubj`, `*.pt`), `node_modules/`, `.venv/`, `__pycache__/`, `.pytest_cache/`, build outputs
- `ci/run_checks.sh` (or cross-platform Python helper `ci/run_checks.py` so Windows PowerShell and Linux GitHub Actions run the exact same command) — runs Python `pytest` and Node `npm test`
- `.github/workflows/ci.yml` — thin wrapper triggered on PR/push; sets up Python `3.12` and Node `26.15.1`, installs from lock files, calls `ci/` script
- Empty smoke tests (clearly labelled as skeleton tests, zero mock/simulated data):
  - `tests/test_skeleton.py` — verifies repository top-level layout exists and contains no forbidden secrets file (`.env`)
  - `web/tests/skeleton.test.ts` — minimal Vitest assertion verifying test runner executes cleanly

---

## 4. Acceptance Test (from Blueprint v2.0 Section 20)

> **Clean checkout installs from the lock files and runs the empty test suite.**

Concrete verification checklist (all must pass with exit code `0`, zero failures, zero unlogged skips):

1. Fresh clone / clean checkout of the repository into a separate directory (or clean venv + clean `npm ci`).
2. Python `3.12` environment installs strictly from the lock file.
3. Node.js `v26.15.1` installs `web/` dependencies strictly via `npm ci`.
4. `ci/` check script runs both `pytest` and `npm --prefix web test`; both exit `0` with zero failures and zero skips.
5. `git status` confirms `.gitignore` ignores dummy `.env`, `*.key`, and `data/raw/sample.tif` paths (checked with `git check-ignore`, without creating secrets).
6. Local environment note: this workstation currently has **Python `3.10.10`** and **Node.js `v24.14.1`**. Python `3.12` and Node.js `v26.15.1` must be available (locally or in CI/container) to execute this acceptance test cleanly; any local runtime gap is reported openly, never worked around by loosening the version pin.

---

## 5. Out of Scope for B1

- Any application, pipeline, model, FastAPI, map UI, or chat code.
- Any dataset downloads, site lists, coordinates, stratum rules, or config thresholds (belongs to B2–B3).
- Importing any prototype data or scripts into the repository (prototype audit runs read-only outside the repo and is logged in `docs/prototype-audit.md` before B2).
- Hardcoding any Gemini model name or adding any API key or secret.
- Editing `docs/AquaTrace_AI_Full_Project_Blueprint.pdf` or moving `docs/AquaTrace_AI_Project_Blueprint.docx` (team handles copying v1.0 into `docs/reference/`).
- Scheduled refresh workflow (B13) or deployment configs for Vercel / Hugging Face Space (B11–B12).
- Creating any top-level folders beyond `AGENT.md` Section 5 plus `.github/`.
- Editing or disabling acceptance tests.

---

## 6. Cross-role review checklist (before marking B1 done)

Temporary single-member rule (`DEC-008`): Prince S completes all three role reviews below until additional team members are confirmed.

- **Senior AI/ML Engineer**: No random-number generators or invented data anywhere; `data/raw/` ignored safely; no model weights or hardcoded values.
- **Senior Full-Stack Developer**: Lock files reproducible; Python `3.12` and Node `v26.15.1` pinned; `.github/workflows/ci.yml` is a thin wrapper calling `ci/`; `.gitignore` covers secrets and caches; clean checkout test runs cleanly.
- **Senior Product Designer**: Any `README.md` or doc text uses plain English, no marketing terms, and says `"Coastal risk map"` (never `"live map"`).
