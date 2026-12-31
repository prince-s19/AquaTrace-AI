"""Pipeline Stage 11: hard blocking release gate (pure stdlib, DEC-018, DEC-020, DEC-039).

Blocks promotion and keeps release/current.json pointing to the last good release
if ANY of the following fail:
1. Stage 7 leakage audit status != 'PASS' or violations > 0.
2. Provenance completeness < 100% (non-null scored row missing valid 64-char SHA256).
3. Appendix B schema violation, non-finite float (NaN/Infinity), invalid grade, or
   missing plain-English evidence_reason.
4. Forbidden public wording claim ('live map', 'safe beach', 'detects microplastic particles', etc.).
5. DEC-013 run-record check fails on the provided run record.
6. RNG / hardcode guard or Colab-only fit guard fails.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ci import check_model_run_record, check_no_local_fit, check_no_rng  # noqa: E402

HEX_64 = re.compile(r"^[0-9a-f]{64}$")
VALID_GRADES = {"A", "B", "C"}
VALID_CATEGORIES = {"CRITICAL", "VERY HIGH", "HIGH", "MODERATE", "UNSCORED"}

REQUIRED_APPENDIX_B_FIELDS = (
    "site_id",
    "date",
    "score",
    "score_scale",
    "interval_low",
    "interval_high",
    "coverage",
    "category",
    "category_margin",
    "evidence_grade",
    "evidence_reason",
    "target_level",
    "scene_count",
    "cloud_fraction",
    "discharge_source",
    "discharge_age_days",
    "model_version",
    "pipeline_version",
    "attribution",
    "data_card_url",
    "source_checksums",
)


def _check_finite_json(obj: Any, path: str = "$") -> list[str]:
    errors: list[str] = []
    if isinstance(obj, float) and not math.isfinite(obj):
        errors.append(f"{path}: non-finite float ({obj}) forbidden in release JSON")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            errors.extend(_check_finite_json(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            errors.extend(_check_finite_json(v, f"{path}[{i}]"))
    return errors


def _scan_forbidden_phrases(text: str, phrases: list[str]) -> list[str]:
    low = text.lower()
    return [p for p in phrases if p.lower() in low]


def run_release_gate(
    *,
    results_doc: dict[str, Any],
    audit_report: dict[str, Any],
    run_record: dict[str, Any] | None = None,
    release_config: dict[str, Any] | None = None,
    run_repo_static_guards: bool = True,
) -> dict[str, Any]:
    """Evaluate all blocking Stage 11 release-gate checks."""
    violations: list[dict[str, str]] = []

    if release_config is None:
        cfg_raw = json.loads((REPO_ROOT / "config" / "release.json").read_text(encoding="utf-8"))
        release_config = {k: v["value"] for k, v in cfg_raw["constants"].items()}

    forbidden_phrases = list(release_config.get("forbidden_public_phrases", []))
    l0_forbidden = list(release_config.get("level_0_forbidden_unit_phrases", []))

    # 1. Leakage audit gate
    if (
        not isinstance(audit_report, dict)
        or audit_report.get("audit_status") != "PASS"
        or int(audit_report.get("violation_count", 1)) != 0
    ):
        violations.append(
            {
                "gate": "leakage_audit",
                "detail": f"Leakage audit did not pass (status={audit_report.get('audit_status') if isinstance(audit_report, dict) else 'invalid'}).",
            }
        )

    # 2. Strict finite JSON check
    for err in _check_finite_json(results_doc):
        violations.append({"gate": "strict_json", "detail": err})

    # 3. Top-level wording check
    freshness = str(results_doc.get("data_freshness_label", ""))
    if "live" in freshness.lower():
        violations.append(
            {"gate": "wording_guard", "detail": f"Forbidden 'live' label in data_freshness_label: '{freshness}'"}
        )
    for hit in _scan_forbidden_phrases(json.dumps(results_doc.get("claim_boundary_note", "")), forbidden_phrases):
        violations.append({"gate": "wording_guard", "detail": f"Forbidden phrase '{hit}' in claim_boundary_note"})

    # 4. Records Appendix B schema, provenance, and wording check
    records = results_doc.get("records")
    if not isinstance(records, list) or not records:
        violations.append({"gate": "schema", "detail": "results.json 'records' must be a non-empty list"})
        records = []

    for idx, rec in enumerate(records):
        if not isinstance(rec, dict):
            violations.append({"gate": "schema", "detail": f"records[{idx}] must be an object"})
            continue
        missing_fields = [f for f in REQUIRED_APPENDIX_B_FIELDS if f not in rec]
        if missing_fields:
            violations.append(
                {"gate": "schema", "detail": f"records[{idx}] missing Appendix B fields: {missing_fields}"}
            )
            continue

        grade = rec.get("evidence_grade")
        reason = rec.get("evidence_reason")
        if grade not in VALID_GRADES:
            violations.append({"gate": "schema", "detail": f"records[{idx}] invalid evidence_grade '{grade}'"})
        if not isinstance(reason, str) or not reason.strip():
            violations.append({"gate": "schema", "detail": f"records[{idx}] missing plain-English evidence_reason"})

        cat = rec.get("category")
        if cat not in VALID_CATEGORIES:
            violations.append({"gate": "schema", "detail": f"records[{idx}] invalid category '{cat}'"})

        t_level = rec.get("target_level")
        if t_level not in (0, 1, 2):
            violations.append({"gate": "schema", "detail": f"records[{idx}] invalid target_level '{t_level}'"})

        score = rec.get("score")
        lo = rec.get("interval_low")
        hi = rec.get("interval_high")
        if score is not None:
            if lo is None or hi is None or float(lo) > float(hi):
                violations.append(
                    {"gate": "schema", "detail": f"records[{idx}] has scored value with invalid interval ({lo}, {hi})"}
                )
            checksums = rec.get("source_checksums")
            if not isinstance(checksums, dict) or not checksums:
                violations.append(
                    {"gate": "provenance", "detail": f"records[{idx}] ({rec.get('site_id')}, {rec.get('date')}) missing source_checksums"}
                )
            else:
                for src_k, sha in checksums.items():
                    if not isinstance(sha, str) or not HEX_64.match(sha):
                        violations.append(
                            {"gate": "provenance", "detail": f"records[{idx}] invalid SHA256 for '{src_k}'"}
                        )

        # Wording guard per record
        check_text = " ".join(
            str(rec.get(k, ""))
            for k in ("evidence_reason", "score_scale", "attribution_note")
        )
        for hit in _scan_forbidden_phrases(check_text, forbidden_phrases):
            violations.append(
                {"gate": "wording_guard", "detail": f"records[{idx}] contains forbidden phrase '{hit}'"}
            )
        if t_level == 0:
            for hit in _scan_forbidden_phrases(check_text, l0_forbidden):
                violations.append(
                    {"gate": "wording_guard", "detail": f"records[{idx}] Level 0 claims concentration unit '{hit}'"}
                )

    # 5. DEC-013 run record check
    if run_record is not None:
        for err in check_model_run_record.validate_run_record(run_record, source_name="run_record"):
            violations.append({"gate": "dec_013_run_record", "detail": err})

    # 6. Static repo guards (RNG & Colab-only fitting)
    if run_repo_static_guards:
        for err in check_no_rng.check_directory(REPO_ROOT / "pipeline"):
            violations.append({"gate": "rng_guard", "detail": err})
        for err in check_no_local_fit.check_repo(REPO_ROOT):
            violations.append({"gate": "colab_fit_guard", "detail": err})

    status = "PASS" if not violations else "BLOCKED"
    return {
        "gate_status": status,
        "violation_count": len(violations),
        "violations": violations,
        "record_count": len(records),
        "plain_english_summary": (
            f"Release gate PASSED ({len(records)} records verified; safe to promote)."
            if status == "PASS"
            else f"Release gate BLOCKED with {len(violations)} violation(s); last good release kept active."
        ),
    }
