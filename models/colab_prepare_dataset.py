"""Colab real-data extractor building audited B6/B7 inputs from B3 Drive backups.

Strictly enforces DEC-018 (real data only):
- Verifies SHA256 checksums of backed-up ERA5, GloFAS, and Sentinel-2 STAC files
  against committed release/provenance/*.provenance.json receipts.
- Extracts real monthly GloFAS discharge (wet-cell matching via pipeline.predictors)
  and real ERA5 weather (tp, u10/v10 wind speed, t2m) using xarray/netCDF4.
- Queries real Copernicus CDSE Sentinel Hub Statistical API (OAuth bearer token from
  CDSE_CLIENT_ID / CDSE_CLIENT_SECRET env vars) for SCL-masked monthly median
  reflectance (B02, B03, B04, B08) over each exact 5 km site buffer — zero huge SAFE
  downloads and zero fake pixels.
- Computes spectral indices strictly via pipeline.satellite_indices, builds targets via
  pipeline.targets, and executes Stage 7 leakage audit via pipeline.leakage_audit.
- Contains ZERO model fitting calls (DEC-013) and ZERO random generators (DEC-018).
"""

from __future__ import annotations

import argparse
import calendar
import csv
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.download import _site_bbox_wsen  # noqa: E402
from pipeline.leakage_audit import run_leakage_audit  # noqa: E402
from pipeline.predictors import (  # noqa: E402
    build_predictor_table,
    generate_study_months,
    load_provenance_checksums,
    match_nearest_wet_glofas_cell,
)
from pipeline.satellite_indices import compute_spectral_indices  # noqa: E402
from pipeline.targets import build_target_table  # noqa: E402

CDSE_TOKEN_URL = (
    "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
)
CDSE_STATS_URL = "https://sh.dataspace.copernicus.eu/api/v1/statistics"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_sites_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def build_scl_masked_evalscript(excluded_scl_classes: list[int]) -> str:
    """Build CDSE Evalscript v3 masking out excluded SCL classes and returning reflectance."""
    cond = " && ".join(f"samples.SCL !== {int(cls)}" for cls in excluded_scl_classes)
    return f"""//VERSION=3
function setup() {{
    return {{
        input: [{{
            bands: ["B02", "B03", "B04", "B05", "B08", "SCL", "dataMask"],
            units: ["REFLECTANCE", "REFLECTANCE", "REFLECTANCE", "REFLECTANCE", "REFLECTANCE", "DN", "DN"]
        }}],
        output: [
            {{ id: "bands", bands: 5, sampleType: "FLOAT32" }},
            {{ id: "dataMask", bands: 1 }}
        ]
    }};
}}

function evaluatePixel(samples) {{
    const valid = samples.dataMask === 1 && ({cond}) ? 1 : 0;
    return {{
        bands: [samples.B02, samples.B03, samples.B04, samples.B05, samples.B08],
        dataMask: [valid]
    }};
}}
"""


def verify_b3_checksum(file_path: Path, receipt_path: Path) -> str:
    """Verify a backed-up B3 file's SHA256 strictly matches its committed provenance receipt."""
    if not receipt_path.is_file():
        raise FileNotFoundError(f"Missing provenance receipt: {receipt_path}")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    expected = str(receipt["sha256"])
    actual = sha256_file(file_path)
    if actual != expected:
        raise ValueError(
            f"SHA256 mismatch for {file_path.name}: expected {expected}, got {actual} (DEC-018)."
        )
    return actual


def _find_extracted_file(search_roots: list[Path], rel_suffix: str) -> Path:
    """Find a file matching rel_suffix (e.g. 'era5/bay_of_bengal_...nc') inside extracted dirs."""
    norm_suffix = rel_suffix.replace("\\", "/")
    fname = Path(norm_suffix).name
    for root in search_roots:
        for candidate in root.rglob(fname):
            if candidate.is_file() and candidate.as_posix().endswith(norm_suffix):
                return candidate
        for candidate in root.rglob(fname):
            if candidate.is_file():
                return candidate
    raise FileNotFoundError(f"Could not find backed-up B3 file matching '{rel_suffix}'")


def _stage_raw_dir(raw_dir: Path, temp_root: Path) -> list[Path]:
    """Unzip any .zip archives inside raw_dir into temp_root; also search raw_dir directly."""
    roots = [raw_dir]
    for zpath in sorted(raw_dir.glob("*.zip")):
        out = temp_root / zpath.stem
        out.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zpath, "r") as zf:
            zf.extractall(out)
        roots.append(out)
    return roots


