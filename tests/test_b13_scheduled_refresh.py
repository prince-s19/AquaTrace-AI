"""B13 scheduled refresh & pointer rollback tests (FIXTURE, NOT DATA for failure injection)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from ci.rollback_release import rollback_pointer
from ci.run_scheduled_refresh import run_refresh

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_dry_run_exits_zero_and_preserves_pointer(tmp_path: Path) -> None:
    pointer_path = REPO_ROOT / "release" / "current.json"
    before = pointer_path.read_bytes()

    code, record = run_refresh(mode="dry-run", output_dir=tmp_path, trigger="pytest")
    assert code == 0
    assert record["gate_status"] == "DRY_RUN_PASS"
    assert record["network_calls_made"] == 0
    assert record["pointer_preserved"] is True
    assert pointer_path.read_bytes() == before


def test_forced_failure_blocks_candidate_and_preserves_last_good_pointer(tmp_path: Path) -> None:
    pointer_path = REPO_ROOT / "release" / "current.json"
    before = pointer_path.read_bytes()

    code, record = run_refresh(mode="forced-failure-test", output_dir=tmp_path, trigger="pytest")
    assert code == 0
    assert record["gate_status"] == "BLOCKED_AS_EXPECTED"
    assert record["blocked_violation_count"] > 0
    assert record["pointer_preserved"] is True
    assert pointer_path.read_bytes() == before

    failure_rec = json.loads((tmp_path / "release_failure_record.json").read_text(encoding="utf-8"))
    assert failure_rec["gate_status"] == "BLOCKED"
    assert failure_rec["fixture_label"] == "FIXTURE, NOT DATA"


def test_refresh_mode_verifies_real_active_release(tmp_path: Path) -> None:
    pointer_path = REPO_ROOT / "release" / "current.json"
    before = pointer_path.read_bytes()

    code, record = run_refresh(mode="refresh", output_dir=tmp_path, trigger="pytest")
    assert code == 0
    assert record["gate_status"] == "PASS"
    assert record["violation_count"] == 0
    assert pointer_path.read_bytes() == before


def test_rollback_pointer_verifies_sha256_and_refuses_mismatch(tmp_path: Path) -> None:
    v1_dir = tmp_path / "versions" / "FIXTURE_v1"
    v2_dir = tmp_path / "versions" / "FIXTURE_v2"
    v1_dir.mkdir(parents=True)
    v2_dir.mkdir(parents=True)

    r1 = b'{"fixture":"FIXTURE, NOT DATA","v":1}'
    g1 = b'{"fixture":"FIXTURE, NOT DATA","geo":1}'
    r2 = b'{"fixture":"FIXTURE, NOT DATA","v":2}'
    g2 = b'{"fixture":"FIXTURE, NOT DATA","geo":2}'
    (v1_dir / "results.json").write_bytes(r1)
    (v1_dir / "sites.geojson").write_bytes(g1)
    (v2_dir / "results.json").write_bytes(r2)
    (v2_dir / "sites.geojson").write_bytes(g2)

    (tmp_path / "current.json").write_text(
        json.dumps(
            {
                "active_release_version": "FIXTURE_v2",
                "previous_release_version": "FIXTURE_v1",
                "results_path": "versions/FIXTURE_v2/results.json",
                "results_sha256": hashlib.sha256(r2).hexdigest(),
                "geojson_path": "versions/FIXTURE_v2/sites.geojson",
                "geojson_sha256": hashlib.sha256(g2).hexdigest(),
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="SHA256 mismatch"):
        rollback_pointer(
            release_dir=tmp_path,
            expected_results_sha256="0" * 64,
        )

    updated = rollback_pointer(
        release_dir=tmp_path,
        expected_results_sha256=hashlib.sha256(r1).hexdigest(),
        expected_geojson_sha256=hashlib.sha256(g1).hexdigest(),
    )
    assert updated["active_release_version"] == "FIXTURE_v1"
    assert updated["previous_release_version"] == "FIXTURE_v2"
    assert updated["rolled_back_from"] == "FIXTURE_v2"
