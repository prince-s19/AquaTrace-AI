"""Tests for true 1-month incremental refresh & Stage 11 promotion gate (DEC-066).

All synthetic model/row data is strictly labeled FIXTURE, NOT DATA.
"""

from __future__ import annotations

from datetime import date
import hashlib
import json
from pathlib import Path
import shutil

import pytest

from ci.run_scheduled_refresh import run_refresh
from pipeline.incremental_refresh import previous_completed_month, score_month_rows
from service.model_loader import load_verified_model

REPO_ROOT = Path(__file__).resolve().parent.parent


def _write_fixture_bundle(tmp_path: Path) -> tuple[Path, Path, str]:
    bundle = {
        "fixture_label": "FIXTURE, NOT DATA",
        "format": "aquatrace_linear_json_v1",
        "primary_model": "ridge",
        "target_level": 0,
        "score_scale": "level_0_uncalibrated_b04_reflectance_v1",
        "coverage": 0.9,
        "feature_names": ["glofas_discharge_mean_lag0", "era5_precipitation_lag0"],
        "mean": {"glofas_discharge_mean_lag0": 100.0, "era5_precipitation_lag0": 0.01},
        "scale": {"glofas_discharge_mean_lag0": 50.0, "era5_precipitation_lag0": 0.005},
        "coef": {"glofas_discharge_mean_lag0": 0.01, "era5_precipitation_lag0": 0.005},
        "intercept": 0.07,
        "conformal_half_width": 0.02,
        "quartiles": {"p25": 0.06, "p50": 0.07, "p75": 0.08},
        "observed_bounds": {
            "glofas_discharge_mean_lag0": [10.0, 500.0],
            "era5_precipitation_lag0": [0.0, 0.05],
        },
    }
    bundle_path = tmp_path / "ridge_bundle.json"
    bundle_bytes = (json.dumps(bundle, indent=2) + "\n").encode("utf-8")
    bundle_path.write_bytes(bundle_bytes)
    sha = hashlib.sha256(bundle_bytes).hexdigest()

    run_record = {
        "fixture_label": "FIXTURE, NOT DATA",
        "model_version": "fixture-ridge-v0.3.0",
        "colab_session": "fixture-session",
        "git_commit_hash": "a" * 40,
        "data_window": {"start_date": "2021-01-01", "end_date": "2026-12-31"},
        "random_seed": 42,
        "input_file_checksums": {"fixture_dataset.json": "b" * 64},
        "model_artefact_sha256": sha,
        "library_versions": {
            "python": "3.12.0",
            "numpy": "2.0.0",
            "pandas": "2.2.0",
            "scikit-learn": "1.6.0",
            "xgboost": "2.1.0",
        },
        "leakage_audit_status": "PASS",
    }
    rec_path = tmp_path / "ridge_run_record.json"
    rec_path.write_text(json.dumps(run_record, indent=2) + "\n", encoding="utf-8")
    return bundle_path, rec_path, sha


def test_previous_completed_month_rollover() -> None:
    assert previous_completed_month(date(2027, 1, 2)) == "2026-12"
    assert previous_completed_month(date(2027, 2, 5)) == "2027-01"
    assert previous_completed_month(date(2027, 12, 5)) == "2027-11"


def test_score_month_rows_grades_and_mismatch(tmp_path: Path) -> None:
    bundle_path, rec_path, _ = _write_fixture_bundle(tmp_path)
    model = load_verified_model(bundle_path, rec_path)
    chk = "c" * 64

    rows = [
        {
            "site_id": "site_b",
            "month": "2027-01",
            "glofas_discharge_mean_lag0": 120.0,
            "era5_precipitation_lag0": 0.015,
            "scene_count": 3,
            "valid_pixel_fraction": 0.8,
            "distance_to_cell_km": 10.0,
            "source_checksums": {"era5_lag0": chk},
        },
        {
            "site_id": "site_c_oob",
            "month": "2027-01",
            "glofas_discharge_mean_lag0": 900.0,  # outside [10, 500]
            "era5_precipitation_lag0": 0.01,
            "scene_count": 2,
            "valid_pixel_fraction": 0.9,
            "distance_to_cell_km": 5.0,
            "source_checksums": {"era5_lag0": chk},
        },
        {
            "site_id": "site_unscored",
            "month": "2027-01",
            "glofas_discharge_mean_lag0": 100.0,
            "era5_precipitation_lag0": None,
            "scene_count": 0,
            "valid_pixel_fraction": 0.1,  # high cloud loss
            "source_checksums": {"era5_lag0": chk},
        },
    ]

    preds = score_month_rows(model=model, month_rows=rows, target_month="2027-01")
    by_id = {p["site_id"]: p for p in preds}
    assert by_id["site_b"]["evidence_grade"] == "B"
    assert by_id["site_b"]["score"] is not None
    assert by_id["site_c_oob"]["evidence_grade"] == "C"
    assert "outside training feature range" in by_id["site_c_oob"]["evidence_reason"]
    assert by_id["site_unscored"]["score"] is None
    assert by_id["site_unscored"]["evidence_grade"] == "C"

    with pytest.raises(ValueError, match="month mismatch"):
        score_month_rows(
            model=model,
            month_rows=[{**rows[0], "month": "2026-12"}],
            target_month="2027-01",
        )