def _pick_coord_name(ds: Any, candidates: tuple[str, ...], kind: str) -> str:
    for name in candidates:
        if name in ds.coords or name in ds.dims:
            return name
    raise KeyError(f"Could not find {kind} coordinate among {list(ds.coords)} / {list(ds.dims)}")


def _pick_data_var(ds: Any, candidates: tuple[str, ...], label: str) -> str | None:
    for name in candidates:
        if name in ds.data_vars:
            return name
    for name in ds.data_vars:
        if any(c in name.lower() for c in candidates):
            return name
    return None


def _month_str(ts: Any) -> str:
    # Works for numpy.datetime64 or pandas.Timestamp
    return str(ts)[:7]


def extract_glofas_monthly(
    *,
    glofas_nc_path: Path,
    glofas_sha256: str,
    sites: list[dict[str, str]],
    max_search_deg: float,
    distance_downgrade_km: float,
) -> tuple[dict[tuple[str, str], dict[str, Any]], list[dict[str, Any]]]:
    """Read real GloFAS v4.0 NetCDF, match wet cells, aggregate daily -> monthly stats."""
    import numpy as np
    import xarray as xr

    ds = xr.open_dataset(glofas_nc_path)
    try:
        lat_name = _pick_coord_name(ds, ("latitude", "lat"), "latitude")
        lon_name = _pick_coord_name(ds, ("longitude", "lon"), "longitude")
        time_name = _pick_coord_name(ds, ("valid_time", "time"), "time")
        var_name = _pick_data_var(ds, ("avg_dis", "dis24", "discharge", "avg_river"), "GloFAS discharge")
        if var_name is None:
            raise KeyError(f"No discharge variable found in {list(ds.data_vars)}")

        da = ds[var_name]
        lats = np.asarray(ds[lat_name].values, dtype=float)
        lons = np.asarray(ds[lon_name].values, dtype=float)
        times = ds[time_name].values
        vals = np.asarray(da.values, dtype=float)

        # Ensure shape is (time, lat, lon)
        if da.dims != (time_name, lat_name, lon_name):
            da = da.transpose(time_name, lat_name, lon_name)
            vals = np.asarray(da.values, dtype=float)

        # Identify wet/active cells (any finite positive discharge during 2025).
        wet_mask = np.any(np.isfinite(vals) & (vals > 0.0), axis=0)
        wet_indices = np.argwhere(wet_mask)
        grid_cells = [
            {
                "cell_id": f"glofas_{lats[r]:.3f}_{lons[c]:.3f}",
                "lat": float(lats[r]),
                "lon": float(lons[c]),
                "is_wet": True,
                "row_idx": int(r),
                "col_idx": int(c),
            }
            for r, c in wet_indices
        ]
        cell_lookup = {c["cell_id"]: (c["row_idx"], c["col_idx"]) for c in grid_cells}

        month_indices: dict[str, list[int]] = {}
        for ti, ts in enumerate(times):
            month_indices.setdefault(_month_str(ts), []).append(ti)

        matches: list[dict[str, Any]] = []
        glofas_monthly: dict[tuple[str, str], dict[str, Any]] = {}
        for site in sites:
            site_id = site["site_id"]
            match = match_nearest_wet_glofas_cell(
                site_id=site_id,
                site_lat=float(site["latitude"]),
                site_lon=float(site["longitude"]),
                grid_cells=grid_cells,
                max_search_deg=max_search_deg,
                has_gauge=False,
                distance_downgrade_km=distance_downgrade_km,
            )
            matches.append(match)
            if match["cell_id"] is None:
                continue
            r_idx, c_idx = cell_lookup[match["cell_id"]]
            series = vals[:, r_idx, c_idx]
            for ym, idxs in sorted(month_indices.items()):
                sub = series[idxs]
                finite = sub[np.isfinite(sub)]
                if finite.size == 0:
                    continue
                glofas_monthly[(site_id, ym)] = {
                    "mean": float(np.mean(finite)),
                    "max": float(np.max(finite)),
                    "p90": float(np.percentile(finite, 90)),
                    "source_checksum": glofas_sha256,
                }
        return glofas_monthly, matches
    finally:
        ds.close()


