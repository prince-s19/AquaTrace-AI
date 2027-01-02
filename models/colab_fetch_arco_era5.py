"""Backup Copernicus ERA5 monthly fetcher from Google Cloud ARCO-ERA5 (zero CDS queue).

Purpose (DEC-018, DEC-065):
- Bypasses ECMWF CDS queue saturation (`Queued: 2000` / `403` risk) when downloading
  real historical ERA5 reanalysis for 2021-2026.
- Pulls the EXACT same 4 single-level variables from the official public mirror
  `gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3` (CC BY 4.0)
  with anonymous GCS access (zero credentials or API keys required).
- Converts hourly `total_precipitation` (m/hour) to the exact CDS monthly-averaged
  convention (`m/day`) via `monthly_mean(hourly) * 24.0`.
- Writes a NetCDF file and a verified SHA-256 provenance receipt compatible with
  `models/colab_prepare_dataset.py` with zero changes.
- Includes `--compare-with-cds` so Colab users can numerically verify agreement
  (MAE, RMSE, max abs diff) against an existing CDS year (e.g. 2021 or 2025).
- Contains ZERO model fitting calls (DEC-013), ZERO RNG (DEC-018), and ZERO secrets.
"""

from __future__ import annotations

import argparse
import calendar
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.provenance import get_git_commit_hash, write_provenance_record  # noqa: E402

ARCO_ZARR_URL = "gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
ARCO_VARS = {
    "2m_temperature": "t2m",
    "10m_u_component_of_wind": "u10",
    "10m_v_component_of_wind": "v10",
    "total_precipitation": "tp",
}


def date_window_for_year(year: int, end_month: int = 12) -> tuple[str, str]:
    """Return ISO start/end dates matching ci/run_b3_download.py."""
    if year < 2015 or year > 2035:
        raise ValueError(f"year must be in 2015..2035, got {year}")
    if end_month < 1 or end_month > 12:
        raise ValueError(f"end_month must be in 1..12, got {end_month}")
    last_day = calendar.monthrange(year, end_month)[1]
    return f"{year:04d}-01-01", f"{year:04d}-{end_month:02d}-{last_day:02d}"


def build_arco_request_metadata(
    *,
    year: int,
    end_month: int,
    bbox_nwse: list[float],
    zarr_url: str = ARCO_ZARR_URL,
) -> dict[str, Any]:
    """Build deterministic request provenance metadata matching CDS conventions."""
    start_date, end_date = date_window_for_year(year, end_month)
    return {
        "request_id": f"bay_of_bengal_era5_{start_date}_{end_date}",
        "start_date": start_date,
        "end_date": end_date,
        "relative_file_path": f"era5/bay_of_bengal_{start_date}_{end_date}.nc",
        "zarr_url": zarr_url,
        "parameters": {
            "source_mirror": "google_cloud_arco_era5_zarr_v3",
            "variables_source": list(ARCO_VARS.keys()),
            "variables_output": list(ARCO_VARS.values()),
            "tp_conversion": "monthly_mean(hourly_m) * 24.0 -> m/day (matches CDS moda)",
            "year": [f"{year:04d}"],
            "month": [f"{m:02d}" for m in range(1, end_month + 1)],
            "area_nwse": bbox_nwse,
            "data_format": "netcdf",
        },
    }


def _slice_lat_lon(ds: Any, bbox_nwse: list[float]) -> Any:
    """Slice latitude & longitude safely regardless of ascending/descending order."""
    north, west, south, east = (float(x) for x in bbox_nwse)
    lat_vals = ds["latitude"].values
    if float(lat_vals[0]) > float(lat_vals[-1]):
        lat_slice = slice(north, south)
    else:
        lat_slice = slice(south, north)
    return ds.sel(latitude=lat_slice, longitude=slice(west, east))


