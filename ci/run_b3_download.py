"""CLI runner for B3 provenance and real-data downloads (DEC-027, DEC-029).

Usage:
  python ci/run_b3_download.py --dry-run    # default: 0 network calls, 0 files written
  python ci/run_b3_download.py --download   # real downloads (requires H3 env vars)
"""

from __future__ import annotations

import argparse
import calendar
import importlib.util
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.download import build_regional_download_plan, run_downloads
from pipeline.provenance import get_git_commit_hash, verify_raw_provenance


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AquaTrace AI B3 downloader CLI")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--dry-run", action="store_true", help="List planned requests only (default)")
    group.add_argument("--download", action="store_true", help="Execute real downloads (requires H3 secrets)")
    parser.add_argument(
        "--scope",
        choices=("all", "reanalysis", "ewds", "stac"),
        default="all",
        help="Optional filter: all providers, reanalysis (ERA5+GloFAS), ewds (GloFAS only, bypasses CDS queue), or stac (Sentinel-2+gauges)",
    )
    parser.add_argument(
        "--year",
        type=int,
        default=None,
        help="Optional single calendar year override (e.g. 2021..2026) for multi-year chunked downloads.",
    )
    parser.add_argument(
        "--end-month",
        type=int,
        default=12,
        help="Optional last month (1..12) when using --year (e.g. 11 if Dec consolidated data is pending).",
    )
    args = parser.parse_args(argv)
    dry_run = not args.download

    if args.end_month < 1 or args.end_month > 12:
        parser.error("--end-month must be between 1 and 12.")
    if args.year is not None and (args.year < 2015 or args.year > 2035):
        parser.error("--year must be between 2015 and 2035 (Sentinel-2 era).")

    config_schema = _load_module("config_schema_b3cli", REPO_ROOT / "config" / "schema.py")
    site_schema = _load_module("site_schema_b3cli", REPO_ROOT / "data" / "reference" / "schema.py")

    study_cfg = config_schema.validate_config_file(
        REPO_ROOT / "config" / "study.json",
        allow_pending=False,
    )
    sites = site_schema.validate_sites_csv(
        REPO_ROOT / "data" / "reference" / "sites.csv",
        allow_empty=False,
        check_strata_counts=True,
    )

    c = study_cfg["constants"]
    if args.year is not None:
        last_day = calendar.monthrange(args.year, args.end_month)[1]
        start_date = f"{args.year:04d}-01-01"
        end_date = f"{args.year:04d}-{args.end_month:02d}-{last_day:02d}"
    else:
        start_date = c["study_start_date"]["value"]
        end_date = c["study_end_date"]["value"]

    plan = build_regional_download_plan(
        sites,
        start_date=start_date,
        end_date=end_date,
        regional_bbox_nwse=c["regional_bbox_nwse"]["value"],
        gauge_access_sites=set(),
    )
    if args.scope == "reanalysis":
        plan = [r for r in plan if r.provider in ("cds_era5", "ewds_glofas")]
    elif args.scope == "ewds":
        plan = [r for r in plan if r.provider == "ewds_glofas"]
    elif args.scope == "stac":
        plan = [r for r in plan if r.provider in ("cdse_stac", "river_gauge")]

    commit_hash = get_git_commit_hash(REPO_ROOT)
    summary = run_downloads(
        plan,
        raw_dir=REPO_ROOT / "data" / "raw",
        provenance_dir=REPO_ROOT / "release" / "provenance",
        downloader_commit_hash=commit_hash,
        dry_run=dry_run,
    )

    print(f"B3 mode: {'dry-run' if dry_run else 'download'} | window: {start_date}..{end_date} | commit: {commit_hash[:12]}")
    print(f"Sites validated: {len(sites)} | Planned items: {len(plan)}")
    print(json.dumps({k: len(v) for k, v in summary.items()}, indent=2))

    if dry_run:
        for line in summary["planned"][:6]:
            print(" ", line)
        if len(summary["planned"]) > 6:
            print(f"  ... ({len(summary['planned']) - 6} more planned items)")
        return 0

    errors = verify_raw_provenance(
        REPO_ROOT / "data" / "raw",
        REPO_ROOT / "release" / "provenance",
    )
    if errors:
        for err in errors:
            print(f"PROVENANCE ERROR: {err}", file=sys.stderr)
        return 1
    print("Provenance verification passed for all files in data/raw/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