def extract_era5_monthly(
    *,
    era5_path: Path,
    era5_sha256: str,
    sites: list[dict[str, str]],
    temp_root: Path,
) -> dict[tuple[str, str], dict[str, Any]]:
    """Read real ERA5 monthly NetCDF (or zip containing NetCDF) for the 24 sites."""
    import numpy as np
    import xarray as xr

    nc_files: list[Path] = []
    if zipfile.is_zipfile(era5_path):
        extract_dir = temp_root / "era5_inner"
        extract_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(era5_path, "r") as zf:
            zf.extractall(extract_dir)
        nc_files = sorted(extract_dir.rglob("*.nc"))
    else:
        nc_files = [era5_path]
    if not nc_files:
        raise FileNotFoundError(f"No .nc files found inside ERA5 archive {era5_path}")

    datasets = [xr.open_dataset(p) for p in nc_files]
    try:
        out: dict[tuple[str, str], dict[str, Any]] = {}
        for ds in datasets:
            lat_name = _pick_coord_name(ds, ("latitude", "lat"), "latitude")
            lon_name = _pick_coord_name(ds, ("longitude", "lon"), "longitude")
            time_name = _pick_coord_name(ds, ("valid_time", "time"), "time")

            tp_var = _pick_data_var(ds, ("tp", "total_precipitation"), "precipitation")
            t2m_var = _pick_data_var(ds, ("t2m", "2m_temperature"), "temperature")
            u10_var = _pick_data_var(ds, ("u10", "10m_u_component_of_wind"), "u10")
            v10_var = _pick_data_var(ds, ("v10", "10m_v_component_of_wind"), "v10")

            lats = np.asarray(ds[lat_name].values, dtype=float)
            lons = np.asarray(ds[lon_name].values, dtype=float)
            times = ds[time_name].values

            for site in sites:
                site_id = site["site_id"]
                r_idx = int(np.argmin(np.abs(lats - float(site["latitude"]))))
                c_idx = int(np.argmin(np.abs(lons - float(site["longitude"]))))
                sel = ds.isel({lat_name: r_idx, lon_name: c_idx})
                for ti, ts in enumerate(times):
                    ym = _month_str(ts)
                    rec = out.setdefault(
                        (site_id, ym),
                        {
                            "source_checksum": era5_sha256,
                            "precipitation": None,
                            "temperature_2m": None,
                            "wind_speed_10m": None,
                        },
                    )
                    if tp_var is not None:
                        v = float(sel[tp_var].isel({time_name: ti}).values)
                        if math.isfinite(v):
                            rec["precipitation"] = v
                    if t2m_var is not None:
                        v = float(sel[t2m_var].isel({time_name: ti}).values)
                        if math.isfinite(v):
                            rec["temperature_2m"] = v
                    if u10_var is not None and v10_var is not None:
                        u = float(sel[u10_var].isel({time_name: ti}).values)
                        v = float(sel[v10_var].isel({time_name: ti}).values)
                        if math.isfinite(u) and math.isfinite(v):
                            rec["wind_speed_10m"] = math.hypot(u, v)

        print(
            "ERA5 extracted non-null counts:",
            {
                "tp": sum(r["precipitation"] is not None for r in out.values()),
                "t2m": sum(r["temperature_2m"] is not None for r in out.values()),
                "wind10m": sum(r["wind_speed_10m"] is not None for r in out.values()),
            },
        )
        return out
    finally:
        for ds in datasets:
            ds.close()


def get_cdse_token() -> str:
    """Obtain CDSE OAuth bearer token strictly from env vars (never hardcoded)."""
    import requests

    cid = os.environ.get("CDSE_CLIENT_ID", "").strip()
    secret = os.environ.get("CDSE_CLIENT_SECRET", "").strip()
    if not cid or not secret:
        raise RuntimeError(
            "CDSE_CLIENT_ID and CDSE_CLIENT_SECRET are required to query real Sentinel-2 L2A "
            "reflectance via CDSE Statistical API. Add them in Google Colab Secrets (key icon)."
        )
    resp = requests.post(
        CDSE_TOKEN_URL,
        data={
            "client_id": cid,
            "client_secret": secret,
            "grant_type": "client_credentials",
        },
        timeout=30,
    )
    resp.raise_for_status()
    return str(resp.json()["access_token"])