def fetch_arco_era5_year(
    *,
    year: int,
    end_month: int,
    out_raw_dir: Path,
    provenance_dir: Path,
    zarr_url: str = ARCO_ZARR_URL,
) -> dict[str, Any]:
    """Download one calendar year of Bay of Bengal ERA5 monthly means from ARCO-ERA5."""
    import numpy as np
    import xarray as xr

    study_cfg = json.loads((REPO_ROOT / "config" / "study.json").read_text(encoding="utf-8"))["constants"]
    bbox_nwse = list(study_cfg["regional_bbox_nwse"]["value"])
    meta = build_arco_request_metadata(
        year=year,
        end_month=end_month,
        bbox_nwse=bbox_nwse,
        zarr_url=zarr_url,
    )
    start_date = meta["start_date"]
    end_date = meta["end_date"]

    ds = xr.open_zarr(
        zarr_url,
        chunks=None,
        storage_options={"token": "anon"},
    )
    try:
        missing_vars = [v for v in ARCO_VARS if v not in ds.data_vars]
        if missing_vars:
            raise KeyError(f"ARCO-ERA5 store missing expected variables: {missing_vars}")

        sub = _slice_lat_lon(ds[list(ARCO_VARS.keys())], bbox_nwse)
        sub = sub.sel(time=slice(f"{start_date}T00:00:00", f"{end_date}T23:59:59"))
        if sub.sizes.get("time", 0) == 0:
            raise RuntimeError(f"ARCO-ERA5 returned 0 hourly steps for {start_date}..{end_date}")

        # Load into memory once (Bay of Bengal 1 yr hourly ~45 MB float32 total).
        sub = sub.load()

        expected_months = [f"{year:04d}-{m:02d}" for m in range(1, end_month + 1)]
        present_months = sorted({str(t)[:7] for t in sub["time"].values})
        missing_months = [m for m in expected_months if m not in present_months]
        if missing_months:
            raise RuntimeError(
                f"ARCO-ERA5 missing requested months {missing_months} (latest available hour: "
                f"{str(sub['time'].values[-1])[:13]}). Try a smaller --end-month."
            )

        monthly = sub.resample(time="MS").mean(dim="time", skipna=True)
        # Convert hourly accumulation (m/hr) -> CDS monthly-averaged daily mean (m/day).
        monthly["total_precipitation"] = monthly["total_precipitation"] * 24.0
        monthly = monthly.rename(ARCO_VARS).rename({"time": "valid_time"})

        for short_name, long_meta in (
            ("t2m", {"long_name": "2 metre temperature", "units": "K"}),
            ("u10", {"long_name": "10 metre U wind component", "units": "m s**-1"}),
            ("v10", {"long_name": "10 metre V wind component", "units": "m s**-1"}),
            ("tp", {"long_name": "Total precipitation (mean daily rate)", "units": "m/day"}),
        ):
            monthly[short_name].attrs.update(long_meta)
            if not bool(np.isfinite(monthly[short_name].values).any()):
                raise RuntimeError(f"ARCO-ERA5 produced all-NaN values for {short_name} ({year})")

        monthly.attrs["source_mirror"] = zarr_url
        monthly.attrs["note"] = "Hourly ARCO-ERA5 aggregated to monthly means matching CDS stream=moda."

        target_path = out_raw_dir / meta["relative_file_path"]
        target_path.parent.mkdir(parents=True, exist_ok=True)
        monthly.to_netcdf(target_path)
    finally:
        ds.close()

    commit_hash = get_git_commit_hash(REPO_ROOT)
    receipt_path = write_provenance_record(
        provenance_dir,
        request_id=meta["request_id"],
        source_url=zarr_url,
        product_name="reanalysis-era5-single-levels-monthly-means (ARCO-ERA5 mirror)",
        product_version="ERA5 / ARCO-ERA5 zarr-v3",
        request_parameters=meta["parameters"],
        licence_and_attribution="Copernicus Climate Change Service / Google Cloud ARCO-ERA5 (CC BY 4.0)",
        raw_file=target_path,
        relative_file_path=meta["relative_file_path"],
        downloader_commit_hash=commit_hash,
    )
    return {
        "year": year,
        "end_month": end_month,
        "output_nc": str(target_path),
        "provenance_json": str(receipt_path),
        "months": present_months,
        "size_bytes": target_path.stat().st_size,
    }


def compare_arco_vs_cds(arco_nc: Path, cds_nc: Path) -> dict[str, dict[str, float]]:
    """Quantify numerical agreement between ARCO-ERA5 monthly NetCDF and CDS monthly NetCDF."""
    import numpy as np
    import xarray as xr

    da = xr.open_dataset(arco_nc)
    dc = xr.open_dataset(cds_nc)
    try:
        t_a = "valid_time" if "valid_time" in da.coords or "valid_time" in da.dims else "time"
        t_c = "valid_time" if "valid_time" in dc.coords or "valid_time" in dc.dims else "time"
        metrics: dict[str, dict[str, float]] = {}
        for var in ("t2m", "u10", "v10", "tp"):
            if var not in da.data_vars or var not in dc.data_vars:
                continue
            a = np.asarray(da[var].values, dtype=float)
            c = np.asarray(dc[var].values, dtype=float)
            if a.shape != c.shape:
                min_t = min(da.sizes[t_a], dc.sizes[t_c])
                a = a[:min_t]
                c = c[:min_t]
            diff = a - c
            finite = np.isfinite(diff)
            if not finite.any():
                continue
            d = diff[finite]
            metrics[var] = {
                "mae": round(float(np.mean(np.abs(d))), 8),
                "rmse": round(float(np.sqrt(np.mean(d * d))), 8),
                "max_abs_diff": round(float(np.max(np.abs(d))), 8),
            }
        return metrics
    finally:
        da.close()
        dc.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch ERA5 monthly means from Google Cloud ARCO-ERA5 (zero CDS queue)."
    )
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--end-month", type=int, default=12)
    parser.add_argument("--out-raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--provenance-dir", type=Path, default=Path("release/provenance"))
    parser.add_argument("--zarr-url", default=ARCO_ZARR_URL)
    parser.add_argument("--dry-run", action="store_true", help="Print planned ARCO-ERA5 metadata only.")
    parser.add_argument(
        "--compare-with-cds",
        type=Path,
        default=None,
        help="Optional existing CDS NetCDF path to verify numerical agreement.",
    )
    args = parser.parse_args(argv)

    if args.dry_run:
        study_cfg = json.loads((REPO_ROOT / "config" / "study.json").read_text(encoding="utf-8"))["constants"]
        bbox = list(study_cfg["regional_bbox_nwse"]["value"])
        print(json.dumps(build_arco_request_metadata(
            year=args.year,
            end_month=args.end_month,
            bbox_nwse=bbox,
            zarr_url=args.zarr_url,
        ), indent=2))
        return 0

    result = fetch_arco_era5_year(
        year=args.year,
        end_month=args.end_month,
        out_raw_dir=args.out_raw_dir,
        provenance_dir=args.provenance_dir,
        zarr_url=args.zarr_url,
    )
    if args.compare_with_cds is not None and args.compare_with_cds.is_file():
        result["cds_agreement"] = compare_arco_vs_cds(Path(result["output_nc"]), args.compare_with_cds)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
