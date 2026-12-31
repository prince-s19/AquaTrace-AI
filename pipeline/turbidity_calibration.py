"""B5 local turbidity calibration interface (Stage 5).

Strict honesty rule (DEC-018, DEC-032):
- While data/field/ contains no real QC-passed in-situ turbidity records, B5 runs
  in 'provisional_uncalibrated' mode: zero fitting, held_out_error_ntu=None,
  grade_a_eligible=False, and explicit plain-English reason recorded.
- Never fits to proxy targets, literature numbers, or synthetic data.
"""

from __future__ import annotations

import csv
from datetime import date
import json
import math
from pathlib import Path
from typing import Any

REQUIRED_FIELD_COLUMNS: tuple[str, ...] = (
    "sample_id",
    "site_id",
    "sample_date",
    "turbidity_ntu",
    "method",
    "protocol_version",
    "instrument_id",
    "blank_qc_pass",
    "source",
)

MAX_MATCH_DAYS = 2  # Word blueprint v1.0 Section 10 rule


class FieldDataValidationError(ValueError):
    """Raised when in-situ field turbidity rows violate the B5 schema."""


def load_field_turbidity_records(field_dir: Path) -> list[dict[str, Any]]:
    """Load and validate real in-situ turbidity CSV records from field_dir.

    Returns [] when no CSV files exist (normal pre-field-campaign state).
    Excludes QC-failed blanks (blank_qc_pass == false) and rejects negative/NaN values.
    """
    if not field_dir.is_dir():
        return []
    csv_files = sorted(field_dir.glob("*.csv"))
    if not csv_files:
        return []

    accepted: list[dict[str, Any]] = []
    for path in csv_files:
        lines = [
            ln
            for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")
        ]
        reader = csv.DictReader(lines)
        if reader.fieldnames is None:
            raise FieldDataValidationError(f"{path.name}: missing CSV header")
        missing = [c for c in REQUIRED_FIELD_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise FieldDataValidationError(f"{path.name}: missing column(s): {missing}")

        for idx, row in enumerate(reader, start=2):
            prefix = f"{path.name}: row {idx}"
            try:
                sample_dt = date.fromisoformat((row["sample_date"] or "").strip())
            except ValueError as exc:
                raise FieldDataValidationError(
                    f"{prefix}: invalid ISO sample_date '{row['sample_date']}'"
                ) from exc

            try:
                ntu = float((row["turbidity_ntu"] or "").strip())
            except ValueError as exc:
                raise FieldDataValidationError(
                    f"{prefix}: invalid turbidity_ntu '{row['turbidity_ntu']}'"
                ) from exc
            if not math.isfinite(ntu) or ntu < 0.0:
                raise FieldDataValidationError(
                    f"{prefix}: turbidity_ntu must be finite and >= 0 (got {ntu})"
                )

            qc_raw = (row["blank_qc_pass"] or "").strip().lower()
            if qc_raw not in ("true", "false"):
                raise FieldDataValidationError(
                    f"{prefix}: blank_qc_pass must be 'true' or 'false'"
                )
            if qc_raw == "false":
                continue  # Exclude QC-failed blank honestly

            if not (row["source"] or "").strip():
                raise FieldDataValidationError(f"{prefix}: missing required 'source'")

            accepted.append(
                {
                    "sample_id": row["sample_id"].strip(),
                    "site_id": row["site_id"].strip(),
                    "sample_date": sample_dt,
                    "turbidity_ntu": ntu,
                    "method": row["method"].strip(),
                    "protocol_version": row["protocol_version"].strip(),
                    "instrument_id": row["instrument_id"].strip(),
                    "source": row["source"].strip(),
                }
            )
    return accepted


def match_field_to_scenes(
    field_records: list[dict[str, Any]],
    scene_dates_by_site: dict[str, list[date]],
    *,
    max_days: int = MAX_MATCH_DAYS,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Match QC-passed field samples to the nearest cloud-free scene within +/-max_days."""
    matched: list[dict[str, Any]] = []
    unmatched: list[dict[str, Any]] = []

    for rec in field_records:
        candidates = scene_dates_by_site.get(rec["site_id"], [])
        if not candidates:
            unmatched.append({**rec, "unmatched_reason": "no_cloud_free_scene_for_site"})
            continue

        nearest = min(candidates, key=lambda d: abs((d - rec["sample_date"]).days))
        delta = abs((nearest - rec["sample_date"]).days)
        if delta <= max_days:
            matched.append({**rec, "matched_scene_date": nearest.isoformat(), "day_offset": delta})
        else:
            unmatched.append(
                {
                    **rec,
                    "nearest_scene_date": nearest.isoformat(),
                    "day_offset": delta,
                    "unmatched_reason": f"nearest_scene_exceeds_{max_days}_days",
                }
            )
    return matched, unmatched


def build_calibration_report(
    field_records: list[dict[str, Any]],
    scene_dates_by_site: dict[str, list[date]],
) -> dict[str, Any]:
    """Build Stage 5 calibration status report.

    When zero matched field records exist, returns provisional_uncalibrated with
    null error metrics and grade_a_eligible=False. Local nonlinear fitting runs
    in Google Colab only once real field records exist (DEC-013).
    """
    matched, unmatched = match_field_to_scenes(field_records, scene_dates_by_site)
    if not matched:
        return {
            "calibration_status": "provisional_uncalibrated",
            "calibration_version": "none_pending_field_data",
            "reference_form": "Nechad, Ruddick & Park (2010), RSE 114(4):854-866 (DOI: 10.1016/j.rse.2009.11.022)",
            "qc_passed_field_samples": len(field_records),
            "matched_field_samples": 0,
            "unmatched_field_samples": len(unmatched),
            "held_out_error_ntu": None,
            "uncalibrated_baseline_error_ntu": None,
            "grade_a_eligible": False,
            "plain_english_reason": (
                "No matched in-situ field turbidity measurements yet; using raw "
                "uncalibrated Sentinel-2 turbidity index only (not eligible for Grade A)."
            ),
        }

    return {
        "calibration_status": "ready_for_colab_calibration",
        "calibration_version": "pending_colab_fit",
        "reference_form": "Nechad, Ruddick & Park (2010), RSE 114(4):854-866 (DOI: 10.1016/j.rse.2009.11.022)",
        "qc_passed_field_samples": len(field_records),
        "matched_field_samples": len(matched),
        "unmatched_field_samples": len(unmatched),
        "held_out_error_ntu": None,
        "uncalibrated_baseline_error_ntu": None,
        "grade_a_eligible": False,
        "plain_english_reason": (
            "Matched in-situ turbidity samples present; run local Nechad-form fitting "
            "in Google Colab (DEC-013) and report held-out error before claiming Grade A."
        ),
    }


def write_calibration_report(report: dict[str, Any], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return out_path
