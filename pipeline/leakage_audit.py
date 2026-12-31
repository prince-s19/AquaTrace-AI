"""Pipeline Stage 7: hard blocking feature & target-leakage audit gate (stdlib only).

Enforces AGENT.md Section 3 Rule 4 and DEC-020 (leakage_audit_failures = 0).
Directly blocks prototype faults recorded in docs/prototype-audit.md Section 2.1:
1. Target column or banned target-lineage helper columns present in X.
2. Constant / zero-variance predictors.
3. Missing or unverified provenance SHA256 checksums on populated predictor rows.
4. Any single feature reconstructing the target (Pearson |r|, Spearman |rho|, or R^2).
5. Full-X OLS deterministically reconstructing the target (R^2 >= threshold).
"""

from __future__ import annotations

import math
from typing import Any


def _clean_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    f = float(val)
    if math.isnan(f) or math.isinf(f):
        return None
    return f


def _ranks_average_ties(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(values):
        j = i
        while j + 1 < len(values) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_rank
        i = j + 1
    return ranks


def pearson_r(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    if n < 3:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx == 0.0 or syy == 0.0:
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return sxy / math.sqrt(sxx * syy)


def spearman_rho(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3:
        return None
    return pearson_r(_ranks_average_ties(xs), _ranks_average_ties(ys))


def ols_r2(x_rows: list[list[float]], ys: list[float]) -> float | None:
    """Compute in-sample OLS R^2 with intercept strictly for leakage probing.

    Uses modified Gram-Schmidt orthonormalization over [1, X] so collinear
    predictors never hide a deterministic reconstruction (e.g. X1 and X2 = 2*X1 + c).
    """
    n = len(ys)
    if n < 3 or not x_rows:
        return None
    p = len(x_rows[0])
    if n < p + 2:
        return None

    my = sum(ys) / n
    sst = sum((y - my) ** 2 for y in ys)
    if sst == 0.0:
        return None

    # Build orthonormal basis Q for the column space of [1, X] via MGS.
    cols: list[list[float]] = [[1.0] * n] + [[row[j] for row in x_rows] for j in range(p)]
    basis: list[list[float]] = []
    for col in cols:
        v = col[:]
        for q in basis:
            dot = sum(a * b for a, b in zip(v, q))
            v = [a - dot * b for a, b in zip(v, q)]
        norm = math.sqrt(sum(a * a for a in v))
        if norm > 1e-10:
            basis.append([a / norm for a in v])

    if not basis:
        return None

    # Project y onto span(Q); SSE = ||y - yhat||^2.
    y_hat = [0.0] * n
    for q in basis:
        coeff = sum(yv * qv for yv, qv in zip(ys, q))
        for i in range(n):
            y_hat[i] += coeff * q[i]
    sse = sum((yv - yh) ** 2 for yv, yh in zip(ys, y_hat))
    return 1.0 - (sse / sst)


def run_leakage_audit(
    *,
    rows: list[dict[str, Any]],
    target_name: str,
    feature_names: list[str],
    banned_features: set[str] | list[str] | None = None,
    target_level: int = 0,
    single_abs_r_max: float = 0.98,
    single_r2_max: float = 0.95,
    full_ols_r2_max: float = 0.99,
    known_provenance_checksums: set[str] | None = None,
    require_provenance: bool = True,
    commit_hash: str = "unknown",
) -> dict[str, Any]:
    """Run Stage 7 leakage audit gate and return structured PASS/FAIL report."""
    violations: list[dict[str, Any]] = []
    banned = set(banned_features or ())
    seen_checksums: set[str] = set()

    # Check 1: target name or explicit target-lineage ban
    for feat in feature_names:
        if feat == target_name or feat in banned:
            violations.append(
                {
                    "check": "banned_or_target_feature",
                    "feature": feat,
                    "detail": (
                        f"Feature '{feat}' matches target or banned target-lineage column."
                    ),
                }
            )

    # Check 2 & 3: constant predictor and provenance completeness
    for feat in feature_names:
        vals = [_clean_float(r.get(feat)) for r in rows]
        non_null = [v for v in vals if v is not None]
        if len(non_null) >= 2 and len(set(non_null)) <= 1:
            violations.append(
                {
                    "check": "constant_predictor",
                    "feature": feat,
                    "detail": (
                        f"Feature '{feat}' is constant ({non_null[0]}) across {len(non_null)} rows."
                    ),
                }
            )

    if require_provenance:
        for idx, row in enumerate(rows):
            has_data = any(_clean_float(row.get(feat)) is not None for feat in feature_names)
            if not has_data:
                continue
            checksums = row.get("source_checksums")
            if not isinstance(checksums, dict) or not checksums:
                violations.append(
                    {
                        "check": "missing_provenance",
                        "feature": None,
                        "detail": (
                            f"Row {idx} ({row.get('site_id')}, {row.get('month')}) has non-null "
                            "predictors without source_checksums."
                        ),
                    }
                )
                continue
            for src_key, sha in checksums.items():
                sha_str = str(sha)
                seen_checksums.add(sha_str)
                if (
                    known_provenance_checksums is not None
                    and sha_str not in known_provenance_checksums
                ):
                    violations.append(
                        {
                            "check": "unverified_provenance_checksum",
                            "feature": src_key,
                            "detail": (
                                f"Row {idx} references checksum '{sha_str}' not present in "
                                "verified B3 provenance records."
                            ),
                        }
                    )

    # Check 4: single-feature reconstruction probe
    for feat in feature_names:
        if feat == target_name or feat in banned:
            continue
        xs: list[float] = []
        ys: list[float] = []
        for row in rows:
            xv = _clean_float(row.get(feat))
            yv = _clean_float(row.get(target_name))
            if xv is not None and yv is not None:
                xs.append(xv)
                ys.append(yv)
        if len(xs) < 3:
            continue
        pr = pearson_r(xs, ys)
        sr = spearman_rho(xs, ys)
        r2_single = (pr * pr) if pr is not None else None
        if (
            (pr is not None and abs(pr) >= single_abs_r_max)
            or (sr is not None and abs(sr) >= single_abs_r_max)
            or (r2_single is not None and r2_single >= single_r2_max)
        ):
            violations.append(
                {
                    "check": "single_feature_reconstruction",
                    "feature": feat,
                    "detail": (
                        f"Feature '{feat}' reconstructs '{target_name}' "
                        f"(pearson_r={None if pr is None else round(pr, 4)}, "
                        f"spearman_rho={None if sr is None else round(sr, 4)}, "
                        f"r2={None if r2_single is None else round(r2_single, 4)})."
                    ),
                }
            )

    # Check 5: full-X OLS deterministic reconstruction probe
    allowed_for_ols = [f for f in feature_names if f != target_name and f not in banned]
    complete_x: list[list[float]] = []
    complete_y: list[float] = []
    if allowed_for_ols:
        for row in rows:
            yv = _clean_float(row.get(target_name))
            if yv is None:
                continue
            x_vals = [_clean_float(row.get(f)) for f in allowed_for_ols]
            if all(v is not None for v in x_vals):
                complete_x.append([float(v) for v in x_vals if v is not None])
                complete_y.append(yv)
    full_r2 = ols_r2(complete_x, complete_y)
    if full_r2 is not None and full_r2 >= full_ols_r2_max:
        violations.append(
            {
                "check": "full_ols_deterministic_echo",
                "feature": "__all__",
                "detail": (
                    f"Predictor set deterministically reconstructs '{target_name}' "
                    f"(OLS R^2={round(full_r2, 5)} >= {full_ols_r2_max})."
                ),
            }
        )

    status = "PASS" if not violations else "FAIL"
    return {
        "audit_status": status,
        "violation_count": len(violations),
        "violations": violations,
        "checked_features": list(feature_names),
        "target_name": target_name,
        "target_level": target_level,
        "row_count": len(rows),
        "complete_case_count": len(complete_y),
        "full_ols_r2_probe": None if full_r2 is None else round(full_r2, 6),
        "commit_hash": commit_hash,
        "input_checksums": sorted(seen_checksums),
        "plain_english_summary": (
            "Leakage audit passed: no banned target lineage, constant placeholders, missing provenance, "
            "or deterministic target reconstruction found."
            if status == "PASS"
            else f"Leakage audit FAILED with {len(violations)} blocking violation(s). Training and release are blocked."
        ),
    }
