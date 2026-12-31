"""B5 turbidity calibration tests (FIXTURE, NOT DATA — DEC-018, DEC-032)."""

from __future__ import annotations

from datetime import date
from pathlib import Path
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.turbidity_calibration import (
    FieldDataValidationError,
    build_calibration_report,
    load_field_turbidity_records,
    match_field_to_scenes,
)


def test_real_empty_field_dir_produces_provisional_uncalibrated_report() -> None:
    records = load_field_turbidity_records(REPO_ROOT / "data" / "field")
    assert records == []
    report = build_calibration_report(records, {})
    assert report["calibration_status"] == "provisional_uncalibrated"
    assert report["matched_field_samples"] == 0
    assert report["held_out_error_ntu"] is None
    assert report["grade_a_eligible"] is False
    assert "uncalibrated" in report["plain_english_reason"].lower()


def test_blank_qc_exclusion_and_negative_turbidity_rejection(tmp_path: Path) -> None:
    # FIXTURE, NOT DATA: QC-failed blank must be skipped
    good_csv = tmp_path / "FIXTURE_NOT_DATA_field.csv"
    good_csv.write_text(
        "# FIXTURE, NOT DATA\n"
        "sample_id,site_id,sample_date,turbidity_ntu,method,protocol_version,instrument_id,blank_qc_pass,source\n"
        "f1,fixture_site,2025-03-10,18.5,nephelometric,v1,meter_1,true,FIXTURE\n"
        "f2,fixture_site,2025-03-12,22.0,nephelometric,v1,meter_1,false,FIXTURE\n",
        encoding="utf-8",
    )
    loaded = load_field_turbidity_records(tmp_path)
    assert len(loaded) == 1
    assert loaded[0]["sample_id"] == "f1"

    # FIXTURE, NOT DATA: negative turbidity rejected
    bad_dir = tmp_path / "bad"
    bad_dir.mkdir()
    (bad_dir / "FIXTURE_NOT_DATA_negative.csv").write_text(
        "# FIXTURE, NOT DATA\n"
        "sample_id,site_id,sample_date,turbidity_ntu,method,protocol_version,instrument_id,blank_qc_pass,source\n"
        "f_neg,fixture_site,2025-03-10,-4.0,nephelometric,v1,meter_1,true,FIXTURE\n",
        encoding="utf-8",
    )
    with pytest.raises(FieldDataValidationError, match=">= 0"):
        load_field_turbidity_records(bad_dir)


def test_two_day_scene_match_rule_and_unmatched_flag() -> None:
    # FIXTURE, NOT DATA
    samples = [
        {"sample_id": "s_ok", "site_id": "site_a", "sample_date": date(2025, 3, 10), "turbidity_ntu": 12.0},
        {"sample_id": "s_far", "site_id": "site_a", "sample_date": date(2025, 3, 20), "turbidity_ntu": 15.0},
    ]
    matched, unmatched = match_field_to_scenes(samples, {"site_a": [date(2025, 3, 12)]})
    assert [m["sample_id"] for m in matched] == ["s_ok"]
    assert matched[0]["day_offset"] == 2
    assert [u["sample_id"] for u in unmatched] == ["s_far"]
    assert unmatched[0]["unmatched_reason"] == "nearest_scene_exceeds_2_days"
