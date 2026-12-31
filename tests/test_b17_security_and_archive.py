"""B17 tests: secret scanner, backup restore drill, FastAPI burst load, and Zenodo/CITATION validity."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import time

from fastapi.testclient import TestClient

from ci.check_no_secrets import scan_repo, scan_text
from service.app import create_app
from tests.test_b11_service import _write_fixture_model_and_record

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_secret_scanner_passes_repo_and_catches_synthetic_patterns() -> None:
    assert scan_repo(REPO_ROOT) == []

    # Build synthetic FIXTURE, NOT DATA strings dynamically so scanner doesn't flag this test file!
    fake_google = "AIza" + ("X" * 35)
    fake_groq = "gsk_" + ("y" * 28)
    assert len(scan_text(fake_google, filename="FIXTURE")) == 1
    assert len(scan_text(fake_groq, filename="FIXTURE")) == 1


def test_backup_restore_drill_matches_active_release_sha256() -> None:
    rel_dir = REPO_ROOT / "release"
    pointer = json.loads((rel_dir / "current.json").read_text(encoding="utf-8"))

    active_r = hashlib.sha256((rel_dir / "results.json").read_bytes()).hexdigest()
    active_g = hashlib.sha256((rel_dir / "sites.geojson").read_bytes()).hexdigest()
    ver_r = hashlib.sha256((rel_dir / pointer["results_path"]).read_bytes()).hexdigest()
    ver_g = hashlib.sha256((rel_dir / pointer["geojson_path"]).read_bytes()).hexdigest()

    assert active_r == pointer["results_sha256"] == ver_r
    assert active_g == pointer["geojson_sha256"] == ver_g


def test_fastapi_burst_load_and_rate_limit(tmp_path: Path) -> None:
    model_path, rec_path = _write_fixture_model_and_record(tmp_path)
    app = create_app(model_path=model_path, run_record_path=rec_path, rate_limit_per_min=10)
    client = TestClient(app)

    t0 = time.monotonic()
    for _ in range(25):
        r = client.post(
            "/score",
            json={
                "features": {
                    "glofas_discharge_mean_lag0": 150.0,
                    "era5_precipitation_lag0": 7.5,
                }
            },
        )
        assert r.status_code == 200
    elapsed = time.monotonic() - t0
    assert elapsed < 5.0  # 25 validated scoring requests in well under 5s

    codes = []
    for _ in range(12):
        r = client.post(
            "/scenario",
            json={
                "base_features": {
                    "glofas_discharge_mean_lag0": 100.0,
                    "era5_precipitation_lag0": 5.0,
                },
                "change": {"feature": "glofas_discharge_mean_lag0", "new_value": 150.0},
            },
        )
        codes.append(r.status_code)
    assert codes.count(200) == 10
    assert codes.count(429) == 2


def test_zenodo_and_citation_metadata_have_no_fake_doi() -> None:
    zenodo = json.loads((REPO_ROOT / ".zenodo.json").read_text(encoding="utf-8"))
    assert zenodo["version"] == "v0.2.0-level0-provisional"
    assert "doi" not in zenodo
    assert zenodo["creators"][0]["name"] == "Prince S"

    cff = (REPO_ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert "cff-version: 1.2.0" in cff
    assert "doi:" not in cff.lower()
    assert "Prince S" in cff
