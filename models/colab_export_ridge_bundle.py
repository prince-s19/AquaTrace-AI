"""Google Colab-ONLY multi-year Ridge JSON bundle exporter (DEC-013, DEC-041, DEC-063).

THIS FILE IS MARKED AQUATRACE_COLAB_ENTRYPOINT = True AND NEVER RUNS LOCALLY OR IN CI.

Purpose:
- Accepts 1 or more verified yearly B6/B7 datasets (e.g. 2021..2026) or a merged dataset.
- Preserves true cross-year 1-month and 2-month hydro-met lags (zero January/February loss
  between consecutive years!).
- Re-runs Stage 7 leakage audit before any fit.
- Runs nested spatial block CV + TRUE inter-annual temporal holdout (optional cutoff year).
- Computes out-of-block 90% conformal interval half-width + RQ3 + RQ4 sanity check.
- Exports a verified pure-JSON Ridge parameter bundle (`aquatrace_linear_json_v1`) compatible
  with BOTH `service/model_loader.py` AND Option A Vercel `/api/scenario/` + `/api/health/`,
  paired with a DEC-013-compliant `ridge_run_record.json` carrying its exact SHA256.
"""

from __future__ import annotations

import argparse
import calendar
import hashlib
import json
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
from pipeline.leakage_audit import run_leakage_audit  # noqa: E402
from pipeline.uncertainty import (  # noqa: E402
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


def _shift_month(ym: str, delta: int) -> str:
    yr, mo = (int(p) for p in ym.split("-"))
    total = yr * 12 + (mo - 1) + delta
    return f"{total // 12:04d}-{(total % 12) + 1:02d}"


def stitch_cross_year_lags(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fill lag1/lag2 across consecutive calendar-year boundaries using real lag0 values.

    Example: 2022-01 lag1 pulls real 2021-12 lag0 (never invented or zero-filled).
    Only fills when the prior real month exists in the merged dataset.
    """
    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        key = (str(row["site_id"]), str(row["month"]))
        by_key[key] = dict(row)

    lag_pairs = (
        ("glofas_discharge_mean_lag1", "glofas_discharge_mean_lag0", -1),
        ("glofas_discharge_mean_lag2", "glofas_discharge_mean_lag0", -2),
        ("era5_precipitation_lag1", "era5_precipitation_lag0", -1),
        ("era5_precipitation_lag2", "era5_precipitation_lag0", -2),
    )
    stitched: list[dict[str, Any]] = []
    for key in sorted(by_key.keys()):
        site_id, ym = key
        row = by_key[key]
        missing_map = dict(row.get("missing_reason") or {})
        for lag_col, base_col, offset in lag_pairs:
            if row.get(lag_col) is None:
                prev = by_key.get((site_id, _shift_month(ym, offset)))
                if prev is not None and prev.get(base_col) is not None:
                    row[lag_col] = prev[base_col]
                    missing_map.pop(lag_col, None)
        if missing_map:
            row["missing_reason"] = missing_map
        stitched.append(row)
    return stitched


def export_ridge_bundle(
    *,
    dataset_paths: list[Path],
    output_dir: Path,
    model_version: str,
    colab_session: str,
    temporal_holdout_year: int | None = None,
    confirm_colab: bool = False,
) -> dict[str, Any]:
    runtime_id = assert_colab_runtime(confirm_colab=confirm_colab)

    import numpy as np
    import pandas as pd
    import sklearn
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    try:
        import xgboost as xgb

        xgboost_version = str(xgb.__version__)
    except ImportError:
        xgboost_version = "not_used_ridge_only"

    model_cfg = json.loads((REPO_ROOT / "models" / "config.json").read_text(encoding="utf-8"))["constants"]
    pred_cfg = json.loads((REPO_ROOT / "config" / "predictors.json").read_text(encoding="utf-8"))["constants"]
    target_cfg = json.loads((REPO_ROOT / "config" / "targets.json").read_text(encoding="utf-8"))["constants"]
    thresholds = load_locked_thresholds(REPO_ROOT / "config" / "thresholds.json")

    feature_names: list[str] = list(pred_cfg["allowed_hydro_met_features"]["value"])
    target_name = str(target_cfg["level_0_target_column"]["value"])
    site_to_block = build_site_to_block_map(model_cfg["spatial_blocks"]["value"])
    ridge_alphas: list[float] = [float(a) for a in model_cfg["ridge_alphas"]["value"]]
    alpha_conf = 1.0 - (float(thresholds["rq3_nominal_conformal_coverage_pct"]) / 100.0)
    seed = int(model_cfg["random_seed"]["value"])

    merged_raw: list[dict[str, Any]] = []
    input_checksums: dict[str, str] = {}
    for p in dataset_paths:
        input_checksums[str(p)] = _sha256_file(p)
        merged_raw.extend(json.loads(p.read_text(encoding="utf-8")))

    merged_rows = stitch_cross_year_lags(merged_raw)
    months = sorted({str(r["month"]) for r in merged_rows})
    last_y, last_m = (int(p) for p in months[-1].split("-"))
    last_day = calendar.monthrange(last_y, last_m)[1]
    start_date = f"{months[0]}-01"
    end_date = f"{last_y:04d}-{last_m:02d}-{last_day:02d}"

    audit = run_leakage_audit(
        rows=merged_rows,
        target_name=target_name,
        feature_names=feature_names,
        banned_features=set(target_cfg["level_0_disjoint_excluded_features"]["value"]),
        target_level=0,
        single_abs_r_max=float(pred_cfg["leakage_single_feature_abs_r_max"]["value"]),
        single_r2_max=float(pred_cfg["leakage_single_feature_r2_max"]["value"]),
        full_ols_r2_max=float(pred_cfg["leakage_full_ols_r2_max"]["value"]),
        known_provenance_checksums=set(),
        require_provenance=False,
        commit_hash=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip(),
    )
    if audit["audit_status"] != "PASS":
        raise RuntimeError(f"Merged leakage audit FAILED: {audit.get('violations')}")

    complete_rows = [
        r
        for r in merged_rows
        if r.get(target_name) is not None and all(r.get(f) is not None for f in feature_names)
    ]
    splits = spatial_block_splits(complete_rows, site_to_block)

    oof_y, oof_p = [], []
    oof_resids: list[float] = []
    chosen_alphas: list[float] = []
    for _block_id, train_rows, test_rows in splits:
        x_tr, y_tr = _extract_xy(train_rows, feature_names, target_name)
        x_te, y_te = _extract_xy(test_rows, feature_names, target_name)

        inner_splits = spatial_block_splits(train_rows, site_to_block)
        best_a = ridge_alphas[0]
        best_rmse = float("inf")
        for cand_a in ridge_alphas:
            iy, ip = [], []
            for _ib, itr, ite in inner_splits:
                ix_tr, iy_tr = _extract_xy(itr, feature_names, target_name)
                ix_te, iy_te = _extract_xy(ite, feature_names, target_name)
                pipe = Pipeline([("scaler", StandardScaler()), ("ridge", Ridge(alpha=cand_a, random_state=seed))])
                pipe.fit(ix_tr, iy_tr)
                iy.extend(iy_te)
                ip.extend(float(v) for v in pipe.predict(ix_te))
            score = compute_aggregate_metrics(iy, ip)["rmse"]
            if score < best_rmse:
                best_rmse = score
                best_a = cand_a

        chosen_alphas.append(best_a)
        pipe = Pipeline([("scaler", StandardScaler()), ("ridge", Ridge(alpha=best_a, random_state=seed))])
        pipe.fit(x_tr, y_tr)
        preds = [float(v) for v in pipe.predict(x_te)]
        oof_y.extend(y_te)
        oof_p.extend(preds)
        oof_resids.extend(abs(yt - yp) for yt, yp in zip(y_te, preds))

    spatial_metrics = compute_aggregate_metrics(oof_y, oof_p)
    half_width = conformal_quantile(oof_resids, alpha=alpha_conf)
    rq3 = evaluate_conformal_coverage(
        y_true=oof_y,
        lows=[p - half_width for p in oof_p],
        highs=[p + half_width for p in oof_p],
        nominal_pct=float(thresholds["rq3_nominal_conformal_coverage_pct"]),
        band_low=float(thresholds["rq3_coverage_band_low_pct"]),
        band_high=float(thresholds["rq3_coverage_band_high_pct"]),
    )

    # Select modal alpha for the final refit across all complete real rows.
    final_alpha = max(set(chosen_alphas), key=chosen_alphas.count)
    x_all, y_all = _extract_xy(complete_rows, feature_names, target_name)
    final_pipe = Pipeline([("scaler", StandardScaler()), ("ridge", Ridge(alpha=final_alpha, random_state=seed))])
    final_pipe.fit(x_all, y_all)

    scaler: StandardScaler = final_pipe.named_steps["scaler"]
    ridge: Ridge = final_pipe.named_steps["ridge"]
    all_preds = [float(v) for v in final_pipe.predict(x_all)]
    quartiles = empirical_quartiles(all_preds)

    # Optional true inter-annual temporal holdout (e.g. train 2021..2024, test unseen 2025/2026)
    temporal_metrics = None
    if temporal_holdout_year is not None:
        cutoff = f"{temporal_holdout_year:04d}-01"
        tr_t = [r for r in complete_rows if str(r["month"]) < cutoff]
        te_t = [r for r in complete_rows if str(r["month"]) >= cutoff]
        if tr_t and te_t:
            tx_tr, ty_tr = _extract_xy(tr_t, feature_names, target_name)
            tx_te, ty_te = _extract_xy(te_t, feature_names, target_name)
            t_pipe = Pipeline([("scaler", StandardScaler()), ("ridge", Ridge(alpha=final_alpha, random_state=seed))])
            t_pipe.fit(tx_tr, ty_tr)
            t_preds = [float(v) for v in t_pipe.predict(tx_te)]
            temporal_metrics = {
                "cutoff_month": cutoff,
                "train_n": len(tr_t),
                "test_n": len(te_t),
                **compute_aggregate_metrics(ty_te, t_preds),
            }

    # RQ4 discharge monotonicity sanity check
    dis_idx = feature_names.index("glofas_discharge_mean_lag0")
    dis_vals = [row[dis_idx] for row in x_all]
    bump_delta = (max(dis_vals) - min(dis_vals)) * 0.1
    x_bump = [list(row) for row in x_all]
    for row in x_bump:
        row[dis_idx] = min(max(dis_vals), row[dis_idx] + bump_delta)
    bumped_preds = [float(v) for v in final_pipe.predict(x_bump)]
    rq4 = evaluate_rq4_direction(
        base_preds=all_preds,
        bumped_preds=bumped_preds,
        threshold_pct=float(thresholds["rq4_direction_match_threshold_pct"]),
    )

    observed_bounds = {
        fname: [
            round(float(min(r[fname] for r in complete_rows)), 8),
            round(float(max(r[fname] for r in complete_rows)), 8),
        ]
        for fname in feature_names
    }

    bundle = {
        "format": "aquatrace_linear_json_v1",
        "primary_model": "ridge",
        "selected_alpha": final_alpha,
        "target_level": 0,
        "score_scale": str(target_cfg["level_0_score_scale"]["value"]),
        "coverage": round(float(thresholds["rq3_nominal_conformal_coverage_pct"]) / 100.0, 4),
        "feature_names": feature_names,
        "mean": {f: round(float(scaler.mean_[i]), 10) for i, f in enumerate(feature_names)},
        "scale": {f: round(float(scaler.scale_[i]), 10) for i, f in enumerate(feature_names)},
        "coef": {f: round(float(ridge.coef_[i]), 10) for i, f in enumerate(feature_names)},
        "intercept": round(float(ridge.intercept_), 10),
        "conformal_half_width": round(float(half_width), 8),
        "quartiles": quartiles,
        "observed_bounds": observed_bounds,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    merged_path = output_dir / "b6_b7_merged_dataset.json"
    merged_path.write_text(json.dumps(merged_rows, indent=2) + "\n", encoding="utf-8")

    bundle_path = output_dir / f"ridge_{model_version}.json"
    bundle_path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    bundle_sha = _sha256_file(bundle_path)

    commit_hash = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    run_record = {
        "model_version": model_version,
        "primary_served_model": "ridge",
        "selected_ridge_alpha": final_alpha,
        "colab_session": f"{colab_session} ({runtime_id})",
        "git_commit_hash": commit_hash,
        "completed_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "data_window": {"start_date": start_date, "end_date": end_date},
        "random_seed": seed,
        "total_rows": len(merged_rows),
        "complete_rows": len(complete_rows),
        "input_file_checksums": input_checksums,
        "model_artefact_path": bundle_path.name,
        "model_artefact_sha256": bundle_sha,
        "leakage_audit_status": audit["audit_status"],
        "library_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit-learn": sklearn.__version__,
            "xgboost": xgboost_version,
        },
        "metrics": {
            "spatial_cv_ridge": spatial_metrics,
            "temporal_holdout_interannual": temporal_metrics,
            "rq3_conformal_ridge": rq3,
            "rq4_direction_ridge": rq4,
        },
    }
    record_path = output_dir / "ridge_run_record.json"
    record_path.write_text(json.dumps(run_record, indent=2) + "\n", encoding="utf-8")
    return run_record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export verified pure-JSON Ridge bundle in Google Colab (DEC-013).")
    parser.add_argument("--datasets", nargs="+", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--model-version", required=True)
    parser.add_argument("--colab-session", required=True)
    parser.add_argument("--temporal-holdout-year", type=int, default=None)
    parser.add_argument("--confirm-colab-runtime", action="store_true")
    args = parser.parse_args(argv)

    rec = export_ridge_bundle(
        dataset_paths=args.datasets,
        output_dir=args.output_dir,
        model_version=args.model_version,
        colab_session=args.colab_session,
        temporal_holdout_year=args.temporal_holdout_year,
        confirm_colab=args.confirm_colab_runtime,
    )
    print(json.dumps(rec, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