def test_incremental_score_skips_cleanly_without_ridge_bundle(tmp_path: Path) -> None:
    code, rec = run_refresh(
        mode="incremental-score",
        output_dir=tmp_path,
        trigger="pytest",
        model_path=tmp_path / "missing_bundle.json",
        run_record_path=tmp_path / "missing_record.json",
    )
    assert code == 0
    assert rec["gate_status"] == "SKIPPED_AWAITING_RIDGE_BUNDLE"
    assert rec["pointer_preserved"] is True


def test_incremental_score_promotes_new_month_and_blocks_tampered_sha(tmp_path: Path) -> None:
    bundle_path, rec_path, _ = _write_fixture_bundle(tmp_path)

    rel_dir = tmp_path / "release"
    shutil.copytree(REPO_ROOT / "release", rel_dir)
    orig_pointer = json.loads((rel_dir / "current.json").read_text(encoding="utf-8"))
    orig_results = json.loads((rel_dir / orig_pointer["results_path"]).read_text(encoding="utf-8"))
    orig_count = len(orig_results["records"])

    chk = "d" * 64
    month_rows_path = tmp_path / "month_2027_01.json"
    month_rows_path.write_text(
        json.dumps(
            [
                {
                    "site_id": "hooghly_mouth",
                    "month": "2027-01",
                    "glofas_discharge_mean_lag0": 150.0,
                    "era5_precipitation_lag0": 0.012,
                    "scene_count": 4,
                    "valid_pixel_fraction": 0.85,
                    "distance_to_cell_km": 12.0,
                    "source_checksums": {
                        "glofas_lag0": chk,
                        "era5_lag0": chk,
                        "sentinel2_stac": chk,
                    },
                }
            ]
        ),
        encoding="utf-8",
    )

    code, rec = run_refresh(
        mode="incremental-score",
        release_dir=rel_dir,
        output_dir=tmp_path / "out_ok",
        trigger="pytest",
        month_rows_path=month_rows_path,
        target_month="2027-01",
        model_path=bundle_path,
        run_record_path=rec_path,
    )
    assert code == 0
    assert rec["gate_status"] == "PASS"
    assert rec["new_rows_scored"] == 1
    assert rec["historical_rows_preserved"] == orig_count
    assert rec["active_release_version_after"].endswith("-m202701")

    after_pointer = json.loads((rel_dir / "current.json").read_text(encoding="utf-8"))
    after_results = json.loads((rel_dir / after_pointer["results_path"]).read_text(encoding="utf-8"))
    assert len(after_results["records"]) == orig_count + 1

    # Tamper bundle bytes and confirm fail-closed block preserves pointer!
    pointer_before_tamper = (rel_dir / "current.json").read_bytes()
    bundle_path.write_text(bundle_path.read_text(encoding="utf-8") + " ", encoding="utf-8")
    code_bad, rec_bad = run_refresh(
        mode="incremental-score",
        release_dir=rel_dir,
        output_dir=tmp_path / "out_bad",
        trigger="pytest",
        month_rows_path=month_rows_path,
        target_month="2027-02",
        model_path=bundle_path,
        run_record_path=rec_path,
    )
    assert code_bad == 1
    assert rec_bad["gate_status"] == "BLOCKED"
    assert rec_bad["pointer_preserved"] is True
    assert (rel_dir / "current.json").read_bytes() == pointer_before_tamper
