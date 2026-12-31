"""B10 unit tests: Appendix B release bundle and hard-blocking release gate (FIXTURE, NOT DATA)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.release_bundle import build_release_bundle, promote_release
from pipeline.release_gate import run_release_gate
from pipeline.uncertainty import NON_CAUSAL_ATTRIBUTION_NOTE


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


config_schema = _load_module("config_schema_b10", REPO_ROOT / "config" / "schema.py")


def _fixture_inputs():
    # FIXTURE, NOT DATA
    cfg = {
        k: v["value"]
        for k, v in json.loads((REPO_ROOT / "config" / "release.json").read_text(encoding="utf-8"))["constants"].items()
    }
    sites = [
        {"site_id": f"FIXTURE_s{i}", "name": f"Site {i}", "stratum": "large_river_mouth", "latitude": 15.0 + i, "longitude": 81.0}
        for i in range(4)
    ]
    preds = [
        {
            "site_id": f"FIXTURE_s{i}",
            "date": "2025-06",
            "model_version": "v0.2.0-FIXTURE",
            "score": 0.05 + 0.03 * i,
            "interval_low": 0.02 + 0.03 * i,
            "interval_high": 0.08 + 0.03 * i,
            "coverage": 0.90,
            "evidence_grade": "B",
            "evidence_reason": "Satellite and GloFAS discharge inputs only (no in-situ field calibration yet).",
            "target_level": 0,
            "scene_count": 2,
            "cloud_fraction": 0.15,
            "discharge_source": "glofas_ewds_v4_0",
            "discharge_age_days": 5,
            "attribution": [{"feature": "glofas_discharge_mean_lag0", "contribution": 0.01}],
            "attribution_note": NON_CAUSAL_ATTRIBUTION_NOTE,
            "source_checksums": {"glofas": "a" * 64},
        }
        for i in range(4)
    ]
    good_audit = {"audit_status": "PASS", "violation_count": 0}
    return cfg, sites, preds, good_audit


def test_release_config_valid() -> None:
    doc = config_schema.validate_config_file(REPO_ROOT / "config" / "release.json", allow_pending=False)
    assert doc["decision_ref"] == "DEC-039"
    assert "live" not in doc["constants"]["freshness_label"]["value"].lower()


def test_valid_release_promotes_and_broken_audit_keeps_last_good_active(tmp_path: Path) -> None:
    # FIXTURE, NOT DATA: Blueprint Section 20 B10 acceptance test!
    cfg, sites, preds, good_audit = _fixture_inputs()
    res_v1, geo_v1 = build_release_bundle(
        predictions=preds, sites=sites, release_version="v0.1.0-FIXTURE",
        git_commit_hash="a" * 40, release_config=cfg,
    )
    out1 = promote_release(
        release_dir=tmp_path, results_doc=res_v1, geojson=geo_v1,
        audit_report=good_audit, release_config=cfg, run_repo_static_guards=True,
    )
    assert out1["promoted"] is True
    assert json.loads((tmp_path / "current.json").read_text())["active_release_version"] == "v0.1.0-FIXTURE"

    # Attempt v0.2.0 with deliberately broken leakage audit -> MUST BLOCK & preserve v0.1.0!
    res_v2, geo_v2 = build_release_bundle(
        predictions=preds, sites=sites, release_version="v0.2.0-BROKEN",
        git_commit_hash="b" * 40, release_config=cfg,
    )
    broken_audit = {"audit_status": "FAIL", "violation_count": 2}
    out2 = promote_release(
        release_dir=tmp_path, results_doc=res_v2, geojson=geo_v2,
        audit_report=broken_audit, release_config=cfg, run_repo_static_guards=False,
    )
    assert out2["promoted"] is False
    assert out2["gate"]["gate_status"] == "BLOCKED"
    assert json.loads((tmp_path / "current.json").read_text())["active_release_version"] == "v0.1.0-FIXTURE"


def test_release_gate_blocks_missing_provenance_nan_and_forbidden_wording() -> None:
    # FIXTURE, NOT DATA
    cfg, sites, preds, good_audit = _fixture_inputs()
    preds[0]["source_checksums"] = {}
    preds[1]["evidence_reason"] = "This is a safe beach with live map data and 5 particles per cubic metre"
    preds[2]["score"] = float("nan")
    res_doc, _ = build_release_bundle(
        predictions=preds, sites=sites, release_version="v0.bad",
        git_commit_hash="c" * 40, release_config=cfg,
    )
    gate = run_release_gate(
        results_doc=res_doc, audit_report=good_audit, release_config=cfg, run_repo_static_guards=False,
    )
    assert gate["gate_status"] == "BLOCKED"
    gates_hit = {v["gate"] for v in gate["violations"]}
    assert {"provenance", "wording_guard", "strict_json"}.issubset(gates_hit)


def test_data_card_and_model_card_exist_with_limitations_first() -> None:
    dc = (REPO_ROOT / "docs" / "data-card.md").read_text(encoding="utf-8")
    mc = (REPO_ROOT / "docs" / "model-card.md").read_text(encoding="utf-8")
    assert "Limitations" in dc and "no_gauge_access" in dc
    assert "Limitations" in mc and "FLAGGED_did_not_beat_climatology" in mc
    assert "342:123036" in dc
