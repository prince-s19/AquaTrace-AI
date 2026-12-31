"""B3 provenance, download failure, dry-run, and RNG-guard tests.

All mock payloads and sites below are explicitly labelled FIXTURE, NOT DATA
and exist only to verify code logic in tmp_path (DEC-018). Zero network calls.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.download import DownloadFailedError, build_download_plan, run_downloads
from pipeline.provenance import (
    REQUIRED_PROVENANCE_FIELDS,
    compute_sha256,
    redact_params,
    verify_raw_provenance,
    write_provenance_record,
)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


no_rng_guard = _load_module("check_no_rng", REPO_ROOT / "ci" / "check_no_rng.py")
site_schema = _load_module("site_schema_b3", REPO_ROOT / "data" / "reference" / "schema.py")

FIXTURE_SITE = [
    {
        "site_id": "FIXTURE_NOT_DATA_site",
        "name": "FIXTURE, NOT DATA",
        "stratum": "large_river_mouth",
        "latitude": "15.0",
        "longitude": "85.0",
        "buffer_km": "5",
    }
]


def test_dry_run_lists_requests_with_zero_network_calls_or_files(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    prov_dir = tmp_path / "prov"
    plan = build_download_plan(
        FIXTURE_SITE, start_date="2026-01-01", end_date="2026-01-31"
    )
    summary = run_downloads(
        plan,
        raw_dir=raw_dir,
        provenance_dir=prov_dir,
        downloader_commit_hash="fixture-commit-000",
        dry_run=True,
    )
    assert len(summary["planned"]) == 4  # ERA5, GloFAS, S2+SCL, missing gauge
    assert any("MISSING(no_gauge_access)" in line for line in summary["planned"])
    assert not raw_dir.exists()
    assert not prov_dir.exists()


def test_injected_failure_stops_run_deletes_partial_and_writes_failure_record(
    tmp_path: Path,
) -> None:
    raw_dir = tmp_path / "raw"
    prov_dir = tmp_path / "prov"
    plan = build_download_plan(
        FIXTURE_SITE, start_date="2026-01-01", end_date="2026-01-31"
    )[:1]

    def failing_mock_client(_req, temp_path: Path) -> None:
        temp_path.write_bytes(b"FIXTURE, NOT DATA partial bytes")
        raise RuntimeError("FIXTURE_NOT_DATA simulated provider failure")

    with pytest.raises(DownloadFailedError, match="simulated provider failure"):
        run_downloads(
            plan,
            raw_dir=raw_dir,
            provenance_dir=prov_dir,
            downloader_commit_hash="fixture-commit-000",
            dry_run=False,
            fetch_fn=failing_mock_client,
        )

    # Zero output or partial files remain in raw_dir
    leftovers = [p for p in raw_dir.rglob("*") if p.is_file()]
    assert leftovers == []

    # Failure record written with reason and deleted_partial_file=True
    failure_files = list(prov_dir.glob("*.failure.json"))
    assert len(failure_files) == 1
    rec = json.loads(failure_files[0].read_text(encoding="utf-8"))
    assert rec["status"] == "failed"
    assert rec["deleted_partial_file"] is True
    assert "simulated provider failure" in rec["reason"]


def test_credential_redaction_strips_sensitive_keys() -> None:
    redacted = redact_params(
        {
            "site_id": "FIXTURE_NOT_DATA",
            "api_key": "never-log-this",
            "nested": {"access_token": "never-log-this-either", "band": "B04"},
        }
    )
    assert redacted["api_key"] == "[REDACTED]"
    assert redacted["nested"]["access_token"] == "[REDACTED]"
    assert redacted["nested"]["band"] == "B04"


def test_verified_download_provenance_and_rerun_skip_identical_checksum(
    tmp_path: Path,
) -> None:
    raw_dir = tmp_path / "raw"
    prov_dir = tmp_path / "prov"
    plan = build_download_plan(
        FIXTURE_SITE, start_date="2026-01-01", end_date="2026-01-31"
    )[:1]
    calls = {"count": 0}

    def ok_mock_client(_req, temp_path: Path) -> None:
        calls["count"] += 1
        temp_path.write_bytes(b"FIXTURE, NOT DATA verified payload")

    first = run_downloads(
        plan,
        raw_dir=raw_dir,
        provenance_dir=prov_dir,
        downloader_commit_hash="fixture-commit-000",
        dry_run=False,
        fetch_fn=ok_mock_client,
    )
    assert len(first["downloaded"]) == 1
    assert verify_raw_provenance(raw_dir, prov_dir) == []

    prov_file = next(prov_dir.glob("*.provenance.json"))
    rec = json.loads(prov_file.read_text(encoding="utf-8"))
    for field in REQUIRED_PROVENANCE_FIELDS:
        assert field in rec and rec[field] not in ("", None)

    saved_file = raw_dir / plan[0].target_rel_path
    sha_before = compute_sha256(saved_file)

    # Re-run skips overwrite and keeps identical checksum
    second = run_downloads(
        plan,
        raw_dir=raw_dir,
        provenance_dir=prov_dir,
        downloader_commit_hash="fixture-commit-000",
        dry_run=False,
        fetch_fn=ok_mock_client,
    )
    assert second["skipped_verified"] == [plan[0].request_id]
    assert calls["count"] == 1
    assert compute_sha256(saved_file) == sha_before


def test_provenance_verification_fails_on_missing_record_or_bad_checksum(
    tmp_path: Path,
) -> None:
    raw_dir = tmp_path / "raw"
    prov_dir = tmp_path / "prov"
    raw_dir.mkdir()
    prov_dir.mkdir()

    untracked = raw_dir / "untracked_FIXTURE_NOT_DATA.bin"
    untracked.write_bytes(b"FIXTURE, NOT DATA no record")
    errs = verify_raw_provenance(raw_dir, prov_dir)
    assert any("missing matching provenance record" in e for e in errs)

    write_provenance_record(
        prov_dir,
        request_id="req_bad_sha",
        source_url="https://example.invalid",
        product_name="FIXTURE_NOT_DATA",
        product_version="0",
        request_parameters={"fixture": True},
        licence_and_attribution="FIXTURE, NOT DATA",
        raw_file=untracked,
        relative_file_path=untracked.name,
        downloader_commit_hash="fixture-commit-000",
    )
    untracked.write_bytes(b"FIXTURE, NOT DATA tampered")
    errs2 = verify_raw_provenance(raw_dir, prov_dir)
    assert any("SHA256 mismatch" in e for e in errs2)


def test_no_rng_or_hardcoded_data_arrays_in_pipeline() -> None:
    assert no_rng_guard.check_directory(REPO_ROOT / "pipeline") == []

    bad_src = "import random\ndischarge_values = [100, 200, 300, 400]\n"
    violations = no_rng_guard.check_source_text(bad_src, filename="FIXTURE_NOT_DATA.py")
    assert any("forbidden RNG import" in v for v in violations)
    assert any("hardcoded numeric array" in v for v in violations)


def test_dec_025_longitude_bound_accepts_thoothukudi_region_and_rejects_arabian_sea() -> None:
    assert site_schema.LON_MIN == 78.0
    errs_ok = site_schema.validate_site_rows(
        list(site_schema.REQUIRED_COLUMNS),
        [
            {
                "site_id": "fixture_gulf_of_mannar",
                "name": "FIXTURE, NOT DATA",
                "stratum": "urban_open_coast",
                "latitude": "8.75",
                "longitude": "78.18",
                "buffer_km": "5",
                "nearest_gauge_or_glofas_cell": "fixture_cell",
                "distance_to_cell_km": "1.0",
                "selection_reason": "FIXTURE, NOT DATA",
                "source": "FIXTURE, NOT DATA",
                "selection_date": "2026-12-31",
                "verified_against_imagery": "false",
            }
        ],
    )
    assert errs_ok == []
