"""B8 spatial validation, aggregated LOOCV, and DEC-020 RQ reporting helpers (stdlib only).

Contains ZERO model fitting calls (DEC-013). Safe to import and test locally and in CI.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


def build_site_to_block_map(spatial_blocks: dict[str, list[str]]) -> dict[str, str]:
    """Invert block_id -> [site_id, ...] into site_id -> block_id, checking uniqueness."""
    mapping: dict[str, str] = {}
    for block_id, site_ids in spatial_blocks.items():
        for sid in site_ids:
            if sid in mapping:
                raise ValueError(f"Duplicate site_id '{sid}' in spatial blocks")
            mapping[sid] = block_id
    return mapping


def spatial_block_splits(
    rows: list[dict[str, Any]],
    site_to_block: dict[str, str],
) -> list[tuple[str, list[dict[str, Any]], list[dict[str, Any]]]]:
    """Return outer leave-one-block-out spatial CV splits."""
    blocks = sorted({site_to_block[str(r["site_id"])] for r in rows})
    splits: list[tuple[str, list[dict[str, Any]], list[dict[str, Any]]]] = []
    for test_block in blocks:
        train = [r for r in rows if site_to_block[str(r["site_id"])] != test_block]
        test = [r for r in rows if site_to_block[str(r["site_id"])] == test_block]
        if train and test:
            splits.append((test_block, train, test))
    return splits


def temporal_holdout_split(
    rows: list[dict[str, Any]],
    *,
    train_end_month: str = "2025-08",
    test_start_month: str = "2025-09",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split rows into 8-month train and 4-month temporal holdout."""
    train = [r for r in rows if str(r["month"]) <= train_end_month]
    test = [r for r in rows if str(r["month"]) >= test_start_month]
    return train, test


def compute_aggregate_metrics(
    y_true: list[float],
    y_pred: list[float],
) -> dict[str, float | int | None]:
    """Compute overall RMSE and MAE only (never per-fold R^2)."""
    if len(y_true) != len(y_pred) or not y_true:
        return {"n": 0, "rmse": None, "mae": None}
    n = len(y_true)
    mse = sum((yt - yp) ** 2 for yt, yp in zip(y_true, y_pred)) / n
    mae = sum(abs(yt - yp) for yt, yp in zip(y_true, y_pred)) / n
    return {
        "n": n,
        "rmse": round(math.sqrt(mse), 6),
        "mae": round(mae, 6),
    }


def aggregated_loocv_summary(
    single_point_predictions: list[tuple[float, float]],
) -> dict[str, Any]:
    """Aggregate sensitivity LOOCV errors across all held-out points.

    Explicitly forbids per-fold R^2 (undefined for single-point folds; AGENT.md Rule 5).
    """
    y_true = [pair[0] for pair in single_point_predictions]
    y_pred = [pair[1] for pair in single_point_predictions]
    metrics = compute_aggregate_metrics(y_true, y_pred)
    return {
        "mode": "loocv_sensitivity_aggregated_only",
        "n": metrics["n"],
        "rmse": metrics["rmse"],
        "mae": metrics["mae"],
        "per_fold_r2_reported": False,
        "note": "Per-fold R^2 is omitted because R^2 is undefined for single-point folds (AGENT.md Section 3 Rule 5).",
    }


def load_locked_thresholds(thresholds_path: Path) -> dict[str, Any]:
    """Read locked DEC-020 thresholds read-only."""
    doc = json.loads(thresholds_path.read_text(encoding="utf-8"))
    return {k: v["value"] for k, v in doc["constants"].items()}


