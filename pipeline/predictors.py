"""Pipeline Stage 6: predictors table builder and GloFAS cell matcher (stdlib only).

Builds monthly site-level predictor rows strictly from real, provenance-verified
inputs (DEC-018):
- Never substitutes 0.0 for missing extractions or out-of-window lags.
- Records missing_reason for every null predictor field.
- Records verified source SHA256 checksums on every row.
- Computes DEC-026 read-only evidence-grade downgrade flags without modifying sites.csv.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometres between two WGS84 coordinates."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


def generate_study_months(start_date: str, end_date: str) -> list[str]:
    """Return inclusive YYYY-MM list from YYYY-MM-DD start and end dates."""
    s_year, s_month = int(start_date[:4]), int(start_date[5:7])
    e_year, e_month = int(end_date[:4]), int(end_date[5:7])
    if (s_year, s_month) > (e_year, e_month):
        raise ValueError(f"start_date {start_date} is after end_date {end_date}")
    months: list[str] = []
    year, month = s_year, s_month
    while (year, month) <= (e_year, e_month):
        months.append(f"{year:04d}-{month:02d}")
        month += 1
        if month == 13:
            month = 1
            year += 1
    return months


def _shift_month(ym: str, lag: int) -> str:
    year, month = int(ym[:4]), int(ym[5:7])
    total = year * 12 + (month - 1) - lag
    new_year, new_month0 = divmod(total, 12)
    return f"{new_year:04d}-{new_month0 + 1:02d}"


def match_nearest_wet_glofas_cell(
    *,
    site_id: str,
    site_lat: float,
    site_lon: float,
    grid_cells: list[dict[str, Any]],
    max_search_deg: float = 0.25,
    has_gauge: bool = False,
    distance_downgrade_km: float = 15.0,
) -> dict[str, Any]:
    """Match a site to its nearest wet/active GloFAS grid cell within max_search_deg.

    Dry/inactive cells (is_wet=False or mean_discharge is None or <= 0) are ignored
    so a site is never silently snapped to a zero-discharge land cell.
    """
    candidates: list[tuple[float, dict[str, Any]]] = []
    for cell in grid_cells:
        if not cell.get("is_wet", False):
            continue
        clat = cell.get("lat")
        clon = cell.get("lon")
        if clat is None or clon is None:
            continue
        if abs(clat - site_lat) > max_search_deg or abs(clon - site_lon) > max_search_deg:
            continue
        dist_km = haversine_km(site_lat, site_lon, float(clat), float(clon))
        candidates.append((dist_km, cell))

    if not candidates:
        return {
            "site_id": site_id,
            "cell_id": None,
            "cell_lat": None,
            "cell_lon": None,
            "distance_to_cell_km": None,
            "discharge_source": "no_wet_glofas_cell_within_radius",
            "discharge_check_downgrade": not has_gauge,
            "downgrade_reason": (
                "No gauge check and no active GloFAS wet cell within search radius"
                if not has_gauge
                else None
            ),
        }

    candidates.sort(key=lambda item: (item[0], str(item[1].get("cell_id", ""))))
    best_dist, best_cell = candidates[0]
    rounded_dist = round(best_dist, 3)
    downgrade = (not has_gauge) and (rounded_dist > distance_downgrade_km)
    return {
        "site_id": site_id,
        "cell_id": str(best_cell["cell_id"]),
        "cell_lat": float(best_cell["lat"]),
        "cell_lon": float(best_cell["lon"]),
        "distance_to_cell_km": rounded_dist,
        "discharge_source": "gauge" if has_gauge else "glofas_ewds_v4_0",
        "discharge_check_downgrade": downgrade,
        "downgrade_reason": (
            f"No gauge check and nearest GloFAS cell is {rounded_dist:.1f} km away (> {distance_downgrade_km:.1f} km)"
            if downgrade
            else None
        ),
    }


def load_provenance_checksums(provenance_dir: Path) -> set[str]:
    """Load verified SHA256 checksums from B3 *.provenance.json receipts."""
    checksums: set[str] = set()
    if not provenance_dir.is_dir():
        return checksums
    for receipt_path in sorted(provenance_dir.glob("*.provenance.json")):
        payload = json.loads(receipt_path.read_text(encoding="utf-8"))
        sha = payload.get("sha256")
        if isinstance(sha, str) and len(sha) == 64:
            checksums.add(sha)
    return checksums


def _clean_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    f = float(val)
    if math.isnan(f) or math.isinf(f):
        return None
    return f


def build_predictor_table(
    *,
    sites: list[dict[str, Any]],
    months: list[str],
    glofas_monthly: dict[tuple[str, str], dict[str, Any]],
    era5_monthly: dict[tuple[str, str], dict[str, Any]],
    optical_monthly: dict[tuple[str, str], dict[str, Any]],
    calibration_status: str = "provisional_uncalibrated",
    lag_months: tuple[int, ...] = (0, 1, 2),
    high_cloud_loss_downgrade_pct: float = 50.0,
    distance_downgrade_km: float = 15.0,
) -> list[dict[str, Any]]:
    """Assemble monthly predictor rows with explicit lags, checksums, and missing flags."""
    if not months:
        return []
    month_set = set(months)
    rows: list[dict[str, Any]] = []

    for site in sites:
        site_id = str(site["site_id"])
        raw_dist = site.get("distance_to_cell_km")
        distance_km = None if raw_dist in (None, "") else float(raw_dist)
        has_gauge = str(site.get("discharge_source", "")).startswith("gauge")
        discharge_downgrade = (not has_gauge) and (
            distance_km is None or distance_km > distance_downgrade_km
        )

        # Compute site-level cloud loss share across study window (DEC-026).
        missing_optical_months = 0
        for m in months:
            opt = optical_monthly.get((site_id, m))
            if not opt or opt.get("scene_count", 0) == 0 or opt.get("turbidity_index") is None:
                missing_optical_months += 1
        cloud_loss_pct = (missing_optical_months / len(months)) * 100.0
        cloud_downgrade = cloud_loss_pct > high_cloud_loss_downgrade_pct

        for month in months:
            missing_reason: dict[str, str] = {}
            source_checksums: dict[str, str] = {}
            row: dict[str, Any] = {
                "site_id": site_id,
                "month": month,
                "stratum": site.get("stratum"),
                "calibration_status": calibration_status,
                "discharge_source": "gauge" if has_gauge else "glofas_ewds_v4_0",
                "distance_to_cell_km": distance_km,
                "cloud_loss_pct": round(cloud_loss_pct, 2),
                "cloud_loss_downgrade": cloud_downgrade,
                "discharge_check_downgrade": discharge_downgrade,
            }

            # GloFAS discharge with lags
            for lag in lag_months:
                lag_m = _shift_month(month, lag)
                mean_key = f"glofas_discharge_mean_lag{lag}"
                if lag_m not in month_set:
                    row[mean_key] = None
                    missing_reason[mean_key] = "lag_before_study_window"
                    if lag == 0:
                        row["glofas_discharge_max_lag0"] = None
                        row["glofas_discharge_p90_lag0"] = None
                        missing_reason["glofas_discharge_max_lag0"] = "lag_before_study_window"
                        missing_reason["glofas_discharge_p90_lag0"] = "lag_before_study_window"
                    continue
                rec = glofas_monthly.get((site_id, lag_m))
                if not rec:
                    row[mean_key] = None
                    missing_reason[mean_key] = "missing_glofas_record"
                    if lag == 0:
                        row["glofas_discharge_max_lag0"] = None
                        row["glofas_discharge_p90_lag0"] = None
                        missing_reason["glofas_discharge_max_lag0"] = "missing_glofas_record"
                        missing_reason["glofas_discharge_p90_lag0"] = "missing_glofas_record"
                    continue
                mean_val = _clean_float(rec.get("mean"))
                row[mean_key] = mean_val
                if mean_val is None:
                    missing_reason[mean_key] = "missing_glofas_value"
                if rec.get("source_checksum"):
                    source_checksums[f"glofas_lag{lag}"] = str(rec["source_checksum"])
                if lag == 0:
                    max_val = _clean_float(rec.get("max"))
                    p90_val = _clean_float(rec.get("p90"))
                    row["glofas_discharge_max_lag0"] = max_val
                    row["glofas_discharge_p90_lag0"] = p90_val
                    if max_val is None:
                        missing_reason["glofas_discharge_max_lag0"] = "missing_glofas_value"
                    if p90_val is None:
                        missing_reason["glofas_discharge_p90_lag0"] = "missing_glofas_value"

            # ERA5 weather with precipitation lags + concurrent evap/wind/temp
            for lag in lag_months:
                lag_m = _shift_month(month, lag)
                p_key = f"era5_precipitation_lag{lag}"
                if lag_m not in month_set:
                    row[p_key] = None
                    missing_reason[p_key] = "lag_before_study_window"
                    continue
                rec = era5_monthly.get((site_id, lag_m))
                if not rec:
                    row[p_key] = None
                    missing_reason[p_key] = "missing_era5_record"
                    continue
                p_val = _clean_float(rec.get("precipitation"))
                row[p_key] = p_val
                if p_val is None:
                    missing_reason[p_key] = "missing_era5_value"
                if rec.get("source_checksum"):
                    source_checksums[f"era5_lag{lag}"] = str(rec["source_checksum"])

            era_curr = era5_monthly.get((site_id, month))
            for src_col, out_col in (
                ("total_evaporation", "era5_total_evaporation_lag0"),
                ("wind_speed_10m", "era5_wind_speed_10m_lag0"),
                ("temperature_2m", "era5_temperature_2m_lag0"),
            ):
                if not era_curr:
                    row[out_col] = None
                    missing_reason[out_col] = "missing_era5_record"
                else:
                    v = _clean_float(era_curr.get(src_col))
                    row[out_col] = v
                    if v is None:
                        missing_reason[out_col] = "missing_era5_value"

            # B4 Sentinel-2 monthly optical indices (kept flagged for B7 disjointness)
            opt = optical_monthly.get((site_id, month))
            if not opt:
                row["scene_count"] = 0
                row["valid_pixel_fraction"] = None
                for idx_col in ("b04", "b04_b03_ratio", "ndvi", "ndwi", "turbidity_index", "chlorophyll_index"):
                    row[idx_col] = None
                    missing_reason[idx_col] = "no_valid_sentinel2_composite"
            else:
                row["scene_count"] = int(opt.get("scene_count", 0))
                row["valid_pixel_fraction"] = _clean_float(opt.get("valid_pixel_fraction"))
                if opt.get("source_checksum"):
                    source_checksums["sentinel2_stac"] = str(opt["source_checksum"])
                for idx_col in ("b04", "b04_b03_ratio", "ndvi", "ndwi", "turbidity_index", "chlorophyll_index"):
                    val = _clean_float(opt.get(idx_col))
                    row[idx_col] = val
                    if val is None:
                        missing_reason[idx_col] = str(
                            opt.get("missing_reason", "masked_or_undefined_index")
                        )

            row["source_checksums"] = source_checksums
            row["missing_reason"] = missing_reason
            rows.append(row)

    return rows
