# B11 Specification — FastAPI Scoring Service

- **Status**: **Implemented locally (tests passing); awaiting `H5` Docker build & private HF Space deploy** (`2026-12-31`, `DEC-041`)
- **Build item**: B11 (`AGENT.md` Section 7; Blueprint v2.0 Sections 12, 15, 16, 17, 20, and 21)
- **Prerequisite**: B10 passed on real data (`v0.2.0-level0-provisional`, commit `e5fe60c`)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Build a small, containerized **FastAPI inference service** under `service/` (designed for a **Hugging Face Space — Docker free CPU tier**) that serves a **pinned, Colab-trained model artefact** (`DEC-013`) and exposes four documented HTTP endpoints:

1. `GET /health` — service status, active model version, commit hash, artefact checksum, and sleep/cold-start notice.
2. `POST /score` — validates a single site-month hydro-meteorological feature vector and returns the relative proxy risk score, 90% conformal interval, empirical-quartile category, category margin, evidence grade + plain-English reason, and model version.
3. `POST /explain` — validates the same feature vector and returns per-predictor linear/model contributions plus the mandatory non-causal attribution note.
4. `POST /scenario` — accepts a base feature vector and **one** perturbed predictor within its observed training range, returning the predicted delta with uncertainty interval, a plain-English caution, and a rate-limit check.

**Core rules enforced**:
- **Never trains (`DEC-013`)**: loads a read-only, versioned model artefact and its `run_record.json`; rejects startup if `run_record.json` fails `ci/check_model_run_record.py` or lacks a matching SHA256 checksum. No `.fit()` calls anywhere in `service/`.
- **Never runs the data pipeline** and **never blocks the map** (`Blueprint Section 12`): the public Coastal risk map reads `release/results.json` directly; only the explanation and scenario panels call this service.
- **No model weights committed to Git (`DEC-013`, `AGENT.md` Section 5)**: artefacts live on Hugging Face Hub (or local env path during testing) and are pulled via pinned `AQUATRACE_MODEL_PATH` / `AQUATRACE_HF_REPO_ID` + revision SHA.
- **No personal data & no secrets in code/logs** (`AGENT.md` Rule 7 & Section 11).

---

## 2. Inputs

- `config/predictors.json` — exact list of allowed hydro-meteorological predictor names (no banned/target-echo names).
- `config/release.json` — score scale name, category method (`p25`/`p50`/`p75`), forbidden public phrases.
- `models/config.json` & `models/run_record.json` / `models/uncertainty_report.json` — pinned served model metadata (`v0.2.0-ridge-level0-provisional`, Ridge `alpha = 100.0`, conformal half-width `±0.05349`, observed predictor min/max ranges, empirical quartiles).
- Environment variables (supplied by platform secret store / Docker runtime, never committed):
  - `AQUATRACE_MODEL_PATH` (local read-only path inside container or mounted volume) OR `AQUATRACE_HF_REPO_ID` + `AQUATRACE_HF_REVISION` (optional `HF_TOKEN` secret only if repo is private).
  - `AQUATRACE_RATE_LIMIT_PER_MIN` (configurable constant with reason in `config/service.json`).
  - `AQUATRACE_ALLOWED_ORIGINS` (CORS allow-list for Vercel preview/production URLs + `http://localhost:3000`).

---

## 3. Outputs & API Contract

### 3.1 Files created when B11 is approved
- `config/service.json` — rate-limit cap, max payload size, CORS defaults, cold-start notice text, and valid predictor bounds (every constant with `value`, `reason`, `source`).
- `service/app.py` — FastAPI application with `/health`, `/score`, `/explain`, `/scenario`.
- `service/schemas.py` — strict Pydantic v2 request/response models (extra fields rejected, `NaN`/`Infinity` rejected, out-of-range fields rejected with HTTP `422` and plain-English reason).
- `service/model_loader.py` — verifies `run_record.json` + SHA256 before loading model artefact read-only (never trains!).
- `service/rate_limit.py` — simple in-memory per-client token-bucket / sliding-window limiter for `/scenario` (no personal data stored; IP hashed transiently in memory only or disabled behind opt-out flag).
- `service/Dockerfile` — minimal reproducible Python `3.12` slim image with non-root user, pinned `service/requirements.lock`, exposing port `7860` (Hugging Face Space Docker standard).
- `service/README.md` — Hugging Face Space YAML frontmatter notes (`sdk: docker`, `app_port: 7860`) + local run instructions.
- `tests/test_b11_service.py` — FastAPI `TestClient` contract tests using an explicitly labelled `FIXTURE, NOT DATA` tiny linear test artefact inside `tests/` (never scientific evidence, never committed as a real model!).

### 3.2 Endpoint Rules
- **`GET /health`**: returns HTTP `200` with `{status: "ok", model_version, primary_model, git_commit_hash, artefact_sha256, cold_start_notice, target_level: 0, claim_boundary_note}`. Returns HTTP `503` if model artefact failed integrity verification.
- **`POST /score`**:
  - Rejects missing predictor, unknown/extra field, `null`, `NaN`/`Infinity`, or value outside observed `[min, max]` bounds with HTTP **`422`** and a clear field-level error.
  - Returns `{score, score_scale, interval_low, interval_high, coverage: 0.90, category, category_margin, evidence_grade, evidence_reason, model_version, claim_boundary_note}`.
  - Never returns `"safe"`, `"unsafe"`, `"live"`, or concentration units when `target_level == 0`.
