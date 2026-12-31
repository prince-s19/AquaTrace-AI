# B13 Specification — Scheduled Refresh Workflow and Failure Handling

- **Status**: **Implemented locally (forced-failure & rollback tests PASS); awaiting 3 consecutive real scheduled GitHub Actions runs to close B13** (`2026-12-31`, `DEC-043`)
- **Build item**: B13 (`AGENT.md` Sections 3, 5, 7, and 9; Blueprint v2.0 Sections 11, 16, 17, 18, 19, and 20; `DEC-003`, `DEC-013`, `DEC-018`)
- **Prerequisite**: B10 release gate passing (`e5fe60c`); B11 & B12 specifications approved
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Automate the **monthly scheduled refresh** as a **thin GitHub Actions workflow** (`.github/workflows/scheduled-refresh.yml`, permitted exception per `DEC-003`) that calls scripts in `ci/` to:

1. Check data freshness and (when a new completed month is available and credentials are present) fetch real inputs with provenance receipts (`DEC-018`).
2. Run **scoring + uncertainty + release bundle assembly + hard-blocking Stage 11 release gate** using a **pinned, Colab-trained model artefact** (`DEC-013`).
3. **Promote `release/current.json` ONLY if all 7 release-gate checks PASS**.
4. **On ANY failure**: abort promotion, keep `release/current.json` pointing at the last good version (`AGENT.md` Rule 9), write a structured failure record, upload diagnostic artifacts, and alert Prince S via GitHub Actions failure summary / optional GitHub Issue notification.

**Hard `DEC-013` rule**:
- **Scheduled refresh NEVER trains or refits a model.** Model retraining is strictly a manual Google Colab run approved by Prince S and recorded as a new `model_version`.
- The workflow enforces `ci/check_no_local_fit.py` and `ci/check_no_rng.py` before running refresh logic.

---

## 2. Inputs

- `.github/workflows/scheduled-refresh.yml` triggers:
  - `schedule`: monthly cron (e.g. `0 4 5 * *` — 5th of each month at `04:00 UTC`, matching the monthly composite availability & `"Updated monthly (scheduled)"` badge!).
  - `workflow_dispatch`: manual run with explicit mode input (`"dry-run"` | `"refresh"` | `"forced-failure-test"`).
- Platform secrets (GitHub Actions secrets — never committed or logged):
  - `CDSAPI_KEY` (already configured in B3)
  - `CDSE_CLIENT_ID`, `CDSE_CLIENT_SECRET` (already configured in B3)
  - Optional `HF_TOKEN` (only if the pinned model artefact repo is private in `H5`)
- Repository state: `data/reference/sites.csv`, `config/*.json`, `models/run_record.json`, `release/current.json`.

---

## 3. Outputs & Workflow Architecture

- `ci/run_scheduled_refresh.py` — orchestrator script called by `.github/workflows/scheduled-refresh.yml`:
  - Supports `--mode dry-run` (verifies config, guards, model run record, current pointer, and planned window with zero network calls and zero writes to `release/current.json`).
  - Supports `--mode refresh` (runs scoring + release gate with strict atomic swap: writes candidate to temp `release/candidates/<version>/`, runs `pipeline/release_gate.py`, and updates `release/current.json` + `release/versions/<version>/` **ONLY** on `PASS`!).
  - Supports `--mode forced-failure-test` (injects a `FIXTURE, NOT DATA` broken-audit candidate inside a temp directory, asserts `pipeline/release_gate.py` returns `BLOCKED`, asserts `release/current.json` SHA256 is byte-for-byte unchanged, and writes a clear `release_failure_record.json` artifact!).
  - Always writes `refresh_run_record.json` (`run_id`, `trigger`, `git_commit_hash`, `started_at_utc`, `completed_at_utc`, `duration_seconds`, `mode`, `model_version`, `gate_status`, `active_release_version_before`, `active_release_version_after`, `alert_emitted`).
- `.github/workflows/scheduled-refresh.yml` — thin wrapper (checkout, setup Python `3.12`, install locked deps, run `ci/check_no_rng.py`, `ci/check_no_local_fit.py`, `ci/check_model_run_record.py`, invoke `ci/run_scheduled_refresh.py`, upload run record artifact, and fail job loudly if refresh failed so GitHub notifies Prince S).
- `ci/rollback_release.py` — deterministic pointer-only rollback utility (`Blueprint Section 18`: *"A rollback is a change of the pointer to the last good release, not a rerun of the pipeline"*) updating `release/current.json` back to `previous_release_version` after verifying its SHA256 checksums!
- `tests/test_b13_scheduled_refresh.py` — `FIXTURE, NOT DATA` unit/integration tests covering dry-run mode, forced-failure rollback preservation (byte-for-byte unchanged `current.json`), failure-record writing, and `rollback_release.py`.

