"""Google Colab-ONLY Stage 10 runner: conformal intervals, attributions, and RQ4 (DEC-013, DEC-038).

THIS FILE IS MARKED AQUATRACE_COLAB_ENTRYPOINT = True AND NEVER RUNS LOCALLY OR IN CI.
Evaluates both Ridge (primary served model per DEC-038) and XGBoost (comparison)
strictly on real out-of-block spatial CV predictions.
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

from models.colab_train import assert_colab_runtime  # noqa: E402
from models.validation import (  # noqa: E402
    build_site_to_block_map,
    compute_aggregate_metrics,
    load_locked_thresholds,
    spatial_block_splits,
)
from pipeline.uncertainty import (  # noqa: E402
    NON_CAUSAL_ATTRIBUTION_NOTE,
    compute_evidence_grade,
    conformal_quantile,
    empirical_quartiles,
    evaluate_conformal_coverage,
    evaluate_rq4_direction,
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _extract_xy(rows: list[dict[str, Any]], feature_names: list[str], target_name: str):
    return (
        [[float(r[f]) for f in feature_names] for r in rows],
        [float(r[target_name]) for r in rows],
    )


def run_colab_uncertainty(
    *,
    dataset_path: Path,
    audit_report_path: Path,
    glofas_matches_path: Path,
    output_dir: Path,
    model_version: str,
    colab_session: str,
    confirm_colab: bool = False,
) -> dict[str, Any]:
    runtime_id = assert_colab_runtime(confirm_colab=confirm_colab)

    import numpy as np
    import sklearn
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    import xgboost as xgb

    audit_report = json.loads(audit_report_path.read_text(encoding="utf-8"))
    if audit_report.get("audit_status") != "PASS":
        raise RuntimeError("Stage 7 leakage audit must be PASS before running B9 uncertainty.")

    model_cfg = json.loads((REPO_ROOT / "models" / "config.json").read_text(encoding="utf-8"))["constants"]
    pred_cfg = json.loads((REPO_ROOT / "config" / "predictors.json").read_text(encoding="utf-8"))["constants"]
    target_cfg = json.loads((REPO_ROOT / "config" / "targets.json").read_text(encoding="utf-8"))["constants"]
    grade_cfg = json.loads((REPO_ROOT / "config" / "evidence_grades.json").read_text(encoding="utf-8"))["constants"]
    thresholds = load_locked_thresholds(REPO_ROOT / "config" / "thresholds.json")

    seed = int(model_cfg["random_seed"]["value"])
    feature_names: list[str] = list(pred_cfg["allowed_hydro_met_features"]["value"])
    target_name = str(target_cfg["level_0_target_column"]["value"])
    site_to_block = build_site_to_block_map(model_cfg["spatial_blocks"]["value"])
    alpha = 1.0 - (float(thresholds["rq3_nominal_conformal_coverage_pct"]) / 100.0)
    cloud_thresh = float(grade_cfg["high_cloud_loss_downgrade_threshold_pct"]["value"])
    dist_thresh = float(pred_cfg["glofas_distance_downgrade_km"]["value"])

    all_rows = json.loads(dataset_path.read_text(encoding="utf-8"))
    matches_list = json.loads(glofas_matches_path.read_text(encoding="utf-8"))
    match_by_site = {str(m["site_id"]): m for m in matches_list}

    complete_rows = [
        r
        for r in all_rows
        if r.get(target_name) is not None and all(r.get(f) is not None for f in feature_names)
    ]
    splits = spatial_block_splits(complete_rows, site_to_block)

    # Outer spatial OOF predictions & residuals (zero peeking at test blocks).
    ridge_oof_y, ridge_oof_p = [], []
    xgb_oof_y, xgb_oof_p = [], []
    ridge_resids_by_block: dict[str, list[float]] = {}
    xgb_resids_by_block: dict[str, list[float]] = {}
    ridge_alphas = list(model_cfg["ridge_alphas"]["value"])

    for block_id, train_rows, test_rows in splits:
        x_tr, y_tr = _extract_xy(train_rows, feature_names, target_name)
        x_te, y_te = _extract_xy(test_rows, feature_names, target_name)

        # Inner spatial CV to pick Ridge alpha
        inner_splits = spatial_block_splits(train_rows, site_to_block)
        best_alpha = ridge_alphas[0]
        best_rmse = float("inf")
        for a in ridge_alphas:
            iy, ip = [], []
            for _ib, itr, ite in inner_splits:
                ix_tr, iy_tr = _extract_xy(itr, feature_names, target_name)
                ix_te, iy_te = _extract_xy(ite, feature_names, target_name)
                p = Pipeline([("scaler", StandardScaler()), ("model", Ridge(alpha=a))])
                p.fit(ix_tr, iy_tr)
                iy.extend(iy_te)
                ip.extend(float(v) for v in p.predict(ix_te))
            err = compute_aggregate_metrics(iy, ip)["rmse"]
            if err is not None and err < best_rmse:
                best_rmse = float(err)
                best_alpha = a

        r_pipe = Pipeline([("scaler", StandardScaler()), ("model", Ridge(alpha=best_alpha))])
        r_pipe.fit(x_tr, y_tr)
        rp = [float(v) for v in r_pipe.predict(x_te)]
        ridge_oof_y.extend(y_te)
        ridge_oof_p.extend(rp)
        ridge_resids_by_block[block_id] = [abs(yt - yp) for yt, yp in zip(y_te, rp)]

        xm = xgb.XGBRegressor(
            n_estimators=100, max_depth=2, learning_rate=0.05,
            random_state=seed, objective="reg:squarederror",
        )
        xm.fit(np.array(x_tr), np.array(y_tr))
        xp = [float(v) for v in xm.predict(np.array(x_te))]
        xgb_oof_y.extend(y_te)
        xgb_oof_p.extend(xp)
        xgb_resids_by_block[block_id] = [abs(yt - yp) for yt, yp in zip(y_te, xp)]

    # Cross-conformal intervals per outer block using ONLY OTHER blocks' residuals!
    ridge_lows, ridge_highs = [], []
    xgb_lows, xgb_highs = [], []
    for block_id, _tr, test_rows in splits:
        other_r = [v for b, lst in ridge_resids_by_block.items() if b != block_id for v in lst]
        other_x = [v for b, lst in xgb_resids_by_block.items() if b != block_id for v in lst]
        qr = conformal_quantile(other_r, alpha=alpha)
        qx = conformal_quantile(other_x, alpha=alpha)
        # Match order of ridge_oof_p / xgb_oof_p
        offset_r = sum(len(ridge_resids_by_block[b]) for b, _, _ in splits[: [s[0] for s in splits].index(block_id)])
        for i in range(len(test_rows)):
            pr = ridge_oof_p[offset_r + i]
            px = xgb_oof_p[offset_r + i]
            ridge_lows.append(max(0.0, pr - qr))
            ridge_highs.append(pr + qr)
            xgb_lows.append(max(0.0, px - qx))
            xgb_highs.append(px + qx)

    ridge_cov = evaluate_conformal_coverage(
        ridge_oof_y, ridge_lows, ridge_highs,
        nominal_coverage_pct=float(thresholds["rq3_nominal_conformal_coverage_pct"]),
        low_band_pct=float(thresholds["rq3_empirical_coverage_low_pct"]),
        high_band_pct=float(thresholds["rq3_empirical_coverage_high_pct"]),
    )
    xgb_cov = evaluate_conformal_coverage(
        xgb_oof_y, xgb_lows, xgb_highs,
        nominal_coverage_pct=float(thresholds["rq3_nominal_conformal_coverage_pct"]),
        low_band_pct=float(thresholds["rq3_empirical_coverage_low_pct"]),
        high_band_pct=float(thresholds["rq3_empirical_coverage_high_pct"]),
    )

    # Full-dataset primary Ridge model (best spatial CV RMSE per DEC-037) + XGBoost comparison
    x_all, y_all = _extract_xy(complete_rows, feature_names, target_name)
    x_arr = np.array(x_all)
    y_arr = np.array(y_all)
    full_q_ridge = conformal_quantile(
        [abs(yt - yp) for yt, yp in zip(ridge_oof_y, ridge_oof_p)], alpha=alpha
    )

    final_alpha = 100.0
    best_a_rmse = float("inf")
    for a in ridge_alphas:
        iy, ip = [], []
        for _b, tr, te in splits:
            p = Pipeline([("scaler", StandardScaler()), ("model", Ridge(alpha=a))])
            p.fit(*_extract_xy(tr, feature_names, target_name))
            iy.extend(float(r[target_name]) for r in te)
            ip.extend(float(v) for v in p.predict(_extract_xy(te, feature_names, target_name)[0]))
        err = compute_aggregate_metrics(iy, ip)["rmse"]
        if err is not None and err < best_a_rmse:
            best_a_rmse = float(err)
            final_alpha = a

    scaler = StandardScaler()
    x_scaled = scaler.fit_transform(x_arr)
    ridge_model = Ridge(alpha=final_alpha)
    ridge_model.fit(x_scaled, y_arr)

    xgb_model = xgb.XGBRegressor(
        n_estimators=100, max_depth=2, learning_rate=0.05,
        random_state=seed, objective="reg:squarederror",
    )
    xgb_model.fit(x_arr, y_arr)

    # Optional SHAP check for XGBoost summary (graceful if shap not installed)
    shap_summary = None
    try:
        import shap  # type: ignore

        explainer = shap.TreeExplainer(xgb_model)
        sv = explainer.shap_values(x_arr)
        shap_summary = {
            fname: round(float(np.mean(np.abs(sv[:, idx]))), 6)
            for idx, fname in enumerate(feature_names)
        }
    except Exception as exc:
        shap_summary = {"unavailable_reason": f"{type(exc).__name__}: {exc}"}

    # RQ4 discharge direction test (+25% capped at observed p95 — strictly in-range!)
    dis_idx = feature_names.index("glofas_discharge_mean_lag0")
    dis_p95 = float(np.percentile(x_arr[:, dis_idx], 95))
    x_pert = x_arr.copy()
    x_pert[:, dis_idx] = np.minimum(x_pert[:, dis_idx] * 1.25, dis_p95)
    rq4_eligible = x_pert[:, dis_idx] > x_arr[:, dis_idx]

    r_base = ridge_model.predict(scaler.transform(x_arr[rq4_eligible]))
    r_pert = ridge_model.predict(scaler.transform(x_pert[rq4_eligible]))
    x_base = xgb_model.predict(x_arr[rq4_eligible])
    x_pert_p = xgb_model.predict(x_pert[rq4_eligible])

    rq4_min = float(thresholds["rq4_scenario_direction_match_pct_min"])
    rq4_ridge = evaluate_rq4_direction(
        [float(v) for v in r_base], [float(v) for v in r_pert], threshold_pct=rq4_min
    )
    rq4_xgb = evaluate_rq4_direction(
        [float(v) for v in x_base], [float(v) for v in x_pert_p], threshold_pct=rq4_min
    )

    # Training feature min/max bounds for extrapolation flagging (DEC-021)
    feat_min = np.min(x_arr, axis=0)
    feat_max = np.max(x_arr, axis=0)

    # Export all 288 real site-month records with intervals, grades, and exact Ridge attributions
    predictions_out: list[dict[str, Any]] = []
    scored_values: list[float] = []
    for row in all_rows:
        sid = str(row["site_id"])
        month = str(row["month"])
        match = match_by_site.get(sid, {})
        dist_km = match.get("distance_to_cell_km")
        cloud_loss_pct = float(row.get("cloud_loss_pct", 0.0) or 0.0)
        has_all_x = all(row.get(f) is not None for f in feature_names)

        if not has_all_x:
            grade, reason = compute_evidence_grade(
                target_level=0,
                is_extrapolated=False,
                cloud_loss_pct=cloud_loss_pct,
                has_gauge=False,
                distance_to_cell_km=dist_km,
                cloud_loss_threshold_pct=cloud_thresh,
                distance_threshold_km=dist_thresh,
            )
            predictions_out.append(
                {
                    "site_id": sid,
                    "date": month,
                    "model_name": "ridge",
                    "model_version": model_version,
                    "score": None,
                    "interval_low": None,
                    "interval_high": None,
                    "coverage": 0.90,
                    "evidence_grade": grade,
                    "evidence_reason": reason,
                    "target_level": int(row.get("target_level", 0)),
                    "scene_count": int(row.get("scene_count", 0)),
                    "cloud_fraction": (
                        None
                        if row.get("valid_pixel_fraction") is None
                        else round(1.0 - float(row["valid_pixel_fraction"]), 4)
                    ),
                    "discharge_source": str(row.get("discharge_source", "glofas_ewds_v4_0")),
                    "attribution": [],
                    "attribution_note": NON_CAUSAL_ATTRIBUTION_NOTE,
                    "source_checksums": dict(row.get("source_checksums") or {}),
                    "missing_reason": row.get("missing_reason") or {"score": "incomplete_lag_or_input_features"},
                }
            )
            continue

        x_vec = np.array([[float(row[f]) for f in feature_names]])
        is_extrap = bool(np.any(x_vec[0] < feat_min) or np.any(x_vec[0] > feat_max))
        x_sc = scaler.transform(x_vec)
        pred = float(ridge_model.predict(x_sc)[0])
        lo = round(max(0.0, pred - full_q_ridge), 6)
        hi = round(pred + full_q_ridge, 6)
        score = round(pred, 6)
        scored_values.append(score)
        contribs = [
            {"feature": fname, "contribution": round(float(ridge_model.coef_[i] * x_sc[0, i]), 6)}
            for i, fname in enumerate(feature_names)
        ]
        grade, reason = compute_evidence_grade(
            target_level=int(row.get("target_level", 0)),
            is_extrapolated=is_extrap,
            cloud_loss_pct=cloud_loss_pct,
            has_gauge=False,
            distance_to_cell_km=dist_km,
            cloud_loss_threshold_pct=cloud_thresh,
            distance_threshold_km=dist_thresh,
        )
        predictions_out.append(
            {
                "site_id": sid,
                "date": month,
                "model_name": "ridge",
                "model_version": model_version,
                "score": score,
                "interval_low": lo,
                "interval_high": hi,
                "coverage": 0.90,
                "evidence_grade": grade,
                "evidence_reason": reason,
                "target_level": int(row.get("target_level", 0)),
                "scene_count": int(row.get("scene_count", 0)),
                "cloud_fraction": (
                    None
                    if row.get("valid_pixel_fraction") is None
                    else round(1.0 - float(row["valid_pixel_fraction"]), 4)
                ),
                "discharge_source": str(row.get("discharge_source", "glofas_ewds_v4_0")),
                "attribution": contribs,
                "attribution_intercept": round(float(ridge_model.intercept_), 6),
                "attribution_note": NON_CAUSAL_ATTRIBUTION_NOTE,
                "source_checksums": dict(row.get("source_checksums") or {}),
                "missing_reason": {},
            }
        )

    quartiles = empirical_quartiles(scored_values)
    commit_hash = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True
    ).strip()

    report = {
        "model_version": model_version,
        "primary_served_model": "ridge",
        "selected_ridge_alpha": final_alpha,
        "colab_session": colab_session or runtime_id,
        "git_commit_hash": commit_hash,
        "completed_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "library_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scikit-learn": sklearn.__version__,
            "xgboost": xgb.__version__,
        },
        "input_file_checksums": {
            str(dataset_path): _sha256_file(dataset_path),
            str(audit_report_path): _sha256_file(audit_report_path),
            str(glofas_matches_path): _sha256_file(glofas_matches_path),
        },
        "conformal_half_width_ridge_90": round(full_q_ridge, 6),
        "rq3_conformal_ridge": ridge_cov,
        "rq3_conformal_xgboost": xgb_cov,
        "rq4_direction_ridge": rq4_ridge,
        "rq4_direction_xgboost": rq4_xgb,
        "xgboost_shap_mean_abs": shap_summary,
        "ridge_score_quartiles": quartiles,
        "scored_rows": len(scored_values),
        "unscored_rows": len(predictions_out) - len(scored_values),
        "grade_counts": {
            g: sum(1 for r in predictions_out if r["evidence_grade"] == g)
            for g in ("A", "B", "C")
        },
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "predictions_with_intervals.json").write_text(
        json.dumps(predictions_out, indent=2) + "\n", encoding="utf-8"
    )
    (output_dir / "uncertainty_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="AquaTrace AI B9 Colab-only uncertainty runner")
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--audit-report", required=True, type=Path)
    parser.add_argument("--glofas-matches", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--model-version", required=True)
    parser.add_argument("--colab-session", default="")
    parser.add_argument("--confirm-colab-runtime", action="store_true")
    args = parser.parse_args()
    rep = run_colab_uncertainty(
        dataset_path=args.dataset,
        audit_report_path=args.audit_report,
        glofas_matches_path=args.glofas_matches,
        output_dir=args.output_dir,
        model_version=args.model_version,
        colab_session=args.colab_session,
        confirm_colab=args.confirm_colab_runtime,
    )
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
