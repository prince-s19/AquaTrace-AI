"""Pointer-only release rollback utility (Blueprint v2.0 Section 18, DEC-043).

Switches release/current.json back to a previous version strictly by verifying
SHA256 checksums of the target version directory — never reruns the pipeline.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from typing import Any


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rollback_pointer(
    *,
    release_dir: Path,
    target_version: str | None = None,
    expected_results_sha256: str | None = None,
    expected_geojson_sha256: str | None = None,
) -> dict[str, Any]:
    """Repoint release/current.json to target_version after verifying file SHA256 hashes."""
    pointer_path = release_dir / "current.json"
    if not pointer_path.is_file():
        raise FileNotFoundError(f"Missing release pointer: {pointer_path}")
    current = json.loads(pointer_path.read_text(encoding="utf-8"))

    chosen_version = target_version or current.get("previous_release_version")
    if not chosen_version:
        raise ValueError("No previous_release_version recorded and no --target-version provided.")

    version_dir = release_dir / "versions" / chosen_version
    results_file = version_dir / "results.json"
    geojson_file = version_dir / "sites.geojson"
    if not results_file.is_file() or not geojson_file.is_file():
        raise FileNotFoundError(f"Target version bundle incomplete in {version_dir}")

    actual_r = _sha256(results_file)
    actual_g = _sha256(geojson_file)
    if expected_results_sha256 and actual_r != expected_results_sha256:
        raise ValueError(
            f"Rollback refused: results.json SHA256 mismatch ({actual_r} != {expected_results_sha256})."
        )
    if expected_geojson_sha256 and actual_g != expected_geojson_sha256:
        raise ValueError(
            f"Rollback refused: sites.geojson SHA256 mismatch ({actual_g} != {expected_geojson_sha256})."
        )

    updated = {
        "active_release_version": chosen_version,
        "previous_release_version": current.get("active_release_version"),
        "results_path": f"versions/{chosen_version}/results.json",
        "results_sha256": actual_r,
        "geojson_path": f"versions/{chosen_version}/sites.geojson",
        "geojson_sha256": actual_g,
        "promoted_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "rolled_back_from": current.get("active_release_version"),
    }
    pointer_path.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
    return updated


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pointer-only release rollback utility")
    parser.add_argument(
        "--release-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "release",
    )
    parser.add_argument("--target-version", default=None)
    parser.add_argument("--expected-results-sha256", default=None)
    parser.add_argument("--expected-geojson-sha256", default=None)
    args = parser.parse_args(argv)

    try:
        updated = rollback_pointer(
            release_dir=args.release_dir,
            target_version=args.target_version,
            expected_results_sha256=args.expected_results_sha256,
            expected_geojson_sha256=args.expected_geojson_sha256,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(updated, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
