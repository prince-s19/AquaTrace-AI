"""True 1-month incremental scoring & release-merge helper (DEC-013, DEC-018, DEC-066).

Scores ONLY a single newly completed month using a verified frozen pure-JSON Ridge
model (`service.model_loader.LoadedLinearModel`), merges those rows into the active
release bundle without mutating historical months, and promotes strictly through the
hard-blocking Stage 11 release gate (`pipeline.release_bundle.promote_release`).

Zero training calls (`.fit()`), zero RNG, zero synthetic defaults.
"""

from __future__ import annotations

from datetime import date
import json
import math
from pathlib import Path
from typing import Any

from pipeline.release_bundle import build_release_bundle, promote_release
from service.model_loader import LoadedLinearModel

DEFAULT_HIGH_CLOUD_LOSS_FRAC = 0.70
DEFAULT_GLOFAS_DOWNGRADE_KM = 30.0


def previous_completed_month(today_utc: date) -> str:
    """Return YYYY-MM for the single calendar month immediately preceding today_utc."""
    if today_utc.month == 1:
        return f"{today_utc.year - 1:04d}-12"
    return f"{today_utc.year:04d}-{today_utc.month - 1:02d}"


def _derive_evidence_grade(
    *,
    outside_bounds: bool,
    cloud_fraction: float | None,
    distance_to_cell_km: float | None,
    high_cloud_loss_frac: float = DEFAULT_HIGH_CLOUD_LOSS_FRAC,
    glofas_downgrade_km: float = DEFAULT_GLOFAS_DOWNGRADE_KM,
) -> tuple[str, str]:
    """Assign honest A/B/C Level 0 evidence grade (Grade A reserved for field calibration)."""
    reasons: list[str] = []
    if outside_bounds:
        reasons.append("input outside training feature range")
    if cloud_fraction is not None and cloud_fraction > high_cloud_loss_frac:
        reasons.append(f"high cloud loss ({round(cloud_fraction * 100)}%)")
    if distance_to_cell_km is not None and distance_to_cell_km > glofas_downgrade_km:
        reasons.append(f"GloFAS cell {round(distance_to_cell_km, 1)} km from site")
    if reasons:
        return (
            "C",
            "Evidence downgraded: " + "; ".join(reasons) + " (no in-situ calibration yet).",
        )
    return (
        "B",
        "Satellite and GloFAS discharge inputs only (no in-situ field calibration yet).",
    )


def score_month_rows(
    *,
    model: LoadedLinearModel,
    month_rows: list[dict[str, Any]],
    target_month: str,
) -> list[dict[str, Any]]:
    """Score prepared single-month site rows with the frozen verified Ridge JSON model."""
    predictions: list[dict[str, Any]] = []
    hw = float(model.conformal_half_width)

    for row in month_rows:
        row_month = str(row.get("month") or row.get("date") or "")
        if row_month != target_month:
            raise ValueError(
                f"Incremental month mismatch: expected '{target_month}', got '{row_month}' "
                f"for site '{row.get('site_id')}'."
            )

        raw_vals = [row.get(f) for f in model.feature_names]
        complete = all(
            v is not None and not isinstance(v, bool) and math.isfinite(float(v))
            for v in raw_vals
        )

        outside_bounds = False
        score: float | None = None
        interval_low: float | None = None
        interval_high: float | None = None
        attribution: list[dict[str, Any]] = []

        if complete:
            features = {f: float(v) for f, v in zip(model.feature_names, raw_vals)}
            for fname, fval in features.items():
                lo, hi = model.observed_bounds[fname]
                if fval < lo or fval > hi:
                    outside_bounds = True
            raw_pred, contribs = model.predict_and_explain(features)
            score = round(max(0.0, raw_pred), 6)
            interval_low = round(max(0.0, score - hw), 6)
            interval_high = round(score + hw, 6)
            contribs_sorted = sorted(contribs, key=lambda kv: abs(kv[1]), reverse=True)
            attribution = [
                {"feature": fname, "contribution": round(cval, 6)}
                for fname, cval in contribs_sorted[:5]
            ]

        valid_frac_raw = row.get("valid_pixel_fraction")
        cloud_frac: float | None = None
        if valid_frac_raw is not None and not isinstance(valid_frac_raw, bool):
            vf = float(valid_frac_raw)
            if math.isfinite(vf):
                cloud_frac = round(max(0.0, min(1.0, 1.0 - vf)), 4)
        elif row.get("cloud_fraction") is not None and not isinstance(row.get("cloud_fraction"), bool):
            cf = float(row["cloud_fraction"])
            if math.isfinite(cf):
                cloud_frac = round(max(0.0, min(1.0, cf)), 4)

        dist_raw = row.get("distance_to_cell_km")
        dist_km = float(dist_raw) if (dist_raw is not None and not isinstance(dist_raw, bool)) else None

        grade, reason = _derive_evidence_grade(
            outside_bounds=outside_bounds,
            cloud_fraction=cloud_frac,
            distance_to_cell_km=dist_km,
        )

        predictions.append(
            {
                "site_id": str(row["site_id"]),
                "date": target_month,
                "score": score,
                "interval_low": interval_low,
                "interval_high": interval_high,
                "coverage": float(model.coverage),
                "evidence_grade": grade,
                "evidence_reason": reason,
                "target_level": model.target_level,
                "scene_count": int(row.get("scene_count") or 0),
                "cloud_fraction": cloud_frac,
                "discharge_source": str(row.get("discharge_source") or "glofas_ewds_v4_0"),
                "discharge_age_days": row.get("discharge_age_days"),
                "model_version": model.model_version,
                "attribution": attribution,
                "source_checksums": dict(row.get("source_checksums") or {}),
            }
        )

    predictions.sort(key=lambda r: r["site_id"])
    return predictions


