# B17 Security, Accessibility, Load & Restore Review

- **Date**: `2026-12-31`
- **Release**: `v0.2.0-level0-provisional`
- **Reviewer**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Automated Security & Hard-Gate Summary (`DEC-020`)

| Check | Command | Exit | Result |
|---|---|---:|---|
| Secret scan | `ci/check_no_secrets.py` | `0` | **`0` potential secrets** across repo |
| Web dependency audit | `npm --prefix web audit` | `0` | **`0` vulnerabilities** (low/mod/high/critical) |
| RNG & hardcode guard | `ci/check_no_rng.py` | `0` | **`0` violations** in `pipeline/` & `service/` |
| Colab-only fitting guard | `ci/check_no_local_fit.py` | `0` | **`0` violations** (`DEC-013`) |
| Model run-record check | `ci/check_model_run_record.py` | `0` | `1` valid run record (`DEC-013`) |
| Stage 11 release gate | `pipeline/release_gate.py` | `0` | `PASS`, **`0` violations** (`288` records) |
| Chat evaluation bank | `chat/evaluate_bank.py --mode deterministic` | `0` | **`0.0%`** numeric/citation error, **`100.0%`** refusal (`106` Qs) |
| Accessibility (`WCAG 2.1 AA`) | `npm --prefix web run test:e2e` | `0` | **`28 passed, 0 failed` (`0` axe violations, EN & TA)** |
| Python + Web unit suites | `ci/run_checks.py` | `0` | **`86` pytest passed, `8` Vitest passed, `0` skipped** |

---

## 2. Scoring Service Security & Burst Load Check (`service/`)

- **Deserialization safety**: Pure-JSON Ridge parameter bundle (`aquatrace_linear_json_v1`) — zero `pickle`/`joblib` usage.
- **Input validation**: Strict Pydantic `extra="forbid"`, finite-float check, custom `RequestValidationError` returning HTTP `422` without echoing raw `NaN` floats.
- **Burst check (`tests/test_b17_security_and_archive.py`)**: 25 sequential validated `/score` requests completed cleanly in `< 5.0s` (HTTP `200`); 12 `/scenario` requests at `rate_limit_per_min=10` returned exactly `10 × 200` and `2 × 429` with `Retry-After`.
- **Container**: Non-root `appuser` (`uid 1000`), port `7860`, pinned `service/requirements.lock`.

---

## 3. Backup & Restore Drill (`Blueprint v2.0 Section 18`)

- Verified `release/versions/v0.2.0-level0-provisional/results.json` matches active `release/results.json` and `release/current.json` byte-for-byte: `aaafdb9591d979949ee168e43ed3846d8632900c8c5b88f1ca96647e381f96fd`.
- Verified `release/versions/v0.2.0-level0-provisional/sites.geojson` matches active `release/sites.geojson` and `release/current.json` byte-for-byte: `c9ae3890da8548546a639fdd1f8b0e89343292abcb35ac2364c89753e4071a04`.
- Pointer-only rollback tested in `tests/test_b13_scheduled_refresh.py` (refuses SHA256 mismatch).

---

## 4. Open Hosting / Non-Local Items (honestly logged, NOT closed early)

1. Live Docker container build & private Hugging Face Space deployment (`H5`).
2. Live Vercel deployment (`H5`).
3. Live Gemini + Groq API smoke test & `chat/evaluate_bank.py --mode live` (`H6`).
4. 3 consecutive real scheduled GitHub Actions runs to close `B13`.
5. Manual Zenodo upload to mint the real archive DOI (`.zenodo.json` and `CITATION.cff` intentionally contain no placeholder DOI).
6. Long-term field sample collection (`data/field/`) to unlock Grade A and `RQ1`.