def fetch_sentinel2_monthly_stats(
    *,
    sites: list[dict[str, str]],
    start_date: str,
    end_date: str,
    max_cloud_fraction: float,
    excluded_scl_classes: list[int],
) -> tuple[dict[tuple[str, str], dict[str, Any]], list[dict[str, Any]]]:
    """Fetch real SCL-masked monthly median reflectance per site from CDSE Statistical API."""
    import requests

    token = get_cdse_token()
    evalscript = build_scl_masked_evalscript(excluded_scl_classes)
    max_cloud_pct = int(round(max_cloud_fraction * 100))
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }

    optical_monthly: dict[tuple[str, str], dict[str, Any]] = {}
    receipts: list[dict[str, Any]] = []

    for site in sites:
        site_id = site["site_id"]
        bbox = _site_bbox_wsen(float(site["latitude"]), float(site["longitude"]), float(site["buffer_km"]))
        payload = {
            "input": {
                "bounds": {
                    "bbox": bbox,
                    "properties": {"crs": "http://www.opengis.net/def/crs/OGC/1.3/CRS84"},
                },
                "data": [
                    {
                        "type": "sentinel-2-l2a",
                        "dataFilter": {
                            "mosaickingOrder": "leastCC",
                            "maxCloudCoverage": max_cloud_pct,
                        },
                    }
                ],
            },
            "aggregation": {
                "timeRange": {
                    "from": f"{start_date}T00:00:00Z",
                    "to": f"{end_date}T23:59:59Z",
                },
                "aggregationInterval": {"of": "P1M"},
                "width": 100,
                "height": 100,
                "evalscript": evalscript,
            },
            "calculations": {
                "bands": {
                    "statistics": {
                        "default": {
                            "percentiles": {"k": [50]},
                        }
                    }
                }
            },
        }

        resp = None
        for attempt in range(5):
            r = requests.post(CDSE_STATS_URL, headers=headers, json=payload, timeout=90)
            if r.status_code == 429:
                wait = 2.0 * (2**attempt)
                print(f"[{site_id}] CDSE 429 backoff {wait:.1f}s...")
                time.sleep(wait)
                continue
            r.raise_for_status()
            resp = r
            break
        if resp is None:
            raise RuntimeError(f"CDSE Statistical API rate-limited repeatedly for {site_id}")

        raw_bytes = resp.content
        resp_sha = hashlib.sha256(raw_bytes).hexdigest()
        body = resp.json()
        receipts.append(
            {
                "site_id": site_id,
                "source_url": CDSE_STATS_URL,
                "retrieved_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "bbox_wsen": bbox,
                "max_cloud_coverage_pct": max_cloud_pct,
                "excluded_scl_classes": excluded_scl_classes,
                "sha256": resp_sha,
                "licence_and_attribution": "Contains modified Copernicus Sentinel data (ESA)",
            }
        )

        for bucket in body.get("data", []):
            ym = str(bucket["interval"]["from"])[:7]
            outputs = bucket.get("outputs", {}).get("bands", {}).get("bands", {})
            b_stats = [outputs.get(f"B{i}", {}).get("stats", {}) for i in range(5)]
            sample_count = int(b_stats[0].get("sampleCount", 0) or 0)
            nodata_count = int(b_stats[0].get("noDataCount", 0) or 0)
            valid_count = max(0, sample_count - nodata_count)
            valid_frac = (valid_count / sample_count) if sample_count > 0 else 0.0
            medians = [
                (
                    s.get("percentiles", {}).get("50.0")
                    if "50.0" in s.get("percentiles", {})
                    else s.get("percentiles", {}).get("50")
                )
                for s in b_stats
            ]

            if valid_count == 0 or any(m is None or m == "NaN" for m in medians):
                optical_monthly[(site_id, ym)] = {
                    "scene_count": 0,
                    "valid_pixel_fraction": round(valid_frac, 4),
                    "source_checksum": resp_sha,
                    "missing_reason": "no_valid_sentinel2_composite",
                }
                continue

            b02, b03, b04, b05, b08 = (float(m) for m in medians)
            indices = compute_spectral_indices(
                {"B02": b02, "B03": b03, "B04": b04, "B05": b05, "B08": b08}
            )
            turb = indices["turbidity_red"]
            b04_b03 = indices["turbidity_ratio_b04_b03"]
            ndvi = indices["ndvi"]
            ndwi = indices["ndwi"]
            ndci = indices["ndci"]
            optical_monthly[(site_id, ym)] = {
                "scene_count": 1,
                "valid_pixel_fraction": round(valid_frac, 4),
                "b04": b04,
                "b04_b03_ratio": None if not math.isfinite(b04_b03) else b04_b03,
                "ndvi": None if not math.isfinite(ndvi) else ndvi,
                "ndwi": None if not math.isfinite(ndwi) else ndwi,
                "turbidity_index": None if not math.isfinite(turb) else turb,
                "chlorophyll_index": None if not math.isfinite(ndci) else ndci,
                "spectral_flags": indices["flags"],
                "source_checksum": resp_sha,
            }

        print(f"Fetched CDSE monthly SCL-masked stats for {site_id}")
        time.sleep(1.0)

    return optical_monthly, receipts


