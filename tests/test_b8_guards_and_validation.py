"""B8 unit tests: DEC-013 guards, spatial validation, aggregated LOOCV, and RQ reporter (FIXTURE, NOT DATA)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ci import check_model_run_record, check_no_local_fit
from models.colab_train import TrainingLocationError, assert_colab_runtime
from models.validation import (
    aggregated_loocv_summary,
    build_site_to_block_map,
    evaluate_rq_statuses,
    load_locked_thresholds,
    spatial_block_splits,
    temporal_holdout_split,
)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


config_schema = _load_module("config_schema_b8", REPO_ROOT / "config" / "schema.py")


def test_models_config_covers_all_24_real_sites_without_overlap() -> None:
    doc = config_schema.validate_config_file(
        REPO_ROOT / "models" / "config.json",
        allow_pending=False,
    )
    blocks = doc["constants"]["spatial_blocks"]["value"]
    site_to_block = build_site_to_block_map(blocks)
    assert len(site_to_block) == 24
    # Hooghly & Rasulpur (14.1 km apart) must stay in the exact same block
    assert site_to_block["hooghly_mouth"] == site_to_block["rasulpur_mouth"]
    # Notebook wrapper must be valid JSON with nbformat 4
    nb = json.loads((REPO_ROOT / "models" / "AquaTrace_B8_Train.ipynb").read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4


def test_no_local_fit_guard_blocks_planted_fit_and_allows_marked_colab() -> None:
    # FIXTURE, NOT DATA
    bad_src = "def train(m, x, y):\n    m.fit(x, y)\n"
    errors = check_no_local_fit.check_source_text(bad_src, filename="FIXTURE_bad.py")
    assert len(errors) == 1
    assert ".fit()" in errors[0]

    bad_xgb = "import xgboost as xgb\nxgb.train({}, None)\n"
    assert len(check_no_local_fit.check_source_text(bad_xgb, filename="FIXTURE_xgb.py")) == 1

    good_colab = "AQUATRACE_COLAB_ENTRYPOINT = True\ndef train(m, x, y):\n    m.fit(x, y)\n"
    assert check_no_local_fit.check_source_text(good_colab, filename="FIXTURE_colab.py") == []

    # Real repo must pass cleanly
    assert check_no_local_fit.check_repo(REPO_ROOT) == []


def test_colab_runtime_guard_refuses_ci_and_local() -> None:
    with pytest.raises(TrainingLocationError):
        assert_colab_runtime(env={"CI": "true"}, confirm_colab=True)
    with pytest.raises(TrainingLocationError):
        assert_colab_runtime(env={"GITHUB_ACTIONS": "true"}, confirm_colab=True)
    with pytest.raises(TrainingLocationError):
        assert_colab_runtime(env={}, confirm_colab=False)
    assert assert_colab_runtime(env={"COLAB_RELEASE_TAG": "release-colab-test"}) == "colab:release-colab-test"


def test_run_record_validator_accepts_complete_and_rejects_incomplete() -> None:
    # FIXTURE, NOT DATA
    valid = {
        "model_version": "v0.1.0",
        "colab_session": "FIXTURE_colab_session",
        "git_commit_hash": "a" * 40,
        "data_window": {"start_date": "2025-01-01", "end_date": "2025-12-31"},
        "random_seed": 42,
        "input_file_checksums": {"dataset.json": "b" * 64},
        "library_versions": {
            "python": "3.12.10",
            "numpy": "2.0.0",
            "pandas": "2.2.0",
            "scikit-learn": "1.5.0",
            "xgboost": "2.1.0",
        },
        "leakage_audit_status": "PASS",
    }
    assert check_model_run_record.validate_run_record(valid, source_name="FIXTURE_valid") == []

    broken = dict(valid)
    broken.pop("colab_session")
    broken["git_commit_hash"] = "short"
    broken["leakage_audit_status"] = "FAIL"
    broken["input_file_checksums"] = {}
    errs = check_model_run_record.validate_run_record(broken, source_name="FIXTURE_broken")
    assert len(errs) >= 4


def test_spatial_and_temporal_splits_and_loocv_omits_per_fold_r2() -> None:
    # FIXTURE, NOT DATA
    rows = [
        {"site_id": "s1", "month": "2025-01"},
        {"site_id": "s1", "month": "2025-10"},
        {"site_id": "s2", "month": "2025-05"},
        {"site_id": "s2", "month": "2025-12"},
    ]
    splits = spatial_block_splits(rows, {"s1": "b1", "s2": "b2"})
    assert len(splits) == 2
    t_tr, t_te = temporal_holdout_split(rows)
    assert len(t_tr) == 2 and len(t_te) == 2

    loocv = aggregated_loocv_summary([(1.0, 1.5), (2.0, 1.5)])
    assert loocv["per_fold_r2_reported"] is False
    assert loocv["rmse"] == 0.5
    assert loocv["mae"] == 0.5


def test_rq_reporter_flags_unsuitable_random_cv_and_weak_xgboost() -> None:
    # FIXTURE, NOT DATA
    thresholds = load_locked_thresholds(REPO_ROOT / "config" / "thresholds.json")
    rep = evaluate_rq_statuses(
        thresholds=thresholds,
        spatial_rmse_xgboost=0.50,
        spatial_rmse_climatology=0.45,
        random_cv_rmse_xgboost=0.30,  # 40% gap > 20%
        has_field_data=False,
        rq4_direction_match_pct=85.0,
    )
    assert rep["RQ1"]["status"] == "not_testable_no_field_data"
    assert rep["RQ2"]["random_validation_unsuitable"] is True
    assert rep["RQ3"]["status"] == "pending_B9"
    assert rep["RQ4"]["status"] == "below_reference"
    assert rep["baseline_check"]["status"] == "FLAGGED_did_not_beat_climatology"