def merge_and_promote_month(
    *,
    release_dir: Path,
    model: LoadedLinearModel,
    run_record: dict[str, Any],
    month_rows: list[dict[str, Any]],
    target_month: str,
    sites: list[dict[str, str]],
    release_config: dict[str, Any],
    git_commit_hash: str,
    new_release_version: str | None = None,
    run_repo_static_guards: bool = True,
) -> dict[str, Any]:
    """Merge a single scored month into the active release and promote strictly on PASS."""
    pointer_path = release_dir / "current.json"
    if not pointer_path.is_file():
        raise FileNotFoundError(f"Missing release pointer: {pointer_path}")
    pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    active_results_path = release_dir / pointer["results_path"]
    active_results = json.loads(active_results_path.read_text(encoding="utf-8"))

    existing_records = [
        r for r in active_results.get("records", []) if str(r.get("date")) != target_month
    ]
    new_month_preds = score_month_rows(
        model=model,
        month_rows=month_rows,
        target_month=target_month,
    )
    if not new_month_preds:
        raise ValueError(f"No site rows supplied for target month '{target_month}'.")

    # Preserve every historical record intact and append the single new month.
    merged_preds: list[dict[str, Any]] = list(existing_records) + new_month_preds
    merged_preds.sort(key=lambda r: (str(r["site_id"]), str(r["date"])))

    base_ver = str(pointer["active_release_version"])
    base_prefix = base_ver.split("-m", 1)[0]
    month_slug = target_month.replace("-", "")
    version_out = new_release_version or f"{base_prefix}-m{month_slug}"

    results_doc, geojson = build_release_bundle(
        predictions=merged_preds,
        sites=sites,
        release_version=version_out,
        git_commit_hash=git_commit_hash,
        release_config=release_config,
        quartiles=model.quartiles,
    )
    months_all = sorted({str(r["date"]) for r in merged_preds})
    results_doc["category_note"] = (
        f"Relative screening bands across {months_all[0]} to {months_all[-1]} "
        f"Bay of Bengal dataset (not legal or health thresholds)."
    )

    audit_stub = {
        "audit_status": str(run_record.get("leakage_audit_status", "FAIL")),
        "violation_count": 0 if run_record.get("leakage_audit_status") == "PASS" else 1,
    }
    promo = promote_release(
        release_dir=release_dir,
        results_doc=results_doc,
        geojson=geojson,
        audit_report=audit_stub,
        run_record=run_record,
        release_config=release_config,
        run_repo_static_guards=run_repo_static_guards,
    )
    return {
        "target_month": target_month,
        "new_rows_scored": sum(1 for r in new_month_preds if r["score"] is not None),
        "new_rows_total": len(new_month_preds),
        "historical_rows_preserved": len(existing_records),
        "candidate_release_version": version_out,
        **promo,
    }
