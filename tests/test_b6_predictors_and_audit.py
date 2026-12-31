"""B6 unit tests: predictors builder and Stage 7 leakage audit gate (FIXTURE, NOT DATA)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.leakage_audit import run_leakage_audit
from pipeline.predictors import (
    build_predictor_table,
    generate_study_months,
    match_nearest_wet_glofas_cell,
)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


config_schema = _load_module("config_schema_b6", REPO_ROOT / "config" / "schema.py")


def test_predictors_config_valid() -> None:
    doc = config_schema.validate_config_file(
        REPO_ROOT / "config" / "predictors.json",
        allow_pending=False,
    )
    assert doc["decision_ref"] == "DEC-033"
    assert doc["constants"]["lag_months"]["value"] == [0, 1, 2]
    assert doc["constants"]["era5_evaporation_api_key"]["value"] == "total_evaporation"


def test_lag_boundary_months_are_null_with_reason_not_zero() -> None:
    # FIXTURE, NOT DATA
    months = generate_study_months("2025-01-01", "2025-03-31")
    sites = [{"site_id": "FIXTURE_site_a", "stratum": "large_river_mouth", "distance_to_cell_km": 8.0}]
    glofas = {
        ("FIXTURE_site_a", m): {"mean": 100.0 + i * 50.0, "max": 200.0 + i * 50.0, "p90": 150.0, "source_checksum": "a" * 64}
        for i, m in enumerate(months)
    }
    era5 = {
        ("FIXTURE_site_a", m): {"precipitation": 10.0 + i, "total_evaporation": -2.0, "wind_speed_10m": 4.0, "temperature_2m": 28.0, "source_checksum": "b" * 64}
        for i, m in enumerate(months)
    }
    rows = build_predictor_table(
        sites=sites,
        months=months,
        glofas_monthly=glofas,
        era5_monthly=era5,
        optical_monthly={},
    )
    jan, feb, mar = rows
    assert jan["glofas_discharge_mean_lag1"] is None
    assert jan["missing_reason"]["glofas_discharge_mean_lag1"] == "lag_before_study_window"
    assert jan["glofas_discharge_mean_lag2"] is None
    assert feb["glofas_discharge_mean_lag1"] == 100.0
    assert feb["glofas_discharge_mean_lag2"] is None
    assert mar["glofas_discharge_mean_lag2"] == 100.0
    # Optical empty -> cloud_loss_pct 100% > 50% downgrade flag
    assert jan["cloud_loss_downgrade"] is True


def test_nearest_wet_glofas_cell_skips_dry_cells_and_flags_far_match() -> None:
    # FIXTURE, NOT DATA
    cells = [
        {"cell_id": "dry_near", "lat": 10.00, "lon": 80.00, "is_wet": False},
        {"cell_id": "wet_far", "lat": 10.18, "lon": 80.00, "is_wet": True},
    ]
    match = match_nearest_wet_glofas_cell(
        site_id="FIXTURE_site",
        site_lat=10.00,
        site_lon=80.00,
        grid_cells=cells,
        max_search_deg=0.25,
        has_gauge=False,
        distance_downgrade_km=15.0,
    )
    assert match["cell_id"] == "wet_far"
    assert match["distance_to_cell_km"] > 15.0
    assert match["discharge_check_downgrade"] is True


def test_leakage_audit_blocks_prototype_echo_and_banned_names() -> None:
    # FIXTURE, NOT DATA: mirrors prototype Cell 6/17 deterministic formula
    rows = []
    for i in range(12):
        turb = 0.1 * (i + 1)
        trans = 0.2 * (i + 2)
        monsoon = 0.3 * (i % 4 + 1)
        target = 40.0 * turb + 35.0 * trans + 25.0 * monsoon
        rows.append(
            {
                "site_id": f"FIXTURE_{i}",
                "month": f"2025-{i + 1:02d}",
                "water_turbidity_score": turb,
                "transport_potential": trans,
                "monsoon_intensity": monsoon,
                "risk_score": target,
                "source_checksums": {"glofas": "c" * 64},
            }
        )
    report = run_leakage_audit(
        rows=rows,
        target_name="risk_score",
        feature_names=["water_turbidity_score", "transport_potential", "monsoon_intensity"],
        banned_features={"water_turbidity_score", "transport_potential", "monsoon_intensity"},
    )
    assert report["audit_status"] == "FAIL"
    checks = {v["check"] for v in report["violations"]}
    assert "banned_or_target_feature" in checks

    # Even without explicit ban list, OLS deterministic echo must block!
    report_unbanned = run_leakage_audit(
        rows=rows,
        target_name="risk_score",
        feature_names=["water_turbidity_score", "transport_potential", "monsoon_intensity"],
        banned_features=set(),
    )
    assert report_unbanned["audit_status"] == "FAIL"
    assert "full_ols_deterministic_echo" in {v["check"] for v in report_unbanned["violations"]}


def test_leakage_audit_blocks_missing_provenance_and_constant_predictor() -> None:
    # FIXTURE, NOT DATA
    rows = [
        {"site_id": "FIXTURE_1", "month": "2025-01", "f1": 1.5, "f_const": 7.3, "y": 10.0, "source_checksums": {}},
        {"site_id": "FIXTURE_2", "month": "2025-02", "f1": 2.9, "f_const": 7.3, "y": 14.0, "source_checksums": {"era5": "d" * 64}},
        {"site_id": "FIXTURE_3", "month": "2025-03", "f1": 4.1, "f_const": 7.3, "y": 11.0, "source_checksums": {"era5": "d" * 64}},
    ]
    report = run_leakage_audit(
        rows=rows,
        target_name="y",
        feature_names=["f1", "f_const"],
        known_provenance_checksums={"e" * 64},
    )
    assert report["audit_status"] == "FAIL"
    checks = {v["check"] for v in report["violations"]}
    assert "constant_predictor" in checks
    assert "missing_provenance" in checks
    assert "unverified_provenance_checksum" in checks


def test_leakage_audit_passes_clean_non_leaking_fixture() -> None:
    # FIXTURE, NOT DATA
    xs1 = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
    xs2 = [5.0, 2.0, 7.0, 1.0, 6.0, 3.0, 8.0, 4.0]
    ys = [0.22, 0.41, 0.19, 0.55, 0.30, 0.62, 0.34, 0.48]
    verified_sha = "f" * 64
    rows = [
        {
            "site_id": f"FIXTURE_{i}",
            "month": f"2025-{i + 1:02d}",
            "glofas_discharge_mean_lag1": x1,
            "era5_precipitation_lag1": x2,
            "turbidity_index": y,
            "source_checksums": {"glofas": verified_sha},
        }
        for i, (x1, x2, y) in enumerate(zip(xs1, xs2, ys))
    ]
    report = run_leakage_audit(
        rows=rows,
        target_name="turbidity_index",
        feature_names=["glofas_discharge_mean_lag1", "era5_precipitation_lag1"],
        known_provenance_checksums={verified_sha},
    )
    assert report["audit_status"] == "PASS"
    assert report["violation_count"] == 0