def evaluate_rq_statuses(
    *,
    thresholds: dict[str, Any],
    spatial_rmse_xgboost: float | None,
    spatial_rmse_climatology: float | None,
    random_cv_rmse_xgboost: float | None,
    has_field_data: bool = False,
    rq1_spearman_rho: float | None = None,
    rq1_ci_low: float | None = None,
    rq1_ci_high: float | None = None,
    rq4_direction_match_pct: float | None = None,
) -> dict[str, Any]:
    """Report RQ1-RQ4 and baseline check honestly against locked DEC-020 thresholds."""
    # RQ1: field measurement association
    if not has_field_data or rq1_spearman_rho is None:
        rq1 = {
            "status": "not_testable_no_field_data",
            "spearman_rho": None,
            "ci_95": None,
            "note": "No in-situ field measurements in data/field/ yet; Level 0 proxy correlation is never reported as RQ1.",
        }
    else:
        excludes_zero = (
            rq1_ci_low is not None and rq1_ci_high is not None and (rq1_ci_low > 0.0 or rq1_ci_high < 0.0)
        )
        met = (rq1_spearman_rho >= float(thresholds["rq1_spearman_rho_min"])) and excludes_zero
        rq1 = {
            "status": "meets_reference" if met else "below_reference",
            "spearman_rho": round(rq1_spearman_rho, 4),
            "ci_95": [rq1_ci_low, rq1_ci_high],
            "note": "Evaluated against locked DEC-020 RQ1 reference (not a hard release block).",
        }

    # RQ2: random CV optimism gap vs spatial CV
    gap_threshold = float(thresholds["rq2_random_vs_spatial_gap_pct_threshold"])
    if (
        spatial_rmse_xgboost is not None
        and spatial_rmse_xgboost > 0.0
        and random_cv_rmse_xgboost is not None
    ):
        gap_pct = ((spatial_rmse_xgboost - random_cv_rmse_xgboost) / spatial_rmse_xgboost) * 100.0
        unsuitable = gap_pct > gap_threshold
        rq2 = {
            "status": "random_validation_unsuitable" if unsuitable else "gap_within_threshold",
            "random_vs_spatial_gap_pct": round(gap_pct, 2),
            "threshold_pct": gap_threshold,
            "random_validation_unsuitable": unsuitable,
            "note": (
                "Random validation is unsuitable for this dataset."
                if unsuitable
                else f"Random-CV optimism gap ({gap_pct:.1f}%) does not exceed {gap_threshold:.1f}%."
            ),
        }
    else:
        rq2 = {
            "status": "pending_colab_run",
            "random_vs_spatial_gap_pct": None,
            "threshold_pct": gap_threshold,
            "random_validation_unsuitable": None,
            "note": "Awaiting Google Colab training run (DEC-013).",
        }

    # RQ3: conformal coverage handled in B9
    rq3 = {
        "status": "pending_B9",
        "nominal_coverage_pct": thresholds["rq3_nominal_conformal_coverage_pct"],
        "target_band_pct": [
            thresholds["rq3_empirical_coverage_low_pct"],
            thresholds["rq3_empirical_coverage_high_pct"],
        ],
    }

    # RQ4: discharge direction monotonicity
    rq4_min = float(thresholds["rq4_scenario_direction_match_pct_min"])
    if rq4_direction_match_pct is None:
        rq4 = {"status": "pending_colab_run", "direction_match_pct": None, "threshold_pct": rq4_min}
    else:
        rq4 = {
            "status": "meets_reference" if rq4_direction_match_pct >= rq4_min else "below_reference",
            "direction_match_pct": round(rq4_direction_match_pct, 2),
            "threshold_pct": rq4_min,
        }

    # Baseline check: XGBoost vs climatology (site-mean)
    if spatial_rmse_xgboost is not None and spatial_rmse_climatology is not None:
        beats = spatial_rmse_xgboost < spatial_rmse_climatology
        baseline = {
            "status": "beats_climatology" if beats else "FLAGGED_did_not_beat_climatology",
            "beats_climatology": beats,
            "xgboost_spatial_rmse": round(spatial_rmse_xgboost, 6),
            "climatology_spatial_rmse": round(spatial_rmse_climatology, 6),
        }
    else:
        baseline = {
            "status": "pending_colab_run",
            "beats_climatology": None,
            "xgboost_spatial_rmse": spatial_rmse_xgboost,
            "climatology_spatial_rmse": spatial_rmse_climatology,
        }

    return {
        "RQ1": rq1,
        "RQ2": rq2,
        "RQ3": rq3,
        "RQ4": rq4,
        "baseline_check": baseline,
    }
