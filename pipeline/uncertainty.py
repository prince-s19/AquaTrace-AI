"""Pipeline Stage 10 helpers: conformal intervals, RQ4, evidence grades, and attributions.

Pure Python 3.12 stdlib, ZERO model fitting calls (DEC-013), ZERO RNGs (DEC-018).
"""

from __future__ import annotations

import math
from typing import Any

NON_CAUSAL_ATTRIBUTION_NOTE = (
    "Attributions describe how the model weighs inputs, not causal proof of pollution."
)


def conformal_quantile(abs_residuals: list[float], *, alpha: float = 0.10) -> float:
    """Exact finite-sample split/cross-conformal quantile ceil((n+1)*(1-alpha))/n."""
    if not abs_residuals:
        raise ValueError("abs_residuals must be non-empty")
    if not (0.0 < alpha < 1.0):
        raise ValueError(f"alpha must be in (0, 1), got {alpha}")
    vals = sorted(float(r) for r in abs_residuals)
    if any(not math.isfinite(v) or v < 0.0 for v in vals):
        raise ValueError("abs_residuals must be finite and non-negative")
    n = len(vals)
    k = math.ceil((n + 1) * (1.0 - alpha))
    idx = min(k - 1, n - 1)
    return vals[idx]


def evaluate_conformal_coverage(
    y_true: list[float],
    lows: list[float],
    highs: list[float],
    *,
    nominal_coverage_pct: float = 90.0,
    low_band_pct: float = 85.0,
    high_band_pct: float = 95.0,
) -> dict[str, Any]:
    """Evaluate empirical conformal interval coverage and mean width on held-out points."""
    if not (len(y_true) == len(lows) == len(highs)) or not y_true:
        return {
            "n": 0,
            "nominal_coverage_pct": nominal_coverage_pct,
            "empirical_coverage_pct": None,
            "mean_width": None,
            "target_band_pct": [low_band_pct, high_band_pct],
            "status": "no_held_out_points",
        }
    n = len(y_true)
    covered = sum(1 for y, lo, hi in zip(y_true, lows, highs) if lo <= y <= hi)
    cov_pct = round((covered / n) * 100.0, 2)
    mean_width = round(sum(hi - lo for lo, hi in zip(lows, highs)) / n, 6)
    meets = low_band_pct <= cov_pct <= high_band_pct
    return {
        "n": n,
        "covered_count": covered,
        "nominal_coverage_pct": nominal_coverage_pct,
        "empirical_coverage_pct": cov_pct,
        "mean_width": mean_width,
        "target_band_pct": [low_band_pct, high_band_pct],
        "status": "meets_band" if meets else "outside_band",
    }


def evaluate_rq4_direction(
    base_preds: list[float],
    perturbed_preds: list[float],
    *,
    threshold_pct: float = 90.0,
) -> dict[str, Any]:
    """Check share of site-scenario pairs where higher discharge increases predicted score."""
    if len(base_preds) != len(perturbed_preds) or not base_preds:
        return {
            "n_pairs": 0,
            "increased_count": 0,
            "direction_match_pct": None,
            "threshold_pct": threshold_pct,
            "status": "no_pairs",
        }
    n = len(base_preds)
    increased = sum(1 for b, p in zip(base_preds, perturbed_preds) if p > b)
    pct = round((increased / n) * 100.0, 2)
    return {
        "n_pairs": n,
        "increased_count": increased,
        "direction_match_pct": pct,
        "threshold_pct": threshold_pct,
        "status": "meets_reference" if pct >= threshold_pct else "below_reference",
        "note": "Directional sanity check only, not causal proof (DEC-020).",
    }


def compute_evidence_grade(
    *,
    target_level: int,
    is_extrapolated: bool = False,
    cloud_loss_pct: float = 0.0,
    has_gauge: bool = False,
    distance_to_cell_km: float | None = None,
    cloud_loss_threshold_pct: float = 50.0,
    distance_threshold_km: float = 15.0,
) -> tuple[str, str]:
    """Compute evidence grade (A, B, or C) and mandatory plain-English reason (DEC-021, DEC-026)."""
    if target_level in (1, 2) and not is_extrapolated:
        return (
            "A",
            "Calibrated against quality-controlled in-situ field measurements.",
        )

    reasons: list[str] = []
    if is_extrapolated:
        reasons.append("outside training feature range")
    if cloud_loss_pct > cloud_loss_threshold_pct:
        reasons.append(f"high cloud loss ({cloud_loss_pct:.0f}% missing months > {cloud_loss_threshold_pct:.0f}%)")
    if (not has_gauge) and (distance_to_cell_km is None or distance_to_cell_km > distance_threshold_km):
        dist_txt = "unknown" if distance_to_cell_km is None else f"{distance_to_cell_km:.1f} km"
        reasons.append(f"no river gauge check and GloFAS cell {dist_txt} away (> {distance_threshold_km:.0f} km)")

    if reasons:
        return (
            "C",
            "Downgraded from B to C: " + "; ".join(reasons) + ".",
        )
    return (
        "B",
        "Satellite and GloFAS discharge inputs only (no in-situ field calibration yet).",
    )


def validate_attribution_record(
    attribution: list[dict[str, Any]],
    *,
    attribution_note: str,
    prediction: float | None = None,
    intercept: float | None = None,
    sum_tol: float = 1e-4,
) -> list[str]:
    """Validate attribution structure, mandatory non-causal note, and optional linear sum."""
    errors: list[str] = []
    if not isinstance(attribution, list) or not attribution:
        return ["attribution must be a non-empty list of {feature, contribution} objects"]
    if not isinstance(attribution_note, str) or "not causal" not in attribution_note.lower():
        errors.append("attribution_note must explicitly state attributions are not causal proof")
    total = 0.0
    for item in attribution:
        if not isinstance(item, dict) or "feature" not in item or "contribution" not in item:
            errors.append("each attribution entry must contain 'feature' and 'contribution'")
            continue
        val = float(item["contribution"])
        if not math.isfinite(val):
            errors.append(f"non-finite contribution for '{item['feature']}'")
        total += val
    if prediction is not None and intercept is not None:
        if abs((intercept + total) - prediction) > sum_tol:
            errors.append(
                f"attribution sum + intercept ({intercept + total:.6f}) differs from prediction ({prediction:.6f})"
            )
    return errors


def empirical_quartiles(values: list[float]) -> dict[str, float]:
    """Compute sorted linear-interpolated p25, p50, p75 quartiles for relative B10 bands."""
    clean = sorted(float(v) for v in values if math.isfinite(v))
    if len(clean) < 4:
        raise ValueError("Need at least 4 finite values to compute empirical quartiles")

    def _pct(p: float) -> float:
        pos = (len(clean) - 1) * p
        lo = int(math.floor(pos))
        hi = int(math.ceil(pos))
        if lo == hi:
            return clean[lo]
        return clean[lo] + (clean[hi] - clean[lo]) * (pos - lo)

    return {
        "p25": round(_pct(0.25), 6),
        "p50": round(_pct(0.50), 6),
        "p75": round(_pct(0.75), 6),
    }
