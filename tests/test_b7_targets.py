"""B7 unit tests: target ladder, QC gating, saturation check, and B6 leakage handoff (FIXTURE, NOT DATA)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.leakage_audit import run_leakage_audit
from pipeline.targets import build_target_table, check_target_saturation


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


config_schema = _load_module("config_schema_b7", REPO_ROOT / "config" / "schema.py")


def test_targets_config_valid() -> None:
    doc = config_schema.validate_config_file(
        REPO_ROOT / "config" / "targets.json",
        allow_pending=False,
    )
    assert doc["decision_ref"] == "DEC-034"
    assert doc["constants"]["level_0_target_column"]["value"] == "turbidity_index"
    assert doc["constants"]["saturation_tie_warning_pct"]["value"] == 10.0


def test_empty_field_data_keeps_all_rows_level_0_and_preserves_nulls() -> None:
    # FIXTURE, NOT DATA
    preds = [
        {"site_id": "FIXTURE_s1", "month": "2025-01", "turbidity_index": 0.12, "source_checksums": {"sentinel2_stac": "a" * 64}},
        {"site_id": "FIXTURE_s2", "month": "2025-01", "turbidity_index": None, "source_checksums": {}, "missing_reason": {"turbidity_index": "no_valid_sentinel2_composite"}},
    ]
    rows, summary = build_target_table(predictor_rows=preds, field_records=[])
    assert summary["counts_by_level"] == {
        "level_0_proxy": 2,
        "level_1_field_turbidity": 0,
        "level_2_lab_microplastic": 0,
    }
    assert summary["null_target_rows"] == 1
    assert rows[0]["target_tag"] == "level_0_proxy"
    assert rows[1]["target_value"] is None
    assert rows[1]["missing_reason"] == "no_valid_sentinel2_composite"


def test_qc_failed_field_record_cannot_promote_to_level_2() -> None:
    # FIXTURE, NOT DATA
    preds = [
        {"site_id": "FIXTURE_s1", "month": "2025-03", "turbidity_index": 0.18, "source_checksums": {"sentinel2_stac": "a" * 64}},
        {"site_id": "FIXTURE_s2", "month": "2025-03", "turbidity_index": 0.25, "source_checksums": {"sentinel2_stac": "a" * 64}},
    ]
    field = [
        {"site_id": "FIXTURE_s1", "month": "2025-03", "target_level": 2, "value": 12.0, "blank_qc_pass": False, "source": "FIXTURE_lab"},
        {"site_id": "FIXTURE_s2", "month": "2025-03", "target_level": 2, "value": 4.2, "blank_qc_pass": True, "source": "FIXTURE_lab", "source_checksum": "b" * 64},
    ]
    rows, summary = build_target_table(predictor_rows=preds, field_records=field)
    assert summary["rejected_field_records"] == 1
    assert rows[0]["target_level"] == 0
    assert rows[1]["target_level"] == 2
    assert rows[1]["target_unit"] == "particles_per_m3"
    assert rows[1]["source_checksums"]["field_level_2"] == "b" * 64


def test_disjoint_excluded_features_triggers_b6_leakage_fail() -> None:
    # FIXTURE, NOT DATA
    preds = [
        {"site_id": f"FIXTURE_{i}", "month": "2025-04", "turbidity_index": 0.1 + 0.05 * i, "b04": 0.1 + 0.05 * i, "source_checksums": {"sentinel2_stac": "a" * 64}}
        for i in range(6)
    ]
    t_rows, _ = build_target_table(predictor_rows=preds, field_records=[])
    merged = [{**p, "turbidity_index": t["target_value"]} for p, t in zip(preds, t_rows)]
    report = run_leakage_audit(
        rows=merged,
        target_name="turbidity_index",
        feature_names=["b04"],
        banned_features=t_rows[0]["disjoint_excluded_features"],
    )
    assert report["audit_status"] == "FAIL"
    assert "banned_or_target_feature" in {v["check"] for v in report["violations"]}


def test_saturation_detector_flags_prototype_ceiling_clipping() -> None:
    # FIXTURE, NOT DATA: mirrors prototype 5/8 sites clipped at 120.0 (docs/prototype-audit.md §2.2)
    proto_scores = [120.0, 120.0, 120.0, 120.0, 120.0, 106.8, 58.1, 58.1]
    sat = check_target_saturation(proto_scores, explicit_max_bound=120.0, warning_pct=10.0)
    assert sat["at_max_count"] == 5
    assert sat["at_max_pct"] == 62.5
    assert sat["saturation_warning"] is True