- **`POST /explain`**:
  - Same validation rules as `/score`.
  - Returns `{model_version, contributions: [{feature, contribution}], base_value, attribution_note}` where `attribution_note` explicitly states attributions describe the model's behaviour, **not causal drivers of pollution**.
- **`POST /scenario`**:
  - Accepts `{base_features, change: {feature, new_value}}` — strictly **one** changed predictor per request.
  - Rejects `new_value` outside the observed training `[min, max]` range with HTTP **`422`**.
  - Enforces rate limit (`HTTP 429` with `Retry-After` header when exceeded).
  - Returns `{base_score, scenario_score, delta, interval_low, interval_high, coverage: 0.90, caution, model_version}`. `caution` warns that scenario output is a relative model sensitivity check, **not a forecast or causal claim**.

---

## 4. Security & Privacy Controls (`Blueprint Section 15`)

- Non-root container user (`appuser`).
- Strict CORS allow-list (never `*` in production).
- Request body size limit and strict schema validation (`extra = "forbid"`).
- No request/response logging of personal data, headers, or secret env vars.
- Dependency versions pinned with lock file; zero unvetted third-party telemetry SDKs.

---

## 5. Acceptance Tests (required before marking B11 done)

1. `GET /health` returns `200` with `model_version`, `artefact_sha256`, and cold-start notice when given a valid `FIXTURE, NOT DATA` artefact + run record.
2. Startup/loader **fails closed** (refuses to serve, `503` / startup error) if `run_record.json` is missing, malformed, or its `model_artefact_sha256` does not match the loaded file (`DEC-013`).
3. `POST /score`, `/explain`, and `/scenario` contract tests pass for valid inputs and return deterministic schema-valid JSON matching strict finite floats.
4. **Out-of-range, missing, extra-field, and `NaN` inputs are rejected with HTTP `422`** and a clear plain-English error message (`DEC-020`: `100%` invalid-input rejection).
5. `POST /scenario` rejects changing more than one feature (`422`), rejects out-of-range `new_value` (`422`), returns `caution` text on success, and triggers `HTTP 429` when rate limit is exceeded.
6. Zero `"live"`, `"safe"`, `"unsafe"`, or particle-concentration wording in any response payload.
7. `ci/check_no_local_fit.py` and `ci/check_no_rng.py` extended to cover `service/` (exit `0`, zero `.fit()` / RNG calls).
8. Docker image builds cleanly **OR** (if Docker daemon is unavailable locally) Dockerfile syntax & non-root config are verified and logged explicitly in `docs/decision-log.md`.
9. `python ci/run_checks.py` passes on `Python 3.12.10` and `Node.js v26.15.1` with zero failures and zero unlogged skips.
10. *(Live deployment gate — requires `H5`)*: Once Prince S creates the Hugging Face Hub model repo + Docker Space and adds `H5` secrets, live Space `/health` responds `200` with the real `v0.2.0-ridge-level0-provisional` artefact.

---

## 6. Open Choices for Prince S Approval (before B11 coding starts)

1. **Docker & `service/` dependencies**:
   - *Option A (Recommended)*: Keep `service/requirements.lock` **separate** from root `requirements.lock` so CI/local `.venv` stays fast & lightweight (install `fastapi`, `uvicorn`, `pydantic`, `httpx` in a small optional dev check OR keep `service` tests runnable in `.venv` via a separate `service` extra/lock). Actually, installing `fastapi` + `httpx` (tiny pure-Python deps) makes `pytest tests/test_b11_service.py` pass out-of-the-box in CI!
   - *Option B*: Mock FastAPI without installing it locally (weaker contract test — not recommended).
2. **Model artefact format for Ridge primary served model (`v0.2.0-ridge-level0-provisional`)**:
   - *Option A (Recommended)*: Export the fitted Ridge + StandardScaler parameters (`feature_names`, `mean`, `scale`, `coef`, `intercept`, `conformal_half_width`, `quartiles`, `observed_bounds`) as a tiny **pure JSON parameter bundle** verified by `model_artefact_sha256` (zero `pickle`/`joblib` arbitrary-code-execution risk in a public Docker Space!).
   - *Option B*: Load `joblib`/`pickle` binary artefact (security risk when loading serialized Python objects).
3. **Hugging Face Space visibility (`H5`)**:
   - *Option A (Recommended)*: Private staging Space first until B12/B13/B17 pass, then flip public (`Blueprint Section 16`).
   - *Option B*: Public Space immediately.

---

## 7. Out of Scope for B11

- Training or refitting any model (`DEC-013`, Google Colab only).
- Running Copernicus downloads or Stages 1–11 inside the container.
- Next.js / Leaflet frontend (`B12`).
- Scheduled GitHub Actions refresh (`B13`).
- Gemini chatbot (`B14`–`B15`).

---

## 8. Cross-Role Review Checklist

Temporary single-member rule (`DEC-008`): Prince S reviews all three perspectives.
- **AI/ML Engineer**: Rejects out-of-range scenario perturbations; non-causal attribution note mandatory; `DEC-013` run-record check fails closed.
- **Full-Stack Developer**: No `pickle` risk (if Option A chosen), strict Pydantic validation, rate limit, non-root Dockerfile, zero secrets or personal data in logs.
- **Product Designer**: Plain-English `422` errors, cold-start notice, `caution` text on scenarios, zero `"live"` / `"safe"` / `"unsafe"` claims.
