"""Google Colab-ONLY training entry point for AquaTrace AI Stage 9 (DEC-013, DEC-035).

THIS IS THE ONLY FILE PERMITTED TO CALL .fit() / .fit_transform() / xgb.train().
It refuses to run locally, in GitHub Actions, or in any CI environment.
All logic is imported from the repository at a named Git commit hash.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AQUATRACE_COLAB_ENTRYPOINT = True

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from models.validation import (  # noqa: E402
    aggregated_loocv_summary,
    build_site_to_block_map,
    compute_aggregate_metrics,
    evaluate_rq_statuses,
    load_locked_thresholds,
    spatial_block_splits,
    temporal_holdout_split,
)
from pipeline.leakage_audit import run_leakage_audit  # noqa: E402


class TrainingLocationError(RuntimeError):
    """Raised when training is attempted outside Google Colab (DEC-013)."""


def assert_colab_runtime(*, env: dict[str, str] | None = None, confirm_colab: bool = False) -> str:
    """Block execution in CI, GitHub Actions, or non-Colab machines."""
    environ = env if env is not None else dict(os.environ)
    if environ.get("GITHUB_ACTIONS", "").lower() == "true" or environ.get("CI", "").lower() == "true":
        raise TrainingLocationError(
            "DEC-013 violation: model training is forbidden in CI / GitHub Actions."
        )
    colab_tag = environ.get("COLAB_RELEASE_TAG", "").strip()
    if colab_tag:
        return f"colab:{colab_tag}"
    if confirm_colab:
        return "colab:manual_confirmed"
    raise TrainingLocationError(
        "DEC-013 violation: COLAB_RELEASE_TAG not detected. Model training runs ONLY in Google Colab."
    )


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _current_git_commit() -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True
    ).strip()


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _extract_xy(rows: list[dict[str, Any]], feature_names: list[str], target_name: str):
    x_mat = [[float(r[f]) for f in feature_names] for r in rows]
    y_vec = [float(r[target_name]) for r in rows]
    return x_mat, y_vec


def run_colab_training(
    *,
    dataset_path: Path,
    audit_report_path: Path,
    output_dir: Path,
    model_version: str,
    colab_session: str,
    confirm_colab: bool = False,
) -> dict[str, Any]:
    """Execute Stage 9 nested spatial CV training strictly inside Google Colab."""
    runtime_id = assert_colab_runtime(confirm_colab=confirm_colab)

    # Lazy ML imports so local/CI tooling can import assert_colab_runtime without heavy deps.
    import numpy as np
    import pandas as pd
    import sklearn
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import Ridge
    from sklearn.model_selection import KFold
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    import xgboost as xgb

    audit_report = _load_json(audit_report_path)
    if audit_report.get("audit_status") != "PASS":
        raise RuntimeError(
            f"Stage 7 leakage audit did not pass ({audit_report.get('audit_status')}). Training blocked."
        )

    model_cfg = _load_json(REPO_ROOT / "models" / "config.json")["constants"]
    pred_cfg = _load_json(REPO_ROOT / "config" / "predictors.json")["constants"]
    target_cfg = _load_json(REPO_ROOT / "config" / "targets.json")["constants"]
    study_cfg = _load_json(REPO_ROOT / "config" / "study.json")["constants"]
    thresholds = load_locked_thresholds(REPO_ROOT / "config" / "thresholds.json")

    seed = int(model_cfg["random_seed"]["value"])
    feature_names: list[str] = list(pred_cfg["allowed_hydro_met_features"]["value"])
    target_name = str(target_cfg["level_0_target_column"]["value"])
    banned_features = set(target_cfg["level_0_disjoint_excluded_features"]["value"])
    site_to_block = build_site_to_block_map(model_cfg["spatial_blocks"]["value"])

    raw_rows = _load_json(dataset_path)
    # Re-run Stage 7 leakage audit inside Colab directly on the exact training rows.
    commit_hash = _current_git_commit()
    recheck = run_leakage_audit(
        rows=raw_rows,
        target_name=target_name,
        feature_names=feature_names,
        banned_features=banned_features,
        target_level=0,
        single_abs_r_max=float(pred_cfg["leakage_single_feature_abs_r_max"]["value"]),
        single_r2_max=float(pred_cfg["leakage_single_feature_r2_max"]["value"]),
        full_ols_r2_max=float(pred_cfg["leakage_full_ols_r2_max"]["value"]),
        commit_hash=commit_hash,
    )
    if recheck["audit_status"] != "PASS":
        raise RuntimeError(f"In-Colab leakage audit re-check FAILED: {recheck['violations']}")

    complete_rows = [
        r
        for r in raw_rows
        if r.get(target_name) is not None and all(r.get(f) is not None for f in feature_names)
    ]
    if len(complete_rows) < 12:
        raise RuntimeError(f"Insufficient complete site-month rows for spatial CV: {len(complete_rows)}")

    # Outer spatial block CV with fold-local StandardScaler (fixes prototype Cell 17 leakage).
    splits = spatial_block_splits(complete_rows, site_to_block)
    y_true_all: list[float] = []
    pred_clim: list[float] = []
    pred_ridge: list[float] = []
    pred_rf: list[float] = []
    pred_xgb: list[float] = []

    ridge_alphas = list(model_cfg["ridge_alphas"]["value"])
    for _block_id, train_rows, test_rows in splits:
        x_tr, y_tr = _extract_xy(train_rows, feature_names, target_name)
        x_te, y_te = _extract_xy(test_rows, feature_names, target_name)
        mean_y = float(np.mean(y_tr))
        pred_clim.extend([mean_y] * len(y_te))

        # Inner spatial block CV to select Ridge alpha (no peeking at outer test block).
        inner_splits = spatial_block_splits(train_rows, site_to_block)
        best_alpha = ridge_alphas[0]
        best_rmse = float("inf")
        for alpha in ridge_alphas:
            iy_true: list[float] = []
            iy_pred: list[float] = []
            for _ib, itr, ite in inner_splits:
                ix_tr, iy_tr = _extract_xy(itr, feature_names, target_name)
                ix_te, iy_te = _extract_xy(ite, feature_names, target_name)
                pipe = Pipeline([("scaler", StandardScaler()), ("model", Ridge(alpha=alpha))])
                pipe.fit(ix_tr, iy_tr)
                iy_true.extend(iy_te)
                iy_pred.extend(float(v) for v in pipe.predict(ix_te))
            err = compute_aggregate_metrics(iy_true, iy_pred)["rmse"]
            if err is not None and err < best_rmse:
                best_rmse = float(err)
                best_alpha = alpha

        ridge_pipe = Pipeline([("scaler", StandardScaler()), ("model", Ridge(alpha=best_alpha))])
        ridge_pipe.fit(x_tr, y_tr)
        pred_ridge.extend(float(v) for v in ridge_pipe.predict(x_te))

        rf_model = RandomForestRegressor(n_estimators=100, max_depth=3, random_state=seed)
        rf_model.fit(x_tr, y_tr)
        pred_rf.extend(float(v) for v in rf_model.predict(x_te))

        xgb_model = xgb.XGBRegressor(
            n_estimators=100,
            max_depth=2,
            learning_rate=0.05,
            random_state=seed,
            objective="reg:squarederror",
        )
        xgb_model.fit(np.array(x_tr), np.array(y_tr))
        pred_xgb.extend(float(v) for v in xgb_model.predict(np.array(x_te)))

        y_true_all.extend(y_te)

    # Random CV strictly for RQ2 optimism-gap comparison.
    x_all, y_all = _extract_xy(complete_rows, feature_names, target_name)
    kf = KFold(n_splits=5, shuffle=True, random_state=seed)
    ry_true: list[float] = []
    ry_pred: list[float] = []
    x_arr = np.array(x_all)
    y_arr = np.array(y_all)
    for tr_idx, te_idx in kf.split(x_arr):
        m = xgb.XGBRegressor(
            n_estimators=100,
            max_depth=2,
            learning_rate=0.05,
            random_state=seed,
            objective="reg:squarederror",
        )
        m.fit(x_arr[tr_idx], y_arr[tr_idx])
        ry_true.extend(float(v) for v in y_arr[te_idx])
        ry_pred.extend(float(v) for v in m.predict(x_arr[te_idx]))

    # Temporal 8/4 holdout.
    temp_train, temp_test = temporal_holdout_split(
        complete_rows,
        train_end_month=str(model_cfg["temporal_train_end_month"]["value"]),
        test_start_month=str(model_cfg["temporal_test_start_month"]["value"]),
    )
    temp_metrics = None
    if temp_train and temp_test:
        tx_tr, ty_tr = _extract_xy(temp_train, feature_names, target_name)
        tx_te, ty_te = _extract_xy(temp_test, feature_names, target_name)
        tm = xgb.XGBRegressor(
            n_estimators=100,
            max_depth=2,
            learning_rate=0.05,
            random_state=seed,
            objective="reg:squarederror",
        )
        tm.fit(np.array(tx_tr), np.array(ty_tr))
        temp_metrics = compute_aggregate_metrics(
            ty_te, [float(v) for v in tm.predict(np.array(tx_te))]
        )

    # Sensitivity LOOCV (aggregated RMSE/MAE only, never per-fold R^2).
    loo_pairs: list[tuple[float, float]] = []
    for i in range(len(complete_rows)):
        lx_tr = np.delete(x_arr, i, axis=0)
        ly_tr = np.delete(y_arr, i, axis=0)
        lm = xgb.XGBRegressor(
            n_estimators=100,
            max_depth=2,
            learning_rate=0.05,
            random_state=seed,
            objective="reg:squarederror",
        )
        lm.fit(lx_tr, ly_tr)
        loo_pairs.append((float(y_arr[i]), float(lm.predict(x_arr[i : i + 1])[0])))

    spatial_clim = compute_aggregate_metrics(y_true_all, pred_clim)
    spatial_ridge = compute_aggregate_metrics(y_true_all, pred_ridge)
    spatial_rf = compute_aggregate_metrics(y_true_all, pred_rf)
    spatial_xgb = compute_aggregate_metrics(y_true_all, pred_xgb)
    random_xgb = compute_aggregate_metrics(ry_true, ry_pred)

    # Fit final artefact on full audited complete dataset (uploaded to HF Hub, not Git).
    final_model = xgb.XGBRegressor(
        n_estimators=100,
        max_depth=2,
        learning_rate=0.05,
        random_state=seed,
        objective="reg:squarederror",
    )
    final_model.fit(x_arr, y_arr)

    output_dir.mkdir(parents=True, exist_ok=True)
    artefact_path = output_dir / f"xgboost_{model_version}.json"
    final_model.save_model(str(artefact_path))

    rq_report = evaluate_rq_statuses(
        thresholds=thresholds,
        spatial_rmse_xgboost=None if spatial_xgb["rmse"] is None else float(spatial_xgb["rmse"]),
        spatial_rmse_climatology=None if spatial_clim["rmse"] is None else float(spatial_clim["rmse"]),
        random_cv_rmse_xgboost=None if random_xgb["rmse"] is None else float(random_xgb["rmse"]),
        has_field_data=False,
    )

    run_record = {
        "model_version": model_version,
        "colab_session": colab_session or runtime_id,
        "git_commit_hash": commit_hash,
        "completed_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "data_window": {
            "start_date": str(study_cfg["study_start_date"]["value"]),
            "end_date": str(study_cfg["study_end_date"]["value"]),
        },
        "random_seed": seed,
        "input_file_checksums": {
            str(dataset_path): _sha256_file(dataset_path),
            str(audit_report_path): _sha256_file(audit_report_path),
        },
        "model_artefact_sha256": _sha256_file(artefact_path),
        "leakage_audit_status": recheck["audit_status"],
        "library_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit-learn": sklearn.__version__,
            "xgboost": xgb.__version__,
        },
        "metrics": {
            "spatial_cv_climatology": spatial_clim,
            "spatial_cv_ridge": spatial_ridge,
            "spatial_cv_random_forest": spatial_rf,
            "spatial_cv_xgboost": spatial_xgb,
            "random_cv_xgboost_rq2_only": random_xgb,
            "temporal_holdout_8_4_xgboost": temp_metrics,
            "loocv_sensitivity_xgboost": aggregated_loocv_summary(loo_pairs),
        },
        "rq_evaluation": rq_report,
    }
    (output_dir / "run_record.json").write_text(
        json.dumps(run_record, indent=2) + "\n", encoding="utf-8"
    )
    return run_record


def main() -> int:
    parser = argparse.ArgumentParser(description="AquaTrace AI B8 Colab-only trainer (DEC-013)")
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--audit-report", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--model-version", required=True)
    parser.add_argument("--colab-session", default="")
    parser.add_argument("--confirm-colab-runtime", action="store_true")
    args = parser.parse_args()

    record = run_colab_training(
        dataset_path=args.dataset,
        audit_report_path=args.audit_report,
        output_dir=args.output_dir,
        model_version=args.model_version,
        colab_session=args.colab_session,
        confirm_colab=args.confirm_colab_runtime,
    )
    print(json.dumps(record["rq_evaluation"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
