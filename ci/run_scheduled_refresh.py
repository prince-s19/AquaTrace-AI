"""B13 scheduled refresh orchestrator (scoring & release gate ONLY — never trains, DEC-013).

Modes:
- dry-run:             Verify guards, DEC-013 run record, and active release hashes (zero network, zero writes).
- refresh:             Verify active release bundle through the 7-check Stage 11 gate and write run record.
                       Never overwrites release/current.json directly on failure.
- forced-failure-test: Inject a FIXTURE, NOT DATA broken-audit candidate, confirm the gate BLOCKS it,
                       confirm release/current.json is byte-for-byte unchanged, and emit a failure record.
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ci import check_model_run_record, check_no_local_fit, check_no_rng  # noqa: E402
from pipeline.incremental_refresh import (  # noqa: E402
    merge_and_promote_month,
    previous_completed_month,
)
from pipeline.release_gate import run_release_gate  # noqa: E402
from service.model_loader import ModelVerificationError, load_verified_model  # noqa: E402


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_commit_sha() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
        return out
    except Exception:
        return "unknown"


def _verify_pointer_hashes(release_dir: Path) -> dict[str, Any]:
    pointer_path = release_dir / "current.json"
    if not pointer_path.is_file():
        raise FileNotFoundError(f"Missing release pointer: {pointer_path}")
    pointer = json.loads(pointer_path.read_text(encoding="utf-8"))

    results_path = release_dir / pointer["results_path"]
    geojson_path = release_dir / pointer["geojson_path"]
    if not results_path.is_file():
        raise FileNotFoundError(f"Missing versioned results file: {results_path}")
    if not geojson_path.is_file():
        raise FileNotFoundError(f"Missing versioned GeoJSON file: {geojson_path}")

    actual_r = _sha256_file(results_path)
    actual_g = _sha256_file(geojson_path)
    if actual_r != pointer["results_sha256"]:
        raise ValueError(
            f"results.json SHA256 mismatch: expected {pointer['results_sha256']}, got {actual_r}"
        )
    if actual_g != pointer["geojson_sha256"]:
        raise ValueError(
            f"sites.geojson SHA256 mismatch: expected {pointer['geojson_sha256']}, got {actual_g}"
        )
    return pointer


def _run_static_guards() -> tuple[bool, list[str]]:
    errors: list[str] = []
    for dirname in ("pipeline", "service"):
        errors.extend(check_no_rng.check_directory(REPO_ROOT / dirname))
    errors.extend(check_no_local_fit.check_repo(REPO_ROOT))
    _, rec_errors = check_model_run_record.check_repo(REPO_ROOT)
    errors.extend(rec_errors)
    return len(errors) == 0, errors


def _active_model_version() -> str:
    for candidate in (REPO_ROOT / "models" / "ridge_run_record.json", REPO_ROOT / "models" / "run_record.json"):
        if candidate.is_file():
            try:
                rec = json.loads(candidate.read_text(encoding="utf-8"))
                mv = rec.get("model_version")
                if isinstance(mv, str) and mv.strip():
                    return mv.strip()
            except Exception:
                continue
    return "unknown"


def run_refresh(
    *,
    mode: str,
    release_dir: Path | None = None,
    output_dir: Path | None = None,
    trigger: str = "manual",
    month_rows_path: Path | None = None,
    target_month: str | None = None,
    model_path: Path | None = None,
    run_record_path: Path | None = None,
    new_release_version: str | None = None,
) -> tuple[int, dict[str, Any]]:
    started_at = _utc_now()
    t0 = time.monotonic()
    rel_dir = release_dir or (REPO_ROOT / "release")
    out_dir = output_dir or (REPO_ROOT / "ci" / "refresh_output")
    out_dir.mkdir(parents=True, exist_ok=True)

    pointer_path = rel_dir / "current.json"
    pointer_bytes_before = pointer_path.read_bytes() if pointer_path.is_file() else b""
    pointer_before = json.loads(pointer_bytes_before.decode("utf-8")) if pointer_bytes_before else {}
    version_before = pointer_before.get("active_release_version")

    guards_ok, guard_errors = _run_static_guards()
    if not guards_ok:
        record = {
            "mode": mode,
            "trigger": trigger,
            "started_at_utc": started_at,
            "completed_at_utc": _utc_now(),
            "duration_seconds": round(time.monotonic() - t0, 3),
            "git_commit_hash": _git_commit_sha(),
            "gate_status": "BLOCKED",
            "active_release_version_before": version_before,
            "active_release_version_after": version_before,
            "pointer_preserved": True,
            "alert_emitted": True,
            "reason": "Static DEC-013/DEC-018 guard check failed: " + "; ".join(guard_errors),
        }
        (out_dir / "refresh_run_record.json").write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf-8"
        )
        return 1, record

    pointer = _verify_pointer_hashes(rel_dir)

    if mode == "dry-run":
        record = {
            "mode": mode,
            "trigger": trigger,
            "started_at_utc": started_at,
            "completed_at_utc": _utc_now(),
            "duration_seconds": round(time.monotonic() - t0, 3),
            "git_commit_hash": _git_commit_sha(),
            "model_version": _active_model_version(),
            "gate_status": "DRY_RUN_PASS",
            "active_release_version_before": version_before,
            "active_release_version_after": pointer["active_release_version"],
            "pointer_preserved": pointer_path.read_bytes() == pointer_bytes_before,
            "network_calls_made": 0,
            "alert_emitted": False,
        }
        (out_dir / "refresh_run_record.json").write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf-8"
        )
        return 0, record

    if mode == "incremental-score":
        mdl_path = model_path or (REPO_ROOT / "models" / "ridge_bundle.json")
        rec_path = run_record_path or (REPO_ROOT / "models" / "ridge_run_record.json")
        t_month = target_month or previous_completed_month(datetime.now(timezone.utc).date())
        if not mdl_path.is_file() or not rec_path.is_file():
            record = {
                "mode": mode,
                "trigger": trigger,
                "target_month": t_month,
                "started_at_utc": started_at,
                "completed_at_utc": _utc_now(),
                "duration_seconds": round(time.monotonic() - t0, 3),
                "git_commit_hash": _git_commit_sha(),
                "gate_status": "SKIPPED_AWAITING_RIDGE_BUNDLE",
                "active_release_version_before": version_before,
                "active_release_version_after": version_before,
                "pointer_preserved": pointer_path.read_bytes() == pointer_bytes_before,
                "alert_emitted": False,
            }
            (out_dir / "refresh_run_record.json").write_text(
                json.dumps(record, indent=2) + "\n", encoding="utf-8"
            )
            return 0, record

        rows_file = month_rows_path or (
            Path(os.environ["INCREMENTAL_MONTH_ROWS"])
            if os.environ.get("INCREMENTAL_MONTH_ROWS")
            else None
        )
        if rows_file is None or not rows_file.is_file():
            record = {
                "mode": mode,
                "trigger": trigger,
                "target_month": t_month,
                "started_at_utc": started_at,
                "completed_at_utc": _utc_now(),
                "duration_seconds": round(time.monotonic() - t0, 3),
                "git_commit_hash": _git_commit_sha(),
                "gate_status": "SKIPPED_NO_MONTH_ROWS",
                "active_release_version_before": version_before,
                "active_release_version_after": version_before,
                "pointer_preserved": pointer_path.read_bytes() == pointer_bytes_before,
                "alert_emitted": False,
            }
            (out_dir / "refresh_run_record.json").write_text(
                json.dumps(record, indent=2) + "\n", encoding="utf-8"
            )
            return 0, record

        try:
            model = load_verified_model(mdl_path, rec_path)
            run_rec = json.loads(rec_path.read_text(encoding="utf-8"))
            month_rows = json.loads(rows_file.read_text(encoding="utf-8"))
            release_cfg = {
                k: v["value"]
                for k, v in json.loads((REPO_ROOT / "config" / "release.json").read_text(encoding="utf-8"))["constants"].items()
            }
            with (REPO_ROOT / "data" / "reference" / "sites.csv").open("r", encoding="utf-8", newline="") as fh:
                sites = list(csv.DictReader(fh))
            result = merge_and_promote_month(
                release_dir=rel_dir,
                model=model,
                run_record=run_rec,
                month_rows=month_rows,
                target_month=t_month,
                sites=sites,
                release_config=release_cfg,
                git_commit_hash=_git_commit_sha(),
                new_release_version=new_release_version,
                run_repo_static_guards=True,
            )
        except (ModelVerificationError, ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
            record = {
                "mode": mode,
                "trigger": trigger,
                "target_month": t_month,
                "started_at_utc": started_at,
                "completed_at_utc": _utc_now(),
                "duration_seconds": round(time.monotonic() - t0, 3),
                "git_commit_hash": _git_commit_sha(),
                "gate_status": "BLOCKED",
                "reason": str(exc),
                "active_release_version_before": version_before,
                "active_release_version_after": version_before,
                "pointer_preserved": pointer_path.read_bytes() == pointer_bytes_before,
                "alert_emitted": True,
            }
            (out_dir / "refresh_run_record.json").write_text(
                json.dumps(record, indent=2) + "\n", encoding="utf-8"
            )
            return 1, record

        ok = bool(result["promoted"])
        after_pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
        record = {
            "mode": mode,
            "trigger": trigger,
            "target_month": t_month,
            "started_at_utc": started_at,
            "completed_at_utc": _utc_now(),
            "duration_seconds": round(time.monotonic() - t0, 3),
            "git_commit_hash": _git_commit_sha(),
            "model_version": model.model_version,
            "gate_status": result["gate"]["gate_status"],
            "violation_count": result["gate"]["violation_count"],
            "new_rows_scored": result["new_rows_scored"],
            "new_rows_total": result["new_rows_total"],
            "historical_rows_preserved": result["historical_rows_preserved"],
            "active_release_version_before": version_before,
            "active_release_version_after": after_pointer["active_release_version"],
            "pointer_preserved": (pointer_path.read_bytes() == pointer_bytes_before) if not ok else False,
            "alert_emitted": not ok,
        }
        (out_dir / "refresh_run_record.json").write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf-8"
        )
        return (0 if ok else 1), record

    if mode == "forced-failure-test":
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            broken_results = {
                "fixture_label": "FIXTURE, NOT DATA",
                "release_version": "fixture-broken-candidate",
                "data_freshness_label": "live map",
                "claim_boundary_note": "safe beach test",
                "leakage_audit_status": "FAIL",
                "records": [],
            }
            broken_audit = {
                "fixture_label": "FIXTURE, NOT DATA",
                "audit_status": "FAIL",
                "violation_count": 2,
            }
            gate_result = run_release_gate(
                results_doc=broken_results,
                audit_report=broken_audit,
                run_repo_static_guards=True,
            )
            failure_rec = {
                "fixture_label": "FIXTURE, NOT DATA",
                "recorded_at_utc": _utc_now(),
                "candidate_version": "fixture-broken-candidate",
                "gate_status": gate_result["gate_status"],
                "violation_count": gate_result["violation_count"],
                "violations": gate_result["violations"],
                "active_release_preserved": version_before,
            }
            (tmp_path / "failure_check.json").write_text(
                json.dumps(failure_rec, indent=2), encoding="utf-8"
            )
            (out_dir / "release_failure_record.json").write_text(
                json.dumps(failure_rec, indent=2) + "\n", encoding="utf-8"
            )

        pointer_unchanged = pointer_path.read_bytes() == pointer_bytes_before
        test_passed = gate_result["gate_status"] == "BLOCKED" and pointer_unchanged
        record = {
            "mode": mode,
            "trigger": trigger,
            "started_at_utc": started_at,
            "completed_at_utc": _utc_now(),
            "duration_seconds": round(time.monotonic() - t0, 3),
            "git_commit_hash": _git_commit_sha(),
            "gate_status": "BLOCKED_AS_EXPECTED" if test_passed else "TEST_FAILED",
            "blocked_violation_count": gate_result["violation_count"],
            "active_release_version_before": version_before,
            "active_release_version_after": version_before,
            "pointer_preserved": pointer_unchanged,
            "alert_emitted": True,
        }
        (out_dir / "refresh_run_record.json").write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf-8"
        )
        return (0 if test_passed else 1), record

    # mode == "refresh": verify active release bundle through the Stage 11 release gate.
    # Never trains (DEC-013); promotes only via PR/branch review (DEC-043 Option A).
    results_doc = json.loads((rel_dir / pointer["results_path"]).read_text(encoding="utf-8"))
    run_rec_path = REPO_ROOT / "models" / "run_record.json"
    run_rec = json.loads(run_rec_path.read_text(encoding="utf-8")) if run_rec_path.is_file() else None
    gate = run_release_gate(
        results_doc=results_doc,
        audit_report={
            "audit_status": results_doc.get("leakage_audit_status"),
            "violation_count": 0 if results_doc.get("leakage_audit_status") == "PASS" else 1,
        },
        run_record=run_rec,
        run_repo_static_guards=True,
    )
    ok = gate["gate_status"] == "PASS"
    record = {
        "mode": mode,
        "trigger": trigger,
        "started_at_utc": started_at,
        "completed_at_utc": _utc_now(),
        "duration_seconds": round(time.monotonic() - t0, 3),
        "git_commit_hash": _git_commit_sha(),
        "model_version": run_rec.get("model_version") if isinstance(run_rec, dict) else "unknown",
        "gate_status": gate["gate_status"],
        "violation_count": gate["violation_count"],
        "active_release_version_before": version_before,
        "active_release_version_after": pointer["active_release_version"],
        "pointer_preserved": pointer_path.read_bytes() == pointer_bytes_before,
        "promotion_policy": "pr_review_required_per_DEC-043",
        "alert_emitted": not ok,
    }
    (out_dir / "refresh_run_record.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8"
    )
    return (0 if ok else 1), record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AquaTrace AI B13 scheduled refresh runner")
    parser.add_argument(
        "--mode",
        choices=("dry-run", "refresh", "incremental-score", "forced-failure-test"),
        default="dry-run",
    )
    parser.add_argument("--trigger", default=os.environ.get("GITHUB_EVENT_NAME", "manual"))
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--month-rows", type=Path, default=None)
    parser.add_argument("--target-month", default=None)
    parser.add_argument("--model-path", type=Path, default=None)
    parser.add_argument("--run-record-path", type=Path, default=None)
    parser.add_argument("--new-release-version", default=None)
    args = parser.parse_args(argv)

    exit_code, record = run_refresh(
        mode=args.mode,
        output_dir=args.output_dir,
        trigger=args.trigger,
        month_rows_path=args.month_rows,
        target_month=args.target_month,
        model_path=args.model_path,
        run_record_path=args.run_record_path,
        new_release_version=args.new_release_version,
    )
    summary = json.dumps(record, indent=2)
    print(summary)

    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as fh:
            fh.write(f"### AquaTrace Scheduled Refresh (`{args.mode}`)\n\n")
            fh.write(f"```json\n{summary}\n```\n")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
