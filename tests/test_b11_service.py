"""B11 FastAPI scoring service contract tests (FIXTURE, NOT DATA).

All model parameters and feature vectors below are labelled FIXTURE, NOT DATA
synthetic logic fixtures solely to verify API contracts, validation, fail-closed
DEC-013 checks, rate limits, and wording rules. Never used as scientific evidence.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from service.app import create_app


def _write_fixture_model_and_record(tmp_path: Path) -> tuple[Path, Path]:
    """Create a tiny FIXTURE, NOT DATA pure-JSON linear model + valid DEC-013 run record."""
    fixture_model = {
        "fixture_label": "FIXTURE, NOT DATA",
        "format": "aquatrace_linear_json_v1",
        "primary_model": "ridge",
        "target_level": 0,
        "score_scale": "level_0_uncalibrated_b04_reflectance_v1",
        "coverage": 0.90,
        "feature_names": ["glofas_discharge_mean_lag0", "era5_precipitation_lag0"],
        "mean": {"glofas_discharge_mean_lag0": 100.0, "era5_precipitation_lag0": 5.0},
        "scale": {"glofas_discharge_mean_lag0": 50.0, "era5_precipitation_lag0": 2.5},
        "coef": {"glofas_discharge_mean_lag0": 0.01, "era5_precipitation_lag0": 0.005},
        "intercept": 0.07,
        "conformal_half_width": 0.05,
        "quartiles": {"p25": 0.06, "p50": 0.07, "p75": 0.08},
        "observed_bounds": {
            "glofas_discharge_mean_lag0": [0.0, 500.0],
            "era5_precipitation_lag0": [0.0, 50.0],
        },
    }
    model_path = tmp_path / "FIXTURE_NOT_DATA_model.json"
    model_bytes = json.dumps(fixture_model, indent=2).encode("utf-8")
    model_path.write_bytes(model_bytes)
    model_sha = hashlib.sha256(model_bytes).hexdigest()

    run_record = {
        "model_version": "fixture-v0.0.1-NOT-DATA",
        "colab_session": "fixture-test-session",
        "git_commit_hash": "a" * 40,
        "data_window": {"start_date": "2025-01-01", "end_date": "2025-12-31"},
        "random_seed": 42,
        "input_file_checksums": {"FIXTURE_NOT_DATA_dataset.json": "b" * 64},
        "model_artefact_sha256": model_sha,
        "library_versions": {
            "python": "3.12.10",
            "numpy": "0.0.0-fixture",
            "pandas": "0.0.0-fixture",
            "scikit-learn": "0.0.0-fixture",
            "xgboost": "0.0.0-fixture",
        },
        "leakage_audit_status": "PASS",
    }
    rec_path = tmp_path / "FIXTURE_NOT_DATA_run_record.json"
    rec_path.write_text(json.dumps(run_record, indent=2), encoding="utf-8")
    return model_path, rec_path


def _check_no_forbidden_claims(payload_text: str) -> None:
    low = payload_text.lower()
    for banned in (
        "live map",
        "safe beach",
        "unsafe beach",
        "detects microplastic particles",
        "particles per cubic metre",
    ):
        assert banned not in low, f"Forbidden wording '{banned}' leaked into response!"


def test_health_and_score_contract(tmp_path: Path) -> None:
    model_path, rec_path = _write_fixture_model_and_record(tmp_path)
    app = create_app(model_path=model_path, run_record_path=rec_path, rate_limit_per_min=5)
    client = TestClient(app)

    h = client.get("/health")
    assert h.status_code == 200
    h_json = h.json()
    assert h_json["status"] == "ok"
    assert h_json["model_version"] == "fixture-v0.0.1-NOT-DATA"
    assert len(h_json["artefact_sha256"]) == 64
    assert "sleep after inactivity" in h_json["cold_start_notice"].lower()
    _check_no_forbidden_claims(h.text)

    s = client.post(
        "/score",
        json={
            "features": {
                "glofas_discharge_mean_lag0": 150.0,
                "era5_precipitation_lag0": 7.5,
            },
            "evidence_grade": "B",
            "evidence_reason": "Satellite and GloFAS discharge only (no field data).",
        },
    )
    assert s.status_code == 200
    s_json = s.json()
    # Expected: 0.07 + 1*0.01 + 1*0.005 = 0.085
    assert s_json["score"] == pytest.approx(0.085, abs=1e-6)
    assert s_json["interval_low"] == pytest.approx(0.035, abs=1e-6)
    assert s_json["interval_high"] == pytest.approx(0.135, abs=1e-6)
    assert s_json["category"] == "CRITICAL"
    assert s_json["evidence_grade"] == "B"
    assert s_json["coverage"] == 0.90
    _check_no_forbidden_claims(s.text)


def test_loader_fails_closed_on_sha_mismatch(tmp_path: Path) -> None:
    model_path, rec_path = _write_fixture_model_and_record(tmp_path)
    # Tamper with model bytes without updating run_record.json
    model_path.write_text(model_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")

    app = create_app(model_path=model_path, run_record_path=rec_path)
    client = TestClient(app)

    h = client.get("/health")
    assert h.status_code == 503
    assert "sha256 mismatch" in h.json()["detail"].lower()


def test_loader_fails_closed_on_missing_run_record(tmp_path: Path) -> None:
    model_path, _ = _write_fixture_model_and_record(tmp_path)
    app = create_app(model_path=model_path, run_record_path=tmp_path / "missing.json")
    client = TestClient(app)

    assert client.get("/health").status_code == 503


def test_invalid_inputs_rejected_with_422(tmp_path: Path) -> None:
    model_path, rec_path = _write_fixture_model_and_record(tmp_path)
    app = create_app(model_path=model_path, run_record_path=rec_path)
    client = TestClient(app)

    # Missing predictor
    r_missing = client.post(
        "/score",
        json={"features": {"glofas_discharge_mean_lag0": 100.0}},
    )
    assert r_missing.status_code == 422

    # Out-of-range predictor
    r_oor = client.post(
        "/score",
        json={
            "features": {
                "glofas_discharge_mean_lag0": 9999.0,
                "era5_precipitation_lag0": 5.0,
            }
        },
    )
    assert r_oor.status_code == 422
    assert "outside the observed range" in r_oor.json()["detail"].lower()

    # Extra unknown top-level field
    r_extra = client.post(
        "/score",
        json={
            "features": {
                "glofas_discharge_mean_lag0": 100.0,
                "era5_precipitation_lag0": 5.0,
            },
            "debug": True,
        },
    )
    assert r_extra.status_code == 422

    # Invalid evidence grade
    r_bad_grade = client.post(
        "/score",
        json={
            "features": {
                "glofas_discharge_mean_lag0": 100.0,
                "era5_precipitation_lag0": 5.0,
            },
            "evidence_grade": "Z",
        },
    )
    assert r_bad_grade.status_code == 422

    # Non-finite string/NaN payload rejected by JSON parser/validator
    r_nan = client.post(
        "/score",
        content='{"features":{"glofas_discharge_mean_lag0":NaN,"era5_precipitation_lag0":5.0}}',
        headers={"Content-Type": "application/json"},
    )
    assert r_nan.status_code == 422


def test_explain_contract_and_non_causal_note(tmp_path: Path) -> None:
    model_path, rec_path = _write_fixture_model_and_record(tmp_path)
    app = create_app(model_path=model_path, run_record_path=rec_path)
    client = TestClient(app)

    r = client.post(
        "/explain",
        json={
            "features": {
                "glofas_discharge_mean_lag0": 150.0,
                "era5_precipitation_lag0": 5.0,
            }
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["predicted_score"] == pytest.approx(0.08, abs=1e-6)
    assert len(body["contributions"]) == 2
    assert "do not prove causal" in body["attribution_note"].lower()
    _check_no_forbidden_claims(r.text)


def test_scenario_bounds_caution_and_rate_limit(tmp_path: Path) -> None:
    model_path, rec_path = _write_fixture_model_and_record(tmp_path)
    app = create_app(model_path=model_path, run_record_path=rec_path, rate_limit_per_min=2)
    client = TestClient(app)

    base = {
        "glofas_discharge_mean_lag0": 100.0,
        "era5_precipitation_lag0": 5.0,
    }
    ok = client.post(
        "/scenario",
        json={
            "base_features": base,
            "change": {"feature": "glofas_discharge_mean_lag0", "new_value": 150.0},
        },
    )
    assert ok.status_code == 200
    ok_json = ok.json()
    assert ok_json["delta"] == pytest.approx(0.01, abs=1e-6)
    assert "not a forecast" in ok_json["caution"].lower()
    _check_no_forbidden_claims(ok.text)

    # Out-of-range perturbation rejected (consumes 2nd request slot)
    oor = client.post(
        "/scenario",
        json={
            "base_features": base,
            "change": {"feature": "glofas_discharge_mean_lag0", "new_value": 1000.0},
        },
    )
    assert oor.status_code == 422

    # 3rd request within minute hits rate limit
    limited = client.post(
        "/scenario",
        json={
            "base_features": base,
            "change": {"feature": "glofas_discharge_mean_lag0", "new_value": 120.0},
        },
    )
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) >= 1
