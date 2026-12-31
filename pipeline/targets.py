"""Pipeline Stage 8: three-level target ladder builder and saturation checker (stdlib only).

Levels (Blueprint v2.0 Section 8; DEC-034 Option A):
- Level 0 (level_0_proxy): uncalibrated Sentinel-2 turbidity_index (disjoint from hydro-met X).
- Level 1 (level_1_field_turbidity): QC-passed in-situ turbidity (NTU) from data/field/.
- Level 2 (level_2_lab_microplastic): QC-passed lab microplastic concentration (particles/m^3).

Never promotes a row to Level 1 or Level 2 without real blank-QC-passed field data.
Never substitutes 0.0 for missing target values.
"""

from __future__ import annotations

import math
from typing import Any

LEVEL_TAGS = {
    0: "level_0_proxy",
    1: "level_1_field_turbidity",
    2: "level_2_lab_microplastic",
}

DEFAULT_EXCLUDED_OPTICAL_AND_PROTOTYPE = (
    "b04",
    "b04_b03_ratio",
    "ndvi",
    "ndwi",
    "turbidity_index",
    "chlorophyll_index",
    "water_turbidity_score",
    "transport_potential",
    "monsoon_intensity",
    "risk_score",
    "microplastic_risk_score",
)


def _clean_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    f = float(val)
    if math.isnan(f) or math.isinf(f):
        return None
    return f


def _qc_passed_field_row(rec: dict[str, Any]) -> bool:
    if rec.get("blank_qc_pass") is not True:
        return False
    val = _clean_float(rec.get("value"))
    if val is None or val < 0.0:
        return False
    return True


def check_target_saturation(
    values: list[float | None],
    *,
    explicit_max_bound: float | None = None,
    explicit_min_bound: float | None = None,
    warning_pct: float = 10.0,
) -> dict[str, Any]:
    """Check whether too many non-null target values pile up at min/max bounds."""
    non_null = [v for v in values if v is not None]
    if not non_null:
        return {
            "non_null_count": 0,
            "min_value": None,
            "max_value": None,
            "at_min_count": 0,
            "at_max_count": 0,
            "at_min_pct": 0.0,
            "at_max_pct": 0.0,
            "saturation_warning": False,
            "plain_english_note": "No non-null target values available to check saturation.",
        }

    lo = explicit_min_bound if explicit_min_bound is not None else min(non_null)
    hi = explicit_max_bound if explicit_max_bound is not None else max(non_null)
    at_min = sum(1 for v in non_null if v == lo)
    at_max = sum(1 for v in non_null if v == hi)
    at_min_pct = round((at_min / len(non_null)) * 100.0, 2)
    at_max_pct = round((at_max / len(non_null)) * 100.0, 2)
    warn = (at_max_pct > warning_pct) or (at_min_pct > warning_pct)
    note = (
        f"Saturation WARNING: {at_max}/{len(non_null)} ({at_max_pct}%) at max bound {hi}, "
        f"{at_min}/{len(non_null)} ({at_min_pct}%) at min bound {lo} (cutoff {warning_pct}%)."
        if warn
        else f"Target spread OK: {at_max_pct}% at max bound {hi}, {at_min_pct}% at min bound {lo}."
    )
    return {
        "non_null_count": len(non_null),
        "min_value": min(non_null),
        "max_value": max(non_null),
        "at_min_count": at_min,
        "at_max_count": at_max,
        "at_min_pct": at_min_pct,
        "at_max_pct": at_max_pct,
        "saturation_warning": warn,
        "plain_english_note": note,
    }


def build_target_table(
    *,
    predictor_rows: list[dict[str, Any]],
    level_0_column: str = "turbidity_index",
    field_records: list[dict[str, Any]] | None = None,
    excluded_features: tuple[str, ...] = DEFAULT_EXCLUDED_OPTICAL_AND_PROTOTYPE,
    saturation_warning_pct: float = 10.0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build Stage 8 target rows and summary diagnostics across Levels 0, 1, and 2."""
    # Index highest QC-passed field level per (site_id, month).
    field_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    rejected_field_records = 0
    for rec in field_records or []:
        level = int(rec.get("target_level", -1))
        if level not in (1, 2) or not _qc_passed_field_row(rec):
            rejected_field_records += 1
            continue
        key = (str(rec["site_id"]), str(rec["month"]))
        existing = field_by_key.get(key)
        if existing is None or level > int(existing["target_level"]):
            field_by_key[key] = rec

    target_rows: list[dict[str, Any]] = []
    counts_by_level = {0: 0, 1: 0, 2: 0}
    null_count = 0

    for row in predictor_rows:
        site_id = str(row["site_id"])
        month = str(row["month"])
        key = (site_id, month)
        checksums = dict(row.get("source_checksums") or {})
        field_rec = field_by_key.get(key)

        if field_rec is not None:
            level = int(field_rec["target_level"])
            val = float(field_rec["value"])
            unit = "NTU" if level == 1 else "particles_per_m3"
            scale_note = (
                "In-situ QC-passed turbidity measurement (proxy, not microplastic count)."
                if level == 1
                else "QC-passed laboratory microplastic concentration (blank_qc_pass=true)."
            )
            source = str(field_rec.get("source", "data/field"))
            if field_rec.get("source_checksum"):
                checksums[f"field_level_{level}"] = str(field_rec["source_checksum"])
            missing_reason = None
        else:
            level = 0
            val = _clean_float(row.get(level_0_column))
            unit = "uncalibrated_reflectance_index"
            scale_note = (
                "Relative optical proxy screening target only; NOT a microplastic particle count or concentration."
            )
            source = "sentinel2_l2a_b4_uncalibrated"
            missing_reason = (
                None
                if val is not None
                else str((row.get("missing_reason") or {}).get(level_0_column, "no_valid_sentinel2_composite"))
            )

        counts_by_level[level] += 1
        if val is None:
            null_count += 1

        target_rows.append(
            {
                "site_id": site_id,
                "month": month,
                "target_value": val,
                "target_level": level,
                "target_tag": LEVEL_TAGS[level],
                "target_unit": unit,
                "target_scale_note": scale_note,
                "source": source,
                "source_checksums": checksums,
                "missing_reason": missing_reason,
                "disjoint_excluded_features": list(excluded_features),
            }
        )

    sat = check_target_saturation(
        [r["target_value"] for r in target_rows],
        warning_pct=saturation_warning_pct,
    )
    # Tag per-row boundary flags for downstream tables.
    for r in target_rows:
        tv = r["target_value"]
        r["at_min_bound"] = tv is not None and sat["min_value"] is not None and tv == sat["min_value"]
        r["at_max_bound"] = tv is not None and sat["max_value"] is not None and tv == sat["max_value"]

    summary = {
        "total_rows": len(target_rows),
        "null_target_rows": null_count,
        "counts_by_level": {
            "level_0_proxy": counts_by_level[0],
            "level_1_field_turbidity": counts_by_level[1],
            "level_2_lab_microplastic": counts_by_level[2],
        },
        "rejected_field_records": rejected_field_records,
        "saturation": sat,
    }
    return target_rows, summary