---

## 4. Safety & Alerting Rules

- **Concurrency group**: `concurrency: { group: aquatrace-refresh, cancel-in-progress: false }` so overlapping runs never race on `release/current.json`.
- **Least privilege**: `permissions: { contents: read, issues: write }` (or `contents: write` strictly only on the approved release-promotion branch/commit step when explicitly enabled).
- **Zero secret leaks**: never echo env vars, URLs with tokens, or raw API responses into job summaries or artifacts.
- **No silent overwrites**: candidate bundles never write over `release/results.json`, `release/sites.geojson`, or `release/current.json` before `pipeline/release_gate.py` returns `PASS`.
- **Failure alerting**: non-zero exit code + GitHub Actions job summary (`$GITHUB_STEP_SUMMARY`) + optional automated GitHub Issue labelled `refresh-failure` on real scheduled failures (never duplicates endlessly — updates/checks open issue).

---

## 5. Acceptance Tests (required before marking B13 done)

1. `ci/run_scheduled_refresh.py --mode dry-run` exits `0` with zero network calls and zero modifications to `release/current.json`.
2. **Forced-failure test (`Blueprint Section 20` mandatory acceptance test!)**: running `--mode forced-failure-test` (and the equivalent `pytest tests/test_b13_scheduled_refresh.py` test) blocks the broken candidate, writes a failure record, and leaves `release/current.json` **byte-for-byte identical** to the previous good release (`v0.2.0-level0-provisional`).
3. `ci/rollback_release.py` switches `release/current.json` back to `previous_release_version` purely by pointer change after verifying SHA256 hashes (and refuses rollback if target hashes mismatch!).
4. Static `DEC-013` checks (`ci/check_no_local_fit.py`, `ci/check_no_rng.py`, `ci/check_model_run_record.py`) all exit `0` — zero training/fitting code in workflow or `ci/run_scheduled_refresh.py`.
5. `python ci/run_checks.py` passes on `Python 3.12.10` and `Node.js v26.15.1` with zero failures and zero unlogged skips.
6. **Three consecutive real scheduled runs pass** on GitHub Actions (`Blueprint Section 19 & 20`):
   - *Important honesty rule*: B13 code & forced-failure test can pass immediately, while **closing B13 as DONE waits until 3 real consecutive scheduled runs succeed** (logged in `docs/decision-log.md` with run URLs/IDs and timestamps — never fabricated!).

---

## 6. Open Choices for Prince S Approval (before B13 coding starts)

1. **Refresh cadence**:
   - *Option A (Recommended)*: **Monthly cron (`0 4 5 * *`, 5th of each month at 04:00 UTC)** — matches our `"Updated monthly (scheduled)"` freshness badge and Sentinel-2 monthly composite cadence while conserving GitHub Actions & CDS/CDSE quotas.
   - *Option B*: Weekly cron (`0 4 * * 1`) — useful to collect the 3 consecutive scheduled runs faster for demo purposes, **provided** we change the badge label to `"Updated weekly (scheduled)"` only if new weekly data is actually fetched (or keep monthly data clearly labelled `"Latest composite: YYYY-MM"`).
2. **Promotion target on scheduled refresh**:
   - *Option A (Recommended)*: Open a **Pull Request** or commit to a `release-candidate` branch for Prince S review (`AGENT.md` Section 11: *"Do not publish a release... without the human team's approval"*), while still running the full gate & writing `refresh_run_record.json`.
   - *Option B*: Auto-commit directly to `main` when all 7 gates pass (faster, but bypasses human review before public publish).
3. **Failure alert channel**:
   - *Option A (Recommended)*: GitHub Actions failed-run email (built-in) + automated GitHub Issue (`refresh-failure` label) + `$GITHUB_STEP_SUMMARY`. Zero external secrets or third-party webhooks needed!
   - *Option B*: External webhook (Slack/Discord/email SMTP — adds extra secret management).

---

## 7. Out of Scope for B13

- Model retraining in GitHub Actions (`DEC-013`, Google Colab only).
- FastAPI scoring service (`B11`).
- Web app UI (`B12`).
- Email alert subscriptions for end users (`B16`).
- Zenodo DOI release archive (`B17`).

---

## 8. Cross-Role Review Checklist

Temporary single-member rule (`DEC-008`): Prince S reviews all three perspectives.
- **AI/ML Engineer**: Zero training inside scheduled job (`DEC-013`); provenance & leakage gates remain hard blockers; no silent gap filling.
- **Full-Stack Developer**: Atomic promotion preserves last good `current.json`; pointer-only rollback verified by SHA256; least-privilege workflow; concurrency lock; zero secret leaks.
- **Product Designer**: Cron cadence matches `"Updated monthly (scheduled)"` badge honestly; run records expose plain-English failure reason and stale-data age.
