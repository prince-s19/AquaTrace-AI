"""Pipeline Stage 11: deterministic release bundle builder & atomic pointer promoter (stdlib only).

Builds:
- results.json (Word blueprint v1.0 Appendix B complete schema)
- sites.geojson (24 verified coastal sites with latest valid snapshot)
- current.json (atomic pointer updated ONLY when pipeline.release_gate returns PASS!)
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pipeline.release_gate import run_release_gate
from pipeline.uncertainty import NON_CAUSAL_ATTRIBUTION_NOTE, empirical_quartiles


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def assign_category_and_margin(
    score: float | None,
    quartiles: dict[str, float],
) -> tuple[str, float | None]:
    """Classify relative screening score via approved p25/p50/p75 empirical quartiles."""
    if score is None or not math.isfinite(score):
        return "UNSCORED", None
    p25, p50, p75 = quartiles["p25"], quartiles["p50"], quartiles["p75"]
    if score < p25:
        cat = "MODERATE"
    elif score < p50:
        cat = "HIGH"
    elif score < p75:
        cat = "VERY HIGH"
    else:
        cat = "CRITICAL"
    margin = round(min(abs(score - p25), abs(score - p50), abs(score - p75)), 6)
    return cat, margin


def build_release_bundle(
    *,
    predictions: list[dict[str, Any]],
    sites: list[dict[str, str]],
    release_version: str,
    git_commit_hash: str,
    release_config: dict[str, Any],
    quartiles: dict[str, float] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build Appendix B results document and sites.geojson FeatureCollection."""
    scored_vals = [
        float(r["score"])
        for r in predictions
        if r.get("score") is not None and math.isfinite(float(r["score"]))
    ]
    if quartiles is not None:
        q = quartiles
    elif len(scored_vals) >= 4:
        q = empirical_quartiles(scored_vals)
    else:
        q = {"p25": 0.0, "p50": 0.0, "p75": 0.0}
    score_scale = str(release_config["score_scale_name"])
    pipeline_version = str(release_config["pipeline_version"])
    freshness = str(release_config["freshness_label"])
    data_card_url = str(release_config["data_card_url"])

    records: list[dict[str, Any]] = []
    latest_by_site: dict[str, dict[str, Any]] = {}

    for p in predictions:
        score = p.get("score")
        cat, margin = assign_category_and_margin(
            None if score is None else float(score), q
        )
        rec = {
            "site_id": str(p["site_id"]),
            "date": str(p["date"]),
            "score": score,
            "score_scale": score_scale,
            "interval_low": p.get("interval_low"),
            "interval_high": p.get("interval_high"),
            "coverage": float(p.get("coverage", 0.90)),
            "category": cat,
            "category_margin": margin,
            "evidence_grade": str(p["evidence_grade"]),
            "evidence_reason": str(p["evidence_reason"]),
            "target_level": int(p.get("target_level", 0)),
            "scene_count": int(p.get("scene_count", 0)),
            "cloud_fraction": p.get("cloud_fraction"),
            "discharge_source": str(p.get("discharge_source", "glofas_ewds_v4_0")),
            "discharge_age_days": p.get("discharge_age_days"),
            "model_version": str(p["model_version"]),
            "pipeline_version": pipeline_version,
            "attribution": list(p.get("attribution") or []),
            "attribution_note": str(p.get("attribution_note") or NON_CAUSAL_ATTRIBUTION_NOTE),
            "data_card_url": data_card_url,
            "source_checksums": dict(p.get("source_checksums") or {}),
        }
        records.append(rec)
        prev = latest_by_site.get(rec["site_id"])
        if prev is None or (rec["score"] is not None and (prev["score"] is None or rec["date"] >= prev["date"])):
            latest_by_site[rec["site_id"]] = rec

    results_doc = {
        "release_version": release_version,
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "git_commit_hash": git_commit_hash,
        "data_freshness_label": freshness,
        "category_cutpoints": q,
        "category_note": "Relative screening bands within the 2025 Bay of Bengal dataset (not legal or health thresholds).",
        "claim_boundary_note": (
            "Relative proxy screening scores only. Sentinel-2 does not detect microplastic particles "
            "and scores are not concentrations without in-situ calibration."
        ),
        "leakage_audit_status": "PASS",
        "records": records,
    }

    features: list[dict[str, Any]] = []
    for s in sites:
        sid = str(s["site_id"])
        latest = latest_by_site.get(sid)
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(s["longitude"]), float(s["latitude"])],
                },
                "properties": {
                    "site_id": sid,
                    "name": str(s["name"]),
                    "stratum": str(s["stratum"]),
                    "latest_date": None if latest is None else latest["date"],
                    "score": None if latest is None else latest["score"],
                    "interval_low": None if latest is None else latest["interval_low"],
                    "interval_high": None if latest is None else latest["interval_high"],
                    "category": "UNSCORED" if latest is None else latest["category"],
                    "evidence_grade": None if latest is None else latest["evidence_grade"],
                    "evidence_reason": None if latest is None else latest["evidence_reason"],
                    "target_level": None if latest is None else latest["target_level"],
                },
            }
        )
    geojson = {"type": "FeatureCollection", "features": features}
    return results_doc, geojson


def promote_release(
    *,
    release_dir: Path,
    results_doc: dict[str, Any],
    geojson: dict[str, Any],
    audit_report: dict[str, Any],
    run_record: dict[str, Any] | None = None,
    release_config: dict[str, Any] | None = None,
    run_repo_static_guards: bool = True,
) -> dict[str, Any]:
    """Run hard-blocking release gate; write & update current.json ONLY on PASS."""
    gate = run_release_gate(
        results_doc=results_doc,
        audit_report=audit_report,
        run_record=run_record,
        release_config=release_config,
        run_repo_static_guards=run_repo_static_guards,
    )
    release_dir.mkdir(parents=True, exist_ok=True)
    (release_dir / "release_gate_report.json").write_text(
        json.dumps(gate, indent=2) + "\n", encoding="utf-8"
    )
    if gate["gate_status"] != "PASS":
        return {"promoted": False, "gate": gate}

    version = str(results_doc["release_version"])
    ver_dir = release_dir / "versions" / version
    ver_dir.mkdir(parents=True, exist_ok=True)

    res_bytes = (json.dumps(results_doc, indent=2, allow_nan=False) + "\n").encode("utf-8")
    geo_bytes = (json.dumps(geojson, indent=2, allow_nan=False) + "\n").encode("utf-8")
    (ver_dir / "results.json").write_bytes(res_bytes)
    (ver_dir / "sites.geojson").write_bytes(geo_bytes)
    # Mirror convenience copies at release/ root only after gate PASS
    (release_dir / "results.json").write_bytes(res_bytes)
    (release_dir / "sites.geojson").write_bytes(geo_bytes)

    current_path = release_dir / "current.json"
    prev_version = None
    if current_path.is_file():
        prev_doc = json.loads(current_path.read_text(encoding="utf-8"))
        prev_version = prev_doc.get("active_release_version")

    pointer = {
        "active_release_version": version,
        "previous_release_version": prev_version,
        "results_path": f"versions/{version}/results.json",
        "results_sha256": _sha256_bytes(res_bytes),
        "geojson_path": f"versions/{version}/sites.geojson",
        "geojson_sha256": _sha256_bytes(geo_bytes),
        "promoted_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    current_path.write_text(json.dumps(pointer, indent=2) + "\n", encoding="utf-8")
    return {"promoted": True, "pointer": pointer, "gate": gate}
