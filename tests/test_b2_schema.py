"""B2 schema validator tests.

Positive tests validate the repository's real config/ and data/reference/ files.
Negative tests use synthetic logic-check fixtures in tests/fixtures/, each
labelled 'FIXTURE, NOT DATA' in both file name and header (DEC-018).
"""

from pathlib import Path
import importlib.util
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


config_schema = _load_module("config_schema", REPO_ROOT / "config" / "schema.py")
site_schema = _load_module("site_schema", REPO_ROOT / "data" / "reference" / "schema.py")


# --- Positive checks on current partial B2 state ---


def test_thresholds_config_valid_and_locked_to_dec_020() -> None:
    doc = config_schema.validate_config_file(
        REPO_ROOT / "config" / "thresholds.json",
        allow_pending=False,
    )
    assert doc["decision_ref"] == "DEC-020"
    assert doc["file_classification"] == "team-approved research thresholds"
    c = doc["constants"]
    assert c["random_generators_in_data_code"]["value"] == 0
    assert c["provenance_record_coverage_pct"]["value"] == 100
    assert c["hardcoded_satellite_or_discharge_values"]["value"] == 0
    assert c["leakage_audit_failures"]["value"] == 0
    assert c["schema_and_invalid_input_checks_pct"]["value"] == 100
    assert c["chatbot_numeric_error_rate_pct"]["value"] == 0
    assert c["chatbot_fabricated_citations_pct"]["value"] == 0
    assert c["chatbot_refusal_accuracy_pct_min"]["value"] == 95
    assert c["wcag_2_1_aa_axe_failures"]["value"] == 0
    assert c["high_or_critical_security_findings_and_leaked_secrets"]["value"] == 0
    assert c["rq1_spearman_rho_min"]["value"] == 0.5
    assert c["rq2_random_vs_spatial_gap_pct_threshold"]["value"] == 20
    assert c["rq3_nominal_conformal_coverage_pct"]["value"] == 90
    assert c["rq3_empirical_coverage_low_pct"]["value"] == 85
    assert c["rq3_empirical_coverage_high_pct"]["value"] == 95
    assert c["rq4_scenario_direction_match_pct_min"]["value"] == 90
    assert c["baseline_check_must_beat_climatology"]["value"] is True


def test_evidence_grades_config_valid_with_pending_downgrade_values() -> None:
    doc = config_schema.validate_config_file(
        REPO_ROOT / "config" / "evidence_grades.json",
        allow_pending=True,
    )
    c = doc["constants"]
    assert c["high_cloud_loss_downgrade_threshold_pct"]["value"] is None
    assert "PENDING" in c["high_cloud_loss_downgrade_threshold_pct"]["status"]
    assert c["small_river_discharge_check_downgrade_rule"]["value"] is None
    assert "PENDING" in c["small_river_discharge_check_downgrade_rule"]["status"]


def test_site_table_has_required_header_and_zero_rows() -> None:
    rows = site_schema.validate_sites_csv(
        REPO_ROOT / "data" / "reference" / "sites.csv",
        allow_empty=True,
    )
    assert rows == []

    with pytest.raises(site_schema.SiteTableValidationError, match="0 rows"):
        site_schema.validate_sites_csv(
            REPO_ROOT / "data" / "reference" / "sites.csv",
            allow_empty=False,
        )


# --- Negative checks on FIXTURE, NOT DATA files ---


def test_config_rejects_missing_reason() -> None:
    path = FIXTURES_DIR / "FIXTURE_NOT_DATA_config_missing_reason.json"
    with pytest.raises(config_schema.ConfigValidationError, match="reason"):
        config_schema.validate_config_file(path, allow_pending=False)


def test_config_rejects_missing_source() -> None:
    path = FIXTURES_DIR / "FIXTURE_NOT_DATA_config_missing_source.json"
    with pytest.raises(config_schema.ConfigValidationError, match="source"):
        config_schema.validate_config_file(path, allow_pending=False)


def test_sites_rejects_duplicate_site_id() -> None:
    path = FIXTURES_DIR / "FIXTURE_NOT_DATA_sites_duplicate_id.csv"
    with pytest.raises(site_schema.SiteTableValidationError, match="duplicate site_id"):
        site_schema.validate_sites_csv(path, allow_empty=False)


def test_sites_rejects_out_of_range_coordinates() -> None:
    path = FIXTURES_DIR / "FIXTURE_NOT_DATA_sites_out_of_range_coords.csv"
    with pytest.raises(site_schema.SiteTableValidationError, match="longitude"):
        site_schema.validate_sites_csv(path, allow_empty=False)


def test_sites_rejects_invalid_stratum() -> None:
    path = FIXTURES_DIR / "FIXTURE_NOT_DATA_sites_invalid_stratum.csv"
    with pytest.raises(site_schema.SiteTableValidationError, match="invalid stratum"):
        site_schema.validate_sites_csv(path, allow_empty=False)


def test_sites_rejects_missing_selection_reason() -> None:
    path = FIXTURES_DIR / "FIXTURE_NOT_DATA_sites_missing_selection_reason.csv"
    with pytest.raises(site_schema.SiteTableValidationError, match="selection_reason"):
        site_schema.validate_sites_csv(path, allow_empty=False)