def prepare_dataset(
    *,
    raw_dir: Path,
    output_dir: Path,
    reuse_optical_from: Path | None = None,
    year: int | None = None,
    end_month: int = 12,
    provenance_dir: Path | None = None,
) -> dict[str, Any]:
    """Run full verified real-data B6 + B7 + Stage 7 audit extraction."""
    sites = load_sites_csv(REPO_ROOT / "data" / "reference" / "sites.csv")
    study_cfg = json.loads((REPO_ROOT / "config" / "study.json").read_text(encoding="utf-8"))["constants"]
    sat_cfg = json.loads((REPO_ROOT / "config" / "satellite.json").read_text(encoding="utf-8"))["constants"]
    pred_cfg = json.loads((REPO_ROOT / "config" / "predictors.json").read_text(encoding="utf-8"))["constants"]
    target_cfg = json.loads((REPO_ROOT / "config" / "targets.json").read_text(encoding="utf-8"))["constants"]

    if year is not None:
        last_day = calendar.monthrange(year, end_month)[1]
        start_date = f"{year:04d}-01-01"
        end_date = f"{year:04d}-{end_month:02d}-{last_day:02d}"
    else:
        start_date = str(study_cfg["study_start_date"]["value"])
        end_date = str(study_cfg["study_end_date"]["value"])
    months = generate_study_months(start_date, end_date)
    prov_dir = provenance_dir or (REPO_ROOT / "release" / "provenance")
    known_checksums = load_provenance_checksums(prov_dir)

    with tempfile.TemporaryDirectory() as tmp:
        temp_root = Path(tmp)
        roots = _stage_raw_dir(raw_dir, temp_root)

        era5_file = _find_extracted_file(roots, f"era5/bay_of_bengal_{start_date}_{end_date}.nc")
        glofas_file = _find_extracted_file(roots, f"glofas/bay_of_bengal_{start_date}_{end_date}.nc")

        era5_sha = verify_b3_checksum(
            era5_file, prov_dir / f"bay_of_bengal_era5_{start_date}_{end_date}.provenance.json"
        )
        glofas_sha = verify_b3_checksum(
            glofas_file, prov_dir / f"bay_of_bengal_glofas_{start_date}_{end_date}.provenance.json"
        )
        for site in sites:
            sid = site["site_id"]
            stac_file = _find_extracted_file(roots, f"sentinel2/{sid}_{start_date}_{end_date}.stac.json")
            verify_b3_checksum(
                stac_file, prov_dir / f"{sid}_s2l2a_stac_{start_date}_{end_date}.provenance.json"
            )
        print("Verified SHA256 checksums for ERA5, GloFAS, and all 24 Sentinel-2 STAC receipts!")

        glofas_monthly, glofas_matches = extract_glofas_monthly(
            glofas_nc_path=glofas_file,
            glofas_sha256=glofas_sha,
            sites=sites,
            max_search_deg=float(pred_cfg["glofas_max_match_distance_deg"]["value"]),
            distance_downgrade_km=float(pred_cfg["glofas_distance_downgrade_km"]["value"]),
        )
        era5_monthly = extract_era5_monthly(
            era5_path=era5_file,
            era5_sha256=era5_sha,
            sites=sites,
            temp_root=temp_root,
        )

    if reuse_optical_from is not None and reuse_optical_from.is_file():
        prev_rows = json.loads(reuse_optical_from.read_text(encoding="utf-8"))
        prev_receipts_path = reuse_optical_from.parent / "optical_stats_provenance.json"
        optical_receipts = (
            json.loads(prev_receipts_path.read_text(encoding="utf-8"))
            if prev_receipts_path.is_file()
            else []
        )
        optical_monthly = {}
        for pr in prev_rows:
            optical_monthly[(str(pr["site_id"]), str(pr["month"]))] = {
                "scene_count": int(pr.get("scene_count", 0)),
                "valid_pixel_fraction": pr.get("valid_pixel_fraction"),
                "b04": pr.get("b04"),
                "b04_b03_ratio": pr.get("b04_b03_ratio"),
                "ndvi": pr.get("ndvi"),
                "ndwi": pr.get("ndwi"),
                "turbidity_index": pr.get("turbidity_index"),
                "chlorophyll_index": pr.get("chlorophyll_index"),
                "source_checksum": (pr.get("source_checksums") or {}).get("sentinel2_stac"),
                "missing_reason": (pr.get("missing_reason") or {}).get(
                    "turbidity_index", "no_valid_sentinel2_composite"
                ),
            }
        print(f"Reused verified CDSE optical composites from {reuse_optical_from}")
    else:
        optical_monthly, optical_receipts = fetch_sentinel2_monthly_stats(
            sites=sites,
            start_date=start_date,
            end_date=end_date,
            max_cloud_fraction=float(sat_cfg["max_cloud_fraction"]["value"]),
            excluded_scl_classes=list(sat_cfg["excluded_scl_classes"]["value"]),
        )
    known_checksums.update(r["sha256"] for r in optical_receipts)

    match_by_site = {m["site_id"]: m for m in glofas_matches}
    enriched_sites = [
        {
            **site,
            "distance_to_cell_km": match_by_site[site["site_id"]]["distance_to_cell_km"],
            "discharge_source": match_by_site[site["site_id"]]["discharge_source"],
        }
        for site in sites
    ]

    pred_rows = build_predictor_table(
        sites=enriched_sites,
        months=months,
        glofas_monthly=glofas_monthly,
        era5_monthly=era5_monthly,
        optical_monthly=optical_monthly,
        calibration_status="provisional_uncalibrated",
        lag_months=tuple(int(x) for x in pred_cfg["lag_months"]["value"]),
        high_cloud_loss_downgrade_pct=float(pred_cfg["high_cloud_loss_downgrade_pct"]["value"]),
        distance_downgrade_km=float(pred_cfg["glofas_distance_downgrade_km"]["value"]),
    )

    target_rows, target_summary = build_target_table(
        predictor_rows=pred_rows,
        level_0_column=str(target_cfg["level_0_target_column"]["value"]),
        field_records=[],
        excluded_features=tuple(target_cfg["level_0_disjoint_excluded_features"]["value"]),
        saturation_warning_pct=float(target_cfg["saturation_tie_warning_pct"]["value"]),
    )
    dataset_rows = [{**p, "target_level": t["target_level"], "target_tag": t["target_tag"]} for p, t in zip(pred_rows, target_rows)]

    commit_hash = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True
    ).strip()
    audit_report = run_leakage_audit(
        rows=dataset_rows,
        target_name=str(target_cfg["level_0_target_column"]["value"]),
        feature_names=list(pred_cfg["allowed_hydro_met_features"]["value"]),
        banned_features=set(target_cfg["level_0_disjoint_excluded_features"]["value"]),
        target_level=0,
        single_abs_r_max=float(pred_cfg["leakage_single_feature_abs_r_max"]["value"]),
        single_r2_max=float(pred_cfg["leakage_single_feature_r2_max"]["value"]),
        full_ols_r2_max=float(pred_cfg["leakage_full_ols_r2_max"]["value"]),
        known_provenance_checksums=known_checksums,
        require_provenance=True,
        commit_hash=commit_hash,
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "b6_b7_dataset.json").write_text(json.dumps(dataset_rows, indent=2) + "\n", encoding="utf-8")
    (output_dir / "audit_report.json").write_text(json.dumps(audit_report, indent=2) + "\n", encoding="utf-8")
    (output_dir / "glofas_cell_matches.json").write_text(json.dumps(glofas_matches, indent=2) + "\n", encoding="utf-8")
    (output_dir / "target_summary.json").write_text(json.dumps(target_summary, indent=2) + "\n", encoding="utf-8")
    (output_dir / "optical_stats_provenance.json").write_text(json.dumps(optical_receipts, indent=2) + "\n", encoding="utf-8")

    return {
        "rows_written": len(dataset_rows),
        "audit_status": audit_report["audit_status"],
        "violations": audit_report["violation_count"],
        "target_summary": target_summary,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare real audited B6/B7 dataset in Colab")
    parser.add_argument("--raw-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--reuse-optical-from", default=None, type=Path)
    parser.add_argument("--year", default=None, type=int)
    parser.add_argument("--end-month", default=12, type=int)
    parser.add_argument("--provenance-dir", default=None, type=Path)
    args = parser.parse_args()
    summary = prepare_dataset(
        raw_dir=args.raw_dir,
        output_dir=args.output_dir,
        reuse_optical_from=args.reuse_optical_from,
        year=args.year,
        end_month=args.end_month,
        provenance_dir=args.provenance_dir,
    )
    print(json.dumps(summary, indent=2))
    return 0 if summary["audit_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
